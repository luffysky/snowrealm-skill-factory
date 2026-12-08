"""Evaluate recorded outputs against exact expectations; never execute product code."""
import json
import re
from pathlib import Path
from . import licensing
from .intake_service import digest
from .planning_gate import scope_digest, scope_approved
from .product_artifacts import _read_version
from .quality import _evidence, inspect, evidence_current
from .tasks import validate, progress

SHA = re.compile(r'[a-f0-9]{64}')
ID = re.compile(r'[A-Za-z0-9_-]{1,64}')
LIMIT = 1048576


def read_suite(path):
    with Path(path).open('rb') as f:
        raw = f.read(LIMIT + 1)
    if len(raw) > LIMIT: raise ValueError('suite too large')
    def unique(pairs):
        d = {}
        for k,v in pairs:
            if k in d: raise ValueError('duplicate JSON key')
            d[k] = v
        return d
    try: return json.loads(raw.decode('utf-8'), object_pairs_hook=unique)
    except (UnicodeError, RecursionError) as exc: raise ValueError('invalid suite') from exc


def _text(s, limit=10000):
    if not isinstance(s,str) or not s.strip() or len(s)>limit: raise ValueError('invalid text')
    return s


def _keys(value, keys):
    if not isinstance(value,dict) or set(value)!=set(keys.split()): raise ValueError('invalid benchmark fields')


def evaluate(service, job, version, suite, *, license_path=None):
    """Shared declared model/tools/input and repetition count; external outputs are unverified."""
    licensing.require('benchmark',license_path)
    return _evaluate(service, job, version, suite)


def _evaluate(service, job, version, suite):
    _keys(suite,'protocol manifest_sha256 profile baseline cases trials')
    if suite['protocol']!='SRF-BENCHMARK/1' or not isinstance(suite['manifest_sha256'],str) or not SHA.fullmatch(suite['manifest_sha256']): raise ValueError('invalid suite version')
    profile=suite['profile'];_keys(profile,'model toolset settings')
    for v in profile.values(): _text(v)
    baseline=suite['baseline'];_keys(baseline,'kind name version')
    if baseline['kind'] not in ('no_skill','free_competitor','previous_version'): raise ValueError('baseline kind')
    _text(baseline['name']);_text(baseline['version'])
    cases=suite['cases'];trials=suite['trials']
    if not isinstance(cases,list) or not 1<=len(cases)<=50 or not isinstance(trials,list) or len(trials)>200: raise ValueError('suite size limit')
    by={}
    for case in cases:
        _keys(case,'id input expected_output repetitions')
        cid=case['id'];n=case['repetitions']
        if not isinstance(cid,str) or not ID.fullmatch(cid) or cid in by or type(n) is not int or not 1<=n<=10: raise ValueError('invalid case')
        if not isinstance(case['input'],str) or len(case['input'])>10000 or '\x00' in case['input']:raise ValueError('invalid case input')
        _text(case['expected_output']);by[cid]=case
    expected={(c['id'],i) for c in cases for i in range(1,c['repetitions']+1)}
    if len(expected)>200: raise ValueError('trial limit')
    directory=service.store.directory(job)
    with service.store.locked(directory):
        plan=service._read(directory); manifest,_=_read_version(directory,version)
        sha=digest(manifest)
        if sha!=suite['manifest_sha256'] or manifest['scope_sha256']!=scope_digest(plan) or not scope_approved(plan): raise ValueError('manifest or scope mismatch')
        key=version+'@'+sha;results={};used=set();total=0
        def arm(record,case):
            nonlocal total
            _keys(record,'status output')
            if record['status']=='NOT_RUN' and record['output'] is None: return {'status':'NOT_RUN','evidence':None}
            if record['status'] not in ('COMPLETED','ERROR') or not isinstance(record['output'],str): raise ValueError('invalid observation')
            evidence=_evidence(directory,record['output'],key)
            path=evidence['path']
            if path in used: raise ValueError('output evidence reused')
            used.add(path)
            with (directory/path).open('rb') as f: raw=f.read(LIMIT+1)
            total+=len(raw)
            if total>4*LIMIT or digest_bytes(raw)!=evidence['sha256']: raise ValueError('output changed or exceeds limit')
            status='ERROR' if record['status']=='ERROR' else 'PASS' if raw.decode('utf-8')==case['expected_output'] else 'FAIL'
            return {'status':status,'evidence':evidence}
        for trial in trials:
            _keys(trial,'case_id repetition baseline candidate')
            cid=trial['case_id'];rep=trial['repetition']
            if not isinstance(cid,str) or type(rep) is not int or (cid,rep) not in expected or (cid,rep) in results: raise ValueError('unexpected or duplicate trial')
            results[cid,rep]={k:arm(trial[k],by[cid]) for k in ('baseline','candidate')}
        missing={'status':'NOT_RUN','evidence':None}
        rows=[{'case_id':cid,'repetition':rep,**results.get((cid,rep),{'baseline':missing,'candidate':missing})} for cid,rep in sorted(expected)]
        paired=[r for r in rows if all(r[k]['status']!='NOT_RUN' for k in ('baseline','candidate'))]
        complete=len(paired)==len(expected)
        scores={k:sum(r[k]['status']=='PASS' for r in paired) for k in ('baseline','candidate')}
        return {'protocol':'SRF-BENCHMARK-REPORT/1','version':version,'manifest_sha256':sha,'suite_sha256':digest(suite),'profile':profile,'baseline':baseline,
                'expected_pairs':len(expected),'completed_pairs':len(paired),'status':'COMPLETE' if complete else 'INCOMPLETE',
                'paired_passes':scores,'candidate_score_percent':round(100*scores['candidate']/len(expected),2) if complete else None,
                'delta_percentage_points':round(100*(scores['candidate']-scores['baseline'])/len(expected),2) if complete else None,
                'observations':'EXTERNAL_UNVERIFIED','rows':rows,'release_authorized':False}


def digest_bytes(raw):
    import hashlib
    return hashlib.sha256(raw).hexdigest()


def summary(service, job, version):
    """Reconcile evidence in a read-only view; never upgrade task status."""
    static=inspect(service,job,version)
    directory=service.store.directory(job)
    with service.store.locked(directory):
        plan=service._read(directory);manifest,_=_read_version(directory,version)
        sha=digest(manifest)
        if sha!=static['manifest_sha256'] or manifest['scope_sha256']!=scope_digest(plan) or not scope_approved(plan): raise ValueError('scope or version changed')
        tasks=json.loads(json.dumps(validate(plan['tasks'])));by={t['id']:t for t in tasks}
        stale=[]
        for t in tasks:
            if t['status']!='PASS': continue
            ok=evidence_current(directory,t,manifest['scope_sha256'],version+'@'+sha)
            if not ok: t['status']='REVIEW';t.pop('evidence',None);stale.append(t['id'])
        change=True
        while change:
            change=False
            for t in tasks:
                if t['status']=='PASS' and any(by[d]['status'] not in ('PASS','N/A') for d in t['depends_on']):
                    t['status']='REVIEW';t.pop('evidence',None);stale.append(t['id']);change=True
        return {'version':version,'manifest_sha256':sha,'revision':plan['revision'],'static':static,'stored_progress':progress(plan['tasks']),
                'current_evidence_progress':progress(tasks),'stale_tasks':sorted(stale),'functional_acceptance':'NOT_VERIFIED','release_authorized':False}


def diagnose(service, job, version):
    """Read-only repair brief; no inherited PASS or authority to edit."""
    report=summary(service,job,version)
    static=report['static']; repairs=[]
    for c in static['checks']:
        if c['status']=='FAIL':
            repairs.append({'code':c['check'],'action':'Inspect and repair failed static check; retest candidate version.'})
    for f in static['security']['findings']:
        repairs.append({'code':f['code'],'path':f['path'],'line':f['line'],'severity':f['severity'],
                        'action':'Review necessity, permissions and source; remove unsafe content or document independent review.'})
    if static['security']['findings_truncated']:
        repairs.append({'code':'SCAN_LIMIT','action':'Reduce findings and repeat a complete scan; do not release truncated results.'})
    for task in report['stale_tasks']:
        repairs.append({'code':'STALE_EVIDENCE','task_id':task,'action':'Re-run affected task and obtain new version-bound evidence.'})
    return {'version':version,'manifest_sha256':report['manifest_sha256'],'planning_revision':report['revision'],
            'repairs':repairs,'functional_acceptance':'NOT_VERIFIED','new_version_retest_required':True,
            'ledger_updated':False,'production_authorized':False,'release_authorized':False}
