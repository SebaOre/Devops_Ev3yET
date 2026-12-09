import json

import pytest

from devops.cambios_entrega import requires_delivery
from devops.metricas_pipeline import coverage_values, cpu_millicores, dashboard, http_availability, memory_bytes


@pytest.mark.parametrize('quantity,expected', [('100000000n', 100), ('50m', 50), ('0.5', 500)])
def test_cpu_quantity_keeps_the_correct_unit(quantity, expected):
    assert cpu_millicores(quantity) == pytest.approx(expected)


@pytest.mark.parametrize('quantity,expected', [('1Ki', 1024), ('2Mi', 2097152)])
def test_memory_quantity_keeps_the_correct_unit(quantity, expected):
    assert memory_bytes(quantity) == expected


@pytest.mark.parametrize('function,value', [(cpu_millicores, 'NaN'), (memory_bytes, '2KB')])
def test_unknown_quantity_cannot_produce_invented_metrics(function, value):
    with pytest.raises(ValueError):
        function(value)


def test_missing_http_is_not_reported_as_available():
    assert http_availability({}) is None


def test_controlled_faults_are_not_mixed_with_final_availability():
    assert http_availability({'http_samples': [
        {'phase': 'fallo-controlado', 'status': 500},
        {'phase': 'verificacion-final', 'status': 200},
    ]}) == 100


def test_final_http_failure_remains_visible():
    assert http_availability({'http_samples': [
        {'phase': 'verificacion-final', 'status': 200},
        {'phase': 'verificacion-final', 'status': 503},
    ]}) == 50


def test_missing_coverage_is_not_zero_or_full(tmp_path):
    assert coverage_values(tmp_path / 'missing.xml') is None


def test_combined_coverage_uses_lines_and_branches(tmp_path):
    path = tmp_path / 'coverage.xml'
    path.write_text('<coverage lines-valid="10" lines-covered="10" branches-valid="10" branches-covered="0"/>')
    assert coverage_values(path) == 50


@pytest.mark.parametrize('paths', [['docs/index.html'], ['docs/evidencias/report.json', 'README.md'], []])
def test_documentation_does_not_promote_another_runtime(paths):
    assert requires_delivery(paths) is False


@pytest.mark.parametrize('path', ['requirements-ci.lock', '.github/workflows/CI.yml', 'frontend/index.html', 'k8s/examen/hpa.yaml'])
def test_runtime_and_pipeline_changes_require_delivery(path):
    assert requires_delivery(['README.md', path]) is True


def test_dashboard_escapes_job_labels():
    data = {'coverage_combined_percent': None, 'build_duration_seconds': None, 'failed_jobs': 0,
            'http_availability_percent': None, 'run_id': '1', 'run_url': 'https://github.com/',
            'revision': 'abc', 'generated_at_utc': '2026-12-09', 'http_final_samples': 0,
            'controlled_http_errors': 0, 'jobs': [{'name': '<script>bad()</script>',
                'conclusion': 'success', 'status': 'completed', 'seconds': 1}]}
    content = dashboard(data)
    assert '<script>bad()' not in content
    assert '&lt;script&gt;' in content
    assert 'Sin dato' in content
