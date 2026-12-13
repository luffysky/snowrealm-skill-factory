"""Explicit provider CLI registration, without direct config rewriting."""
import os
import json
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
        return [binary,'mcp','list',*(['--json'] if host=='codex' else [])]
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

def _snapshot(host, result):
    """Conservative inventory parsing. Unknown provider output forbids mutation."""
    if result.returncode!=0: raise ValueError('provider inventory failed')
    raw=result.stdout
    if isinstance(raw,bytes): raw=raw.decode('utf-8',errors='strict')
    if not isinstance(raw,str) or len(raw)>262144: raise ValueError('invalid inventory')
    if host=='codex':
        rows=json.loads(raw)
        if not isinstance(rows,list) or any(not isinstance(row,dict) or not isinstance(row.get('name'),str) for row in rows):
            raise ValueError('unknown provider inventory format')
        matches=[row for row in rows if row['name']==NAME]
        if not matches: return 'ABSENT',None
        if len(matches)!=1: return 'CONFLICT',None
        transport=matches[0].get('transport')
        if not isinstance(transport,dict): return 'CONFLICT',None
        command=transport.get('command'); args=transport.get('args')
        if not isinstance(command,str) or not isinstance(args,list): return 'CONFLICT',None
        if transport.get('env') or transport.get('env_vars') or transport.get('cwd'):
            return 'CONFLICT',None
        return 'PRESENT',[command,*args]
    raise ValueError('unsupported inventory')

def _unique(pairs):
    result={}
    for key,value in pairs:
        if key in result: raise ValueError('duplicate config key')
        result[key]=value
    return result

def _claude_snapshot(home=None):
    """Read only user scope; never return credentials or rewrite provider files."""
    override=os.environ.get('CLAUDE_CONFIG_DIR')
    base=Path(home) if home is not None else Path(override) if override else Path.home()
    if not base.is_absolute() or not base.is_dir() or base.is_symlink():
        raise ValueError('unsafe Claude config directory')
    path=base/'.claude.json'
    if path.is_symlink(): raise ValueError('unsafe Claude config file')
    if not path.exists(): return 'ABSENT',None
    if not path.is_file() or path.stat().st_size>16777216:
        raise ValueError('invalid Claude config file')
    data=json.loads(path.read_text(encoding='utf-8'),object_pairs_hook=_unique)
    if not isinstance(data,dict): raise ValueError('invalid Claude config')
    servers=data.get('mcpServers',{})
    if not isinstance(servers,dict): raise ValueError('invalid Claude MCP map')
    if NAME not in servers: return 'ABSENT',None
    entry=servers[NAME]
    if not isinstance(entry,dict) or set(entry)-{'type','command','args','env'}:
        return 'CONFLICT',None
    if entry.get('type','stdio')!='stdio' or entry.get('env',{})!={}:
        return 'CONFLICT',None
    command=entry.get('command'); args=entry.get('args')
    if not isinstance(command,str) or not isinstance(args,list) or not all(isinstance(x,str) for x in args):
        return 'CONFLICT',None
    return 'PRESENT',[command,*args]

def register(host,action,workspace=None,*,approved=False,runner=subprocess.run,find=shutil.which,home=None):
    args=plan(host,action,workspace,find=find)
    if action!='list' and not approved:
        raise ValueError('explicit confirmation required')
    if os.name=='nt' and Path(args[0]).suffix.lower() in ('.cmd','.bat'):
        raise ValueError('host CLI requires a native executable; use manual registration')
    def run(command):
        return runner(command,stdin=subprocess.DEVNULL,capture_output=True,timeout=30,check=False)
    def report(status,ok=True,changed=False):
        return {'host':host,'action':action,'ok':ok,'status':status,'changed':changed,
                'host_acceptance':'NOT_RUN'}
    def snapshot():
        if host=='claude-code': return _claude_snapshot(home)
        return _snapshot(host,run(plan(host,'list',find=find)))
    state,existing=snapshot()
    if action=='list': return report(state)
    if action=='add':
        expected=args[args.index('--')+1:]
        if state=='PRESENT' and existing==expected: return report('CURRENT')
        if state!='ABSENT': return report('CONFLICT',False)
    else:
        if state=='ABSENT': return report('ABSENT')
        # Never remove a registration without a matching explicit workspace.
        if workspace is None or state!='PRESENT': return report('CONFLICT',False)
        expected_plan=plan(host,'add',workspace,find=find)
        if existing!=expected_plan[expected_plan.index('--')+1:]:
            return report('CONFLICT',False)
    result=run(args)
    if result.returncode!=0: return report('PROVIDER_EXIT_FAILED',False)
    after,observed=snapshot()
    if action=='remove':
        return report('ABSENT' if after=='ABSENT' else 'UNVERIFIED',after=='ABSENT',True)
    if after=='PRESENT' and observed==expected: return report('CURRENT',True,True)
    # No rollback by blind deletion: the provider may have changed concurrently.
    return report('UNVERIFIED',False,True)
