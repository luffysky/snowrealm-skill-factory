"""Versioned read-only operation interface for untrusted clients."""
from .planning_gate import scope_approved, scope_digest


def execute(service, request):
    if not isinstance(request, dict) or set(request) != {'version','operation','job_id'}:
        raise ValueError('invalid operation envelope')
    if type(request['version']) is not int or request['version'] != 1:
        raise ValueError('unsupported operation version')
    op = request['operation']
    if op not in ('job.status','planning.status','job.progress','job.ledger'):
        raise PermissionError('operation unavailable through read-only interface')
    job_id = request['job_id']
    if op == 'job.status':
        result = service.store.read(job_id)
    elif op == 'job.ledger':
        from .navigation import ledger_snapshot
        result=ledger_snapshot(service,job_id)
    elif op == 'job.progress':
        from .navigation import progress_snapshot
        result = progress_snapshot(service, job_id)
    else:
        directory = service.store.directory(job_id)
        with service.store.locked(directory):
            data = service._read(directory)
            result = {'revision':data['revision'], 'scope_sha256':scope_digest(data),
                      'scope_approved':scope_approved(data), 'production_authorized':False}
    return {'version':1,'operation':op,'result':result}
