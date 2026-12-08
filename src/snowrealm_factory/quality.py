"""Static checks and explicit manual acceptance; never execute product scripts."""
import ast
import hashlib
import json
from pathlib import Path
from . import licensing
from .intake_service import digest
from .planning_gate import scope_approved, scope_digest
from .product_artifacts import _read_version, _compile
from .tasks import validate, progress
from .security_scan import scan


def inspect(service, job, version):
    directory = service.store.directory(job)
    with service.store.locked(directory):
        plan = service._read(directory)
        manifest, payload = _read_version(directory, version)
        checks = []
        def check(name, ok):
            checks.append({'check':name,'status':'PASS' if ok else 'FAIL'})
        check('current_scope', manifest['scope_sha256']==scope_digest(plan) and scope_approved(plan))
        try:
            proposal = {'version':version,'files':[{'path':n,'content':raw.decode('utf-8'),
                         'requirement_ids':manifest['files'][n]['requirement_ids']} for n,raw in payload.items()]}
            _, rebuilt = _compile(plan,proposal)
            check('metadata_and_coverage',rebuilt==manifest)
            from .production_modes import verify_delta
            verify_delta(directory,plan,version,manifest['files'])
            check('approved_baseline_and_delta',True)
        except (ValueError, KeyError, TypeError, UnicodeError, OSError, PermissionError):
            if not any(c['check']=='metadata_and_coverage' for c in checks):check('metadata_and_coverage',False)
            check('approved_baseline_and_delta',False)
        for name,raw in sorted(payload.items()):
            # Preserve the v0.1 scaffold-placeholder gate; a draft may be saved,
            # but an unresolved explicit marker cannot pass static release checks.
            check('placeholder:'+name, b'TODO_FACTORY' not in raw)
            if name.endswith(('.py','.json')):
                try:
                    if name.endswith('.py'): ast.parse(raw.decode('utf-8'),filename=name)
                    else: json.loads(raw.decode('utf-8'))
                    check('syntax:'+name,True)
                except (ValueError, SyntaxError, RecursionError):
                    check('syntax:'+name,False)
        from .static_contract import checks as structure_checks
        checks.extend(structure_checks(plan,payload))
        security=scan(payload)
        check('security_blockers',security['status']!='BLOCK')
        return {'version':version,'manifest_sha256':digest(manifest),'checks':checks,'security':security,
                'static_status':'PASS' if all(c['status']=='PASS' for c in checks) else 'FAIL',
                'functional_tests':'NOT_RUN','independent_review':'NOT_RUN','release_authorized':False}


def _evidence(directory, relative, version_key):
    rel = Path(relative)
    if rel.is_absolute() or '..' in rel.parts or len(rel.parts)<2 or rel.parts[0]!='evidence':
        raise ValueError('evidence must be inside evidence directory')
    p=directory
    for part in rel.parts:
        p=p/part
        if p.is_symlink(): raise ValueError('symlink evidence')
    if not p.is_file(): raise ValueError('evidence missing')
    with p.open('rb') as f: raw=f.read(1048577)
    if not raw or len(raw)>1048576: raise ValueError('invalid evidence size')
    return {'path':rel.as_posix(),'version':version_key,'sha256':hashlib.sha256(raw).hexdigest()}


EARLY_PHASES = {'S00', 'S01', 'S02', 'S03'}


def evidence_current(directory, task, scope, version_key=None):
    """Scope-bound planning evidence is valid only for early phases."""
    e = task.get('evidence', {})
    key = e.get('version')
    allowed = {version_key} if version_key is not None else set()
    if task['id'][:3] in EARLY_PHASES:
        allowed.add('scope@' + scope)
    if key not in allowed: return False
    try: return e == _evidence(directory, e['path'], key)
    except (ValueError, OSError, KeyError, TypeError): return False


def record(service, job, task_id, version, *, expected_revision, expected_scope,
           expected_manifest, status, reason, evidence_path=None, confirm=None, license_path=None):
    """Human-reviewed outcome; file hashes are not independent proof of test success."""
    licensing.require('record',license_path)
    if status not in ('PASS','FAILED','REVIEW','BLOCKED') or not isinstance(reason,str) or not reason.strip() or len(reason)>1000:
        raise ValueError('invalid outcome or reason')
    directory=service.store.directory(job)
    def prepare():
        state=service.store.read(job); plan=service._read(directory)
        if state['status']!='RUNNING' or plan['revision']!=expected_revision or not scope_approved(plan) or scope_digest(plan)!=expected_scope:
            raise PermissionError('current running approved planning revision required')
        if version == 'scope':
            if task_id[:3] not in EARLY_PHASES or expected_manifest != expected_scope:
                raise ValueError('scope evidence restricted to early phases and exact scope')
            key = 'scope@' + expected_scope
            version_key = None
        else:
            manifest,_=_read_version(directory,version)
            if digest(manifest)!=expected_manifest or manifest['scope_sha256']!=expected_scope:
                raise ValueError('artifact version or scope changed')
            key=version+'@'+expected_manifest
            version_key=key
        tasks=json.loads(json.dumps(validate(plan['tasks'])))
        # Recheck hashes with the stricter bounded evidence path policy too.
        for t in tasks:
            if t['status']=='PASS':
                valid=evidence_current(directory,t,expected_scope,version_key)
                if not valid: t['status']='REVIEW';t.pop('evidence',None)
        by={t['id']:t for t in tasks}
        def reopen_dependents():
            changed=True
            while changed:
                changed=False
                for t in tasks:
                    if t['status']=='PASS' and any(by[d]['status'] not in ('PASS','N/A') for d in t['depends_on']):
                        t['status']='REVIEW';t.pop('evidence',None);changed=True
        reopen_dependents()
        if task_id not in by: raise ValueError('unknown task')
        task=by[task_id];task['status']=status;task['reason']=reason;task.pop('evidence',None)
        if status=='PASS':
            if not evidence_path: raise ValueError('PASS needs observed evidence')
            task['evidence']=_evidence(directory,evidence_path,key)
            if any(by[d]['status'] not in ('PASS','N/A') for d in task['depends_on']): raise ValueError('unfinished dependency')
        elif evidence_path is not None: raise ValueError('evidence path only for PASS')
        reopen_dependents();validate(tasks)
        return plan,tasks,{'task':task,'manifest_sha256':expected_manifest,'lifecycle_revision':state['revision'],
                           'planning_revision':expected_revision,'review_type':'MANUAL','ledger_sha256':digest(tasks)}
    with service.store.locked(directory): _,_,proposal=prepare()
    if not callable(confirm) or confirm(json.loads(json.dumps(proposal))) is not True: raise PermissionError('explicit outcome confirmation required')
    licensing.require('record',license_path)
    with service.store.locked(directory):
        plan,tasks,again=prepare()
        if again!=proposal: raise ValueError('evidence or state changed during confirmation')
        plan['tasks']=tasks;plan['revision']+=1
        # Only execution metadata changed; the previously confirmed scope is unchanged.
        plan['approval']={**plan['approval'],'revision':plan['revision']}
        service._save(directory,plan)
    return {'revision':plan['revision'],'scope_sha256':scope_digest(plan),'progress':progress(tasks),
            'task_id':task_id,'status':status,'review_type':'MANUAL','release_authorized':False}
