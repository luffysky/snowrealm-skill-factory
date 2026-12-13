"""Build an unsigned development CLI on its native OS; never upload or release."""
import argparse
import importlib.util
import os
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def command(output, *, system=None):
    system = system or platform.system()
    if system not in {'Windows', 'Darwin', 'Linux'}:
        raise ValueError('unsupported build platform')
    output = Path(output).resolve()
    if output == ROOT or output.is_relative_to(ROOT / 'src'):
        raise ValueError('unsafe output directory')
    args = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean',
            '--onefile', '--name', 'srf', '--distpath', str(output / 'dist'),
            '--workpath', str(output / 'work'), '--specpath', str(output),
            '--paths', str(ROOT / 'src'), '--collect-data', 'jsonschema_specifications',
            '--copy-metadata', 'jsonschema', '--copy-metadata', 'jsonschema-specifications',
            str(ROOT / 'packaging' / 'cli_entry.py')]
    return args


def build(output):
    if importlib.util.find_spec('PyInstaller') is None:
        raise RuntimeError('PyInstaller unavailable; install packaging/requirements-build.txt in a build environment')
    output = Path(output).resolve()
    args = command(output)
    output.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ, PYTHONHASHSEED='0', SOURCE_DATE_EPOCH=os.environ.get('SOURCE_DATE_EPOCH','1700000000'))
    subprocess.run(args, cwd=ROOT, check=True, env=env)
    binary = output / 'dist' / ('srf.exe' if platform.system() == 'Windows' else 'srf')
    if not binary.is_file():
        raise RuntimeError('expected executable missing')
    subprocess.run([str(binary), '--help'], check=True, timeout=60)
    return binary


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    print(build(p.parse_args().output))
