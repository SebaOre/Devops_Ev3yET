"""Genera el dashboard a partir de Jobs API, JUnit, cobertura y pruebas HTTP reales."""
import argparse
from datetime import datetime, timezone
import html
import json
import os
import re
from pathlib import Path
import xml.etree.ElementTree as ET
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent


def cpu_millicores(quantity):
    match = re.fullmatch(r'([0-9]+(?:\.[0-9]+)?)(n|u|m)?', quantity)
    if not match:
        raise ValueError('Cantidad de CPU no reconocida')
    return float(match[1]) * {'n': 0.000001, 'u': 0.001, 'm': 1, None: 1000}[match[2]]


def memory_bytes(quantity):
    match = re.fullmatch(r'([0-9]+(?:\.[0-9]+)?)(Ki|Mi|Gi|Ti)?', quantity)
    if not match:
        raise ValueError('Cantidad de memoria no reconocida')
    return float(match[1]) * {None: 1, 'Ki': 1024, 'Mi': 1024**2, 'Gi': 1024**3, 'Ti': 1024**4}[match[2]]


def coverage_values(path):
    if not path.exists():
        return None
    root = ET.parse(path).getroot()
    total = int(root.get('lines-valid')) + int(root.get('branches-valid'))
    covered = int(root.get('lines-covered')) + int(root.get('branches-covered'))
    return round(100 * covered / total, 2) if total else None


def http_availability(record):
    samples = [s for s in record.get('http_samples', []) if s['phase'] == 'verificacion-final']
    return round(100 * sum(200 <= s['status'] < 400 for s in samples) / len(samples), 2) if samples else None


def dashboard(data):
    def value(item, suffix=''):
        return 'Sin dato' if item is None else html.escape(str(item)) + suffix
    cards = [('Cobertura de servicios', value(data['coverage_combined_percent'], '%')),
             ('Build', value(data['build_duration_seconds'], ' s')),
             ('Jobs fallidos', value(data['failed_jobs'])),
             ('HTTP final', value(data['http_availability_percent'], '%'))]
    card_html = ''.join(f'<article><span>{html.escape(name)}</span><strong>{val}</strong></article>' for name, val in cards)
    rows = ''.join('<tr><td>' + html.escape(j['name']) + '</td><td>' + html.escape(j['conclusion'] or j['status']) +
                   '</td><td>' + value(j['seconds'], ' s') + '</td></tr>' for j in data['jobs'])
    return f'''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Examen transversal · Métricas de entrega</title><style>
body{{font:16px system-ui,sans-serif;background:#f3f6fb;color:#142338;margin:0;padding:36px;max-width:1160px;margin:auto}}
h1{{font-size:32px;margin:8px 0}}p{{line-height:1.6}}.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:16px;margin:28px 0}}
article,section{{background:white;border:1px solid #dae2ee;border-radius:12px;padding:22px}}article span{{display:block;color:#526178}}strong{{display:block;font-size:32px;margin-top:12px}}
table{{border-collapse:collapse;width:100%}}th,td{{text-align:left;border-bottom:1px solid #e4e9f1;padding:12px}}a{{color:#145cc2}}code{{overflow-wrap:anywhere}}
footer{{font-size:14px;color:#526178;margin-top:24px}}@media(max-width:600px){{body{{padding:18px}}td,th{{padding:8px}}}}
</style><header><small>DOY0101 · Ingeniería DevOps</small><h1>Examen transversal</h1>
<p>Métricas de la ejecución <a href="{html.escape(data['run_url'], quote=True)}">{data['run_id']}</a>.
Commit <code>{html.escape(data['revision'])}</code>.</p></header><div class="cards">{card_html}</div>
<section><h2>Etapas del pipeline</h2><table><thead><tr><th>Etapa</th><th>Estado observado</th><th>Duración</th></tr></thead><tbody>{rows}</tbody></table></section>
<footer>Generado: {html.escape(data['generated_at_utc'])}. Datos de GitHub Actions y reportes de esta ejecución.
La disponibilidad corresponde a {data['http_final_samples']} comprobaciones HTTP finales; no representa un SLA ni disponibilidad continua.
Los fallos HTTP controlados se registran por separado ({data['controlled_http_errors']}). Las etapas sin dato no se presentan como aprobadas.</footer></html>'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-id', default=os.getenv('GITHUB_RUN_ID'), required=False)
    parser.add_argument('--revision', default=os.getenv('GITHUB_SHA'), required=False)
    args = parser.parse_args()
    repository = os.getenv('GITHUB_REPOSITORY', 'SebaOre/Devops_Ev-2')
    headers = {'User-Agent': 'Devops-Examen', 'Authorization': 'Bearer ' + os.environ['GITHUB_TOKEN']}
    base = f'https://api.github.com/repos/{repository}/actions/runs/{args.run_id}'
    with urlopen(Request(base, headers=headers), timeout=30) as response:
        run = json.load(response)
    with urlopen(Request(base + '/jobs?filter=latest&per_page=100', headers=headers), timeout=30) as response:
        raw_jobs = json.load(response)['jobs']
    if run['event'] != 'pull_request' and run['head_sha'] != args.revision:
        raise ValueError('Las metricas no corresponden al commit de la ejecucion')
    jobs = []
    for job in raw_jobs:
        if job['name'] in ['Metricas del pipeline', 'Comprobar entrega']:
            continue
        seconds = None
        if job['started_at'] and job['completed_at']:
            seconds = (datetime.fromisoformat(job['completed_at'].replace('Z', '+00:00')) -
                       datetime.fromisoformat(job['started_at'].replace('Z', '+00:00'))).total_seconds()
        jobs.append({'name': job['name'], 'status': job['status'], 'conclusion': job['conclusion'], 'seconds': seconds})
    reports = ROOT / 'reports'
    reports.mkdir(exist_ok=True)
    kube_path = reports / 'kubernetes.json'
    kube = json.loads(kube_path.read_text()) if kube_path.exists() else {}
    build = next((j['seconds'] for j in jobs if j['name'].startswith('Construir')), None)
    final_samples = [s for s in kube.get('http_samples', []) if s['phase'] == 'verificacion-final']
    controlled = [s for s in kube.get('http_samples', []) if s['phase'] == 'fallo-controlado' and s['status'] >= 500]
    data = {'generated_at_utc': datetime.now(timezone.utc).isoformat(), 'run_id': args.run_id,
            'run_url': run['html_url'], 'revision': args.revision, 'source_head_sha': run['head_sha'],
            'branch': run['head_branch'], 'jobs': jobs, 'coverage_combined_percent': coverage_values(reports / 'coverage.xml'),
            'build_duration_seconds': build, 'failed_jobs': sum(j['conclusion'] in ['failure', 'timed_out'] for j in jobs),
            'http_availability_percent': http_availability(kube), 'http_final_samples': len(final_samples),
            'controlled_http_errors': len(controlled), 'controlled_http_samples': controlled,
            'kubernetes_status': kube.get('status'), 'cleanup': kube.get('cleanup')}
    data['node_resources'] = [
        {'node': node['metadata']['name'], 'phase': sample['phase'], 'timestamp_utc': node['timestamp'],
         'cpu_millicores': cpu_millicores(node['usage']['cpu']), 'memory_bytes': memory_bytes(node['usage']['memory'])}
        for sample in kube.get('resource_samples', []) for node in sample['nodes']['items']]
    (reports / 'metricas-pipeline.json').write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    (reports / 'dashboard.html').write_text(dashboard(data), encoding='utf-8')
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as out:
            out.write(f'## Métricas del examen\n\nCommit: `{args.revision}`\n\n')
            out.write(f'Cobertura: {data["coverage_combined_percent"]}% · HTTP final: {data["http_availability_percent"]}% · Jobs fallidos: {data["failed_jobs"]}\n\n')
            out.write('El artefacto metricas contiene el dashboard HTML y los datos originales.\n')


if __name__ == '__main__':
    main()
