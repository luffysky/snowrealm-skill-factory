"""Actual Codex app-server explicit skill injection and script transport QA.

Synthetic, loopback-only Responses endpoint. No real inference, provider auth,
paid API, production job, external network, or user workspace access.
"""
import argparse
import asyncio
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('qa_kit',ROOT/'packaging/build_host_kit.py')
kit=importlib.util.module_from_spec(spec);spec.loader.exec_module(kit)
MARKER='SRF_SYNTHETIC_TRANSPORT_ONLY'


class FixtureHandler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_POST(self):
        if self.path.split('?')[0]!='/v1/responses':
            self.send_error(404);return
        length=int(self.headers.get('Content-Length','0'))
        if not 0<length<=4*1024*1024:
            self.send_error(413);return
        try:
            request=json.loads(self.rfile.read(length))
        except (ValueError,UnicodeError):
            self.send_error(400);return
        self.server.requests.append(request)
        idx=len(self.server.requests);rid=f'qa-response-{idx}'
        events=[
          {'type':'response.created','response':{'id':rid}},
          {'type':'response.output_item.done','item':{'type':'message','role':'assistant','id':f'qa-message-{idx}',
             'content':[{'type':'output_text','text':MARKER}]}},
          {'type':'response.completed','response':{'id':rid,'usage':{'input_tokens':0,'input_tokens_details':None,
             'output_tokens':0,'output_tokens_details':None,'total_tokens':0}}}]
        body=''.join('data: '+json.dumps(event)+'\n\n' for event in events).encode()
        self.send_response(200);self.send_header('Content-Type','text/event-stream')
        self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)

    def do_GET(self):
        self.send_error(404)


async def verify(binary,project,home,entry,server):
    env={'PATH':os.environ['PATH'],'HOME':str(home),'CODEX_HOME':str(home/'codex'),
         'XDG_CONFIG_HOME':str(home/'config'),'XDG_DATA_HOME':str(home/'data'),
         'LANG':'C.UTF-8','TMPDIR':str(home)}
    proc=await asyncio.create_subprocess_exec(str(binary),'app-server',cwd=project,env=env,
        stdin=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,limit=4*1024*1024)
    messages=[]
    async def send(obj):
        proc.stdin.write((json.dumps(obj)+'\n').encode());await asyncio.wait_for(proc.stdin.drain(),5)
    async def until(predicate):
        for _ in range(300):
            line=await asyncio.wait_for(proc.stdout.readline(),25)
            if not line:raise RuntimeError('app-server closed')
            event=json.loads(line);messages.append(event)
            if predicate(event):return event
        raise RuntimeError('missing app-server event')
    async def rpc(rid,method,params):
        await send({'id':rid,'method':method,'params':params})
        result=await until(lambda e:e.get('id')==rid)
        if 'error' in result:raise RuntimeError(method+' failed '+str(result['error'].get('code'))+' '+str(result['error'].get('message',''))[:500])
        return result['result']
    try:
        await rpc(1,'initialize',{'clientInfo':{'name':'srf-qa','version':'1.0.0'}})
        await send({'method':'initialized'})
        thread=(await rpc(2,'thread/start',{'cwd':str(project),'model':'mock-model',
            'approvalPolicy':'never','sandbox':'read-only'}))['thread']['id']
        prompt='$'+kit.NAME+' Compare competitors only; no development.'
        await rpc(3,'turn/start',{'threadId':thread,'input':[{'type':'text','text':prompt,'text_elements':[]},
             {'type':'skill','name':kit.NAME,'path':str(entry)}]})
        completed=await until(lambda e:e.get('method')=='turn/completed')
        assert completed['params']['turn']['status']=='completed',completed['params']['turn']['status']
        serialized=json.dumps(server.requests,ensure_ascii=False)
        # Verify full instructions reached the inference boundary, not just name.
        assert server.requests and 'Default ECO' in serialized and 'independent reviewer attestation' in serialized and 'Independent objectives' in serialized
        assert MARKER in json.dumps(messages,ensure_ascii=False)
        print('CODEX_EXPLICIT_SKILL_INJECTION=VERIFIED')
        print('CODEX_SYNTHETIC_RESPONSE_TRANSPORT=VERIFIED')
        # The client explicitly requests a read-only, fixed synthetic calculation.
        # No arbitrary model-generated shell command is executed.
        code=("import json,sys;sys.path.insert(0,"+repr(str(entry.parent/'src'))+");"
              "from snowrealm_factory.economics import evaluate;"
              "print(json.dumps(evaluate(dict(currency='USD',price_minor=100,fee_bps=1000,"
              "unit_cost_minor=10,setup_cost_minor=0,fixed_cost_minor=0,units=2))))")
        # Outer Linux namespace has no external interface; avoid nesting a
        # second network namespace while preserving the read-only filesystem.
        policy={'type':'readOnly','networkAccess':True}
        result=await rpc(4,'command/exec',{'command':[sys.executable,'-B','-c',code],
            'cwd':str(project),'timeoutMs':15000,'outputBytesCap':65536,'sandboxPolicy':policy})
        assert result['exitCode']==0,{'exitCode':result['exitCode'],'stderr':result.get('stderr','')[-1500:]}
        data=json.loads(result['stdout']);assert data['net_minor']==160 and data['production_authorized'] is False
        print('CODEX_ACTUAL_SCRIPT_EXECUTION=VERIFIED')
        print('CODEX_ACTUAL_SCRIPT_OUTPUT_NET_MINOR=160')
        negative=await rpc(5,'command/exec',{'command':[sys.executable,'-B','-c',
             "from pathlib import Path; Path('qa-forbidden-write').write_text('fixture')"],
             'cwd':str(project),'timeoutMs':15000,'outputBytesCap':65536,'sandboxPolicy':policy})
        assert negative['exitCode']!=0 and not (project/'qa-forbidden-write').exists()
        print('CODEX_READ_ONLY_WRITE_REJECTED=VERIFIED')
        assert not (project/'jobs').exists()
        print('CODEX_PRODUCT_JOB_COUNT=0')
    finally:
        if proc.returncode is None:
            try:proc.terminate()
            except ProcessLookupError:pass
            try:await asyncio.wait_for(proc.wait(),5)
            except asyncio.TimeoutError:proc.kill();await proc.wait()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('binary',type=Path);a=p.parse_args()
    binary=a.binary.resolve()
    # Fail closed when invoked outside the intended isolated namespace.
    links=json.loads(subprocess.run(['ip','-j','link'],check=True,capture_output=True,text=True,timeout=5).stdout)
    assert {row['ifname'] for row in links}=={'lo'},'external network interface present'
    print('CODEX_NETWORK_NAMESPACE_LOOPBACK_ONLY=VERIFIED')
    with tempfile.TemporaryDirectory(prefix='srf-codex-turn-') as tmp:
        folder=Path(tmp).resolve();project=folder/'project';project.mkdir()
        home=folder/'home';home.mkdir();(home/'codex').mkdir()
        subprocess.run(['git','init','-q',str(project)],check=True,timeout=10)
        result=kit.install_project('codex',project,confirm=lambda _:True)
        entry=Path(result['destination'])/'SKILL.md'
        server=ThreadingHTTPServer(('127.0.0.1',0),FixtureHandler);server.requests=[]
        th=threading.Thread(target=server.serve_forever,daemon=True);th.start()
        cfg=('model = "mock-model"\napproval_policy = "never"\nsandbox_mode = "read-only"\nmodel_provider = "mock_provider"\n'
             '[skills]\ninclude_instructions = true\n[skills.bundled]\nenabled = false\n'
             '[features]\nenable_request_compression = false\n'
             '[model_providers.mock_provider]\nname = "Local synthetic QA"\nbase_url = "http://127.0.0.1:'+str(server.server_port)+'/v1"\n'
             'wire_api = "responses"\nrequest_max_retries = 0\nstream_max_retries = 0\n'
             '[projects.'+json.dumps(str(project))+']\ntrust_level = "trusted"\n')
        (home/'codex/config.toml').write_text(cfg,encoding='utf-8')
        try:asyncio.run(verify(binary,project,home,entry,server))
        finally:server.shutdown();server.server_close();th.join(timeout=5)
        print('REAL_MODEL_INFERENCE=NOT_RUN OWNER_ACCOUNT=NOT_RUN')


if __name__=='__main__':main()
