"""Pre-register and capture paired host trials; never call a provider or run code.

A trusted in-process adapter performs each fresh session. Adapter metadata is
reported, not independently authenticated. No test PASS or release is granted.
"""
import copy
import json
import os
import re
import uuid
from datetime import datetime, timezone
from urllib.parse import urlsplit

from . import licensing
from .acceptance import _plan
from .benchmark import evaluate, digest_bytes, _keys
from .intake_service import digest
from .product_artifacts import _read_version
from .quality_score import benchmark_plan
from .security_scan import CREDENTIAL

LIMIT = 1048576
SESSION = re.compile(r'[A-Za-z0-9_-]{1,128}')


def _public_text(value):
    if not isinstance(value, str) or not value.strip() or len(value)>4000 or '\x00' in value or CREDENTIAL.search(value):
        raise ValueError('invalid trial metadata')


def _baseline(directory, config, version, source, bundle):
    kind = config['baseline']['kind']
    if kind == 'no_skill':
        if source is not None or bundle is not None:
            raise ValueError('no-skill baseline cannot include a skill')
        return {}, {'kind':kind}
    if kind == 'previous_version':
        if source is not None or bundle is not None or config['baseline']['version']==version:
            raise ValueError('previous baseline must be a distinct stored version')
        manifest, payload = _read_version(directory, config['baseline']['version'])
        return payload, {'kind':kind,'manifest_sha256':digest(manifest)}
    _keys(source, 'url license access sha256')
    for value in source.values():
        _public_text(value)
    url = urlsplit(source['url'])
    if url.scheme!='https' or not url.hostname or url.username or url.password or url.query or url.fragment:
        raise ValueError('public competitor HTTPS source required')
    if source['access']!='FREE':
        raise ValueError('free competitor source required')
    if isinstance(bundle,bytes):
        files={'SKILL.md':bundle};identity=digest_bytes(bundle)
    elif isinstance(bundle,dict):
        from .portable import _validate_names, _check_private_text
        if not 1<=len(bundle)<=100 or 'SKILL.md' not in bundle:
            raise ValueError('competitor file inventory')
        if any(not isinstance(k,str) or not isinstance(v,bytes) for k,v in bundle.items()):
            raise ValueError('competitor file types')
        _validate_names(['source/'+k for k in bundle])
        files=dict(bundle);identity=digest({k:digest_bytes(v) for k,v in sorted(files.items())})
        for raw in files.values():_check_private_text(raw)
    else:
        raise ValueError('free competitor source bytes required')
    if not 0<sum(map(len,files.values()))<=LIMIT or identity!=source['sha256']:
        raise ValueError('competitor source hash or size mismatch')
    for raw in files.values():
        text=raw.decode('utf-8')
        if not raw or '\x00' in text or CREDENTIAL.search(text):raise ValueError('unsafe competitor source text')
    return files, {'kind':kind, **source, 'rights':'DECLARED_NOT_VERIFIED'}


def _snapshot(service, job, version, config, source, bundle):
    plan = benchmark_plan(service,job,version,config)
    for value in (*config['profile'].values(),*config['baseline'].values()):
        _public_text(value)
    directory = service.store.directory(job)
    with service.store.locked(directory):
        suite = _plan(service,job,version)
        manifest, payload = _read_version(directory,version)
        state = service.store.read(job)
        planning = service._read(directory)
        if suite['suite_sha256']!=plan['acceptance_suite_sha256'] or digest(manifest)!=plan['benchmark']['manifest_sha256']:
            raise ValueError('trial scope changed')
        baseline, identity = _baseline(directory,config,version,source,bundle)
    if state['status'] not in ('RUNNING','REVIEW'):
        raise PermissionError('active approved product required')
    schedule = [{'case_id':case['id'],'repetition':n,
                 'order':['baseline','candidate'] if n%2 else ['candidate','baseline']}
                for case in plan['benchmark']['cases'] for n in range(1,case['repetitions']+1)]
    registration = {'protocol':'SRF-PAIRED-CAPTURE/1','job_id':job,'version':version,
        'manifest_sha256':digest(manifest),'plan_sha256':plan['plan_sha256'],
        'scope_sha256':suite['scope_sha256'],'planning_revision':planning['revision'],
        'lifecycle_revision':state['revision'],'config':copy.deepcopy(config),
        'baseline_identity':identity,'schedule':schedule}
    return registration, plan, {'baseline':baseline,'candidate':payload}


def preview(service, job, version, config, *, source=None, bundle=None):
    registration, _, _ = _snapshot(service,job,version,config,source,bundle)
    return {**registration,'capture_sha256':digest(registration),'execution':'NOT_RUN','release_authorized':False}


def _write(path, raw):
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def _json(path, value):
    _write(path,json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8'))


def capture(service, job, version, config, *, expected_sha256, adapter, confirm, source=None, bundle=None, license_path=None):
    """Freeze plan and source bytes before any callback; record actual outputs.

    Each callback receives arm, case input, repetition, profile and runtime
    bytes (excluding tests). It must provide a fresh session and observed
    activation state. Never receives the evaluator's expected output.
    """
    def entitled():
        licensing.require('record',license_path)
        licensing.require('benchmark',license_path)
    entitled()
    if not callable(adapter) or not callable(confirm):
        raise ValueError('trusted adapter and explicit confirmation required')
    config=copy.deepcopy(config);source=copy.deepcopy(source)
    registration, plan, payloads = _snapshot(service,job,version,config,source,bundle)
    if digest(registration)!=expected_sha256:
        raise ValueError('stale paired capture preview')
    if confirm(copy.deepcopy(registration)) is not True:
        raise PermissionError('paired capture not confirmed')
    directory=service.store.directory(job)
    def current():
        entitled()
        fresh, _, _ = _snapshot(service,job,version,config,source,bundle)
        if fresh!=registration:
            raise ValueError('paired capture state changed')
    def locked_current():
        suite=_plan(service,job,version)
        if (suite['suite_sha256']!=plan['acceptance_suite_sha256'] or service._read(directory)['revision']!=registration['planning_revision']
                or service.store.read(job)['revision']!=registration['lifecycle_revision']):
            raise ValueError('paired capture state changed before evidence write')
        _, identity = _baseline(directory,config,version,source,bundle)
        if identity!=registration['baseline_identity']:
            raise ValueError('baseline changed')
    current()
    run_id='paired-'+uuid.uuid4().hex
    with service.store.locked(directory):
        locked_current()
        evidence=directory/'evidence'
        if evidence.is_symlink():
            raise ValueError('unsafe evidence root')
        evidence.mkdir(exist_ok=True)
        run=evidence/run_id;run.mkdir()
        registered={'registration':registration,'capture_sha256':expected_sha256,
                    'registered_at':datetime.now(timezone.utc).isoformat()}
        _json(run/'registration.json',registered)
    trials=[];receipts=[];sessions=set();total=0
    cases={case['id']:case for case in plan['benchmark']['cases']}
    for index,slot in enumerate(registration['schedule'],1):
        row={'case_id':slot['case_id'],'repetition':slot['repetition']}
        for arm in slot['order']:
            current()
            request={**row,'arm':arm,'input':cases[slot['case_id']]['input'],
                     'profile':copy.deepcopy(config['profile']), 'baseline_kind':config['baseline']['kind']}
            # The row may already contain the other arm's observation: do not pass it.
            request={k:request[k] for k in ('case_id','repetition','arm','input','profile','baseline_kind')}
            observed=adapter(request,{k:v for k,v in payloads[arm].items() if not k.startswith('tests/')})
            _keys(observed,'status output session_id profile trigger')
            status=observed['status'];raw=observed['output'];session=observed['session_id'];trigger=observed['trigger']
            if status=='NOT_RUN':
                if any(observed[k] is not None for k in ('output','session_id','profile','trigger')):
                    raise ValueError('NOT_RUN cannot contain trial evidence')
                output=None
            else:
                if status not in ('COMPLETED','ERROR') or not isinstance(raw,bytes) or not 0<len(raw)<=LIMIT:
                    raise ValueError('invalid observed output')
                if observed['profile']!=config['profile'] or not isinstance(session,str) or not SESSION.fullmatch(session) or CREDENTIAL.search(session) or session in sessions:
                    raise ValueError('mismatched profile or reused session')
                sessions.add(session)
                if trigger not in ('SKILL_ACTIVE','SKILL_INACTIVE','NO_SKILL','UNKNOWN'):
                    raise ValueError('invalid trigger observation')
                expected='NO_SKILL' if arm=='baseline' and config['baseline']['kind']=='no_skill' else 'SKILL_ACTIVE'
                if trigger!=expected:
                    status='ERROR'
                text=raw.decode('utf-8');total+=len(raw)
                if '\x00' in text or CREDENTIAL.search(text) or total>4*LIMIT:
                    raise ValueError('unsafe or excessive trial output')
                filename=f'{index:03}-{arm}.txt'
                current()
                with service.store.locked(directory):
                    locked_current()
                    if run.is_symlink() or evidence.is_symlink() or not run.is_dir():
                        raise ValueError('unsafe evidence directory')
                    _write(run/filename,raw)
                output='evidence/'+run_id+'/'+filename
            row[arm]={'status':status,'output':output}
            receipts.append({'case_id':slot['case_id'],'repetition':slot['repetition'],'arm':arm,
                             'session_id':session,'trigger':trigger,'status':status,'output':output,
                             'sha256':digest_bytes(raw) if raw is not None else None})
        trials.append(row)
    current()
    observations={'plan_sha256':plan['plan_sha256'],'trials':trials}
    report=evaluate(service,job,version,{**plan['benchmark'],'trials':trials},license_path=license_path)
    result={'protocol':'SRF-PAIRED-CAPTURE-REPORT/1','run_id':run_id,'capture_sha256':expected_sha256,
            'observations':observations,'report':report,'receipts':receipts,
            'host_identity':'CALLER_REPORTED','trigger_verification':'CALLER_REPORTED',
            'registration_trust':'LOCAL_NOT_TAMPER_PROOF','ledger_updated':False,'release_authorized':False}
    current()
    with service.store.locked(directory):
        locked_current()
        if run.is_symlink() or evidence.is_symlink() or not run.is_dir():
            raise ValueError('unsafe evidence directory')
        if json.loads((run/'registration.json').read_text(encoding='utf-8'))!=registered:
            raise ValueError('registration changed')
        for receipt in receipts:
            if receipt['output'] is not None:
                path=directory/receipt['output']
                if path.is_symlink() or digest_bytes(path.read_bytes())!=receipt['sha256']:
                    raise ValueError('trial output changed')
        _json(run/'report.json',result)
    return result
