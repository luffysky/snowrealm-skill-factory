"""Authorize a bounded production lifecycle transition, not arbitrary code execution."""
from . import licensing
from .job_state import transition
from .planning_gate import scope_approved, scope_digest


def begin(service, job_id, *, action, expected_revision, expected_scope, authorize,
          license_path=None):
    if action not in ('start', 'resume', 'revise'):
        raise ValueError('unsupported production transition')
    if not callable(authorize) or authorize('production.' + action, job_id) is not True:
        raise PermissionError('explicit operation authorization required')
    licensing.require('advance', license_path)
    directory = service.store.directory(job_id)
    with service.store.locked(directory):
        data = service._read(directory)
        if not scope_approved(data) or scope_digest(data) != expected_scope:
            raise PermissionError('current scope must be approved')
        state = service.store.read(job_id)
        updated = transition(state, action, expected_revision=expected_revision,
                             reason='approved production scope')
        service.store._write(directory, updated)
        return {'job_id':job_id, 'status':updated['status'], 'revision':updated['revision'],
                'scope_sha256':expected_scope}
