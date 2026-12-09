import pytest

from devops.control_seguridad import evaluate_trivy


def report(severity, fixed=''):
    return {'SchemaVersion': 2, 'Results': [{'Vulnerabilities': [{
        'VulnerabilityID': 'CVE-TEST-0001', 'PkgName': 'paquete-de-prueba',
        'InstalledVersion': '1.0', 'Severity': severity, 'FixedVersion': fixed,
    }]}]}


@pytest.mark.parametrize('fixed', ['', '2.0'])
def test_critical_blocks_even_without_patch(fixed):
    assert evaluate_trivy(report('CRITICAL', fixed))['passed'] is False


def test_high_with_fix_blocks_release():
    result = evaluate_trivy(report('HIGH', '2.0'))
    assert result['passed'] is False
    assert result['blocking'][0]['fixed'] == '2.0'


def test_high_without_fix_remains_visible():
    result = evaluate_trivy(report('HIGH'))
    assert result['passed'] is True
    assert result['counts']['HIGH'] == 1


def test_empty_scan_is_valid():
    assert evaluate_trivy({'SchemaVersion': 2, 'Results': []})['passed'] is True


@pytest.mark.parametrize('value', [{}, {'SchemaVersion': 1, 'Results': []}, {'SchemaVersion': 2}])
def test_missing_or_unsupported_report_fails_closed(value):
    with pytest.raises(ValueError):
        evaluate_trivy(value)


def test_unknown_severity_cannot_be_silently_ignored():
    with pytest.raises(ValueError):
        evaluate_trivy(report('INVALID'))
