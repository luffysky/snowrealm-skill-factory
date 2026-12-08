"""Actual Gemini CLI skill discovery, isolated network and no account.

This proves discovery only, not an actual Gemini model turn.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('host_kit',ROOT/'packaging/build_host_kit.py')
kit=importlib.util.module_from_spec(spec);spec.loader.exec_module(kit)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('binary',type=Path);a=p.parse_args()
    binary=a.binary.absolute()
    with tempfile.TemporaryDirectory(prefix='srf-gemini-qa-') as tmp:
        folder=Path(tmp).resolve();project=folder/'project';project.mkdir()
        home=folder/'home';home.mkdir();(home/'.gemini').mkdir()
        env={'PATH':os.environ['PATH'],'HOME':str(home),'GEMINI_CLI_HOME':str(home),
             'XDG_CONFIG_HOME':str(home/'config'),'XDG_DATA_HOME':str(home/'data'),
             'LANG':'C.UTF-8','TMPDIR':str(home),'NO_COLOR':'1','CI':'true'}
        subprocess.run(['git','init','-q',str(project)],check=True,timeout=10)
        # Explicit local QA project only. Do not disable workspace trust.
        (home/'.gemini/trustedFolders.json').write_text(json.dumps({str(project):'TRUST_FOLDER'}),encoding='utf-8')
        (home/'.gemini/settings.json').write_text(json.dumps({'security':{'folderTrust':{'enabled':True}},
            'general':{'disableAutoUpdate':True},'telemetry':{'enabled':False}}),encoding='utf-8')
        def run(*args):
            r=subprocess.run([str(binary),*args],cwd=project,env=env,timeout=60,capture_output=True,text=True)
            if r.returncode:raise RuntimeError('Gemini command failed: '+r.stderr[-1000:])
            return r.stdout
        print('GEMINI_VERSION='+run('--version').strip())
        before=run('skills','list')
        assert kit.NAME not in before,before[-500:]
        print('GEMINI_DISCOVERY_ABSENT_BEFORE')
        placed=kit.install_project('gemini-cli',project,confirm=lambda _:True)
        path=Path(placed['destination'])/'SKILL.md'
        after=run('skills','list')
        assert kit.NAME in after,after[-1000:]
        assert path.read_bytes()==(ROOT/'SKILL.md').read_bytes()
        print('GEMINI_DISCOVERY_VERIFIED_AFTER')
        print('GEMINI_ENTRY_SHA256='+hashlib.sha256(path.read_bytes()).hexdigest())
        print('GEMINI_TRIGGER=NOT_RUN MODEL_OUTPUT=NOT_RUN OWNER_ACCOUNT=NOT_RUN')


if __name__=='__main__':main()
