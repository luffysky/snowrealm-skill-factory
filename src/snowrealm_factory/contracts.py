"""Versioned JSON Schema definitions for portable records; no authorization implied."""
from jsonschema import Draft202012Validator
from .locales import LANGUAGES


def obj(properties, required=None):
    return {'type':'object','properties':properties,'required':list(properties) if required is None else required,'additionalProperties':False}

TEXT={'type':'string','minLength':1,'pattern':r'\S'}
REV={'type':'integer','minimum':0}
VERSION={'type':'integer','const':1}
TASK_ID={'type':'string','pattern':r'^[PS][0-9]{2}-T[0-9]{3}$'}
JOB_ID={'type':'string','pattern':r'^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$'}
HASH={'type':'string','pattern':r'^[a-f0-9]{64}$'}
EVIDENCE=obj({'path':TEXT,'version':TEXT,'sha256':HASH})
TASK=obj({'id':TASK_ID,'title':TEXT,'acceptance':TEXT,'depends_on':{'type':'array','items':TASK_ID,'uniqueItems':True},'status':{'enum':['TODO','IN_PROGRESS','REVIEW','TESTING','BLOCKED','FAILED','PASS','N/A']},'reason':TEXT,'evidence':EVIDENCE},['id','title','acceptance','depends_on','status'])
TASK['allOf']=[{'if':{'properties':{'status':{'const':'PASS'}}},'then':{'required':['evidence']}},{'if':{'properties':{'status':{'const':'N/A'}}},'then':{'required':['reason']}}]
STATE=obj({'schema_version':VERSION,'job_id':JOB_ID,'revision':REV,'status':{'enum':['QUEUED','RUNNING','PAUSED','BLOCKED','REVIEW','CANCELLED']},'reason':{'type':['string','null']},'updated_at':TEXT},['schema_version','job_id','revision','status'])
CAPABILITY={'type':'object','propertyNames':{'enum':['host_ai','network','archive_download','mcp','github_write','native_forms','gui','cli','config','workspace_read','workspace_write','python','script_execution','shell','git']},'additionalProperties':{'enum':['VERIFIED','REPORTED','UNKNOWN','UNAVAILABLE']}}
PRODUCT=obj({'schema_version':VERSION,'slug':{'type':'string','pattern':'^[a-z0-9]+(-[a-z0-9]+)*$','maxLength':64},'title':TEXT,'goal':TEXT,'languages':{'type':'array','items':{'enum':list(LANGUAGES)},'minItems':1,'uniqueItems':True},'allow_paid_api':{'type':'boolean'}})
BASE={'version':VERSION,'request_id':{'type':'string','pattern':'^[A-Za-z0-9_-]{1,64}$'},'job_id':JOB_ID}
REQUEST={'oneOf':[obj({**BASE,'operation':{'enum':['job.status','planning.status','job.progress','job.ledger']}}),obj({**BASE,'operation':{'enum':['job.pause','job.cancel','job.block','job.review']},'expected_revision':REV,'reason':{'type':'string','minLength':1,'maxLength':1000,'pattern':r'\S'}})]}
SCHEMAS={'task':TASK,'tasks':obj({'schema_version':VERSION,'tasks':{'type':'array','items':TASK}}),'evidence':EVIDENCE,'state':STATE,'capabilities':CAPABILITY,'product':PRODUCT,'request':REQUEST}


STATUS_RESULT=obj({'job_id':JOB_ID,'revision':REV,'status':STATE['properties']['status']})
PLANNING_RESULT=obj({'revision':REV,'scope_sha256':HASH,'scope_approved':{'type':'boolean'},'production_authorized':{'const':False}})
ERROR=obj({'code':{'enum':['FORBIDDEN','NOT_FOUND','INVALID_OR_CONFLICT','IO_ERROR','INTERNAL_ERROR']}})
OPS=['job.status','planning.status','job.progress','job.ledger','job.pause','job.cancel','job.block','job.review']
RESPONSE=obj({'version':VERSION,'request_id':{'anyOf':[BASE['request_id'],{'type':'null'}]},'operation':{'enum':OPS+[None]},'ok':{'type':'boolean'},'result':{'type':['object','null']},'error':{'anyOf':[ERROR,{'type':'null'}]},'audit_warning':{'const':'AUDIT_WRITE_FAILED'}},['version','request_id','operation','ok','result','error'])
RESPONSE['allOf']=[{'if':{'properties':{'ok':{'const':True}}},'then':{'properties':{'request_id':BASE['request_id'],'operation':{'enum':OPS},'error':{'type':'null'},'result':{'type':'object'}}},'else':{'properties':{'result':{'type':'null'},'error':ERROR}}}, {'if':{'properties':{'ok':{'const':True},'operation':{'const':'planning.status'}}},'then':{'properties':{'result':PLANNING_RESULT}}}, {'if':{'properties':{'ok':{'const':True},'operation':{'enum':[x for x in OPS if x not in ('planning.status','job.progress','job.ledger')]}}},'then':{'properties':{'result':STATUS_RESULT}}}]
RESPONSE['allOf'].append({'if':{'properties':{'ok':{'const':True},'operation':{'const':'job.progress'}}},
    'then':{'properties':{'result':obj({**STATUS_RESULT['properties'],
        'planning_revision':{'anyOf':[REV,{'type':'null'}]},
        'progress':obj({'done':REV,'total':REV,'not_applicable':REV}),
        'progress_basis':{'const':'STORED_LEDGER_ONLY'},'production_authorized':{'const':False}})}}})
RESPONSE['allOf'].append({'if':{'properties':{'ok':{'const':True},'operation':{'const':'job.ledger'}}},
    'then':{'properties':{'result':obj({**STATUS_RESULT['properties'],
        'planning_revision':{'anyOf':[REV,{'type':'null'}]},
        'tasks':{'type':'array','items':TASK},'checklist':TEXT,
        'progress':obj({'done':REV,'total':REV,'not_applicable':REV}),
        'progress_basis':{'const':'STORED_LEDGER_ONLY'},
        'evidence_basis':{'const':'STORED_REFERENCES_NOT_INDEPENDENTLY_VERIFIED'},
        'production_authorized':{'const':False}})}}})
PRODUCTION_OPS=['production.start','production.resume','production.revise']
REQUEST['oneOf'].append(obj({**BASE,'operation':{'enum':PRODUCTION_OPS},'expected_revision':REV,'expected_scope':HASH}))
RESPONSE['properties']['operation']['enum'].extend(PRODUCTION_OPS)
RESPONSE['allOf'][0]['then']['properties']['operation']['enum'].extend(PRODUCTION_OPS)
RESPONSE['allOf'].append({'if':{'properties':{'ok':{'const':True},'operation':{'enum':PRODUCTION_OPS}}},'then':{'properties':{'result':obj({**STATUS_RESULT['properties'],'scope_sha256':HASH})}}})
SCHEMAS['response']=RESPONSE


def validate_record(kind, value):
    """Structural validation only. Domain checks and authorization remain separate."""
    if kind not in SCHEMAS:
        raise ValueError('unknown contract')
    if not Draft202012Validator(SCHEMAS[kind]).is_valid(value):
        raise ValueError('invalid '+kind+' record')
    return value
