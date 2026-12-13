"""Explicit provider CLI registration, without direct config rewriting."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

NAME='snowrealm-skill-factory'
HOSTS={'codex':'codex','claude-code':'claude'}

def plan(host,action,workspace=None,*,find=shutil.which):
    if host not in HOSTS or action not in ('add','remove','list'):
        raise ValueError('unsupported MCP registration operation')
    binary=find(HOSTS[host])
    if not binary: raise ValueError('host CLI not installed')
    if action=='list':
        return [binary,'mcp','list']
    if action=='remove':
        return [binary,'mcp','remove',*(['--scope','user'] if host=='claude-code' else []),NAME]
    root=Path(workspace or '')
    if not root.is_absolute() or not root.is_dir() or root.is_symlink():
        raise ValueError('existing absolute workspace required')
    # Prefer the absolute installed entry point, never a command supplied by the model.
    if getattr(sys,'frozen',False):
        server=str(Path(sys.executable).resolve())
    else:
        server=find('srf')
        if not server: raise ValueError('install srf on PATH first')
        server=str(Path(server).resolve())
    if os.name=='nt' and Path(server).suffix.lower() in ('.cmd','.bat'):
        raise ValueError('use native srf.exe or Python wheel executable on Windows')
    args=[server,'--workspace',str(root.resolve()),'mcp']
    if host=='codex':
        return [binary,'mcp','add',NAME,'--',*args]
    return [binary,'mcp','add','--scope','user',NAME,'--',*args]

def register(host,action,workspace=None,*,approved=False,runner=subprocess.run,find=shutil.which):
    args=plan(host,action,workspace,find=find)
    if action!='list' and not approved:
        raise ValueError('explicit confirmation required')
    if os.name=='nt' and Path(args[0]).suffix.lower() in ('.cmd','.bat'):
        raise ValueError('host CLI requires a native executable; use manual registration')
    # No shell, no automatic retries or replacement of existing registrations.
    # Provider owns its configuration format and conflict behavior.
    result=runner(args,stdin=subprocess.DEVNULL,capture_output=True,timeout=30,check=False)
    return {'host':host,'action':action,'ok':result.returncode==0,
            'status':'PROVIDER_EXIT_OK' if result.returncode==0 else 'PROVIDER_EXIT_FAILED',
            'exit_code':result.returncode,'host_acceptance':'NOT_RUN'}
