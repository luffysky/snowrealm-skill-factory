"""Generate a candidate wheel-hash lock for explicit reviewed package pins.

Maintenance tool: requires network, does not install or execute downloaded
packages, and never modifies a committed lock automatically.
"""
import argparse
import json
from pathlib import Path
import re
import urllib.request

RUNTIME = (
    ('attrs','26.1.0',''),
    ('cffi','2.0.0',''),
    ('cryptography','46.0.4',''),
    ('jsonschema','4.26.0',''),
    ('jsonschema-specifications','2025.9.1',''),
    ('pycparser','3.0',''),
    ('referencing','0.37.0',''),
    ('rpds-py','0.28.0','python_version < "3.11"'),
    ('rpds-py','2026.5.1','python_version >= "3.11"'),
    ('typing-extensions','4.16.0','python_version < "3.13"'),
)
BACKEND = (('setuptools','82.0.1',''),)

def lock(pins):
    lines=['# SnowRealm Factory development wheel lock; explicit pins, SHA-256, no source distributions.',
           '# Review version and hash changes before committing. Use pip --require-hashes --only-binary=:all:.']
    for name,version,marker in pins:
        request=urllib.request.Request(f'https://pypi.org/pypi/{name}/{version}/json',
                                       headers={'User-Agent':'SnowRealm-Factory-lock-maintenance/1'})
        with urllib.request.urlopen(request,timeout=20) as response:
            raw=response.read(8*1024*1024+1)
        if len(raw)>8*1024*1024: raise ValueError('oversized package metadata')
        data=json.loads(raw)
        if data['info']['version']!=version: raise ValueError('version mismatch')
        hashes=sorted({f['digests']['sha256'] for f in data['urls']
                       if f['packagetype']=='bdist_wheel' and not f['yanked']})
        if not hashes or not all(re.fullmatch('[a-f0-9]{64}',h) for h in hashes):
            raise ValueError('wheel hashes missing or invalid: '+name)
        lines.append(name+'=='+version+('; '+marker if marker else '')+' '+chr(92))
        for i,h in enumerate(hashes):
            lines.append('    --hash=sha256:'+h+(' '+chr(92) if i<len(hashes)-1 else ''))
    return '\n'.join(lines)+'\n'

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    for name,pins in [('requirements-runtime.lock',RUNTIME),('requirements-build-backend.lock',BACKEND)]:
        value=lock(pins)
        (args.output/name).write_text(value,encoding='utf-8')
        print('SRF_LOCK_JSON '+json.dumps({'name':name,'content':value},separators=(',',':')))
