"""Untrusted offline planner exchange. Never imports approval or execution state."""
import json
import re
import tempfile
import unicodedata
from pathlib import Path
from .intake_service import digest
from .onboarding import task_route
from .locales import LANGUAGES

MAX = 1024 * 1024
FIELDS = {'protocol','mode','idea','goal','language','allow_paid_api','github_opt_in','documents','production_authorized','status'}


def read_plan(path):
    with Path(path).open('rb') as f:
        raw = f.read(8 * MAX + 1)
    if len(raw) > 8 * MAX: raise ValueError('exchange too large')
    def unique(pairs):
        result = {}
        for k,v in pairs:
            if k in result: raise ValueError('duplicate JSON key')
            result[k] = v
        return result
    try:
        p = json.loads(raw.decode('utf-8'), object_pairs_hook=unique)
    except (UnicodeError, RecursionError) as exc:
        raise ValueError('invalid JSON encoding or nesting') from exc
    if not isinstance(p,dict) or set(p)!=FIELDS: raise ValueError('invalid fields')
    if p['protocol']!='SRF-PLANNING/1' or p['status']!='REVIEW_REQUIRED' or any(p[k] is not False for k in ('production_authorized','allow_paid_api','github_opt_in')): raise ValueError('invalid authority or preferences')
    if p['goal'] not in ('sell','personal','team') or p['language'] not in LANGUAGES: raise ValueError('invalid preferences')
    idea=p['idea']; docs=p['documents']
    if not isinstance(idea,str) or len(idea)>20000 or '\x00' in idea or any(0xD800<=ord(c)<=0xDFFF for c in idea) or not isinstance(docs,list) or len(docs)>32: raise ValueError('invalid input')
    seen=set(); total=0
    for d in docs:
        if not isinstance(d,dict) or set(d)!={'name','content'}: raise ValueError('invalid document')
        name=d['name']; content=d['content']
        if not isinstance(name,str) or not isinstance(content,str) or any(0xD800<=ord(c)<=0xDFFF for c in name+content) or not name.lower().endswith('.md') or len(name.encode())>200 or name.startswith('.') or name!=unicodedata.normalize('NFC',name) or re.search(r'[\\/:*?"<>|\x00-\x1f]',name) or name.upper().lower() in seen: raise ValueError('invalid filename')
        if not content.strip() or '\x00' in content: raise ValueError('invalid content')
        seen.add(name.upper().lower());total+=len(content.encode())
    if total>MAX: raise ValueError('document size limit')
    if p['mode']!=task_route(idea, has_references=bool(docs))['mode']: raise ValueError('mode mismatch')
    return p


def preview(path):
    p=read_plan(path)
    return {'plan':p,'sha256':digest(p),'production_authorized':False}


def import_plan(service,path,job,*,expected_sha256,confirm):
    p=read_plan(path)
    if digest(p)!=expected_sha256: raise ValueError('exchange changed since preview')
    if not callable(confirm) or confirm(expected_sha256) is not True: raise PermissionError('confirmation required')
    # New job only. Store draft separately, not as a reviewed planning record.
    directory=service.store.directory(job)
    state=service.store.create(job)
    try:
        with service.store.locked(directory):
            with (directory/'browser-draft.json').open('x',encoding='utf-8') as f: json.dump(p,f,ensure_ascii=False,indent=2)
    except BaseException:
        # Keep reserved job on failure; never remove someone else's files.
        raise
    return {**state,'mode':p['mode'],'draft_sha256':expected_sha256,'production_authorized':False}


def promote_draft(service, job, *, expected_sha256, confirm):
    """Route an imported draft; reference planning remains unreviewed."""
    import hashlib
    directory = service.store.directory(job)
    path = directory / 'browser-draft.json'
    if path.is_symlink():
        raise ValueError('unsafe draft file')
    p = read_plan(path)
    if digest(p) != expected_sha256:
        raise ValueError('draft changed since preview')
    if not callable(confirm) or confirm(expected_sha256) is not True:
        raise PermissionError('confirmation required')
    with service.store.locked(directory):
        if path.is_symlink() or digest(read_plan(path)) != expected_sha256:
            raise ValueError('draft changed since preview')
        if service.store.read(job)['status'] != 'QUEUED' or (directory / 'planning.json').exists():
            raise ValueError('requires queued job without existing planning')
        route = task_route(p['idea'], has_references=bool(p['documents']))
        if route['mode'] == 'DISCOVER':
            return {'mode':route['mode'],'next':route['next'],'production_authorized':False}
        docs = list(p['documents'])
        if p['idea'].strip():
            name = 'browser-idea.md'
            while any(d['name'].casefold() == name.casefold() for d in docs):
                name = 'draft-' + name
            docs.append({'name':name,'content':p['idea']})
        if len(docs)>32 or sum(len(d['content'].encode('utf-8')) for d in docs)>MAX:
            raise ValueError('combined idea and references exceed intake limit')
        records = [{'source_id':f'D{i:03}', 'path':d['name'],
                    'sha256':hashlib.sha256(d['content'].encode('utf-8')).hexdigest(),
                    'line_count':len(d['content'].splitlines()), 'content':d['content']}
                   for i,d in enumerate(docs,1)]
        intake = {'schema_version':1,'mode':'REFERENCE_INTAKE','documents':records,
                  'status':'REVIEW_REQUIRED','production_authorized':False}
        service._save(directory, {'schema_version':1,'revision':0,'intake':intake,
                                  'review':None,'tasks':[],'approval':None,'production_authorized':False})
        return {'mode':route['mode'],'next':route['next'],'revision':0,'documents':len(records),'production_authorized':False}
