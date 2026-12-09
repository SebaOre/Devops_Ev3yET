"""Despliega el commit aprobado en Kubernetes, verifica la malla y retira el entorno."""
import argparse
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from uuid import uuid4

import yaml

from devops import desplegar_simulado
from devops.instalar_herramientas import verified_download
from k8s.scripts import render

ROOT = Path(__file__).resolve().parent.parent
NAMESPACE = 'examen'


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def ensure(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision', required=True)
    parser.add_argument('--local', action='store_true')
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    suffix = uuid4().hex[:10]
    cluster = f'examen-{suffix}'
    folder = ROOT / 'tmp' / cluster
    reports = ROOT / 'reports'
    reports.mkdir(exist_ok=True)
    folder.mkdir(parents=True, exist_ok=False)
    os.environ['KUBECONFIG'] = str(folder / 'kubeconfig')
    settings = json.loads((ROOT / 'devops/herramientas.json').read_text())
    record = {'revision': args.revision, 'cluster': cluster, 'namespace': NAMESPACE, 'provider': 'kind',
              'simulation': True, 'started_at_utc': timestamp(), 'status': 'failed', 'http_samples': [],
              'workflow_run_id': os.getenv('GITHUB_RUN_ID'), 'workflow_run_attempt': os.getenv('GITHUB_RUN_ATTEMPT')}
    forwards, handles, burners = [], [], []
    created, successful = False, False
    phase = 'aceptacion'

    def run(*command, timeout=300, check=True, input=None):
        result = subprocess.run(command, cwd=ROOT, capture_output=True, input=input, text=True,
                                encoding='utf-8', errors='replace', timeout=timeout)
        if check and result.returncode:
            raise RuntimeError(f'{command[0]} {command[1:3]}: {(result.stdout + result.stderr)[-6000:]}')
        return result

    def kub(*command, **kwargs):
        return run('kubectl', *command, **kwargs)

    def kubejson(*command):
        return json.loads(kub(*command, '-o', 'json').stdout)

    def save(name, data):
        (reports / name).write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')

    def apply(items):
        kub('apply', '-f', '-', input=json.dumps({'apiVersion': 'v1', 'kind': 'List', 'items': items}))

    def rollout(namespace, deployment):
        kub('-n', namespace, 'rollout', 'status', 'deployment/' + deployment, '--timeout=300s', timeout=330)

    def forward(namespace, service, port):
        with socket.socket() as listener:
            listener.bind(('127.0.0.1', 0))
            local_port = listener.getsockname()[1]
        logfile = open(folder / (service + '-forward.log'), 'w', encoding='utf-8')
        handles.append(logfile)
        child = subprocess.Popen(['kubectl', '-n', namespace, 'port-forward', 'service/' + service,
                                  f'{local_port}:{port}', '--address=127.0.0.1'], cwd=ROOT,
                                 stdout=logfile, stderr=subprocess.STDOUT)
        forwards.append(child)
        for _ in range(60):
            if child.poll() is not None:
                raise RuntimeError('El port-forward termino antes de estar disponible')
            try:
                with socket.create_connection(('127.0.0.1', local_port), timeout=1):
                    return f'http://127.0.0.1:{local_port}'
            except OSError:
                time.sleep(1)
        raise RuntimeError('El port-forward no estuvo disponible en el plazo esperado')

    def request(base, route, method='GET', payload=None, headers=None):
        started = time.monotonic()
        req = Request(base + route, data=None if payload is None else json.dumps(payload).encode(),
                      method=method, headers={'Content-Type': 'application/json', **(headers or {})})
        try:
            response = urlopen(req, timeout=15)
        except HTTPError as error:
            response = error
        with response:
            raw = response.read()
            try:
                content = json.loads(raw) if raw else None
            except ValueError:
                content = raw.decode('utf-8', errors='replace')
            record['http_samples'].append({'phase': phase, 'timestamp_utc': timestamp(),
                'method': method, 'route': route, 'status': response.status,
                'milliseconds': round((time.monotonic() - started) * 1000, 3)})
            return response.status, content

    network_existed = run('docker', 'network', 'inspect', 'kind', check=False).returncode == 0
    node_volumes = set()
    try:
        ensure(cluster not in run('kind', 'get', 'clusters').stdout.split(), 'El nombre del cluster ya existe')
        manifest = json.loads((ROOT / 'artifacts/images-manifest.json').read_text())
        ensure(manifest['revision'] == args.revision, 'El paquete corresponde a otro commit')
        if not args.local:
            ensure(args.revision == os.getenv('GITHUB_SHA'), 'La revision no coincide con Actions')
            ensure(manifest['workflow_run']['id'] == os.getenv('GITHUB_RUN_ID'), 'El paquete proviene de otra ejecucion')
            ensure(manifest['workflow_run']['attempt'] == os.getenv('GITHUB_RUN_ATTEMPT'), 'El paquete proviene de otro intento')
        run(sys.executable, 'devops/verificar_artefactos.py', '--load', '--revision', args.revision, timeout=240)
        record['artifact'] = manifest
        record['node_image'] = settings['kind_node_image']
        created = True
        print('Creando el entorno Kubernetes temporal...', flush=True)
        run('kind', 'create', 'cluster', '--name', cluster, '--config', 'k8s/examen/kind.yaml',
            '--image', settings['kind_node_image'], '--kubeconfig', os.environ['KUBECONFIG'], '--wait', '180s', timeout=600)
        node_names = run('kind', 'get', 'nodes', '--name', cluster).stdout.split()
        for node in node_names:
            for mount in json.loads(run('docker', 'inspect', node).stdout)[0]['Mounts']:
                if mount['Type'] == 'volume':
                    node_volumes.add(mount['Name'])
        record['nodes'] = kubejson('get', 'nodes')
        publication_path = ROOT / 'reports/publicacion.json'
        publication = json.loads(publication_path.read_text()) if publication_path.exists() else None
        if publication:
            ensure(publication['status'] == 'passed' and publication['revision'] == args.revision,
                   'La publicacion no corresponde al commit aprobado')
            images = {name: image['reference'] for name, image in publication['images'].items()}
            record['registry_images'] = images
        else:
            images = {name: image['reference'] for name, image in manifest['images'].items()}
            run('kind', 'load', 'docker-image', *images.values(), '--name', cluster, timeout=300)
            record['image_delivery'] = 'Paquete verificado del mismo run de Actions'
        for name, item in settings['manifests'].items():
            (folder / (name + '.yaml')).write_bytes(verified_download(item['url'], item['sha256']))
        print('Instalando Istio y observabilidad...', flush=True)
        run('istioctl', 'install', '--set', 'profile=default', '--set', 'meshConfig.accessLogFile=/dev/stdout',
            '--set', 'meshConfig.enableTracing=false', '--set', 'values.gateways.istio-ingressgateway.type=ClusterIP',
            '--set', 'values.pilot.resources.requests.cpu=100m', '--set', 'values.pilot.resources.requests.memory=128Mi',
            '--set', 'values.global.proxy.resources.requests.cpu=50m', '--set', 'values.global.proxy.resources.requests.memory=64Mi',
            '--set', 'components.egressGateways[0].enabled=false', '-y', timeout=600)
        for service in ['istiod', 'istio-ingressgateway']:
            rollout('istio-system', service)
        for name in ['prometheus', 'kiali', 'metrics-server']:
            kub('apply', '-f', str(folder / (name + '.yaml')))
        kub('-n', 'kube-system', 'patch', 'deployment', 'metrics-server', '--type=json', '-p',
            '[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--kubelet-insecure-tls"}]')
        # kind utiliza certificados de kubelet autofirmados en esta simulacion aislada.
        rollout('kube-system', 'metrics-server')
        for service in ['prometheus', 'kiali']:
            rollout('istio-system', service)
        apps = folder / 'apps'
        old_env = {key: os.environ.get(key) for key in ['ECR_REGISTRY', 'IMAGE_TAG']}
        os.environ.update(ECR_REGISTRY='placeholder.invalid', IMAGE_TAG=args.revision)
        try:
            run(sys.executable, 'k8s/scripts/render.py', 'k8s/apps', str(apps))
        finally:
            for key, value in old_env.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
        shutil.copytree(ROOT / 'k8s/examen', folder / 'examen')
        objects = list(yaml.safe_load_all(kub('kustomize', str(folder / 'examen')).stdout))
        for obj in objects:
            if obj['kind'] == 'Deployment':
                name = obj['metadata']['name']
                obj['spec']['template']['spec']['containers'][0]['image'] = images[name]
        apply(objects)
        mesh = []
        for name in ['gateway', 'virtualservice', 'destinationrule', 'peerauthentication']:
            docs = list(yaml.safe_load_all((ROOT / f'k8s/istio/{name}.yaml').read_text()))
            for obj in docs:
                obj['metadata']['namespace'] = NAMESPACE
                mesh.append(obj)
        apply(mesh)
        for service in ['usuarios', 'estadisticas']:
            rollout(NAMESPACE, service)
        record['pods_initial'] = kubejson('-n', NAMESPACE, 'get', 'pods')
        for pod in record['pods_initial']['items']:
            statuses = pod['status'].get('containerStatuses', []) + pod['status'].get('initContainerStatuses', [])
            ensure(any(s['name'] == 'istio-proxy' and s.get('ready') for s in statuses),
                   'Un pod de aplicacion no tiene el proxy Istio preparado')
        record['storage'] = kubejson('-n', NAMESPACE, 'get', 'pvc')
        ingress = forward('istio-system', 'istio-ingressgateway', 80)
        for _ in range(60):
            try:
                if request(ingress, '/health')[0] == 200:
                    break
            except (URLError, OSError):
                pass
            time.sleep(2)
        else:
            raise RuntimeError('La entrada de Istio no respondio')
        previous_http = desplegar_simulado.http
        desplegar_simulado.http = request
        def recreate():
            kub('-n', NAMESPACE, 'rollout', 'restart', 'deployment/usuarios')
            rollout(NAMESPACE, 'usuarios')
        try:
            record['acceptance_checks'] = desplegar_simulado.smoke(ingress, recreate)
        finally:
            desplegar_simulado.http = previous_http
        print('Verificando escalado por CPU...', flush=True)
        deadline = time.monotonic() + 150
        while time.monotonic() < deadline:
            hpa = kubejson('-n', NAMESPACE, 'get', 'hpa', 'estadisticas')
            status = hpa.get('status', {})
            if status.get('currentReplicas') == 2 and status.get('desiredReplicas') == 2 and status.get('currentMetrics'):
                record['hpa_before'] = hpa
                break
            time.sleep(10)
        else:
            raise RuntimeError('El HPA no alcanzo una base estable de dos replicas con metricas')
        record['scaling_test'] = {'method': 'Carga de CPU controlada dentro de los contenedores de estadisticas',
                                  'configured_duration_seconds': 100, 'started_at_utc': timestamp()}
        pods = kubejson('-n', NAMESPACE, 'get', 'pods', '-l', 'app=estadisticas')['items']
        load = 'import time\nend=time.monotonic()+100\nwhile time.monotonic()<end: sum(i*i for i in range(100000))'
        for pod in pods:
            burners.append(subprocess.Popen(['kubectl', '-n', NAMESPACE, 'exec', pod['metadata']['name'],
                '-c', 'estadisticas', '--', 'python', '-c', load], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        deadline = time.monotonic() + 210
        while time.monotonic() < deadline:
            hpa = kubejson('-n', NAMESPACE, 'get', 'hpa', 'estadisticas')
            if hpa.get('status', {}).get('currentReplicas', 0) >= 3:
                record['hpa_scaled'] = hpa
                rollout(NAMESPACE, 'estadisticas')
                record['pods_scaled'] = kubejson('-n', NAMESPACE, 'get', 'pods', '-l', 'app=estadisticas')
                record.setdefault('resource_samples', []).append({'phase': 'escalado', 'nodes':
                    json.loads(kub('get', '--raw', '/apis/metrics.k8s.io/v1beta1/nodes').stdout)})
                record['service_endpoints_scaled'] = kubejson('-n', NAMESPACE, 'get', 'endpointslices',
                    '-l', 'kubernetes.io/service-name=estadisticas')
                phase = 'escalado'
                for _ in range(15):
                    ensure(request(ingress, '/stats')[0] == 200, 'Una replica escalada no respondio')
                break
            time.sleep(10)
        else:
            raise RuntimeError('El HPA no demostro el aumento a tres replicas')
        for child in burners:
            ensure(child.wait(timeout=130) == 0, 'La carga controlada no termino correctamente')
        record['scaling_test']['load_finished_at_utc'] = timestamp()
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            hpa = kubejson('-n', NAMESPACE, 'get', 'hpa', 'estadisticas')
            if hpa.get('status', {}).get('currentReplicas') == 2 and hpa['status'].get('desiredReplicas') == 2:
                record['hpa_restored'] = hpa
                break
            time.sleep(10)
        else:
            raise RuntimeError('El HPA no demostro la reduccion a dos replicas')
        print('Verificando deteccion de errores y restauracion de la ruta...', flush=True)
        route = next(obj for obj in mesh if obj['kind'] == 'VirtualService')
        modified = json.loads(json.dumps(route))
        rule = json.loads(json.dumps(route['spec']['http'][0]))
        rule['name'] = 'prueba-controlada'
        rule['match'][0]['headers'] = {'x-examen-fallo': {'exact': 'enabled'}}
        rule['fault'] = {'abort': {'httpStatus': 500, 'percentage': {'value': 100}}}
        rule.pop('retries', None)
        modified['spec']['http'].insert(0, rule)
        phase = 'fallo-controlado'
        try:
            apply([modified])
            time.sleep(5)
            for _ in range(5):
                ensure(request(ingress, '/stats', headers={'x-examen-fallo': 'enabled'})[0] == 500,
                       'La regla de fallo no produjo el HTTP 500 esperado')
            phase = 'observabilidad'
            # Kiali calcula tasas: necesita trafico reciente entre dos scrapes.
            for _ in range(30):
                ensure(request(ingress, '/stats')[0] == 200, 'Fallo el trafico de observabilidad')
                time.sleep(1)
            time.sleep(20)
            kiali = forward('istio-system', 'kiali', 20001)
            graph_url = '/kiali/api/namespaces/graph?' + urlencode({'namespaces': NAMESPACE, 'duration': '300s',
                'graphType': 'app', 'injectServiceNodes': 'true', 'appenders': 'deadNode,sidecarsCheck,serviceEntry,istio'})
            with urlopen(kiali + graph_url, timeout=30) as response:
                graph = json.load(response)
            save('kiali-grafo.json', graph)
            elements = graph.get('elements', {})
            apps = {node.get('data', {}).get('app') for node in elements.get('nodes', [])}
            ensure({'usuarios', 'estadisticas'} <= apps and elements.get('edges'),
                   'Kiali no acredito la comunicacion entre usuarios y estadisticas')
            record['kiali'] = {'nodes': len(elements['nodes']), 'edges': len(elements['edges']),
                              'observed_apps': sorted(app for app in apps if app)}
        finally:
            apply([route])
        phase = 'verificacion-final'
        time.sleep(5)
        for _ in range(10):
            ensure(request(ingress, '/stats')[0] == 200, 'La ruta no se recupero tras el fallo controlado')
        prometheus = forward('istio-system', 'prometheus', 9090)
        time.sleep(20)  # Permite al recolector observar las solicitudes finales.
        queries = {
            'requests': 'sum(istio_requests_total{destination_service_namespace="examen"}) by (source_workload,destination_workload,response_code)',
            'mtls': 'sum(istio_requests_total{destination_service_namespace="examen",connection_security_policy="mutual_tls"})',
            'latency_p95': 'histogram_quantile(0.95,sum(rate(istio_request_duration_milliseconds_bucket{destination_service_namespace="examen"}[5m])) by (le,destination_workload))',
        }
        measurements = {}
        for name, query in queries.items():
            with urlopen(prometheus + '/api/v1/query?' + urlencode({'query': query}), timeout=30) as response:
                measurements[name] = json.load(response)
            ensure(measurements[name]['status'] == 'success' and measurements[name]['data']['result'],
                   'Prometheus no devolvio la serie ' + name)
            values = [float(item['value'][1]) for item in measurements[name]['data']['result']]
            ensure(any(math.isfinite(value) and value > 0 for value in values),
                   'Prometheus no acredito un valor positivo para ' + name)
        save('prometheus-metricas.json', measurements)
        record['pods_final'] = kubejson('-n', NAMESPACE, 'get', 'pods')
        record.setdefault('resource_samples', []).append({'phase': 'final', 'nodes':
            json.loads(kub('get', '--raw', '/apis/metrics.k8s.io/v1beta1/nodes').stdout)})
        record['services'] = kubejson('-n', NAMESPACE, 'get', 'services')
        record['pdb'] = kubejson('-n', NAMESPACE, 'get', 'pdb')
        record['status'] = 'passed'
        successful = True
    except Exception as error:
        record['error'] = str(error)
        print('ERROR:', error, flush=True)
    finally:
        for child in burners:
            if child.poll() is None:
                child.terminate()
        if created:
            for command, filename in [
                (['get', 'pods', '-A', '-o', 'wide'], 'kubernetes-pods-diagnostico.log'),
                (['get', 'events', '-A', '--sort-by=.metadata.creationTimestamp'], 'kubernetes-eventos-sistema.log'),
                (['-n', NAMESPACE, 'get', 'events', '--sort-by=.metadata.creationTimestamp'], 'kubernetes-eventos.log'),
                (['-n', NAMESPACE, 'logs', '-l', 'app=usuarios', '--all-containers=true', '--prefix=true', '--tail=100'], 'usuarios-kubernetes.log'),
                (['-n', NAMESPACE, 'logs', '-l', 'app=estadisticas', '--all-containers=true', '--prefix=true', '--tail=100'], 'estadisticas-kubernetes.log'),
            ]:
                try:
                    diagnostic = kub(*command, check=False, timeout=30)
                    (reports / filename).write_text(diagnostic.stdout + diagnostic.stderr, encoding='utf-8')
                except Exception:
                    pass
        for child in forwards:
            child.terminate()
            child.wait(timeout=15)
        for handle in handles:
            handle.close()
        try:
            if created:
                run('kind', 'delete', 'cluster', '--name', cluster, timeout=300)
            remaining = run('docker', 'ps', '-aq', '--filter', 'label=io.x-k8s.kind.cluster=' + cluster).stdout.split()
            volumes = [name for name in node_volumes if run('docker', 'volume', 'inspect', name, check=False).returncode == 0]
            for name in list(volumes):
                in_use = run('docker', 'ps', '-aq', '--filter', 'volume=' + name).stdout.split()
                if not in_use:
                    run('docker', 'volume', 'rm', name)
                    volumes.remove(name)
            if not network_existed:
                network = run('docker', 'network', 'inspect', 'kind', check=False)
                if network.returncode == 0 and not json.loads(network.stdout)[0].get('Containers'):
                    run('docker', 'network', 'rm', 'kind')
            record['cleanup'] = {'completed': not remaining and not volumes, 'containers': remaining,
                                 'volumes': volumes, 'preexisting_kind_network_preserved': network_existed}
            ensure(record['cleanup']['completed'], 'Quedaron recursos propios del cluster temporal')
        except Exception as error:
            record['cleanup'] = {'completed': False, 'error': str(error)}
            successful = False
        record['status'] = 'passed' if successful else 'failed'
        record['finished_at_utc'] = timestamp()
        save('kubernetes.json', record)
    return 0 if successful else 1


if __name__ == '__main__':
    raise SystemExit(main())
