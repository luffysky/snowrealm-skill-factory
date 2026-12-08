"""Read-only, shared job inventory and next-action recommendations."""
from .browser_intake import read_plan
from .intake_service import digest
from .planning_gate import eligible, scope_approved, scope_digest
from .tasks import progress, validate
from .onboarding import task_route


def inventory(service):
    rows, invalid = [], []
    for path in sorted(service.store.root.iterdir()):
        if path.name.startswith('.srf-stage-') or not path.is_dir() or path.is_symlink():
            continue
        try:
            rows.append(service.store.read(path.name))
        except (ValueError, OSError, KeyError, TypeError):
            invalid.append(path.name)
    return {'jobs': rows, 'invalid_jobs': invalid}


def next_action(service, job):
    directory = service.store.directory(job)
    with service.store.locked(directory):
        state = service.store.read(job)
        result = {'job_id': job, 'status': state['status'], 'revision': state['revision'],
                  'production_authorized': False, 'advisory': True}
        def answer(action, **extra):
            return {**result, 'next': action, **extra}
        if state['status'] == 'CANCELLED':
            return answer('NO_ACTION')
        if state['status'] in ('PAUSED', 'BLOCKED'):
            return answer('REVIEW_RESUME')
        planning = directory / 'planning.json'
        if planning.is_symlink():
            raise ValueError('unsafe planning record')
        if not planning.exists():
            draft = directory / 'browser-draft.json'
            if draft.is_symlink():
                raise ValueError('unsafe draft')
            if state['status'] != 'QUEUED':
                return answer('REPAIR_PLANNING')
            if draft.exists():
                data = read_plan(draft)
                route = task_route(data['idea'],has_references=bool(data['documents']))
                return answer(route['next'] if route['mode'] == 'DISCOVER' else 'PROMOTE_DRAFT',
                              mode=data['mode'], draft_sha256=digest(data))
            return answer('CHOOSE_MODE')
        data = service._read(directory)
        tasks = validate(data['tasks'])
        result.update(planning_revision=data['revision'], progress=progress(tasks))
        if data['review'] is None or not tasks:
            return answer('REVIEW_REQUIREMENTS')
        if not eligible(data):
            return answer('RESOLVE_SCOPE')
        result['scope_sha256'] = scope_digest(data)
        if not scope_approved(data):
            return answer('REQUEST_SCOPE_APPROVAL')
        if state['status'] == 'QUEUED':
            return answer('REQUEST_START')
        if state['status'] == 'REVIEW':
            return answer('REQUEST_REVISION')
        if state['status'] != 'RUNNING':
            return answer('REPAIR_STATE')
        by = {t['id']:t for t in tasks}
        ready = [t['id'] for t in tasks if t['status'] in ('TODO','IN_PROGRESS','REVIEW','TESTING','FAILED')
                 and all(by[d]['status'] in ('PASS','N/A') for d in t['depends_on'])]
        if ready:
            return answer('REVIEW_TASKS', task_ids=ready)
        if all(t['status'] in ('PASS','N/A') for t in tasks):
            return answer('VERIFY_EVIDENCE')
        return answer('RESOLVE_BLOCKERS')


def progress_snapshot(service, job):
    """A consistent stored ledger snapshot; not independent evidence acceptance."""
    directory = service.store.directory(job)
    state = service.store.read(job)
    with service.store.locked(directory):
        state = service.store.read(job)
        try:
            data = service._read(directory)
        except FileNotFoundError:
            return {'job_id':job, 'status':state['status'], 'revision':state['revision'],
                    'planning_revision':None, 'progress':progress([]),
                    'progress_basis':'STORED_LEDGER_ONLY', 'production_authorized':False}
        return {'job_id':job, 'status':state['status'], 'revision':state['revision'],
                'planning_revision':data['revision'], 'progress':progress(data['tasks']),
                'progress_basis':'STORED_LEDGER_ONLY', 'production_authorized':False}
