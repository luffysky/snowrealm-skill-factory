"""Pure job lifecycle transitions; persistence and authorization are separate."""
from datetime import datetime, timezone

TRANSITIONS = {
    'QUEUED': {'start':'RUNNING','cancel':'CANCELLED'},
    'RUNNING': {'pause':'PAUSED','block':'BLOCKED','review':'REVIEW','cancel':'CANCELLED'},
    'PAUSED': {'resume':'RUNNING','cancel':'CANCELLED'},
    'BLOCKED': {'resume':'RUNNING','cancel':'CANCELLED'},
    'REVIEW': {'revise':'RUNNING','cancel':'CANCELLED'},
    'CANCELLED': {},
}

def transition(state, action, *, expected_revision, reason=None):
    if type(expected_revision) is not int or type(state.get('revision')) is not int or expected_revision != state['revision'] or expected_revision < 0:
        raise ValueError('stale or invalid revision')
    target = TRANSITIONS.get(state.get('status'), {}).get(action)
    if target is None:
        raise ValueError('invalid transition')
    if action in {'block','cancel','revise'} and (not isinstance(reason,str) or not reason.strip()):
        raise ValueError('reason required')
    return {**state, 'status':target, 'revision':expected_revision+1,
            'reason':reason, 'updated_at':datetime.now(timezone.utc).isoformat()}
