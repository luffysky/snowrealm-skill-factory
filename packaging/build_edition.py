"""Five separate DEVELOPMENT edition archives; no signing keys or private assets."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import zipfile
from build_host_kit import build as host_build, ROOT
sys.path.insert(0,str(ROOT/'src'))
from snowrealm_factory.licensing import LEVELS, FEATURES, PRODUCT, RELEASE_SERIES
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat, load_pem_public_key


def build(edition, output, *, root=ROOT, issuer_public_key=None, issuer_fingerprint=None):
    if edition not in LEVELS: raise ValueError('unknown edition')
    root=Path(root).resolve();output=Path(output).resolve()
    if output.is_relative_to(root) or not output.name.endswith('-DEVELOPMENT.zip'):
        raise ValueError('external DEVELOPMENT destination required')
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp)/'base-DEVELOPMENT.zip'
        host_build('other',base,root=root,mode='files')
        with zipfile.ZipFile(base) as archive:
            files={n:archive.read(n) for n in archive.namelist() if n!='manifest.json'}
    if (issuer_public_key is None) != (issuer_fingerprint is None):
        raise ValueError('public key and owner-confirmed fingerprint required together')
    if issuer_public_key is not None:
        keypath=Path(issuer_public_key)
        if keypath.is_symlink(): raise ValueError('symlink key')
        with keypath.open('rb') as f: raw=f.read(16385)
        if len(raw)>16384: raise ValueError('public key too large')
        key=load_pem_public_key(raw)
        if not isinstance(key,Ed25519PublicKey): raise ValueError('Ed25519 public key required')
        if hashlib.sha256(key.public_bytes(Encoding.Raw,PublicFormat.Raw)).hexdigest()!=issuer_fingerprint:
            raise ValueError('issuer fingerprint mismatch')
        files['src/snowrealm_factory/issuer-public.pem']=key.public_bytes(Encoding.PEM,PublicFormat.SubjectPublicKeyInfo)
        files['START.md']=files['START.md'].replace(b'No license, issuer trust anchor, paid assets, customer data or release authorization is included.',b'Only the owner-pinned public issuer key is included; no license, private key, paid assets, customer data or release authorization is included.')
    def enc(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2).encode('utf-8')
    features=sorted(k for k,v in FEATURES.items() if v<=LEVELS[edition])
    policy=dict(schema_version=1,product=PRODUCT,release_series=RELEASE_SERIES,edition=edition)
    files['src/snowrealm_factory/edition-policy.json']=enc(policy)
    files['EDITION.json']=enc({**policy,'eligible_features':features,'status':'DEVELOPMENT','release_authorized':False})
    tier_notes = {
        'community': 'No-cost single-Skill creation, research workflow, validation records, and ZIP export. Includes the offline text-to-ZIP packager.',
        'creator': 'Community single-Skill core plus the implemented batch workflow.',
        'professional': 'Creator capabilities plus implemented benchmark and host-adaptation advisory workflows.',
        'studio': 'Professional capabilities. Custom policy controls are planned and are not represented as delivered in this development build.',
        'enterprise': 'Studio capabilities. Enterprise policy controls are planned and are not represented as delivered in this development build.',
    }
    files['EDITION.md']=(f'# {edition.title()} development edition\n\n'
        + tier_notes[edition] + '\n\n'
        'Eligible feature identifiers (not a promise of completed features): '+', '.join(features)+'\n\n'
        'Paid capabilities require a valid signed license and an issuer trust anchor. No signed license is included. '
        'Community core capabilities are available without a license. Read START.md and SKILL.md for manual AI Native use. Pure text guidance cannot enforce paid entitlement. '
        'The shared public core is included; no private paid assets, issuer tools or signing keys are included. '
        'This is not a sale-ready package.\n').encode('utf-8')
    manifest={'protocol':'SRF-EDITION-KIT/1','edition':edition,'release_series':RELEASE_SERIES,'status':'DEVELOPMENT','release_authorized':False,
              'issuer_key_sha256':issuer_fingerprint,
              'files':{n:{'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)} for n,b in sorted(files.items())}}
    files['manifest.json']=enc(manifest)
    with output.open('xb') as f:
        try:
            with zipfile.ZipFile(f,'w',compression=zipfile.ZIP_DEFLATED) as z:
                for n,b in sorted(files.items()):
                    info=zipfile.ZipInfo(n);info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,b)
        except BaseException:
            f.close();output.unlink(missing_ok=True);raise
    return manifest


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('edition',choices=LEVELS);p.add_argument('output',type=Path)
    p.add_argument('--issuer-public-key',type=Path);p.add_argument('--issuer-fingerprint')
    a=p.parse_args();print(json.dumps(build(a.edition,a.output,issuer_public_key=a.issuer_public_key,issuer_fingerprint=a.issuer_fingerprint),ensure_ascii=False,indent=2))
