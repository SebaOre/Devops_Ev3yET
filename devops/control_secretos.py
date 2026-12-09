"""Escanea el historial Git y comprueba el detector con un canario transitorio."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import secrets
import subprocess

ROOT = Path(__file__).resolve().parent.parent


def main():
    reports = ROOT / 'reports'
    reports.mkdir(exist_ok=True)
    target = reports / 'gitleaks.json'
    scan = subprocess.run(['gitleaks', 'git', str(ROOT), '--log-opts=--all', '--redact=100',
                           '--no-banner', '--report-format=json', '--report-path', str(target)],
                          cwd=ROOT, timeout=300)
    if scan.returncode not in [0, 1] or not target.is_file():
        raise RuntimeError('Gitleaks no completo el escaneo del historial')
    findings = json.loads(target.read_text())
    for item in findings:
        item['Secret'] = '[REDACTED]'
        item['Match'] = '[REDACTED]'
    target.write_text(json.dumps(findings, indent=2) + '\n', encoding='utf-8')
    canary_path = reports / 'gitleaks-autoprueba.json'
    # El valor no es una credencial emitida por un proveedor y no se persiste.
    canary = 'GITHUB_TOKEN=ghp_' + secrets.token_hex(18)
    probe = subprocess.run(['gitleaks', 'stdin', '--redact=100', '--no-banner', '--report-format=json',
                            '--report-path', str(canary_path)], input=canary, cwd=ROOT,
                           text=True, capture_output=True, timeout=60)
    canary = None
    detected = probe.returncode == 1 and canary_path.is_file() and bool(json.loads(canary_path.read_text()))
    if canary_path.is_file():
        canary_report = json.loads(canary_path.read_text())
        for item in canary_report:
            item['Secret'] = '[REDACTED]'
            item['Match'] = '[REDACTED]'
        canary_path.write_text(json.dumps(canary_report, indent=2) + '\n', encoding='utf-8')
    summary = {'timestamp_utc': datetime.now(timezone.utc).isoformat(), 'revision': os.getenv('GITHUB_SHA'),
               'scope': 'Historial Git de las referencias descargadas', 'findings': len(findings),
               'synthetic_canary_rejected': detected, 'passed': scan.returncode == 0 and not findings and detected}
    (reports / 'seguridad-secretos.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    return 0 if summary['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
