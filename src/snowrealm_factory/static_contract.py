"""Static Agent Skills subset and dependency/code validation; no execution."""
import ast
import json
import re
import sys
from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError
from .portable import _strict_json
from .security_scan import scan

FIELDS={'name','description','license','compatibility','metadata','allowed-tools'}
NAME=re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')


def _scalar(value):
    value=value.strip()
    if not value or value[0] in '!&*|>{[' or '\x00' in value:raise ValueError('unsupported metadata scalar')
    if value.startswith('"'):
        parsed=json.loads(value)
        if not isinstance(parsed,str):raise ValueError('metadata string required')
        return parsed
    if value.startswith("'"):
        if not value.endswith("'") or len(value)<2:raise ValueError('invalid quoted metadata')
        inside=value[1:-1]
        if "'" in inside.replace("''",""):raise ValueError('invalid quoted metadata')
        return inside.replace("''","'")
    if ': ' in value or ' #' in value or value in ('true','false','null','~') or re.fullmatch(r'[+-]?\d+(?:\.\d+)?',value):
        raise ValueError('quote ambiguous YAML scalar')
    return value


def metadata(raw):
    """Factory subset, not a general YAML loader. Fail closed on unsupported syntax."""
    text=raw.decode('utf-8')
    lines=text.splitlines()
    if not lines or lines[0]!='---' or '---' not in lines[1:]:raise ValueError('metadata frontmatter missing')
    end=lines.index('---',1)
    if end>100 or not any(line.strip() for line in lines[end+1:]):raise ValueError('metadata limit or body missing')
    data={};nested=False
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith('#'):continue
        if line.startswith('  ') and nested:
            match=re.fullmatch(r'  ([A-Za-z0-9_.-]+): (.+)',line)
            if not match or match[1] in data['metadata']:raise ValueError('invalid nested metadata')
            data['metadata'][match[1]]=_scalar(match[2]);continue
        nested=False
        match=re.fullmatch(r'([a-z][a-z-]*):(?: (.*))?',line)
        if not match or match[1] not in FIELDS or match[1] in data:raise ValueError('unknown or duplicate frontmatter field')
        key,value=match[1],match[2] or ''
        if key=='metadata':
            if value:raise ValueError('use two-space metadata mapping')
            data[key]={};nested=True
        else:data[key]=_scalar(value)
    if not {'name','description'}<=data.keys() or not NAME.fullmatch(data['name']) or len(data['name'])>64:
        raise ValueError('invalid skill name')
    if not data['description'].strip() or len(data['description'])>1024:raise ValueError('invalid description')
    if 'compatibility' in data and not 1<=len(data['compatibility'])<=500:raise ValueError('invalid compatibility')
    if 'allowed-tools' in data:raise ValueError('preapproved tools unsupported by Factory policy')
    return data


def _local_imports(tree):
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):
            for alias in node.names:yield alias.name
        elif isinstance(node,ast.ImportFrom):
            if node.level:yield ''
            else:yield node.module or ''


def _local_schema(value):
    Draft202012Validator.check_schema(value)
    def visit(node):
        if isinstance(node,dict):
            for k,v in node.items():
                if k in ('$ref','$dynamicRef') and (not isinstance(v,str) or not v.startswith('#')):
                    raise ValueError('external schema references unsupported')
                visit(v)
        elif isinstance(node,list):
            for v in node:visit(v)
    visit(value)


def checks(plan,payload):
    """Return explicit structural checks; unsupported runtime formats are not certified."""
    result=[]
    def mark(name,ok):result.append({'check':name,'status':'PASS' if ok else 'FAIL'})
    c=(plan.get('review') or {}).get('product_blueprint',{}).get('engineering',{})
    try:
        info=metadata(payload['SKILL.md'])
        mark('skill_frontmatter',not c or info['name']==c['slug'])
    except (ValueError,KeyError,TypeError,UnicodeError):mark('skill_frontmatter',False)
    findings=scan(payload)
    mark('local_references',not any(f['code'] in ('MISSING_LOCAL_REFERENCE','UNSAFE_LOCAL_REFERENCE','UNSAFE_LINK_SCHEME','INVALID_LINK') for f in findings['findings']))
    declared={r['path']:r for r in c.get('artifacts',[])}
    deps={r['id']:r for r in c.get('dependencies',[])}
    local={n.split('/')[-1][:-3] for n in payload if n.endswith('.py')}
    for name,raw in sorted(payload.items()):
        if name.endswith('.py'):
            try:
                source=raw.decode('utf-8');tree=ast.parse(source,filename=name)
                compile(tree,name,'exec',dont_inherit=True)
                mark('python_compile:'+name,True)
                allowed={deps[x]['name'].split('.')[0] for x in declared.get(name,{}).get('dependency_ids',[]) if x in deps}
                imports=list(_local_imports(tree))
                mark('dependency_declarations:'+name,all(x and x.split('.')[0]!='snowrealm_factory' and
                    x.split('.')[0] in sys.stdlib_module_names|local|allowed for x in imports))
            except (ValueError,SyntaxError,TypeError,RecursionError,UnicodeError):
                mark('python_compile:'+name,False)
        elif name.endswith('.json'):
            try:
                value=_strict_json(raw)
                mark('strict_json:'+name,True)
            except (ValueError,TypeError,RecursionError,UnicodeError):
                mark('strict_json:'+name,False);continue
            if name.endswith('.schema.json') or declared.get(name,{}).get('role')=='schema':
                try:_local_schema(value);mark('schema:'+name,True)
                except (ValueError,TypeError,SchemaError,RecursionError):mark('schema:'+name,False)
    return result
