"""Optional GitHub handover: scoped private branch references, never local uploads."""
import re
import uuid
import json
import urllib.request
import urllib.error
from . import licensing

REPO = re.compile(r'[A-Za-z0-9-]+/[A-Za-z0-9_.-]+')
SHA = re.compile(r'[a-f0-9]{40}')
BRANCH = re.compile(r'srf-handover/[a-f0-9]{32}')


def _repository_name(name):
    if not isinstance(name,str) or not REPO.fullmatch(name) or name.split('/')[-1] in ('.','..'):
        raise ValueError('invalid repository')
    return name


def _private_info(info,repository,permission):
    if not isinstance(info,dict) or info.get('repository_full_name')!=repository or info.get('visibility')!='private':
        raise PermissionError('private destination required; use local ZIP otherwise')
    perms=info.get('permissions')
    if not isinstance(perms,dict) or perms.get(permission) is not True:
        raise PermissionError('repository permission required')
    return info


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None


class GitHubRESTAdapter:
    """Explicit in-process token only; fixed HTTPS API, no redirect or local uploads.

    The caller must obtain token and consent from a trusted host. This object
    is not created from a job, descriptor or imported document.
    """
    def __init__(self,token):
        if not isinstance(token,str) or not token or len(token)>4096 or any(c.isspace() for c in token):
            raise PermissionError('explicit GitHub credential required')
        self._token=token
        self._opener=urllib.request.build_opener(_NoRedirect())

    def _request(self,repo,suffix='',*,body=None):
        repo=_repository_name(repo)
        request=urllib.request.Request('https://api.github.com/repos/'+repo+suffix,
            data=json.dumps(body,separators=(',',':')).encode() if body is not None else None,
            headers={'Accept':'application/vnd.github+json','Content-Type':'application/json',
                     'Authorization':'Bearer '+self._token,'User-Agent':'SnowRealm-Factory-Handover/1'},
            method='POST' if body is not None else 'GET')
        try:
            with self._opener.open(request,timeout=15) as response:
                raw=response.read(1024*1024+1)
                if response.status!=(201 if body is not None else 200) or len(raw)>1024*1024:
                    raise ValueError('invalid GitHub response')
            result=json.loads(raw)
            if not isinstance(result,dict): raise ValueError('invalid GitHub response')
            return result
        except urllib.error.HTTPError as exc:
            if exc.code in (401,403,404): raise PermissionError('GitHub access unavailable') from None
            raise OSError('GitHub operation failed; inspect before retrying') from None
        except (urllib.error.URLError,TimeoutError,ValueError,TypeError):
            raise OSError('GitHub response unavailable; inspect before retrying') from None

    def repository(self,name):
        data=self._request(name)
        return {'repository_full_name':data.get('full_name'),'visibility':data.get('visibility'),
                'permissions':data.get('permissions'),'repository_id':data.get('id')}

    def resolve_commit(self,name,sha):
        if not isinstance(sha,str) or not SHA.fullmatch(sha): raise ValueError('invalid commit')
        return self._request(name,'/git/commits/'+sha).get('sha')

    def create_branch(self,name,branch,sha):
        if not isinstance(branch,str) or not BRANCH.fullmatch(branch) or not isinstance(sha,str) or not SHA.fullmatch(sha):
            raise ValueError('invalid branch or commit')
        _private_info(self.repository(name),name,'push')
        return self._request(name,'/git/refs',body={'ref':'refs/heads/'+branch,'sha':sha})

    def branch_head(self,name,branch):
        if not isinstance(branch,str) or not BRANCH.fullmatch(branch): raise ValueError('invalid branch')
        ref=self._request(name,'/git/ref/heads/'+branch)
        if ref.get('ref')!='refs/heads/'+branch or ref.get('object',{}).get('type')!='commit':
            raise ValueError('unexpected GitHub ref')
        return ref['object'].get('sha')



def create_handover(adapter, repository, commit, *, license_path=None, confirm=None):
    """Branch an existing remote commit; never upload workspace data or merge.

    Adapter methods: repository(name), resolve_commit(name, sha),
    create_branch(name, branch, sha), branch_head(name, branch).
    The host must supply these through authorized GitHub tools.
    """
    licensing.require('handover', license_path)
    _repository_name(repository)
    if not isinstance(commit, str) or not SHA.fullmatch(commit):
        raise ValueError('full commit SHA required')
    info=_private_info(adapter.repository(repository),repository,'push')
    if adapter.resolve_commit(repository, commit) != commit:
        raise ValueError('commit not verified')
    branch = 'srf-handover/' + uuid.uuid4().hex
    proposal = {'repository': repository, 'commit': commit, 'branch': branch}
    if not callable(confirm) or confirm(dict(proposal)) is not True:
        raise PermissionError('explicit confirmation required')
    licensing.require('handover',license_path)
    # Recheck destination after confirmation; never use an untrusted ref.
    current=_private_info(adapter.repository(repository),repository,'push')
    if info.get('repository_id')!=current.get('repository_id') or adapter.resolve_commit(repository,commit)!=commit:
        raise PermissionError('repository or commit changed')
    adapter.create_branch(repository, branch, commit)
    if adapter.branch_head(repository, branch) != commit:
        raise ValueError('branch created but head unverified; inspect before retrying')
    return {'protocol': 'SAHP-GIT/1', **proposal, 'production_authorized': False,
            'status': 'VERIFIED_BRANCH', 'url': f'https://github.com/{repository}/tree/{commit}'}


def verify_handover(adapter,descriptor,*,license_path=None):
    """Receiver rechecks private read permission and the pinned branch/commit."""
    licensing.require('handover',license_path)
    fields={'protocol','repository','commit','branch','production_authorized','status','url'}
    if not isinstance(descriptor,dict) or set(descriptor)!=fields or descriptor['protocol']!='SAHP-GIT/1' or descriptor['production_authorized'] is not False or descriptor['status']!='VERIFIED_BRANCH':
        raise ValueError('invalid handover descriptor')
    repository=_repository_name(descriptor['repository'])
    commit=descriptor['commit'];branch=descriptor['branch']
    if not isinstance(commit,str) or not SHA.fullmatch(commit) or not isinstance(branch,str) or not BRANCH.fullmatch(branch):
        raise ValueError('invalid pinned branch')
    url=f'https://github.com/{repository}/tree/{commit}'
    if descriptor['url']!=url: raise ValueError('invalid pinned URL')
    _private_info(adapter.repository(repository),repository,'pull')
    if adapter.resolve_commit(repository,commit)!=commit or adapter.branch_head(repository,branch)!=commit:
        raise ValueError('pinned branch or commit changed')
    return {'protocol':'SAHP-GIT-VERIFY/1','repository':repository,'commit':commit,'branch':branch,
            'status':'VERIFIED_REFERENCE','production_authorized':False,'files_imported':False}
