"""Clasifica reportes reales de Trivy y aplica la politica de entrega."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent.parent


def evaluate_trivy(report):
    if report.get('SchemaVersion') != 2 or not isinstance(report.get('Results'), list):
        raise ValueError('Reporte Trivy ausente o con esquema inesperado')
    counts, blocking = Counter(), []
    for result in report['Results']:
        for item in result.get('Vulnerabilities') or []:
            severity = item.get('Severity')
            if severity not in ['UNKNOWN', 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL']:
                raise ValueError('La vulnerabilidad no informa una severidad reconocida')
            counts[severity] += 1
            if severity == 'CRITICAL' or (severity == 'HIGH' and item.get('FixedVersion')):
                blocking.append({'id': item['VulnerabilityID'], 'package': item['PkgName'],
                                 'severity': severity, 'installed': item.get('InstalledVersion'),
                                 'fixed': item.get('FixedVersion', '')})
    return {'counts': dict(counts), 'blocking': blocking, 'passed': not blocking}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision', required=True)
    args = parser.parse_args()
    manifest = json.loads((ROOT / 'artifacts/images-manifest.json').read_text())
    if manifest['revision'] != args.revision:
        raise ValueError('Las imagenes no corresponden al commit aprobado')
    reports = ROOT / 'reports'
    reports.mkdir(exist_ok=True)
    targets = {name: image['reference'] for name, image in manifest['images'].items()}
    summary = {'revision': args.revision, 'policy': 'CRITICAL: bloquea siempre; HIGH: bloquea cuando hay version corregida', 'images': {}}
    for name, image in targets.items():
        path = reports / f'trivy-{name}.json'
        subprocess.run(['trivy', 'image', '--no-progress', '--scanners', 'vuln', '--format', 'json', '--list-all-pkgs',
                        '--output', str(path), '--exit-code', '0', '--timeout', '10m', image],
                       check=True, timeout=660)
        summary['images'][name] = {'image': image, **evaluate_trivy(json.loads(path.read_text()))}
        subprocess.run(['trivy', 'image', '--no-progress', '--format', 'cyclonedx', '--output',
                        str(reports / f'sbom-{name}.cdx.json'), '--timeout', '5m', image], check=True, timeout=360)
    summary['passed'] = all(v['passed'] for v in summary['images'].values())
    (reports / 'seguridad-imagenes.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    return 0 if summary['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
