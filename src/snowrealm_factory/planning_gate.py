"""Scope approval records, not identity authentication or edition entitlements."""
from datetime import datetime, timezone
from .intake_service import digest


def scope_digest(data):
    return digest({'scope_version':2, 'intake':data['intake'], 'review':data['review'],
                   'tasks':[{k:t[k] for k in ('id','title','acceptance','depends_on')} for t in data['tasks']]})


def eligible(data):
    review = data.get('review')
    if not (review and data.get('tasks') and not any(item['kind'] in {'conflict','question'} for item in review['items'])):return False
    if 'engineering' in (review.get('product_blueprint') or {}):
        from .engineering import contract_report
        try:return not contract_report(data)['blockers']
        except (ValueError,TypeError,KeyError,RecursionError):return False
    return True


def approve(service, job_id, *, expected_revision, expected_digest, confirm):
    """Only a trusted interface may supply a real user confirmation callback.

    Imported documents and generic operation payloads must never call this directly.
    Confirmation happens outside the lock; the scope is checked again before saving.
    """
    directory = service.store.directory(job_id)
    with service.store.locked(directory):
        data = service._read(directory)
        if data['revision'] != expected_revision or scope_digest(data) != expected_digest:
            raise ValueError('stale scope')
        if not eligible(data):
            raise ValueError('unresolved scope or missing plan')
    if not callable(confirm) or confirm(expected_digest) is not True:
        raise PermissionError('explicit user confirmation required')
    with service.store.locked(directory):
        data = service._read(directory)
        if data['revision'] != expected_revision or scope_digest(data) != expected_digest:
            raise ValueError('scope changed during confirmation')
        data['revision'] += 1
        data['approval'] = {'scope_sha256':expected_digest, 'revision':data['revision'],
                            'confirmed_at':datetime.now(timezone.utc).isoformat()}
        service._save(directory, data)
        return data


def scope_approved(data):
    approval = data.get('approval')
    return bool(eligible(data) and isinstance(approval, dict)
                and approval.get('revision') == data.get('revision')
                and approval.get('scope_sha256') == scope_digest(data))


def revoke(service, job_id, *, expected_revision):
    directory = service.store.directory(job_id)
    with service.store.locked(directory):
        data = service._read(directory)
        if data['revision'] != expected_revision:
            raise ValueError('stale scope')
        data.update(approval=None, production_authorized=False, revision=expected_revision+1)
        service._save(directory, data)
        return data
