"""Live P00 engineering checks using a real local MCP server and GitHub API.

QA only; no account token required for the public repository read. No tools
are invoked on the MCP server, no repository writes, and no user data.
External AI-host compatibility is NOT_RUN, not implied by this smoke.
"""
import asyncio
import json
import os
from pathlib import Path
import sys
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from snowrealm_factory.host_adapter import launch
from snowrealm_factory.host_probes import HostBindings
from snowrealm_factory.github_handover import GitHubRESTAdapter

REPOSITORY = 'luffysky/snowrealm-skill-factory'
SERVER = "from mcp.server.fastmcp import FastMCP; FastMCP('srf-probe').run(transport='stdio')"


async def exchange_mcp(request):
    # Launch only the known QA server; do not execute a job-supplied command.
    proc = await asyncio.create_subprocess_exec(sys.executable, '-c', SERVER,
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
        stderr=None, limit=65536, env={k:v for k,v in os.environ.items() if k!='SRF_QA_GITHUB_TOKEN'})
    async def send(value):
        proc.stdin.write((json.dumps(value, separators=(',', ':'))+'\n').encode())
        await asyncio.wait_for(proc.stdin.drain(), 5)
    async def receive(request_id):
        for _ in range(16):
            line = await asyncio.wait_for(proc.stdout.readline(), 5)
            if not line or len(line) > 65536:
                raise RuntimeError('MCP response missing or oversized')
            value = json.loads(line)
            if isinstance(value, dict) and value.get('id') == request_id:
                return value
        raise RuntimeError('MCP response ID not found')
    try:
        await send({'jsonrpc':'2.0','id':'initialize','method':'initialize',
                    'params':{'protocolVersion':'2024-11-05','capabilities':{},
                              'clientInfo':{'name':'srf-qa','version':'1'}}})
        initial = await receive('initialize')
        if 'error' in initial or not isinstance(initial.get('result',{}).get('protocolVersion'),str):
            raise RuntimeError('MCP initialization failed')
        await send({'jsonrpc':'2.0','method':'notifications/initialized'})
        await send(request)
        response = await receive(request['id'])
        print('mcp_wire_response_keys='+','.join(sorted(response)))
        if 'result' in response and isinstance(response['result'], dict):
            print('mcp_wire_result_keys='+','.join(sorted(response['result'])))
        return response
    finally:
        if proc.returncode is None:
            try:
                proc.terminate()
            except ProcessLookupError:
                pass
            try:
                await asyncio.wait_for(proc.wait(),5)
            except asyncio.TimeoutError:
                proc.kill()
                await proc.wait()


def read_repository(name):
    if name != REPOSITORY:
        raise ValueError('QA repository allowlist')
    headers={'Accept':'application/vnd.github+json','User-Agent':'SnowRealm-Factory-QA'}
    token=os.environ.get('SRF_QA_GITHUB_TOKEN')
    if token:
        headers['Authorization']='Bearer '+token
    req=urllib.request.Request('https://api.github.com/repos/'+REPOSITORY,headers=headers)
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):
            return None
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=10) as response:
        raw = response.read(65537)
        if response.status != 200 or len(raw) > 65536:
            raise RuntimeError('GitHub metadata read failed')
    data = json.loads(raw)
    if data.get('full_name') != name or data.get('visibility') not in ('public','private'):
        raise RuntimeError('unexpected repository metadata')
    print('github_metadata_read=VERIFIED visibility='+data['visibility'])
    return {'repository_full_name':data['full_name'],'visibility':data['visibility'],
            'permissions':data.get('permissions')}


def live_exchange(request):
    try:
        return asyncio.run(exchange_mcp(request))
    except Exception as exc:
        print('mcp_qa_error_type='+type(exc).__name__)
        raise


if __name__ == '__main__':
    bindings = HostBindings(exchange=live_exchange,
                            read_repository=read_repository,repository=REPOSITORY)
    result = launch('other',confirmed_language='en',bindings=bindings,github_opt_in=True)
    caps = result['capabilities']
    print('mcp_local_stdio='+caps['mcp'])
    print('github_public_write_policy='+caps['github_write'])
    print('external_ai_host_acceptance='+result['host_acceptance'])
    assert caps['mcp']=='VERIFIED'
    assert caps['github_write']=='UNAVAILABLE'
    assert result['host_acceptance']=='NOT_RUN'
    assert not result['production_authorized']
    token=os.environ.get('SRF_QA_GITHUB_TOKEN')
    if token:
        meta=GitHubRESTAdapter(token).repository(REPOSITORY)
        assert meta['repository_full_name']==REPOSITORY and meta['visibility']=='public'
        print('github_handover_rest_read=VERIFIED public only')
