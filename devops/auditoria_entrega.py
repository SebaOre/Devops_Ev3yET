"""Conserva el resultado de los controles y los hashes de sus evidencias."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    needs = json.loads(os.environ['NEEDS_JSON'])
    delivery = os.environ['DELIVERY_REQUIRED'] == 'true'
    required = ['validate', 'secrets', 'sonar', 'metrics']
    if delivery:
        required += ['build', 'acceptance', 'kubernetes']
        if os.environ['REQUIRE_PUBLICATION'] == 'true':
            required += ['publish']
    failed = [name for name in required if needs[name]['result'] != 'success']
    reports = ROOT / 'reports'
    files = []
    for path in sorted(reports.rglob('*')):
        if path.is_file() and path.name != 'auditoria-entrega.json':
            files.append({'path': path.relative_to(reports).as_posix(),
                          'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    result = {'schema_version': 2, 'revision': os.environ['GITHUB_SHA'], 'run_id': os.environ['GITHUB_RUN_ID'],
              'timestamp_utc': datetime.now(timezone.utc).isoformat(),
              'required_jobs': required, 'jobs': {name: item['result'] for name, item in needs.items()},
              'failed_required_jobs': failed, 'status': 'failed' if failed else 'passed',
              'evidence_sha256': files,
              'reference': 'NIST SP 800-218 SSDF v1.1; correspondencia tecnica, sin certificacion',
              'controls': {'PO.3': ['validate', 'secrets', 'build'], 'PO.4': required,
                           'PS.2': ['build', 'acceptance'], 'PS.3': ['build', 'publish'],
                           'PW.7': ['sonar'], 'PW.8': ['validate', 'acceptance', 'kubernetes'],
                           'RV.1': ['validate', 'secrets', 'build']}}
    reports.mkdir(exist_ok=True)
    (reports / 'auditoria-entrega.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    if failed:
        raise SystemExit('Entrega bloqueada por: ' + ', '.join(failed))
    print('Los controles obligatorios aprobaron; las etapas omitidas conservan su estado skipped.')


if __name__ == '__main__':
    main()
