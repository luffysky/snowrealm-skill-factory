"""Deterministic development release inventory; no remote publication."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

def encode(value):
    return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()

def build(root, output, commit):
    root=Path(root)
    output=Path(output)
    if not re.fullmatch(r'[0-9a-f]{40}',commit):
        raise ValueError('exact source commit required')
    if root.is_symlink() or not root.is_dir() or output.resolve().is_relative_to(root.resolve()):
        raise ValueError('unsafe input or output')
    files={}
    for item in sorted(root.iterdir()):
        if item.is_symlink() or not item.is_file() or not re.fullmatch(r'[A-Za-z0-9_.-]+\.(?:tgz|zip|whl|json)',item.name):
            raise ValueError('unexpected release asset')
        if item.stat().st_size>500*1024*1024:
            raise ValueError('asset too large')
        files[item.name]=item.read_bytes()
    if not files: raise ValueError('no assets')
    manifest={'protocol':'SRF-DEVELOPMENT-ASSETS/1','version':'0.2.0-development','commit':commit,
              'release_authorized':False,'files':{name:{'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)} for name,raw in files.items()}}
    payload={**files,'asset-manifest.json':encode(manifest)}
    if len(payload)!=len(files)+1: raise ValueError('reserved asset name')
    with zipfile.ZipFile(output,'x',compression=zipfile.ZIP_STORED) as z:
        for name,raw in sorted(payload.items()):
            info=zipfile.ZipInfo(name)
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,raw)
    verify(output,commit)
    return manifest

def verify(path,commit):
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or z.testzip(): raise ValueError('invalid archive')
        manifest=json.loads(z.read('asset-manifest.json'))
        if manifest['commit']!=commit or manifest['release_authorized'] is not False or manifest['version']!='0.2.0-development':
            raise ValueError('invalid release identity')
        if set(names)!=set(manifest['files'])|{'asset-manifest.json'}:
            raise ValueError('asset coverage mismatch')
        for name,entry in manifest['files'].items():
            if not re.fullmatch(r'[A-Za-z0-9_.-]+\.(?:tgz|zip|whl|json)',name):
                raise ValueError('unsafe asset name')
            raw=z.read(name)
            if entry!={'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}:
                raise ValueError('asset integrity mismatch')
    return manifest

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path);p.add_argument('output',type=Path);p.add_argument('--commit',required=True)
    a=p.parse_args();print(json.dumps(build(a.root,a.output,a.commit)))
