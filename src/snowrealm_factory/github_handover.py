"""Optional GitHub handover via trusted host adapter; no credentials or uploads."""
import re
import uuid
from . import licensing

REPO = re.compile(r'[A-Za-z0-9-]+/[A-Za-z0-9_.-]+')
SHA = re.compile(r'[a-f0-9]{40}')


def create_handover(adapter, repository, commit, *, license_path=None, confirm=None):
    """Branch an existing remote commit; never upload workspace data or merge.

    Adapter methods: repository(name), resolve_commit(name, sha),
    create_branch(name, branch, sha), branch_head(name, branch).
    The host must supply these through authorized GitHub tools.
    """
    licensing.require('handover', license_path)
    if not isinstance(repository, str) or not REPO.fullmatch(repository):
        raise ValueError('invalid repository')
    if not isinstance(commit, str) or not SHA.fullmatch(commit):
        raise ValueError('full commit SHA required')
    info = adapter.repository(repository)
    if info.get('repository_full_name') != repository or info.get('visibility') != 'private':
        raise PermissionError('private destination required; use local ZIP otherwise')
    if info.get('permissions', {}).get('push') is not True:
        raise PermissionError('repository write permission required')
    if adapter.resolve_commit(repository, commit) != commit:
        raise ValueError('commit not verified')
    branch = 'srf-handover/' + uuid.uuid4().hex
    proposal = {'repository': repository, 'commit': commit, 'branch': branch}
    if not callable(confirm) or confirm(dict(proposal)) is not True:
        raise PermissionError('explicit confirmation required')
    licensing.require('handover',license_path)
    # Recheck destination after confirmation; never use an untrusted ref.
    current = adapter.repository(repository)
    if current.get('repository_full_name') != repository or current.get('visibility') != 'private' or current.get('permissions', {}).get('push') is not True:
        raise PermissionError('repository access changed')
    adapter.create_branch(repository, branch, commit)
    if adapter.branch_head(repository, branch) != commit:
        raise ValueError('branch created but head unverified; inspect before retrying')
    return {'protocol': 'SAHP-GIT/1', **proposal, 'production_authorized': False,
            'status': 'VERIFIED_BRANCH', 'url': f'https://github.com/{repository}/tree/{commit}'}
