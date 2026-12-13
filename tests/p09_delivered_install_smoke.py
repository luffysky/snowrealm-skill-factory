"""Install a freshly delivered files kit, not the source checkout, with a local wheelhouse."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import venv
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'packaging'))
from build_host_kit import build

def run(args,cwd,env=None):
    result=subprocess.run([str(a) for a in args],cwd=cwd,env=env,capture_output=True,text=True,timeout=240)
    if result.returncode:
        print(result.stdout);print(result.stderr,file=sys.stderr)
        result.check_returncode()
    return result.stdout

def main():
    with tempfile.TemporaryDirectory(prefix='srf-delivery-qa-') as tmp:
        root=Path(tmp)
        archive=root/'files-DEVELOPMENT.zip'
        build('other',archive,mode='files')
        dest=root/'delivered'
        with zipfile.ZipFile(archive) as z:
            manifest=json.loads(z.read('manifest.json'))
            assert manifest['release_authorized'] is False
            assert len(z.namelist())==len(set(z.namelist()))
            assert set(z.namelist())==set(manifest['files'])|{'manifest.json'}
            for name,meta in manifest['files'].items():
                assert not name.startswith('/') and '..' not in Path(name).parts
                raw=z.read(name)
                assert meta=={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
            z.extractall(dest)
        assert (dest/'README.md').is_file()
        assert (dest/'docs/USER-GUIDE.md').is_file()
        assert (dest/'docs/TROUBLESHOOTING.md').is_file()
        wheelhouse=root/'wheelhouse';wheelhouse.mkdir()
        locks=[dest/'packaging/requirements-runtime.lock',dest/'packaging/requirements-build-backend.lock']
        lock_args=[str(y) for x in locks for y in ('-r',x)]
        # Network permitted only during dependency acquisition. All install
        # and build commands below use the local wheelhouse, never the index.
        run([sys.executable,'-m','pip','download','--require-hashes','--only-binary=:all:','--dest',wheelhouse,*lock_args],root)
        env=dict(os.environ,PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1')
        env.pop('PYTHONPATH',None);env.pop('PYTHONHOME',None)
        runtime=root/'venv';venv.create(runtime,with_pip=True)
        bins=runtime/('Scripts' if os.name=='nt' else 'bin')
        ext='.exe' if os.name=='nt' else ''
        python=bins/('python'+ext)
        run([python,'-m','pip','install','--no-index','--find-links',wheelhouse,'--require-hashes','--only-binary=:all:',*lock_args],root,env)
        run([python,'-m','pip','wheel','--no-index','--no-deps','--no-build-isolation','--wheel-dir',wheelhouse,dest],root,env)
        wheels=list(wheelhouse.glob('snowrealm_skill_fac_cli-*.whl'))
        assert len(wheels)==1
        workspace=root/'workspace'
        def install():
            run([python,'-m','pip','install','--no-index','--no-deps',wheels[0]],root,env)
            run([python,'-m','pip','check'],root,env)
        def cli(*args):
            return json.loads(run([bins/('srf'+ext),'--workspace',workspace,*args],root,env))
        install()
        assert cli('entitlements')['edition']=='community'
        assert cli('init','delivered-recovery')['status']=='QUEUED'
        assert cli('status','delivered-recovery')['result']['status']=='QUEUED'
        run([python,'-m','pip','uninstall','-y','snowrealm-skill-fac-cli'],root,env)
        install()
        assert cli('status','delivered-recovery')['result']['status']=='QUEUED'
        print(json.dumps({'test':'DELIVERED_OFFLINE_WHEEL_RECOVERY_PASS','python':sys.version.split()[0],'platform':sys.platform,'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'network_scope':'wheel acquisition only; pip no-index for install/build'}))

if __name__=='__main__':main()
