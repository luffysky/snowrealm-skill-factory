"""Real Codex local discovery, no user auth or model calls.

Run inside an isolated QA environment with an installed, reviewed Codex binary.
This exercises actual app-server skills/list, not a model turn or user account.
"""
import argparse
import asyncio
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('qa_host_kit',ROOT/'packaging/build_host_kit.py')
kit=importlib.util.module_from_spec(spec);spec.loader.exec_module(kit)


async def probe(binary,project,home,expected):
    env={'PATH':os.environ['PATH'],'HOME':str(home),'CODEX_HOME':str(home/'codex'),
         'XDG_CONFIG_HOME':str(home/'config'),'XDG_DATA_HOME':str(home/'data'),
         'LANG':'C.UTF-8','TMPDIR':str(home)}
    proc=await asyncio.create_subprocess_exec(str(binary),'app-server',cwd=project,env=env,
        stdin=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,limit=4*1024*1024)
    async def send(obj):
        proc.stdin.write((json.dumps(obj)+'\n').encode())
        await asyncio.wait_for(proc.stdin.drain(),5)
    async def recv(rid):
        for _ in range(200):
            line=await asyncio.wait_for(proc.stdout.readline(),15)
            if not line: raise RuntimeError('app-server closed')
            data=json.loads(line)
            if data.get('id')==rid:
                if 'error' in data: raise RuntimeError('app-server request failed: '+str(data['error'].get('code')))
                return data['result']
        raise RuntimeError('app-server response missing')
    try:
        await send({'id':1,'method':'initialize','params':{'clientInfo':{'name':'srf-qa','version':'1.0.0'}}})
        await recv(1)
        await send({'method':'initialized'})
        await send({'id':2,'method':'skills/list','params':{'cwds':[str(project)],'forceReload':True}})
        response=await recv(2)
        rows=response['data']
        assert len(rows)==1 and Path(rows[0]['cwd']).resolve()==project
        matches=[s for s in rows[0]['skills'] if s['name']==kit.NAME]
        if expected is None:
            assert not matches
        else:
            assert len(matches)==1
            assert Path(matches[0]['path']).resolve()==expected.resolve()
            assert matches[0].get('enabled',True) is True
        print('CODEX_DISCOVERY_'+('ABSENT_BEFORE' if expected is None else 'VERIFIED_AFTER'))
    finally:
        if proc.returncode is None:
            try: proc.terminate()
            except ProcessLookupError: pass
            try: await asyncio.wait_for(proc.wait(),5)
            except asyncio.TimeoutError:
                proc.kill();await proc.wait()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('binary',type=Path);a=p.parse_args()
    binary=a.binary.resolve()
    with tempfile.TemporaryDirectory(prefix='srf-codex-qa-') as tmp:
        folder=Path(tmp).resolve();project=folder/'project';project.mkdir()
        home=folder/'home';home.mkdir();(home/'codex').mkdir()
        subprocess.run(['git','init','-q',str(project)],check=True,timeout=10)
        (home/'codex/config.toml').write_text('[projects.'+json.dumps(str(project))+']\ntrust_level = "trusted"\n',encoding='utf-8')
        version=subprocess.run([str(binary),'--version'],check=True,capture_output=True,text=True,timeout=15).stdout.strip()
        print('CODEX_VERSION='+version)
        asyncio.run(probe(binary,project,home,None))
        result=kit.install_project('codex',project,confirm=lambda _:True)
        path=Path(result['destination'])/'SKILL.md'
        asyncio.run(probe(binary,project,home,path))
        assert path.read_bytes()==(ROOT/'SKILL.md').read_bytes()
        print('CODEX_ENTRY_SHA256='+hashlib.sha256(path.read_bytes()).hexdigest())
        print('CODEX_TRIGGER=NOT_RUN MODEL_OUTPUT=NOT_RUN OWNER_ACCOUNT=NOT_RUN')


if __name__=='__main__':main()
