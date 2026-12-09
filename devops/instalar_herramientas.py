"""Instala binarios versionados y verifica su SHA-256 antes de ejecutarlos."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import tarfile
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent


def verified_download(url, expected):
    if not url.startswith('https://'):
        raise ValueError('La descarga debe utilizar HTTPS')
    with urlopen(Request(url, headers={'User-Agent': 'Devops-Examen'}), timeout=120) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('El SHA-256 de la descarga no coincide con el versionado')
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tools', nargs='+')
    parser.add_argument('--bin-dir', required=True, type=Path)
    args = parser.parse_args()
    if platform.system() != 'Linux' or platform.machine() not in ['x86_64', 'amd64']:
        raise SystemExit('Estos binarios corresponden a Linux amd64')
    settings = json.loads((ROOT / 'devops/herramientas.json').read_text())
    args.bin_dir.mkdir(parents=True, exist_ok=True)
    installed = []
    for name in args.tools:
        item = settings['tools'][name]
        data = verified_download(item['url'], item['sha256'])
        if item['archive'] == 'tar.gz':
            with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
                matches = [m for m in archive.getmembers() if m.isfile() and Path(m.name).name == item['member']]
                if len(matches) != 1:
                    raise ValueError('El archivo no contiene un unico binario esperado')
                data = archive.extractfile(matches[0]).read()
        target = args.bin_dir / name
        target.write_bytes(data)
        target.chmod(0o755)
        installed.append({'tool': name, 'version': item['version'], 'archive_sha256': item['sha256'],
                          'binary_sha256': hashlib.sha256(data).hexdigest()})
        print(f'{name}: {item["version"]}, descarga verificada', flush=True)
    if os.getenv('GITHUB_PATH'):
        with open(os.environ['GITHUB_PATH'], 'a', encoding='utf-8') as output:
            output.write(str(args.bin_dir.resolve()) + '\n')
    reports = ROOT / 'reports'
    reports.mkdir(exist_ok=True)
    (reports / ('herramientas-' + '-'.join(args.tools) + '.json')).write_text(
        json.dumps(installed, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
