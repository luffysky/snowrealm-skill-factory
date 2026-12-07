"""Versioned task ledger. Evidence records are not proof of independent review."""
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

ID = re.compile(r'[PS][0-9]{2}-T[0-9]{3}')
STATES = {'TODO','IN_PROGRESS','REVIEW','TESTING','BLOCKED','FAILED','PASS','N/A'}


def validate(tasks):
    if not isinstance(tasks, list):
        raise ValueError('tasks must be a list')
    ids = set()
    for t in tasks:
        if not isinstance(t, dict) or not ID.fullmatch(t.get('id','')) or t['id'] in ids:
            raise ValueError('invalid or duplicate task id')
        ids.add(t['id'])
        if not isinstance(t.get('title'),str) or not t['title'].strip() or not isinstance(t.get('acceptance'),str) or not t['acceptance'].strip():
            raise ValueError('title and acceptance required')
        if t.get('status') not in STATES or not isinstance(t.get('depends_on'),list):
            raise ValueError('invalid task status or dependencies')
        if t['status']=='N/A' and not t.get('reason','').strip():
            raise ValueError('N/A requires reason')
        if t['status']=='PASS':
            e=t.get('evidence',{})
            if not isinstance(e,dict) or not re.fullmatch('[a-f0-9]{64}',e.get('sha256','')) or not e.get('version') or not e.get('path'):
                raise ValueError('PASS requires versioned evidence')
    by={t['id']:t for t in tasks}
    seen=set(); active=set()
    def visit(k):
        if k in active: raise ValueError('dependency cycle')
        if k in seen: return
        if k not in by: raise ValueError('unknown dependency')
        active.add(k)
        for d in by[k]['depends_on']: visit(d)
        active.remove(k); seen.add(k)
    for k in by: visit(k)
    for t in tasks:
        if t['status']=='PASS' and any(by[d]['status'] not in {'PASS','N/A'} for d in t['depends_on']):
            raise ValueError('passed task has unfinished dependency')
    return tasks


def progress(tasks):
    validate(tasks)
    applicable=[t for t in tasks if t['status']!='N/A']
    return {'done':sum(t['status']=='PASS' for t in applicable),'total':len(applicable),'not_applicable':len(tasks)-len(applicable)}


def evidence(root, relative, version):
    root=Path(root).resolve(); rel=Path(relative)
    if rel.is_absolute() or '..' in rel.parts or not version: raise ValueError('invalid evidence reference')
    p=(root/rel).resolve()
    if not p.is_relative_to(root) or not p.is_file(): raise ValueError('evidence outside workspace or absent')
    return {'path':rel.as_posix(),'version':version,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}


def invalidate(tasks, root, version):
    """Return copy with stale evidence and dependent passes reopened."""
    validate(tasks); result=json.loads(json.dumps(tasks)); changed=True
    while changed:
        changed=False; by={t['id']:t for t in result}
        for t in result:
            if t['status']!='PASS': continue
            e=t['evidence']
            try: valid=e==evidence(root,e['path'],version)
            except (OSError,ValueError): valid=False
            if not valid or any(by[d]['status'] not in {'PASS','N/A'} for d in t['depends_on']):
                t['status']='REVIEW'; t.pop('evidence'); changed=True
    return validate(result)


def save(path,tasks):
    validate(tasks); path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.tasks-')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:
            json.dump({'schema_version':1,'tasks':tasks},f,ensure_ascii=False,indent=2); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)


def load(path):
    data=json.loads(Path(path).read_text(encoding='utf-8'))
    if data.get('schema_version')!=1: raise ValueError('unsupported task schema')
    return validate(data['tasks'])


def markdown(tasks):
    """Render the same ledger for humans; machine data remains authoritative."""
    validate(tasks)
    p=progress(tasks)
    lines=['# Development checklist', '', f"Progress: {p['done']}/{p['total']} (N/A: {p['not_applicable']})", '']
    for t in tasks:
        title=' '.join(t['title'].splitlines())
        mark='x' if t['status']=='PASS' else ' '
        lines.append(f"- [{mark}] {t['id']} {title} ({t['status']})")
    return '\n'.join(lines)+'\n'
