"""Structured local operation forms over the same CLI parser; no shell or remote server."""
import argparse
from .onboarding import MODULE_ROUTES

# Curated operation groups. A route does not claim domain execution is finished.
GROUPS = {
    'environment': ('config','setup','doctor','env','entitlements','adapt','host-profile','host-matrix','host-text','localized-summary','localized-guide','audit-log'),
    'sessions': ('native-turn','form-schema','form-run','module-open','module-status','module-action','module-run','batch-preview','batch-run'),
    'research': ('discover','discovery-start','commercial-report','commercial-select','library-save','library-load','library-list','research-preview','research-save','research-history','research-compare','research-portfolio','research-experiment','research-select','research-promote','economics','economics-scenarios'),
    'planning': ('create','list','status','next','progress','ledger','planning','intake','preview-change','review','approve','blueprint-preview','blueprint-apply','blueprint-amend-preview','blueprint-amend','blueprint-report','engineering-report','product-mode-preview','product-mode-apply','browser-preview','browser-import','browser-promote'),
    'development': ('start','pause','resume','revise','block','submit-review','cancel','product-preview','product-write','product-originality','artifact-preview','artifact-write','artifact-verify','artifact-zip'),
    'quality': ('validate','audit','acceptance-plan','test','test-capture-plan','rights-review','retest-plan','retest-compare','benchmark-plan','host-trial-plan','host-trial-register','host-trial-report','benchmark-report','quality-score','quality-diagnose','task-record','report'),
    'handover': ('checkpoint','checkpoints','compare','restore','handover','export','import','handover-text-preview','handover-text-import','handover-diff','handover-github','handover-github-verify'),
    'delivery': ('delivery-preview','commercial-guide','marketplace-guide','commercial-materials','listing-preview','archive-verify','github-release-plan','build','review-request','release-preview','release'),
    'maintenance': ('catalog-list','catalog-recover','catalog-export','update-preview','update-export','feedback-list','feedback-history','feedback-add','feedback-transition','repair-brief'),
}
MODULE_GROUPS = {
    'market-research':'research','opportunity':'research','competitor':'research',
    'demand-gap':'research','commercial-assessment':'research','pricing':'research',
    'quality':'quality','repair':'quality','upgrade':'development','convert':'planning',
    'package':'delivery','marketplace-research':'research','maintenance':'maintenance',
}


def _parsers():
    from .core_cli import _parser
    parser = _parser()
    return next(a.choices for a in parser._actions if isinstance(a,argparse._SubParsersAction))


def allowed_commands():
    return frozenset(_parsers()) - {'gui'}


def schema(command):
    if not isinstance(command,str) or command not in allowed_commands():
        raise ValueError('unsupported local operation')
    fields=[]
    for a in _parsers()[command]._actions:
        if isinstance(a,argparse._HelpAction): continue
        flag=a.option_strings[0] if a.option_strings else None
        multi=a.nargs in ('+','*')
        kind=('boolean' if isinstance(a,argparse._StoreTrueAction) else 'list' if multi else
              'integer' if a.type is int else 'path' if getattr(a.type,'__name__',None)=='Path' else 'text')
        fields.append({'name':a.dest,'flag':flag,'kind':kind,'required':a.required,
                       'choices':list(a.choices) if a.choices else [],
                       'default':False if kind=='boolean' else None})
    return {'protocol':'SRF-OPERATION-FORM/1','command':command,'fields':fields,
            'production_authorized':False,'release_authorized':False}


def _text(value, positional):
    if (not isinstance(value,str) or not value or len(value)>20000 or '\x00' in value
            or any(0xD800<=ord(c)<=0xDFFF for c in value) or (positional and value.startswith('-'))):
        raise ValueError('invalid form value')
    return value


def arguments(command,values):
    """Exact typed field names; no user-selected flags, global args or shell interpolation."""
    fields=schema(command)['fields']
    if not isinstance(values,dict) or set(values)-{f['name'] for f in fields}:
        raise ValueError('unknown form field')
    args=[command]
    for f in fields:
        value=values.get(f['name']); flag=f['flag'];kind=f['kind']
        if value is None or value=='':
            if f['required']:raise ValueError('required field missing')
            continue
        if kind=='boolean':
            if type(value) is not bool:raise ValueError('boolean field required')
            if value:args.append(flag)
            continue
        if kind=='integer':
            if type(value) is not int:raise ValueError('integer field required')
            items=[str(value)]
        elif kind=='list':
            if not isinstance(value,list) or not 1<=len(value)<=32:raise ValueError('invalid list field')
            items=[_text(v,True) for v in value]
        else:
            items=[_text(value,flag is None)]
        if f['choices'] and any(v not in f['choices'] for v in items):raise ValueError('invalid choice')
        args.extend([flag+'='+items[0]] if flag else items)
    return args


def module_directory():
    return [{'id':m,'group':MODULE_GROUPS[m],'operations':list(GROUPS[MODULE_GROUPS[m]]),
             'operation_status':'NOT_RUN'} for m in MODULE_ROUTES]
