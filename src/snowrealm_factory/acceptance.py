"""Evaluate recorded functional outputs against the approved blueprint; never execute scripts."""
from . import licensing
from .intake_service import digest
from .planning_gate import scope_approved, scope_digest
from .product_artifacts import _read_version
from .quality import _evidence
from .benchmark import digest_bytes
from .product_blueprint import feature_cases


def _plan(service, job, version):
    directory = service.store.directory(job)
    plan = service._read(directory)
    manifest, _ = _read_version(directory, version)
    scope = scope_digest(plan)
    if not scope_approved(plan) or manifest['scope_sha256'] != scope:
        raise ValueError('current approved scope required')
    return _suite_from_plan(job,version,plan,manifest)


def _suite_from_plan(job,version,plan,manifest):
    scope=scope_digest(plan)
    if manifest['scope_sha256']!=scope:raise ValueError('historical scope mismatch')
    blueprint = plan['review'].get('product_blueprint')
    if not blueprint:
        raise ValueError('approved product blueprint required')
    features = blueprint['features']
    required = {r['id'] for r in plan['review']['items'] if r['kind']=='requirement'}
    ids = [f['requirement_id'] for f in features]
    if not required or len(ids)!=len(set(ids)) or set(ids)!=required:
        raise ValueError('incomplete approved case coverage')
    cases = []
    for index, f in enumerate(sorted(blueprint['features'], key=lambda f: f['requirement_id']), 1):
        cases.extend({**case,'task_id':f'S05-T{index:03}','comparison':'EXACT_UTF8'} for case in feature_cases(f))
    suite = {'protocol':'SRF-ACCEPTANCE/1','job_id':job,'version':version,
             'scope_sha256':scope,'manifest_sha256':digest(manifest),'cases':cases}
    return {**suite,'suite_sha256':digest(suite),'execution':'NOT_RUN','release_authorized':False}


def plan_cases(service, job, version):
    with service.store.locked(service.store.directory(job)):
        return _plan(service,job,version)


def evaluate(service, job, version, observations, *, license_path=None):
    licensing.require('record',license_path)
    return _evaluate(service, job, version, observations)


def _evaluate(service, job, version, observations):
    if not isinstance(observations,dict) or set(observations)!={'suite_sha256','results'}:
        raise ValueError('invalid acceptance observations')
    directory = service.store.directory(job)
    with service.store.locked(directory):
        suite = _plan(service,job,version)
        if observations['suite_sha256'] != suite['suite_sha256']:
            raise ValueError('acceptance suite changed')
        rows = observations['results']
        cases = {c['id']:c for c in suite['cases']}
        if not isinstance(rows,list) or len(rows)>len(cases):
            raise ValueError('invalid result count')
        results = {}; paths = set(); total = 0
        for row in rows:
            if not isinstance(row,dict) or set(row)!={'id','status','output'}:
                raise ValueError('invalid result fields')
            cid = row['id']
            if not isinstance(cid,str) or cid not in cases or cid in results:
                raise ValueError('unknown or duplicate case')
            status = row['status']; output = row['output']
            if status == 'NOT_RUN' and output is None:
                continue_status = {'status':'NOT_RUN','evidence':None}
            else:
                if status not in ('COMPLETED','ERROR') or not isinstance(output,str):
                    raise ValueError('invalid result status')
                e = _evidence(directory,output,version+'@'+suite['manifest_sha256'])
                if e['path'] in paths: raise ValueError('output evidence reused')
                paths.add(e['path'])
                with (directory/e['path']).open('rb') as f: raw=f.read(1048577)
                total += len(raw)
                if len(raw)>1048576 or total>4*1048576 or digest_bytes(raw)!=e['sha256']:
                    raise ValueError('evidence changed or size limit')
                actual = raw.decode('utf-8')
                outcome = 'ERROR' if status=='ERROR' else 'PASS' if actual==cases[cid]['expected_output'] else 'FAIL'
                continue_status = {'status':outcome,'evidence':e}
            results[cid] = continue_status
        report = [{'id':cid,'task_id':c['task_id'],**results.get(cid,{'status':'NOT_RUN','evidence':None})} for cid,c in cases.items()]
        counts = {s:sum(r['status']==s for r in report) for s in ('PASS','FAIL','ERROR','NOT_RUN')}
        return {'protocol':'SRF-ACCEPTANCE-REPORT/1','suite_sha256':suite['suite_sha256'],
                'manifest_sha256':suite['manifest_sha256'],'counts':counts,'results':report,
                'status':'FAIL' if counts['FAIL'] or counts['ERROR'] else 'INCOMPLETE' if counts['NOT_RUN'] else 'MATCH',
                'observations':'EXTERNAL_UNVERIFIED','ledger_updated':False,'release_authorized':False}
