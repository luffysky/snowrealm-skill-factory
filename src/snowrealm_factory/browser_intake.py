"""Untrusted offline planner exchange. Never imports approval or execution state."""
import json
import re
import tempfile
import unicodedata
from pathlib import Path
from .intake_service import digest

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
    p = json.loads(raw.decode('utf-8'), object_pairs_hook=unique)
    if not isinstance(p,dict) or set(p)!=FIELDS: raise ValueError('invalid fields')
    if p['protocol']!='SRF-PLANNING/1' or p['status']!='REVIEW_REQUIRED' or any(p[k] is not False for k in ('production_authorized','allow_paid_api','github_opt_in')): raise ValueError('invalid authority or preferences')
    if p['goal'] not in ('sell','personal','team') or p['language'] not in ('zh-TW','zh-CN','en'): raise ValueError('invalid preferences')
    idea=p['idea']; docs=p['documents']
    if not isinstance(idea,str) or len(idea)>20000 or '\x00' in idea or not isinstance(docs,list) or len(docs)>32: raise ValueError('invalid input')
    seen=set(); total=0
    for d in docs:
        if not isinstance(d,dict) or set(d)!={'name','content'}: raise ValueError('invalid document')
        name=d['name']; content=d['content']
        if not isinstance(name,str) or not isinstance(content,str) or not name.lower().endswith('.md') or len(name.encode())>200 or name.startswith('.') or name!=unicodedata.normalize('NFC',name) or re.search(r'[\\/:*?"<>|\x00-\x1f]',name) or name.casefold() in seen: raise ValueError('invalid filename')
        if not content.strip() or '\x00' in content: raise ValueError('invalid content')
        seen.add(name.casefold());total+=len(content.encode())
    if total>MAX: raise ValueError('document size limit')
    if p['mode']!=('REFERENCE_INTAKE' if docs else 'CREATE' if idea.strip() else 'DISCOVER'): raise ValueError('mode mismatch')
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
