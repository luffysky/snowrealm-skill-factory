"""Owner-pinned reviewer attestation and local buyer release. Never publish remotely."""
import base64
import hashlib
import json
import os
import tempfile
import re
import sqlite3
import zipfile
from pathlib import Path
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import load_pem_public_key, Encoding, PublicFormat
from . import licensing
from .delivery import _snapshot, _json
from .intake_service import digest
from .quality import _evidence, inspect
from .portable import SECRET
from .quality_score import _score

CHECKS = {'functional_tests', 'baseline_comparison', 'security', 'rights', 'buyer_package', 'independent_acceptance'}
ORIGINS = {'original', 'generated', 'user_supplied', 'third_party', 'unknown'}
SHA = re.compile(r'[a-f0-9]{64}')


def read_document(path):
    from .portable import _strict_json
    with Path(path).open('rb') as f: raw = f.read(1048577)
    if len(raw) > 1048576: raise ValueError('review document too large')
    return _strict_json(raw)


def _fields(data, fields):
    if not isinstance(data, dict) or set(data) != set(fields.split()):
        raise ValueError('invalid review fields')


def _text(value):
    if not isinstance(value, str) or not value.strip() or len(value)>4000 or '\x00' in value or SECRET.search(value):
        raise ValueError('invalid review text')


def _sha(raw): return hashlib.sha256(raw).hexdigest()


def _rights(directory, report, buyer, inventory):
    _fields(inventory, 'protocol manifest_sha256 entries')
    if inventory['protocol'] != 'SRF-RIGHTS/1' or inventory['manifest_sha256'] != report['manifest_sha256']:
        raise ValueError('rights inventory version mismatch')
    entries = inventory['entries']
    if not isinstance(entries, list) or len(entries) != len(buyer): raise ValueError('rights inventory must cover buyer files')
    seen = set(); blockers = []; evidence = {}
    key = report['version']+'@'+report['manifest_sha256']
    for entry in entries:
        _fields(entry, 'path origin license source status evidence_path')
        name=entry['path']
        if not isinstance(name,str) or name not in buyer or name in seen: raise ValueError('rights file coverage')
        seen.add(name)
        if entry['origin'] not in ORIGINS or entry['status'] not in ('CLEARED','UNRESOLVED'): raise ValueError('invalid rights classification')
        _text(entry['license']); _text(entry['source'])
        if entry['status']=='UNRESOLVED' or entry['origin']=='unknown': blockers.append('RIGHTS_UNRESOLVED:'+name)
        if entry['origin']=='unknown' and entry['status']=='CLEARED': raise ValueError('unknown origin cannot be cleared')
        if entry['evidence_path'] is not None:
            if not isinstance(entry['evidence_path'],str): raise ValueError('invalid rights evidence path')
            evidence[name]=_evidence(directory,entry['evidence_path'],key)
        elif entry['status']=='CLEARED': blockers.append('RIGHTS_EVIDENCE_REQUIRED:'+name)
        if entry['origin']=='third_party' and 'references/THIRD_PARTY_NOTICES.md' not in buyer:
            blockers.append('THIRD_PARTY_NOTICE_REQUIRED:'+name)
    return {'inventory_sha256':digest(inventory),'evidence':evidence,'blockers':sorted(blockers),'status':'DECLARATIONS_ONLY'}


def _quality(service, job, version, quality, license_path):
    if quality is None: return None
    # Packaging entitlement permits mandatory gate evaluation, not standalone benchmark tooling.
    licensing.require('package',license_path)
    _fields(quality,'config functional benchmark')
    return _score(service,job,version,quality['config'],quality['functional'],quality['benchmark'])


def _quality_gate(directory, delivery, quality):
    if quality is None:
        return {'status':'MISSING','blockers':['QUALITY_EVIDENCE_REQUIRED']}
    if quality['manifest_sha256']!=delivery['manifest_sha256'] or quality['planning_revision']!=delivery['planning_revision']:
        raise ValueError('quality snapshot changed')
    evidence = [r['evidence'] for r in quality['functional']['results']]
    evidence += [r[arm]['evidence'] for r in quality['benchmark']['rows'] for arm in ('baseline','candidate')]
    for e in evidence:
        if e is not None and e!=_evidence(directory,e['path'],delivery['version']+'@'+delivery['manifest_sha256']):
            raise ValueError('quality output changed')
    return {'status':quality['status'],'report_sha256':digest(quality),'plan_sha256':quality['plan_sha256'],
            'blockers':['QUALITY:'+x for x in quality['blockers']]}


def _request(service, job, version, inventory, static, quality):
    directory=service.store.directory(job)
    report,buyer,_,manifest,plan=_snapshot(service,job,version,static)
    rights=_rights(directory,report,buyer,inventory)
    from .rights_review import crosscheck
    provenance=crosscheck(plan,manifest,buyer,inventory)
    if provenance['status']!='LEGACY_UNASSESSED':
        rights['provenance']=provenance
        rights['blockers']=sorted(rights['blockers']+provenance['blockers'])
    gate=_quality_gate(directory,report,quality)
    request={'protocol':'SRF-REVIEW-REQUEST/2','job_id':job,'version':version,
             'delivery_sha256':digest(report),'manifest_sha256':report['manifest_sha256'],
             'rights':rights,'quality':gate,'blockers':sorted(report['blockers']+rights['blockers']+gate['blockers'])}
    from .quality_workflow import capability_checks
    extra=capability_checks(plan)
    if extra:
        request['capability_checks']=extra
        request['required_review_checks']=sorted(CHECKS|set(extra))
    return request,buyer


def review_request(service, job, version, inventory, *, quality=None, license_path=None):
    checked=_quality(service,job,version,quality,license_path)
    static=inspect(service,job,version)
    with service.store.locked(service.store.directory(job)):
        req,_=_request(service,job,version,inventory,static,checked)
    return {'request':req,'request_sha256':digest(req),'release_authorized':False}


def reviewer_key(path, fingerprint):
    if not isinstance(fingerprint,str) or not SHA.fullmatch(fingerprint): raise ValueError('pinned reviewer fingerprint required')
    with Path(path).open('rb') as f: raw=f.read(16385)
    if len(raw)>16384: raise ValueError('reviewer key too large')
    key=load_pem_public_key(raw)
    if not isinstance(key,Ed25519PublicKey): raise ValueError('Ed25519 reviewer public key required')
    if _sha(key.public_bytes(Encoding.Raw,PublicFormat.Raw)) != fingerprint:
        raise PermissionError('reviewer key not pinned')
    return key


def _attestation(directory, request, envelope, key):
    _fields(envelope,'payload signature')
    p=envelope['payload']; _fields(p,'protocol request_sha256 reviewer independent checks')
    if p['protocol']!='SRF-REVIEW/1' or p['request_sha256']!=digest(request) or p['independent'] is not True:
        raise ValueError('review request mismatch or independence not attested')
    _text(p['reviewer'])
    try: key.verify(base64.b64decode(envelope['signature'],validate=True),licensing.canonical(p))
    except (InvalidSignature,ValueError,TypeError) as exc: raise PermissionError('review signature invalid') from exc
    required=CHECKS|set(request.get('capability_checks',{}))
    if not isinstance(p['checks'],dict) or set(p['checks'])!=required: raise ValueError('review checks incomplete')
    version_key=request['version']+'@'+request['manifest_sha256']; blockers=[]
    capability_paths=set();base_paths=set()
    for name,check in p['checks'].items():
        _fields(check,'status evidence')
        if check['status'] not in ('PASS','FAIL','NOT_RUN'): raise ValueError('invalid reviewer outcome')
        if check['status']!='PASS': blockers.append('REVIEW_NOT_PASS:'+name)
        if not isinstance(check['evidence'],dict): raise ValueError('review evidence required')
        _fields(check['evidence'],'path sha256 version')
        if check['evidence']!=_evidence(directory,check['evidence']['path'],version_key):
            raise ValueError('review evidence stale')
        if name in request.get('capability_checks',{}):
            path=check['evidence']['path']
            if path in capability_paths:raise ValueError('capability evidence reused')
            capability_paths.add(path)
        else:base_paths.add(check['evidence']['path'])
    if capability_paths & base_paths:raise ValueError('capability evidence reused in base review')
    return {'attestation_sha256':digest(envelope),'reviewer':p['reviewer'],'independence':'ATTESTED_NOT_IDENTITY_VERIFIED',
            'blockers':sorted(blockers)}


def _assess(service, job, version, inventory, envelope, key_path, fingerprint, static, quality):
    directory=service.store.directory(job)
    # Trust is supplied by the owner, not by a job or imported package.
    if Path(key_path).resolve().is_relative_to(service.store.root): raise ValueError('reviewer key must be outside job storage')
    key=reviewer_key(key_path,fingerprint)
    request,buyer=_request(service,job,version,inventory,static,quality)
    review=_attestation(directory,request,envelope,key)
    result={'protocol':'SRF-RELEASE-PREVIEW/1','request_sha256':digest(request),'reviewer_key_sha256':fingerprint,
            'review':review,'blockers':sorted(request['blockers']+review['blockers']),
            'buyer_files':sorted(buyer),'release_authorized':False}
    return result,buyer


def preview(service, job, version, inventory, envelope, key_path, fingerprint, *, quality=None, license_path=None):
    checked=_quality(service,job,version,quality,license_path)
    static=inspect(service,job,version)
    with service.store.locked(service.store.directory(job)):
        r,_=_assess(service,job,version,inventory,envelope,key_path,fingerprint,static,checked)
    return {**r,'preview_sha256':digest(r)}


def release(service, job, version, inventory, envelope, key_path, fingerprint, output, *, expected_sha256, confirm, license_path=None, quality=None):
    licensing.require('package',license_path)
    output=Path(output)
    if output.is_symlink():raise ValueError('unsafe release output')
    output=output.resolve()
    if not output.name.endswith('-RELEASE.zip') or output.is_relative_to(service.store.root): raise ValueError('invalid release output')
    proposed=preview(service,job,version,inventory,envelope,key_path,fingerprint,quality=quality,license_path=license_path)
    if proposed['preview_sha256']!=expected_sha256 or proposed['blockers']: raise PermissionError('release blockers or stale preview')
    if not callable(confirm) or confirm(json.loads(json.dumps(proposed))) is not True: raise PermissionError('owner approval required')
    licensing.require('package',license_path)
    checked=_quality(service,job,version,quality,license_path)
    static=inspect(service,job,version)
    with service.store.locked(service.store.directory(job)):
        current,buyer=_assess(service,job,version,inventory,envelope,key_path,fingerprint,static,checked)
        if digest(current)!=expected_sha256 or current['blockers']: raise ValueError('release changed during confirmation')
        if sum(map(len,buyer.values()))>1048576 or any(SECRET.search(b.decode('utf-8')) for b in buyer.values()): raise ValueError('invalid buyer payload')
        public={'protocol':'SRF-PACKAGE/1','version':version,'kind':'buyer','status':'OWNER_APPROVED_LOCAL_RELEASE',
                'release_authorized':True,'files':{n:{'sha256':_sha(b),'bytes':len(b)} for n,b in buyer.items()}}
        files={**buyer,'manifest.json':_json(public)}
        # Stage and publish while holding the cooperative job lock. No
        # partial archive is visible and no existing path can be overwritten.
        with tempfile.TemporaryDirectory(dir=output.parent,prefix='.release-stage-') as tmp:
            stage=Path(tmp)/'release.zip'
            with zipfile.ZipFile(stage,'x',compression=zipfile.ZIP_STORED) as z:
                for name in sorted(files): z.writestr(zipfile.ZipInfo(name),files[name])
            with zipfile.ZipFile(stage) as z:
                if z.testzip() or set(z.namelist())!=set(files) or any(z.read(n)!=raw for n,raw in files.items()):raise ValueError('release readback mismatch')
            from .commercial_delivery import verify_package
            verify_package(stage,expected_version=version,expected_kind='buyer')
            licensing.require('package',license_path)
            # Recheck live evidence and exact review before making bytes public.
            again,_=_assess(service,job,version,inventory,envelope,key_path,fingerprint,static,checked)
            if digest(again)!=expected_sha256 or again['blockers']:raise ValueError('release changed before publication')
            with stage.open('r+b') as stream:os.fsync(stream.fileno())
            os.link(stage,output)
    result = {'status':public['status'],'archive_sha256':_sha(output.read_bytes()),'files':sorted(files),
              'review_preview_sha256':expected_sha256,'release_authorized':True,'published':False}
    # The archive already exists. A catalog failure must not falsely report
    # packaging failure or remove an approved archive.
    from .catalog import Catalog
    try:
        result['catalog_receipt'] = Catalog(service.store.root.parent,license_path).record_release(
            job, version, result['archive_sha256'], expected_sha256, output)
        result['catalog_status'] = 'RECORDED'
    except (OSError, ValueError, sqlite3.Error):
        result['catalog_status'] = 'NOT_RECORDED'
    return result
