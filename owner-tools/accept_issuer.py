"""Owner-controlled local issuer acceptance; never run with production keys in CI."""
import argparse
import getpass
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import zipfile
from unittest.mock import patch

import issue_license as issuer
from snowrealm_factory import licensing as L
sys.path.insert(0,str(issuer.ROOT/'packaging'))
from build_edition import build

def run(key_path, phrase, output):
    output=issuer.external(output)
    if output.exists(): raise FileExistsError('select a new external output directory')
    key=issuer.load(key_path,phrase)
    from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
    fingerprint=hashlib.sha256(key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)).hexdigest()
    output.mkdir(mode=0o700)
    public=output/'issuer-public.pem'
    issuer.public_key(key_path,phrase,public)
    records=[]
    with tempfile.TemporaryDirectory() as temp:
        scratch=Path(temp)
        licenses={}
        for signed in L.LEVELS:
            if signed=='community': continue
            candidate=scratch/(signed+'.json')
            issuer.issue(key_path,phrase,candidate,edition=signed)
            licenses[signed]=candidate
        for edition in L.LEVELS:
            archive=output/(edition+'-DEVELOPMENT.zip')
            build(edition,archive,issuer_public_key=public,issuer_fingerprint=fingerprint)
            with zipfile.ZipFile(archive) as z:
                manifest=json.loads(z.read('manifest.json'))
                assert manifest['release_authorized'] is False
                assert set(z.namelist())==set(manifest['files'])|{'manifest.json'}
                assert all({'sha256':hashlib.sha256(z.read(n)).hexdigest(),'bytes':len(z.read(n))}==m for n,m in manifest['files'].items())
                assert not any(n.startswith('owner-tools/') or 'private.pem' in n for n in z.namelist())
                policy=scratch/'policy.json'
                policy.write_bytes(z.read('src/snowrealm_factory/edition-policy.json'))
                assert z.read('src/snowrealm_factory/issuer-public.pem')==public.read_bytes()
            with patch.object(L,'EDITION_POLICY',policy):
                for signed in L.LEVELS:
                    result=L.verify(licenses.get(signed),key_path=public)
                    assert L.LEVELS[L.effective_edition(result['edition'])]==min(L.LEVELS[signed],L.LEVELS[edition])
                sample=json.loads(licenses['creator'].read_text())
                sample['payload']['edition']='enterprise'
                bad=scratch/'tampered.json';bad.write_text(json.dumps(sample))
                try:L.verify(bad,key_path=public)
                except PermissionError:pass
                else:raise RuntimeError('tampered license accepted')
            records.append({'edition':edition,'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'ceiling_checks':5,'tamper_rejected':True})
    report={'task':'P09-T006','status':'OBSERVED','issuer_public_fingerprint':fingerprint,'records':records,
            'release_authorized':False,'limits':['owner custody and commercial rights require independent confirmation','development series only','update/export and other negative cases remain separate']}
    issuer.write_new(output/'P09-T006.json',json.dumps(report,indent=2).encode())
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('key',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args()
    print(json.dumps(run(a.key,getpass.getpass('Local private-key passphrase: ').encode(),a.output),indent=2))
