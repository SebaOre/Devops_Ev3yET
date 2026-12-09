"""Distingue cambios de entrega de actualizaciones documentales."""
import json
import os
from pathlib import PurePosixPath
import subprocess


def requires_delivery(paths):
    return any(PurePosixPath(path).parts[0] != 'docs' and path not in ['README.md', 'CONTRIBUTING.md']
               for path in paths if path)


def main():
    event = os.getenv('GITHUB_EVENT_NAME')
    if event != 'push':
        required = True
    else:
        with open(os.environ['GITHUB_EVENT_PATH'], encoding='utf-8') as source:
            payload = json.load(source)
        before, after = payload.get('before'), payload.get('after')
        if not before or set(before) == {'0'} or not after:
            required = True
        else:
            changed = subprocess.run(['git', 'diff', '--name-only', before, after], check=True,
                                     capture_output=True, text=True).stdout.splitlines()
            required = requires_delivery(changed)
    with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as output:
        output.write(f'delivery_required={str(required).lower()}\n')
    print('Cambio de entrega:', required)


if __name__ == '__main__':
    main()
