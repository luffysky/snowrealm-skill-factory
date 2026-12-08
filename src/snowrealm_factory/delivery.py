"""Separated delivery packages and fail-closed release readiness. No publication."""
import hashlib
import json
import os
import tempfile
import zipfile
from pathlib import Path
from . import licensing
from .intake_service import digest
from .planning_gate import scope_approved, scope_digest
from .product_artifacts import _read_version
from .quality import inspect, evidence_current
from .tasks import validate, markdown
from .portable import SECRET

REQUIRED = {'SKILL.md', 'README.md', 'LICENSE.md', 'CHANGELOG.md'}
PHASES = {f'S{i:02}' for i in range(9)}


def _snapshot(service, job, version, static):
    directory = service.store.directory(job)
    state = service.store.read(job)
    plan = service._read(directory)
    manifest, payload = _read_version(directory, version)
    sha = digest(manifest)
    if static['manifest_sha256'] != sha:
        raise ValueError('version changed during inspection')
    buyer = {n: raw for n, raw in payload.items() if not n.startswith('tests/')}
    required = {r['id'] for r in plan['review']['items'] if r['kind'] == 'requirement'} if plan.get('review') else set()
    covered = {r for n in buyer for r in manifest['files'][n]['requirement_ids']}
    blockers = []
    if state['status'] not in ('RUNNING', 'REVIEW'): blockers.append('JOB_NOT_ACTIVE')
    if not scope_approved(plan) or scope_digest(plan) != manifest['scope_sha256']: blockers.append('SCOPE_NOT_CURRENT')
    if static['static_status'] != 'PASS': blockers.append('STATIC_CHECK_FAILED')
    if static['security']['status']=='BLOCK': blockers.append('SECURITY_BLOCKED')
    if REQUIRED - buyer.keys(): blockers.append('MISSING_DELIVERY_DOCUMENTS')
    if not required or covered != required: blockers.append('BUYER_REQUIREMENT_COVERAGE')
    tasks = validate(plan['tasks'])
    pre = [t for t in tasks if t['id'][:3] in PHASES]
    if {t['id'][:3] for t in pre} != PHASES: blockers.append('INCOMPLETE_PHASES')
    evidence = {}
    for t in pre:
        if t['status'] != 'PASS': blockers.append('TASK_NOT_PASS:'+t['id']); continue
        try:
            e = t['evidence']
            if not evidence_current(directory,t,manifest['scope_sha256'],version+'@'+sha): raise ValueError('stale')
            evidence[t['id']] = e
        except (ValueError, OSError, KeyError, TypeError): blockers.append('STALE_EVIDENCE:'+t['id'])
    if any(t['id'][:3] not in PHASES and not t['id'].startswith('S09-') for t in tasks): blockers.append('UNKNOWN_PHASE')
    if any(d.startswith('S09-') for t in pre for d in t['depends_on']): blockers.append('POST_RELEASE_DEPENDENCY')
    report = {'protocol':'SRF-DELIVERY/1','job_id':job,'version':version,'manifest_sha256':sha,
              'scope_sha256':scope_digest(plan),'planning_revision':plan['revision'],
              'lifecycle_revision':state['revision'],'ledger_sha256':digest(tasks),
              'buyer_files':sorted(buyer),'development_files':sorted(payload),
              'blockers':sorted(blockers),'security':static['security'],'evidence':evidence,'independent_review':'NOT_VERIFIED',
              'release_authorized':False}
    return report, buyer, payload, manifest, plan


def preview(service, job, version):
    static = inspect(service, job, version)
    with service.store.locked(service.store.directory(job)):
        report, *_ = _snapshot(service, job, version, static)
    return {**report, 'release_blockers':report['blockers']+['INDEPENDENT_REVIEW_REQUIRED'],
            'preview_sha256':digest(report)}


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2).encode('utf-8')


def package(service, job, version, output, *, kind, expected_sha256, confirm, license_path=None):
    """Create a clearly labeled preview ZIP. Formal release deliberately unavailable."""
    licensing.require('package', license_path)
    suffix = {'buyer':'-BUYER-DRAFT.zip','development':'-DEVELOPMENT.zip'}.get(kind)
    output = Path(output)
    if output.is_symlink(): raise ValueError('unsafe delivery output')
    output = output.resolve()
    if not suffix or not output.name.endswith(suffix) or output.is_relative_to(service.store.root):
        raise ValueError('invalid delivery kind or output')
    report = preview(service, job, version)
    if report['preview_sha256'] != expected_sha256: raise ValueError('stale delivery preview')
    if not callable(confirm) or confirm(json.loads(json.dumps(report))) is not True:
        raise PermissionError('explicit delivery confirmation required')
    licensing.require('package',license_path)
    static = inspect(service, job, version)
    directory = service.store.directory(job)
    with service.store.locked(directory):
        current, buyer, payload, manifest, plan = _snapshot(service, job, version, static)
        if digest(current) != expected_sha256: raise ValueError('delivery changed during confirmation')
        if kind=='buyer' and static['security']['status']=='BLOCK':
            raise PermissionError('security blockers prevent buyer package')
        files = dict(buyer if kind=='buyer' else payload)
        # A buyer manifest must never expose private requirement IDs or scope/evidence hashes.
        public = {'protocol':'SRF-PACKAGE/1','version':version,'kind':kind,
                  'status':'UNTESTED_DRAFT' if kind=='buyer' else 'DEVELOPMENT_ONLY',
                  'release_authorized':False,'files':{n:{'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)} for n,raw in files.items()}}
        if kind=='development':
            files = {'product/'+n:raw for n,raw in files.items()}
            files['engineering/planning.json'] = _json({**plan,'approval':None,'production_authorized':False})
            files['engineering/TODO.md'] = markdown(plan['tasks']).encode('utf-8')
            files['engineering/source-manifest.json'] = _json(manifest)
            files['engineering/delivery-review.json'] = _json(current)
            files['engineering/README.md'] = b'Historical engineering data; no inherited approval. Full job history requires a separate SAHP handover. Evidence files are not included.\n'
            public['files'] = {n:{'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)} for n,raw in files.items()}
        if sum(map(len,files.values()))>4*1048576 or any(SECRET.search(raw.decode('utf-8')) for raw in files.values()):
            raise ValueError('delivery exceeds limit or contains possible secret')
        files['manifest.json'] = _json(public)
        from .commercial_delivery import verify_package
        with tempfile.TemporaryDirectory(dir=output.parent,prefix='.delivery-stage-') as tmp:
            stage=Path(tmp)/'delivery.zip'
            with zipfile.ZipFile(stage,'x',compression=zipfile.ZIP_STORED) as z:
                for name in sorted(files): z.writestr(zipfile.ZipInfo(name),files[name])
            verify_package(stage,expected_version=version,expected_kind=kind)
            licensing.require('package',license_path)
            again,*_= _snapshot(service,job,version,static)
            if digest(again)!=expected_sha256: raise ValueError('delivery changed before publication')
            with stage.open('r+b') as stream: os.fsync(stream.fileno())
            os.link(stage,output)
    return {'status':public['status'],'kind':kind,'archive_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),
            'files':sorted(files),'release_authorized':False}
