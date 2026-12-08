"""Version-bound test capture through an explicitly supplied trusted host adapter.

Never launches a subprocess, shell or remote model. A trusted caller supplies
an observed execution callback and is responsible for isolation, limits and
permissions. Imported files cannot select a callback or grant authority.
"""
import copy
import os
import tempfile
import uuid
from pathlib import Path

from . import licensing
from .acceptance import _plan, _suite_from_plan, evaluate
from .intake_service import digest
from .planning_gate import scope_digest, scope_approved
from .product_artifacts import _read_version
from .quality import _evidence
from .security_scan import CREDENTIAL

LIMIT=1048576
LEVELS=('unit','integration')
STATUSES=('COMPLETED','ERROR','NOT_RUN')


def plan(service,job,version):
    directory=service.store.directory(job)
    with service.store.locked(directory):
        suite=_plan(service,job,version)
        lifecycle=service.store.read(job)
        planning=service._read(directory)
        cases=[]
        for row in suite['cases']:
            # Old examples are integration cases. New authors may explicitly
            # declare unit cases in their approved blueprint.
            cases.append({**row,'level':row.get('level','integration')})
        request={'protocol':'SRF-TEST-CAPTURE/1','suite_sha256':suite['suite_sha256'],
            'job_id':job,'version':version,'manifest_sha256':suite['manifest_sha256'],
            'scope_sha256':suite['scope_sha256'],'planning_revision':planning['revision'],
            'lifecycle_revision':lifecycle['revision'],'cases':cases,
            'levels':{key:sum(c['level']==key for c in cases) for key in LEVELS},
            'kinds':{key:sum(c['kind']==key for c in cases) for key in ('normal','error','boundary')}}
    return {**request,'capture_sha256':digest(request),'execution':'NOT_RUN','release_authorized':False}


def capture(service,job,version,*,expected_sha256,adapter,confirm,license_path=None):
    """Collect bounded observed output, not attested identity or a sandbox.

    The adapter is a trusted in-process binding, not deserialized user data.
    It receives a case and exact reviewed product bytes, may return NOT_RUN,
    and must enforce its own runtime isolation and resource limits.
    """
    licensing.require('record',license_path)
    if not callable(adapter):raise ValueError('trusted execution adapter required')
    before=plan(service,job,version)
    if len(before['cases'])>100:raise ValueError('capture case limit')
    if expected_sha256!=before['capture_sha256']:raise ValueError('stale capture plan')
    if not callable(confirm) or confirm(copy.deepcopy(before)) is not True:raise PermissionError('explicit test capture confirmation required')
    licensing.require('record',license_path)
    if plan(service,job,version)!=before:raise ValueError('capture plan changed during confirmation')
    directory=service.store.directory(job)
    with service.store.locked(directory):
        lifecycle=service.store.read(job);planning=service._read(directory)
        manifest,payload=_read_version(directory,version)
        if (lifecycle['status'] not in ('RUNNING','REVIEW') or lifecycle['revision']!=before['lifecycle_revision']
                or planning['revision']!=before['planning_revision'] or not scope_approved(planning)
                or scope_digest(planning)!=before['scope_sha256'] or digest(manifest)!=before['manifest_sha256']):
            raise PermissionError('active approved product required')
    results=[];outputs={};total=0
    for index,case in enumerate(before['cases'],1):
        licensing.require('record',license_path)
        if plan(service,job,version)!=before:raise ValueError('capture changed before next case')
        # Expected result is withheld from the adapter to avoid accidental echo.
        public={k:v for k,v in case.items() if k!='expected_output'}
        observation=adapter(copy.deepcopy(public),dict(payload))
        if not isinstance(observation,dict) or set(observation)!={'status','output'} or observation['status'] not in STATUSES:
            raise ValueError('invalid host observation')
        status=observation['status'];raw=observation['output']
        if status=='NOT_RUN':
            if raw is not None:raise ValueError('NOT_RUN cannot have output')
            results.append({'id':case['id'],'status':status,'output':None});continue
        if not isinstance(raw,bytes) or not raw or len(raw)>LIMIT:
            raise ValueError('host output must be nonempty bounded bytes; report explicit ERROR diagnostic if empty')
        text=raw.decode('utf-8')
        if '\x00' in text or CREDENTIAL.search(text):raise ValueError('possible sensitive host output')
        total+=len(raw)
        if total>4*LIMIT:raise ValueError('capture total exceeds limit')
        name=f'{index:03}.txt';outputs[name]=raw
        results.append({'id':case['id'],'status':status,'output':name})
    licensing.require('record',license_path)
    if plan(service,job,version)!=before:raise ValueError('capture changed after execution')
    run_id='capture-'+uuid.uuid4().hex
    with service.store.locked(directory):
        lifecycle=service.store.read(job);planning=service._read(directory)
        if lifecycle['revision']!=before['lifecycle_revision'] or planning['revision']!=before['planning_revision'] or _plan(service,job,version)['suite_sha256']!=before['suite_sha256']:
            raise ValueError('capture changed before evidence publication')
        evidence=directory/'evidence'
        if evidence.is_symlink():raise ValueError('unsafe evidence root')
        evidence.mkdir(exist_ok=True)
        destination=evidence/run_id
        with tempfile.TemporaryDirectory(dir=evidence,prefix='.capture-stage-') as tmp:
            stage=Path(tmp)/run_id;stage.mkdir()
            for name,raw in outputs.items():
                with (stage/name).open('xb') as stream:
                    stream.write(raw);stream.flush();os.fsync(stream.fileno())
            if destination.exists() or destination.is_symlink():raise FileExistsError('capture already exists')
            stage.rename(destination)
        for row in results:
            if row['output'] is not None:row['output']='evidence/'+run_id+'/'+row['output']
    observations={'suite_sha256':before['suite_sha256'],'results':results}
    report=evaluate(service,job,version,observations,license_path=license_path)
    return {'protocol':'SRF-TEST-CAPTURE-REPORT/1','run_id':run_id,'capture_sha256':expected_sha256,
            'observations':observations,'report':report,'adapter_basis':'TRUSTED_CALLER_REPORTED',
            'isolation':'NOT_INDEPENDENTLY_VERIFIED','ledger_updated':False,'release_authorized':False}


def retest_plan(service,job,version,observations,*,license_path=None):
    """Recompute observed functional failures, not a user-provided score."""
    report=evaluate(service,job,version,observations,license_path=license_path)
    suite=plan(service,job,version)
    if report['manifest_sha256']!=suite['manifest_sha256'] or report['suite_sha256']!=suite['suite_sha256']:raise ValueError('case plan changed')
    by={c['id']:c for c in suite['cases']}
    failures=[]
    for result in report['results']:
        if result['status']!='PASS':
            case=by[result['id']]
            failures.append({'case_id':result['id'],'task_id':case['task_id'],'kind':case['kind'],
                'level':case['level'],'status':result['status'],'input':case['input'],'expected_output':case['expected_output'],
                'evidence':result['evidence'],'action':'COLLECT_MISSING_OUTPUT' if result['status']=='NOT_RUN' else 'REPRODUCE_AND_REPAIR'})
    return {'protocol':'SRF-RETEST/1','version':version,'manifest_sha256':suite['manifest_sha256'],
        'suite_sha256':suite['suite_sha256'],'failures':failures,
        'retest_all_case_ids':[c['id'] for c in suite['cases']],
        'next':'REVIEW_REPAIR_SCOPE' if any(f['status'] in ('FAIL','ERROR') for f in failures) else 'COLLECT_OR_REVIEW',
        'observations':'EXTERNAL_UNVERIFIED','production_authorized':False,'release_authorized':False}


def _historical_suite(directory,job,manifest):
    """Find an immutable historical scope matching the actual baseline manifest."""
    from .portable import _strict_json
    history=directory/'planning-history'
    if history.is_symlink() or not history.is_dir():raise ValueError('historical plan unavailable')
    paths=sorted(history.glob('*.json'))
    if len(paths)>1000:raise ValueError('historical plan limit')
    for path in paths:
        if path.is_symlink() or not path.is_file():raise ValueError('unsafe historical record')
        with path.open('rb') as stream:raw=stream.read(4*LIMIT+1)
        if len(raw)>4*LIMIT:raise ValueError('historical record exceeds limit')
        old=_strict_json(raw)
        if path.name!=f"{old['revision']}-{digest(old)}.json":raise ValueError('historical record hash mismatch')
        if old['approval'] is not None or old['production_authorized'] is not False:raise ValueError('historical authority forbidden')
        if scope_digest(old)==manifest['scope_sha256']:
            return _suite_from_plan(job,manifest['version'],old,manifest)
    raise ValueError('matching historical scope unavailable')


def compare_retest(service,job,version,prior,observations,*,license_path=None):
    """Compare prior recorded failures with a new approved repair candidate.

    Prior reports are not trusted as PASS or release evidence. Only the current
    run is recomputed. For a v2 repair the prior manifest must be its baseline.
    """
    licensing.require('record',license_path)
    if not isinstance(prior,dict) or prior.get('protocol')!='SRF-RETEST/1':
        raise ValueError('prior diagnostic required')
    directory=service.store.directory(job)
    with service.store.locked(directory):
        planning=service._read(directory)
        c=planning['review']['product_blueprint'].get('engineering',{})
        lineage=c.get('lineage',{})
        if c.get('version')!=2 or lineage.get('mode')!='REPAIR' or lineage['base_version']!=prior.get('version') or lineage['base_manifest_sha256']!=prior.get('manifest_sha256'):
            raise ValueError('repair baseline mismatch')
        manifest,_=_read_version(directory,lineage['base_version'])
        if digest(manifest)!=prior['manifest_sha256']:raise ValueError('prior version changed')
        original=_historical_suite(directory,job,manifest)
        if original['suite_sha256']!=prior.get('suite_sha256'):raise ValueError('prior suite mismatch')
        old_cases={r['id']:r for r in original['cases']}
        # Evidence path+hash must still be readable and belong to old version.
        failures=prior.get('failures')
        if not isinstance(failures,list) or len(failures)>1000:raise ValueError('invalid prior diagnostic')
        seen=set()
        for failure in failures:
            if not isinstance(failure,dict) or failure.get('status') not in ('FAIL','ERROR','NOT_RUN') or not isinstance(failure.get('case_id'),str) or failure['case_id'] in seen:raise ValueError('invalid prior failure')
            seen.add(failure['case_id']);ev=failure.get('evidence')
            case=old_cases.get(failure['case_id'])
            if case is None or failure.get('input')!=case['input'] or failure.get('expected_output')!=case['expected_output']:
                raise ValueError('prior case changed')
            if failure['status']=='NOT_RUN':
                if ev is not None:raise ValueError('unrun failure has evidence')
            elif not isinstance(ev,dict) or ev!=_evidence(directory,ev['path'],prior['version']+'@'+prior['manifest_sha256']):
                raise ValueError('prior failure evidence changed')
            if failure['status']=='FAIL':
                with (directory/ev['path']).open('rb') as stream:raw=stream.read(LIMIT+1)
                if raw.decode('utf-8')==case['expected_output']:raise ValueError('claimed failure actually matched')
    current=evaluate(service,job,version,observations,license_path=license_path)
    with service.store.locked(directory):
        again=service._read(directory)
        if scope_digest(again)!=scope_digest(planning) or not scope_approved(again) or digest(_read_version(directory,version)[0])!=current['manifest_sha256']:raise ValueError('repair scope changed')
    new_plan=plan(service,job,version)
    if new_plan['suite_sha256']!=current['suite_sha256']:raise ValueError('current suite changed')
    by={r['id']:r for r in current['results']}
    new_cases={r['id']:r for r in new_plan['cases']}
    outcomes=[]
    for cid in sorted(seen):
        new=new_cases.get(cid);old=old_cases[cid]
        status=by.get(cid,{}).get('status','REMOVED')
        if new is not None and (any(new.get(k)!=old.get(k) for k in ('input','expected_output','kind')) or new.get('level','integration')!=old.get('level','integration')):
            status='CHANGED_EXPECTATION_OR_INPUT'
        outcomes.append({'case_id':cid,'current_status':status,'prior_status':'REPORTED_NOT_INDEPENDENTLY_VERIFIED'})
    return {'protocol':'SRF-RETEST-COMPARISON/1','prior_manifest_sha256':prior['manifest_sha256'],
        'current_manifest_sha256':current['manifest_sha256'],'previous_failed_cases':outcomes,
        'current_report':current,'status':'MATCH' if current['status']=='MATCH' and outcomes and all(r['current_status']=='PASS' for r in outcomes) else 'INCOMPLETE_OR_FAILED',
        'independent_verification':'NOT_RUN','ledger_updated':False,'release_authorized':False}
