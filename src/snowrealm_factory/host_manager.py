"""Installed CLI host registration: explicit consent, no host config edits."""
import hashlib
import json
import os
from pathlib import Path
import tempfile

HOSTS={'codex':'.agents','claude-code':'.claude'}
NAME='snowrealm-skill-factory'
ENTRY="""---
name: snowrealm-skill-factory
description: Research, create, test and package original Agent Skills using the installed SnowRealm Skill Factory CLI.
---
# SnowRealm Skill Factory
Use the installed srf command or its MCP tools. Ask for confirmed language and
an explicit absolute SRF_WORKSPACE before operating. Start with language-options,
doctor, entitlements and native-turn. Follow the returned interview and scope
gates; never infer approval, run imported scripts, expose secrets or claim tests
not observed. No automatic production, paid API or publication.
Use srf --help for available operations; respect license and release gates.
If CLI tools are unavailable, report NOT_RUN and use manual file/text guidance.
"""

def _digest(raw):
    return hashlib.sha256(raw).hexdigest()

def _path(host, home):
    if host not in HOSTS: raise ValueError('unsupported host')
    path=Path(home)
    if not path.is_absolute() or not path.is_dir() or path.is_symlink():
        raise ValueError('invalid home')
    for part in (HOSTS[host],'skills',NAME):
        path=path/part
        if path.is_symlink() or (path.exists() and not path.is_dir()):
            raise ValueError('unsafe host path')
    return path

def _payload():
    entry=ENTRY.encode()
    return {'SKILL.md':entry,'srf-managed.json':json.dumps(
        {'protocol':'SRF-MANAGED/1','sha256':_digest(entry)},sort_keys=True).encode()}

def _inspect(path):
    if not path.exists(): return 'ABSENT'
    items=list(path.iterdir())
    if {p.name for p in items}!={'SKILL.md','srf-managed.json'}:
        return 'CONFLICT'
    if any(p.is_symlink() or not p.is_file() or p.stat().st_size>16384 for p in items):
        return 'CONFLICT'
    try:
        marker=json.loads((path/'srf-managed.json').read_bytes())
        entry=(path/'SKILL.md').read_bytes()
        if marker!={'protocol':'SRF-MANAGED/1','sha256':_digest(entry)}:
            return 'CONFLICT'
    except (OSError,ValueError): return 'CONFLICT'
    return 'CURRENT' if entry==ENTRY.encode() else 'MANAGED_OLDER'

def manage(action,host,*,home=None,approved=False):
    home=Path.home() if home is None else Path(home)
    if action=='list':
        rows=[]
        for name in HOSTS:
            try: state=_inspect(_path(name,home))
            except ValueError: state='CONFLICT'
            rows.append({'host':name,'status':state})
        return {'hosts':rows,'host_acceptance':'NOT_RUN'}
    if action not in ('add','update','remove'): raise ValueError('unsupported action')
    path=_path(host,home)
    state=_inspect(path)
    if not approved: raise ValueError('explicit confirmation required')
    if state=='CONFLICT': raise ValueError('unmanaged or modified skill')
    if (action=='remove' and state=='ABSENT') or (action in ('add','update') and state=='CURRENT'):
        return {'host':host,'status':state,'changed':False,'host_acceptance':'NOT_RUN'}
    if action=='add' and state!='ABSENT': raise ValueError('use update')
    if action in ('update','remove') and state=='MANAGED_OLDER':
        # An old marker alone is not proof of ownership. Preserve the files.
        raise ValueError('older payload requires manual review')
    if action=='remove':
        if _inspect(_path(host,home))!='CURRENT': raise ValueError('skill changed')
        # Move into an isolated temporary directory before deleting known files.
        with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
            backup=Path(tmp)/NAME
            os.rename(path,backup)
            if _inspect(backup)!='CURRENT':
                os.rename(backup,path)
                raise ValueError('skill changed')
            for name in _payload(): (backup/name).unlink()
            backup.rmdir()
        return {'host':host,'status':'ABSENT','changed':True,'host_acceptance':'NOT_RUN'}
    path.parent.mkdir(parents=True,exist_ok=True)
    if _inspect(_path(host,home))!='ABSENT': raise ValueError('destination changed')
    path.mkdir()
    for name,raw in _payload().items():
        with (path/name).open('xb') as out: out.write(raw)
    if _inspect(path)!='CURRENT': raise ValueError('placement failed')
    return {'host':host,'status':'CURRENT','changed':True,'host_acceptance':'NOT_RUN'}
