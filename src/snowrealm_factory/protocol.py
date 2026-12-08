"""Versioned operation envelope; lifecycle control never grants production rights."""
import json
import hashlib
import re
from datetime import datetime, timezone
from .operations import execute
from .contracts import validate_record
from .production_gate import begin
PRODUCTION = {"production.start", "production.resume", "production.revise"}

READ = {'job.status', 'planning.status', 'job.progress', 'job.ledger'}
CONTROL = {'job.pause', 'job.cancel', 'job.block', 'job.review'}
REQUEST_ID = re.compile(r'[A-Za-z0-9_-]{1,64}')


def dispatch(service, request, *, authorize=None, license_path=None):
    """Trusted host supplies authorization callback; never accept it from JSON.

    Production transitions require a signed entitlement and current scope approval. Build remains unavailable.
    Returned audit metadata contains no document contents or exception strings.
    """
    rid = None
    op = None
    try:
        if not isinstance(request, dict):
            raise ValueError('invalid request')
        if isinstance(request.get('request_id'), str) and REQUEST_ID.fullmatch(request['request_id']):
            rid = request['request_id']
        if rid is None or type(request.get('version')) is not int or request['version'] != 1:
            raise ValueError('invalid envelope')
        candidate = request.get('operation')
        if not isinstance(candidate, str) or candidate not in READ | CONTROL | PRODUCTION:
            raise PermissionError('operation unavailable')
        op = candidate
        common = {'version','request_id','operation','job_id'}
        required = common if op in READ else common | ({'expected_revision','expected_scope'} if op in PRODUCTION else {'expected_revision','reason'})
        if set(request) != required:
            raise ValueError('invalid fields')
        validate_record('request', request)
        job_id = request['job_id']
        if not callable(authorize) or authorize(op, job_id) is not True:
            raise PermissionError('authorization required')
        service.store.directory(job_id)
        if op in PRODUCTION:
            result = begin(service, job_id, action=op.split('.')[1], expected_revision=request['expected_revision'], expected_scope=request['expected_scope'], authorize=authorize, license_path=license_path)
        elif op in READ:
            result = execute(service, {k:request[k] for k in ('version','operation','job_id')})['result']
            if op == 'job.status':
                result = {k:result[k] for k in ('job_id','status','revision')}
        else:
            reason = request['reason']
            if not isinstance(reason,str) or not reason.strip() or len(reason)>1000:
                raise ValueError('invalid reason')
            state = service.store.apply(job_id, op.split('.')[1], expected_revision=request['expected_revision'], reason=reason)
            result = {k:state[k] for k in ('job_id','status','revision')}
        return _response(rid,op,result=result)
    except PermissionError:
        return _response(rid,op,error='FORBIDDEN')
    except FileNotFoundError:
        return _response(rid,op,error='NOT_FOUND')
    except (ValueError,TypeError,KeyError):
        return _response(rid,op,error='INVALID_OR_CONFLICT')
    except OSError:
        return _response(rid,op,error='IO_ERROR')
    except Exception:
        return _response(rid,op,error='INTERNAL_ERROR')


def _response(rid, op, *, result=None, error=None):
    return validate_record('response', {'version':1,'request_id':rid,'operation':op,'ok':error is None,
            'result':result,'error':{'code':error} if error else None})


def audit_line(response):
    """Allowlisted event, suitable for an interface-owned JSONL log."""
    validate_record('response', response)
    rid = response['request_id']
    return json.dumps({'timestamp':datetime.now(timezone.utc).isoformat(),
                       'request_id_sha256':hashlib.sha256(rid.encode()).hexdigest() if rid is not None else None,
                       'operation':response['operation'],
                       'ok':response['ok'],'error_code':(response['error'] or {}).get('code')},
                      ensure_ascii=False, separators=(',',':'))+'\n'
