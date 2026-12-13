"""Clean runtime install in a new environment, including both installed CLI aliases."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import venv

ROOT=Path(__file__).resolve().parents[1]

def run(args, cwd):
    try:
        return subprocess.run([str(x) for x in args],cwd=cwd,check=True,text=True,
                              stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=180)
    except subprocess.CalledProcessError as exc:
        # These are isolated synthetic QA invocations; retain failures for diagnosis.
        print(exc.stdout or '',file=sys.stderr)
        print(exc.stderr or '',file=sys.stderr)
        raise

with tempfile.TemporaryDirectory(prefix='srf-lock-qa-') as tmp:
    root=Path(tmp);env=root/'env';venv.create(env,with_pip=True)
    bin_dir=env/('Scripts' if os.name=='nt' else 'bin')
    suffix='.exe' if os.name=='nt' else ''
    p=bin_dir/('python'+suffix)
    result=run([p,'-m','pip','install','--require-hashes','--only-binary=:all:',
                '-r',ROOT/'packaging/requirements-runtime.lock',
                '-r',ROOT/'packaging/requirements-build-backend.lock'],root)
    print(result.stdout)
    wheel_dir=root/'wheels';wheel_dir.mkdir()
    result=run([p,'-m','pip','wheel','--no-deps','--no-build-isolation',
                '--wheel-dir',wheel_dir,ROOT],root)
    print(result.stdout)
    wheels=list(wheel_dir.glob('*.whl'))
    assert len(wheels)==1, 'expected exactly one Factory wheel'
    result=run([p,'-m','pip','install','--no-index','--no-deps',wheels[0]],root)
    print(result.stdout)
    print(run([p,'-m','pip','check'],root).stdout.strip())
    def cli(name,*args):
        return json.loads(run([bin_dir/(name+suffix),'--workspace',root/'workspace',*args],root).stdout)
    assert cli('srf','entitlements')['edition']=='community'
    assert cli('snowrealm-skill-fac','init','lock-smoke')['status']=='QUEUED'
    assert cli('srf','status','lock-smoke')['result']['status']=='QUEUED'
    handover=run([p,'-m','unittest','discover','-s',ROOT/'tests','-p','test_p02_transfer_acceptance.py','-v'],root)
    print(handover.stderr)
    interface=run([p,'-m','unittest','discover','-s',ROOT/'tests','-p','test_interface_acceptance.py','-v'],root)
    print(interface.stderr)
    discovery=run([p,'-m','unittest','discover','-s',ROOT/'tests','-p','test_discovery*.py','-v'],root)
    print(discovery.stderr)
    presentation=run([p,'-m','unittest','discover','-s',ROOT/'tests','-p','test_presentation.py','-v'],root)
    print(presentation.stderr)
    engineering=run([p,'-m','unittest','discover','-s',ROOT/'tests','-p','test_engineering.py','-v'],root)
    print(engineering.stderr)
    modes=run([p,'-m','unittest','discover','-s',ROOT/'tests','-p','test_production_modes.py','-v'],root)
    print(modes.stderr)
    static_check=run([p,'-m','unittest','discover','-s',ROOT/'tests','-p','test_static_contract.py','-v'],root)
    print(static_check.stderr)
    quality=run([p,'-m','unittest','discover','-s',ROOT/'tests','-p','test_quality_capture.py','-v'],root)
    print(quality.stderr)
    catalog=run([p,'-m','unittest','discover','-s',ROOT/'tests','-p','test_catalog.py','-v'],root)
    print(catalog.stderr)
    workflow=run([p,'-m','unittest','discover','-s',ROOT/'tests','-p','test_quality_workflow.py','-v'],root)
    print(workflow.stderr)
    diagnostic=cli('srf','doctor')['runtime']['python_diagnostic']
    assert diagnostic['status'] in ('PYTHON_READY','PYTHON_PATH_MISSING'),diagnostic
    assert diagnostic['search_complete'] is False
    runtime=run([p,'-m','unittest','discover','-s',ROOT/'tests','-p','test_python_runtime.py','-v'],root)
    print(runtime.stderr)
    delivery=run([p,ROOT/'tests/p09_delivered_install_smoke.py'],root)
    print(delivery.stdout)
    assert 'DELIVERED_OFFLINE_WHEEL_RECOVERY_PASS' in delivery.stdout
    print('LOCKED_INSTALL_PASS '+sys.platform+' '+sys.version.split()[0])
