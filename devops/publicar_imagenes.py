"""Publica las imagenes aprobadas y registra referencias inmutables por digest."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision', required=True)
    parser.add_argument('--sesion-local', action='store_true')
    args = parser.parse_args()
    username = os.environ['DOCKERHUB_USERNAME']
    if not re.fullmatch(r'[a-z0-9][a-z0-9_-]{2,29}', username):
        raise ValueError('Usuario del registro invalido')
    report = {'revision': args.revision, 'registry': 'docker.io', 'username': username,
              'timestamp_utc': datetime.now(timezone.utc).isoformat(), 'status': 'failed', 'images': {}}
    env = os.environ.copy()
    reports = ROOT / 'reports'
    reports.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='examen-registry-') as config:
        if not args.sesion_local:
            env['DOCKER_CONFIG'] = config
        def run(*command, input=None):
            result = subprocess.run(command, cwd=ROOT, env=env, input=input, capture_output=True,
                                    text=True, encoding='utf-8', errors='replace', timeout=600)
            if result.returncode:
                raise RuntimeError(f'{command[0]} {command[1]} no pudo completar la operacion')
            return result.stdout
        try:
            run(sys.executable, 'devops/verificar_artefactos.py', '--load', '--revision', args.revision)
            manifest = json.loads((ROOT / 'artifacts/images-manifest.json').read_text())
            if manifest['revision'] != args.revision:
                raise ValueError('El paquete no coincide con el commit')
            if not args.sesion_local:
                secret = env.pop('DOCKERHUB_TOKEN')
                run('docker', 'login', '--username', username, '--password-stdin', input=secret)
                secret = None
            tag = args.revision + '-' + str(manifest['workflow_run']['id']) + '-' + str(manifest['workflow_run']['attempt'])
            for name, image in manifest['images'].items():
                if name == 'gateway':
                    continue  # El proxy de aceptacion viaja en el paquete; Kubernetes utiliza Istio.
                remote = f'docker.io/{username}/devops-{name}:{tag}'
                run('docker', 'tag', image['reference'], remote)
                run('docker', 'push', remote)
                actual = json.loads(run('docker', 'image', 'inspect', remote))[0]
                if actual['Id'] != image['image_id']:
                    raise ValueError('Se intento publicar una imagen diferente de la aprobada')
                repository = f'{username}/devops-{name}'
                digests = [d for d in actual.get('RepoDigests', []) if d.split('@')[0].removeprefix('docker.io/') == repository]
                if not digests:
                    raise ValueError('El registro no devolvio un digest para la imagen publicada')
                digest = digests[-1].split('@', 1)[1]
                report['images'][name] = {'tag': remote, 'digest': digest,
                    'reference': f'docker.io/{repository}@{digest}', 'image_id': actual['Id']}
                print(f'{name}: publicado y verificado por digest', flush=True)
            report['status'] = 'passed'
        finally:
            if not args.sesion_local:
                try:
                    run('docker', 'logout')
                except Exception:
                    # El directorio de credenciales temporal se elimina al salir.
                    print('No se pudo confirmar logout; se elimina la configuracion temporal.', flush=True)
            (reports / 'publicacion.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
