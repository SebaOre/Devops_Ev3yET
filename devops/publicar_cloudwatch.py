"""Publica metricas y eventos reales de CI y configura su dashboard y alarma."""
import argparse
from datetime import datetime, timezone
import json
import os
import re
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parent.parent
GROUP = '/devops/examen/pipeline'
NAMESPACE = 'DOY0101/Examen'
DASHBOARD = 'DevOps-Examen-Transversal'
ALARM = 'DevOps-Examen-ControlHTTP'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--region', default=os.getenv('AWS_REGION', 'us-east-1'))
    args = parser.parse_args()
    expected = os.environ['AWS_ACCOUNT_ID']
    directory = ROOT / 'tmp/cloudwatch-examen'
    directory.mkdir(parents=True, exist_ok=True)
    def aws(service, operation, *parameters, missing=()):
        command = ['aws', service, operation, *parameters, '--region', args.region, '--output', 'json', '--no-cli-pager']
        r = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=90)
        if r.returncode:
            if any('(' + code + ')' in r.stderr for code in missing):
                return None
            raise RuntimeError(f'{service} {operation}: {r.stderr.strip()}')
        return json.loads(r.stdout) if r.stdout.strip() else {}
    def parameter(name, value):
        path = directory / name
        path.write_text(json.dumps(value), encoding='utf-8')
        return 'file://' + str(path.resolve())
    identity = aws('sts', 'get-caller-identity')
    if identity['Account'] != expected:
        raise ValueError('La cuenta AWS no coincide con la configurada para el examen')
    data = json.loads((ROOT / 'reports/metricas-pipeline.json').read_text())
    dimensions = [{'Name': 'Repository', 'Value': 'SebaOre/Devops_Ev-2'}, {'Name': 'Branch', 'Value': 'examen-transversal'}]
    metrics = []
    now = datetime.now(timezone.utc).isoformat()
    for name, key, unit in [('BuildDuration', 'build_duration_seconds', 'Seconds'),
                            ('Coverage', 'coverage_combined_percent', 'Percent'),
                            ('FailedJobs', 'failed_jobs', 'Count'),
                            ('HttpAvailability', 'http_availability_percent', 'Percent')]:
        if data.get(key) is not None:
            metrics.append({'MetricName': name, 'Dimensions': dimensions, 'Timestamp': now,
                            'Value': data[key], 'Unit': unit})
    if data.get('controlled_http_samples'):
        metrics.append({'MetricName': 'ControlledHttpErrors', 'Dimensions': dimensions,
                        'Timestamp': data['controlled_http_samples'][-1]['timestamp_utc'],
                        'Value': len(data['controlled_http_samples']), 'Unit': 'Count'})
    for sample in data.get('node_resources', []):
        match = re.search(r'(control-plane|worker2|worker)$', sample['node'])
        if not match:
            raise ValueError('El nodo no pertenece a la topologia declarada')
        node_dimensions = dimensions + [{'Name': 'Node', 'Value': match[1]}]
        for name, key, unit in [('NodeCpuMillicores', 'cpu_millicores', 'Count'), ('NodeMemory', 'memory_bytes', 'Bytes')]:
            metrics.append({'MetricName': name, 'Dimensions': node_dimensions, 'Timestamp': sample['timestamp_utc'],
                            'Value': sample[key], 'Unit': unit})
    aws('cloudwatch', 'put-metric-data', '--namespace', NAMESPACE, '--metric-data', parameter('metricas.json', metrics))
    aws('logs', 'create-log-group', '--log-group-name', GROUP, missing=('ResourceAlreadyExistsException',))
    aws('logs', 'put-retention-policy', '--log-group-name', GROUP, '--retention-in-days', '14')
    stream = str(data['run_id']) + '-' + os.getenv('GITHUB_RUN_ATTEMPT', '1')
    aws('logs', 'create-log-stream', '--log-group-name', GROUP, '--log-stream-name', stream,
        missing=('ResourceAlreadyExistsException',))
    events = [{'timestamp': int(time.time() * 1000), 'message': json.dumps(data)}]
    events.extend({'timestamp': int(datetime.fromisoformat(s['timestamp_utc']).timestamp() * 1000),
                   'message': json.dumps({'revision': data['revision'], 'run_id': data['run_id'], **s})}
                  for s in data.get('controlled_http_samples', []))
    aws('logs', 'put-log-events', '--log-group-name', GROUP, '--log-stream-name', stream,
        '--log-events', parameter('eventos.json', sorted(events, key=lambda e: e['timestamp'])))
    widgets = []
    for i, (name, title) in enumerate([('BuildDuration', 'Duracion de build (s)'), ('Coverage', 'Cobertura de servicios (%)'),
                                      ('FailedJobs', 'Jobs fallidos'), ('HttpAvailability', 'Muestra HTTP final (%)'),
                                      ('ControlledHttpErrors', 'Errores HTTP de la prueba controlada')]):
        widgets.append({'type': 'metric', 'x': (i % 2) * 12, 'y': (i // 2) * 6, 'width': 12, 'height': 6,
                        'properties': {'region': args.region, 'title': title, 'period': 60, 'stat': 'Maximum',
                            'metrics': [[NAMESPACE, name, 'Repository', 'SebaOre/Devops_Ev-2', 'Branch', 'examen-transversal']]}})
    widgets.append({'type': 'log', 'x': 0, 'y': 18, 'width': 24, 'height': 7,
                    'properties': {'region': args.region, 'title': 'Evidencia de CI y prueba de fallo',
                        'query': f'SOURCE \'{GROUP}\' | fields @timestamp, revision, run_id, phase, status | sort @timestamp desc | limit 30',
                        'view': 'table'}})
    for name, title, x in [('NodeCpuMillicores', 'CPU de nodos reportada por Metrics Server (millicores)', 0),
                            ('NodeMemory', 'Memoria de nodos reportada por Metrics Server (bytes)', 12)]:
        widgets.append({'type': 'metric', 'x': x, 'y': 25, 'width': 12, 'height': 6,
                        'properties': {'region': args.region, 'title': title, 'period': 60, 'stat': 'Average',
                            'metrics': [[NAMESPACE, name, 'Repository', 'SebaOre/Devops_Ev-2', 'Branch', 'examen-transversal', 'Node', node]
                                        for node in ['control-plane', 'worker', 'worker2']]}})
    aws('cloudwatch', 'put-dashboard', '--dashboard-name', DASHBOARD,
        '--dashboard-body', parameter('dashboard.json', {'widgets': widgets}))
    alarm = {'AlarmName': ALARM, 'AlarmDescription': 'Prueba controlada HTTP 500 del examen; sin acciones de notificacion.',
             'Namespace': NAMESPACE, 'MetricName': 'ControlledHttpErrors', 'Dimensions': dimensions,
             'Statistic': 'Sum', 'Period': 60, 'EvaluationPeriods': 15, 'DatapointsToAlarm': 1,
             'Threshold': 1, 'ComparisonOperator': 'GreaterThanOrEqualToThreshold', 'TreatMissingData': 'notBreaching'}
    aws('cloudwatch', 'put-metric-alarm', '--cli-input-json', parameter('alarma.json', alarm))
    state = aws('cloudwatch', 'describe-alarms', '--alarm-names', ALARM)
    if data.get('controlled_http_samples'):
        for _ in range(12):
            state = aws('cloudwatch', 'describe-alarms', '--alarm-names', ALARM)
            if state['MetricAlarms'][0]['StateValue'] == 'ALARM':
                break
            time.sleep(15)
    receipt = {'account': expected, 'region': args.region, 'namespace': NAMESPACE, 'dashboard': DASHBOARD,
               'log_group': GROUP, 'log_stream': stream, 'published_metrics': metrics, 'alarm': state,
               'revision': data['revision'], 'run_id': data['run_id'], 'timestamp_utc': now, 'status': 'passed'}
    receipt['alarm_control_test'] = ('observed' if state['MetricAlarms'][0]['StateValue'] == 'ALARM'
                                     else 'not_observed') if data.get('controlled_http_samples') else 'not_executed'
    (ROOT / 'reports/cloudwatch.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    print('Metricas, logs, dashboard y alarma del examen publicados y consultados.', flush=True)


if __name__ == '__main__':
    main()
