"""Versioned JSON Schema definitions for portable records; no authorization implied."""
from jsonschema import Draft202012Validator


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
PRODUCT=obj({'schema_version':VERSION,'slug':{'type':'string','pattern':'^[a-z0-9]+(-[a-z0-9]+)*$','maxLength':64},'title':TEXT,'goal':TEXT,'languages':{'type':'array','items':{'enum':['zh-TW','zh-CN','en']},'minItems':1,'uniqueItems':True},'allow_paid_api':{'type':'boolean'}})
BASE={'version':VERSION,'request_id':{'type':'string','pattern':'^[A-Za-z0-9_-]{1,64}$'},'job_id':JOB_ID}
REQUEST={'oneOf':[obj({**BASE,'operation':{'enum':['job.status','planning.status']}}),obj({**BASE,'operation':{'enum':['job.pause','job.cancel','job.block']},'expected_revision':REV,'reason':{'type':'string','minLength':1,'maxLength':1000,'pattern':r'\S'}})]}
SCHEMAS={'task':TASK,'tasks':obj({'schema_version':VERSION,'tasks':{'type':'array','items':TASK}}),'evidence':EVIDENCE,'state':STATE,'capabilities':CAPABILITY,'product':PRODUCT,'request':REQUEST}


def validate_record(kind, value):
    """Structural validation only. Domain checks and authorization remain separate."""
    if kind not in SCHEMAS:
        raise ValueError('unknown contract')
    if not Draft202012Validator(SCHEMAS[kind]).is_valid(value):
        raise ValueError('invalid '+kind+' record')
    return value
