"""Stage a private development npm bridge around an existing native CLI.
No downloads, install scripts, registry writes or release authorization.
"""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import shutil
import tarfile
import re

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


def merge(archives, output):
    """Combine exact per-platform npm candidates, never extract untrusted paths."""
    payload={}
    common=None
    for archive in archives:
        with tarfile.open(archive,'r:gz') as tar:
            members=tar.getmembers()
            files={}
            for member in members:
                if not member.isfile() or member.name in files or member.size>150*1024*1024:
                    raise ValueError('unsafe npm member')
                if not re.fullmatch(r'package/(?:package\.json|launcher\.cjs|native-manifest\.json|native/(?:win32|darwin|linux)-(?:x64|arm64)/srf(?:\.exe)?)',member.name):
                    raise ValueError('unexpected npm member')
                with tar.extractfile(member) as stream:
                    files[member.name]=stream.read()
            package=json.loads(files['package/package.json'])
            manifest=json.loads(files['package/native-manifest.json'])
            if len(manifest)!=1 or files['package/launcher.cjs']!=LAUNCHER.encode():
                raise ValueError('invalid candidate manifest or launcher')
            key=next(iter(manifest))
            if not re.fullmatch(r'(win32|darwin|linux)-(x64|arm64)',key) or key in payload:
                raise ValueError('invalid or duplicate platform')
            name='package/native/'+key+('/srf.exe' if key.startswith('win32-') else '/srf')
            if set(files)!={'package/package.json','package/native-manifest.json','package/launcher.cjs',name}:
                raise ValueError('unexpected candidate payload')
            raw=files[name]
            if not raw or manifest[key]!={'sha256':hashlib.sha256(raw).hexdigest()}:
                raise ValueError('native integrity mismatch')
            if package.pop('os',None)!=[key.split('-')[0]] or package.pop('cpu',None)!=[key.split('-')[1]]:
                raise ValueError('platform metadata mismatch')
            expected={'name':'@snowrealm/skill-factory','version':'0.2.0-development','private':True,
                      'description':'Private SnowRealm Factory native bridge development candidate',
                      'bin':{'srf':'launcher.cjs','snowrealm-skill-factory':'launcher.cjs'},
                      'engines':{'node':'>=20'},'files':['launcher.cjs','native-manifest.json','native/']}
            if package!=expected or (common is not None and common!=package):
                raise ValueError('unexpected package metadata')
            common=package
            payload[key]=raw
    if {key.split('-')[0] for key in payload}!={'win32','darwin','linux'}:
        raise ValueError('all three operating systems required')
    output=Path(output)
    output.mkdir(parents=True,exist_ok=False)
    manifest={}
    for key,raw in sorted(payload.items()):
        dest=output/'native'/key/('srf.exe' if key.startswith('win32-') else 'srf')
        dest.parent.mkdir(parents=True)
        dest.write_bytes(raw);dest.chmod(0o755)
        manifest[key]={'sha256':hashlib.sha256(raw).hexdigest()}
    for name,value in [('package.json',common),('native-manifest.json',manifest)]:
        (output/name).write_text(json.dumps(value,sort_keys=True,indent=2)+'\n',encoding='utf-8',newline='\n')
    (output/'launcher.cjs').write_text(LAUNCHER,encoding='utf-8',newline='\n')
    (output/'launcher.cjs').chmod(0o755)
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--binary', type=Path)
    group.add_argument('--merge',type=Path,nargs='+')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(merge(args.merge,args.output) if args.merge else stage(args.binary,args.output))
