"""Stage a private development npm bridge around an existing native CLI.
No downloads, install scripts, registry writes or release authorization.
"""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import shutil

LAUNCHER = r"""#!/usr/bin/env node
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const {spawnSync} = require('node:child_process');
function fail(message) {
  console.error('SRF: ' + message);
  process.exit(1);
}
const manifest = require('./native-manifest.json');
const key = process.platform + '-' + process.arch;
if (!Object.hasOwn(manifest, key)) fail('unsupported platform: ' + key);
const entry = manifest[key];
const binary = path.join(__dirname, 'native', key, process.platform === 'win32' ? 'srf.exe' : 'srf');
try {
  if (!fs.lstatSync(binary).isFile()) fail('native executable is not a regular file');
  const actual = crypto.createHash('sha256').update(fs.readFileSync(binary)).digest('hex');
  if (actual !== entry.sha256) fail('native executable integrity mismatch');
  const result = spawnSync(binary, process.argv.slice(2), {stdio: 'inherit', shell: false});
  if (result.error) fail(result.error.message);
  if (result.signal) fail('native process terminated: ' + result.signal);
  process.exit(result.status === null ? 1 : result.status);
} catch (error) { fail(error.message); }
"""


def platform_key():
    systems = {'Windows': 'win32', 'Darwin': 'darwin', 'Linux': 'linux'}
    machines = {'amd64': 'x64', 'x86_64': 'x64', 'arm64': 'arm64', 'aarch64': 'arm64'}
    system = systems.get(platform.system())
    machine = machines.get(platform.machine().lower())
    if not system or not machine:
        raise ValueError('unsupported native platform')
    return system + '-' + machine


def stage(binary, output):
    binary = Path(binary).resolve(strict=True)
    if not binary.is_file():
        raise ValueError('expected native executable')
    key = platform_key()
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    target = output / 'native' / key / ('srf.exe' if key.startswith('win32-') else 'srf')
    target.parent.mkdir(parents=True)
    shutil.copy2(binary, target)
    target.chmod(0o755)
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    manifest = {key: {'sha256': digest}}
    package = {
        'name': '@snowrealm/skill-factory',
        'version': '0.2.0-development',
        'private': True,
        'description': 'Private SnowRealm Factory native bridge development candidate',
        'bin': {'srf': 'launcher.cjs', 'snowrealm-skill-factory': 'launcher.cjs'},
        'engines': {'node': '>=20'},
        'files': ['launcher.cjs', 'native-manifest.json', 'native/'],
        'os': [key.split('-')[0]],
        'cpu': [key.split('-')[1]],
    }
    for name, value in [('package.json', package), ('native-manifest.json', manifest)]:
        (output / name).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    launcher = output / 'launcher.cjs'
    launcher.write_text(LAUNCHER, encoding='utf-8', newline='\n')
    launcher.chmod(0o755)
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(stage(args.binary, args.output))
