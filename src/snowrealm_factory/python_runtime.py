"""Read-only Python runtime diagnosis; no downloads or PATH changes."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

PROBE = "import sys,json,importlib.util; print(json.dumps({'version':list(sys.version_info[:3]),'executable':sys.executable,'missing':[n for n in ('cryptography','jsonschema') if importlib.util.find_spec(n) is None]}))"

def candidates():
    seen=set()
    def add(path,source,args=()):
        if not path: return
        p=Path(path)
        if not p.is_absolute() or not p.is_file(): return
        # Windows Store aliases can open an installer rather than Python.
        if 'windowsapps' in str(p).lower(): return
        key=(os.path.normcase(str(p.resolve())),args)
        if key not in seen:
            seen.add(key)
            yield (str(p),source,args)
    for name in ('python3','python','py'):
        if name=='py' and os.name!='nt': continue
        yield from add(shutil.which(name),'PATH',('-3',) if name=='py' else ())
    if not getattr(sys,'frozen',False):
        yield from add(sys.executable,'CURRENT')
    roots=[]
    if os.name=='nt':
        # Standard per-user and system CPython installation directories only.
        for var in ('LOCALAPPDATA','ProgramFiles','ProgramFiles(x86)'):
            base=os.environ.get(var)
            if not base or not Path(base).is_absolute(): continue
            root=Path(base)
            roots.append(root/'Programs'/'Python' if var=='LOCALAPPDATA' else root)
        for root in roots:
            for path in sorted(root.glob('Python*/python.exe'))[:32]:
                yield from add(path,'STANDARD_LOCATION')
    else:
        for root in (Path('/usr/bin'),Path('/usr/local/bin'),Path('/opt/homebrew/bin')):
            for name in ('python3','python'):
                yield from add(root/name,'STANDARD_LOCATION')
            for path in sorted(root.glob('python3.*'))[:32]:
                if path.name.split('.')[-1].isdigit():
                    yield from add(path,'STANDARD_LOCATION')

def diagnose(*, entries=None, runner=subprocess.run, frozen=None):
    if frozen is None: frozen=bool(getattr(sys,'frozen',False))
    if frozen:
        return {'status':'PYTHON_NOT_REQUIRED','candidates':[],'search_complete':False}
    rows=[]
    for path,source,args in list(candidates() if entries is None else entries)[:64]:
        row={'source':source,'status':'PYTHON_EXECUTION_FAILED'}
        try:
            run=runner([path,*args,'-I','-c',PROBE],capture_output=True,text=True,timeout=5,check=False)
            if run.returncode==0:
                data=json.loads(run.stdout)
                v=data['version']
                if not isinstance(v,list) or len(v)!=3 or any(type(x) is not int for x in v):
                    raise ValueError('invalid version')
                missing=data['missing']
                if not isinstance(missing,list) or any(x not in ('cryptography','jsonschema') for x in missing):
                    raise ValueError('invalid dependencies')
                row.update(version='.'.join(map(str,v)),missing=missing)
                if v[:2]<[3,10] or v[0]!=3: row['status']='PYTHON_VERSION_UNSUPPORTED'
                elif missing: row['status']='PYTHON_DEPENDENCY_MISSING'
                else: row['status']='PYTHON_READY' if source=='PATH' else 'PYTHON_PATH_MISSING'
        except PermissionError: row['status']='PYTHON_PERMISSION_DENIED'
        except (OSError,subprocess.SubprocessError,ValueError,KeyError,TypeError): pass
        rows.append(row)
    priority=('PYTHON_READY','PYTHON_PATH_MISSING','PYTHON_DEPENDENCY_MISSING','PYTHON_VERSION_UNSUPPORTED','PYTHON_PERMISSION_DENIED','PYTHON_EXECUTION_FAILED')
    status=next((s for s in priority if any(row['status']==s for row in rows)),'PYTHON_NOT_FOUND')
    return {'status':status,'candidates':rows,'search_complete':False,
            'note':'Bounded known-location search; not proof that Python is absent. Dependency discovery is not an import or full compatibility test.'}
