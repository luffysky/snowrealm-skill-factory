"""Minimal local MCP stdio transport. No shell execution or write tools."""
import json
import sys
import os
from pathlib import Path
from .job_store import JobStore
from .interaction import native_turn
from .host_profiles import compatibility
from .locales import selector

TOOLS=[
 {'name':'language_options','description':'Select a confirmed language','inputSchema':{'type':'object','properties':{},'additionalProperties':False}},
 {'name':'host_matrix','description':'Read host compatibility; not account verification','inputSchema':{'type':'object','properties':{},'additionalProperties':False}},
 {'name':'native_turn','description':'Guided advisory workflow; no production authorization','inputSchema':{'type':'object','properties':{'language':{'type':'string'},'message':{'type':'string'}},'required':['language'],'additionalProperties':False}}
 ,{'name':'job_status','description':'Read lifecycle state from the explicitly bound local workspace','inputSchema':{'type':'object','properties':{'job':{'type':'string'}},'required':['job'],'additionalProperties':False}}
]

def dispatch(request, *, workspace=None):
    if not isinstance(request,dict) or request.get('jsonrpc')!='2.0':
        return {'jsonrpc':'2.0','id':None,'error':{'code':-32600,'message':'Invalid request'}}
    if 'id' not in request: return None
    response={'jsonrpc':'2.0','id':request['id']}
    method=request.get('method'); params=request.get('params',{})
    try:
        if not isinstance(params,dict): raise ValueError()
        if method=='initialize':
            version=params.get('protocolVersion')
            result={'protocolVersion':version if version in ('2024-11-05','2025-03-26','2025-06-18','2025-11-25') else '2025-03-26','capabilities':{'tools':{}},'serverInfo':{'name':'snowrealm-skill-factory','version':'0.2.0'}}
        elif method=='ping': result={}
        elif method=='tools/list': result={'tools':TOOLS}
        elif method=='tools/call':
            name=params.get('name'); args=params.get('arguments',{})
            if not isinstance(args,dict): raise ValueError()
            if name=='language_options' and not args: data=selector(None)
            elif name=='host_matrix' and not args: data=compatibility()
            elif name=='native_turn' and set(args)<={'language','message'} and isinstance(args.get('language'),str) and isinstance(args.get('message',''),str):
                data=native_turn(language=args['language'],message=args.get('message'))
            elif name=='job_status' and set(args)=={'job'} and isinstance(args['job'],str):
                if workspace is None: raise ValueError('workspace required')
                root=Path(workspace)
                if not root.is_absolute() or not root.is_dir() or not (root/'jobs').is_dir():
                    raise ValueError('existing absolute workspace required')
                data=JobStore(root).read(args['job'])
            else: raise ValueError()
            result={'content':[{'type':'text','text':json.dumps(data,ensure_ascii=False)}]}
        else: return {**response,'error':{'code':-32601,'message':'Method not found'}}
        return {**response,'result':result}
    except (ValueError,TypeError,KeyError,OSError):
        return {**response,'error':{'code':-32602,'message':'Invalid params'}}

def serve(workspace=None):
    workspace=workspace or os.environ.get('SRF_WORKSPACE')
    for line in sys.stdin:
        try:
            if len(line)>1048576: raise ValueError()
            result=dispatch(json.loads(line),workspace=workspace)
        except ValueError:
            result={'jsonrpc':'2.0','id':None,'error':{'code':-32700,'message':'Parse error'}}
        if result is not None:
            print(json.dumps(result,ensure_ascii=True),flush=True)
    return 0
