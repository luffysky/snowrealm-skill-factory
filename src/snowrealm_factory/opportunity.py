"""Evidence-first opportunity research. No network calls or production authority."""
import json
from pathlib import Path
from datetime import date
import re
from urllib.parse import urlsplit
from .intake_service import digest
from . import licensing

MODES = frozenset('market pain competitor trend capability asset industry occupation combination cost innovation audience'.split())
METRICS = frozenset('sales rank reviews downloads users price qualitative estimate'.split())
FACTORS = ('demand', 'gap', 'feasibility', 'maintenance')
ID = re.compile(r'[A-Z][0-9]{3,8}')


def _text(value):
    if not isinstance(value, str) or not value.strip() or len(value)>10000:
        raise ValueError('nonempty bounded text required')
    return value.strip()


def validate(record):
    if not isinstance(record,dict) or set(record)!={'mode','market','research_language','sources','candidates'}:
        raise ValueError('invalid research record')
    if record['mode'] not in MODES: raise ValueError('unknown exploration mode')
    _text(record['market']); _text(record['research_language'])
    sources=record['sources']; candidates=record['candidates']
    if not isinstance(sources,list) or len(sources)>200 or not isinstance(candidates,list) or not 1<=len(candidates)<=50:
        raise ValueError('research size limit')
    by={}
    for s in sources:
        if not isinstance(s,dict) or set(s)!={'id','url','observed_on','metric','observation'}: raise ValueError('invalid source')
        if not isinstance(s['id'],str) or not ID.fullmatch(s['id']) or s['id'] in by: raise ValueError('source id')
        u=urlsplit(_text(s['url']))
        if u.scheme not in ('http','https') or not u.hostname or u.username or u.password: raise ValueError('source URL')
        if date.fromisoformat(s['observed_on'])>date.today(): raise ValueError('future observation')
        if s['metric'] not in METRICS: raise ValueError('metric type')
        _text(s['observation']); by[s['id']]=s
    ids=set(); names=set(); results=[]
    for c in candidates:
        if not isinstance(c,dict) or set(c)!={'id','name','audience','problem','alternatives','factors'}: raise ValueError('invalid candidate')
        if not isinstance(c['id'],str) or not ID.fullmatch(c['id']) or c['id'] in ids: raise ValueError('candidate id')
        name=' '.join(_text(c['name']).casefold().split())
        if name in names: raise ValueError('duplicate candidate')
        ids.add(c['id']); names.add(name); _text(c['audience']); _text(c['problem'])
        if not isinstance(c['alternatives'],list) or len(c['alternatives'])>50: raise ValueError('alternatives')
        for a in c['alternatives']:
            if not isinstance(a,dict) or set(a)!={'name','pricing','source_id'} or a['pricing'] not in ('free','paid','mixed','unknown') or a['source_id'] not in by: raise ValueError('alternative evidence')
            _text(a['name'])
        if not isinstance(c['factors'],dict) or set(c['factors'])!=set(FACTORS): raise ValueError('factors')
        scores=[]; missing=[]
        for factor in FACTORS:
            f=c['factors'][factor]
            if f is None: missing.append(factor);continue
            if not isinstance(f,dict) or set(f)!={'score','source_ids','rationale'} or type(f['score']) is not int or not 0<=f['score']<=5: raise ValueError('factor score')
            refs=f['source_ids']
            if not isinstance(refs,list) or not refs or any(r not in by for r in refs): raise ValueError('factor evidence')
            _text(f['rationale']);scores.append(f['score'])
        coverage={a['pricing'] for a in c['alternatives']}
        results.append({'id':c['id'],'score':sum(scores)*5 if not missing else None,'missing':missing,
                        'free_alternative_recorded':bool(coverage & {'free','mixed'}),'paid_alternative_recorded':bool(coverage & {'paid','mixed'}),
                        'evidence_status':'UNVERIFIED_RESEARCH_INPUT'})
    return {'research_sha256':digest(record),'candidates':results,'production_authorized':False}


def read_record(path):
    with Path(path).open('rb') as f:
        raw=f.read(2*1024*1024+1)
    if len(raw)>2*1024*1024: raise ValueError('research file too large')
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d: raise ValueError('duplicate JSON key')
            d[k]=v
        return d
    try:
        record=json.loads(raw.decode('utf-8'),object_pairs_hook=unique)
        validate(record)
    except (TypeError, RecursionError, UnicodeError) as exc:
        raise ValueError('invalid research record') from exc
    return record


def select(record, candidate_id, *, expected_sha256, confirm, license_path=None):
    licensing.require('discover',license_path)
    report=validate(record)
    if expected_sha256!=report['research_sha256']: raise ValueError('research changed')
    result=next((c for c in report['candidates'] if c['id']==candidate_id),None)
    if result is None: raise ValueError('unknown candidate')
    if not callable(confirm) or confirm({'candidate':next(c for c in record['candidates'] if c['id']==candidate_id),'assessment':result,'research_sha256':expected_sha256}) is not True: raise PermissionError('selection requires consent')
    licensing.require('discover',license_path)
    if digest(record)!=expected_sha256: raise ValueError('research changed during confirmation')
    return {'candidate_id':candidate_id,'research_sha256':expected_sha256,'next':'PRODUCT_PLANNING','commercial_decision':'UNASSESSED','production_authorized':False,'evidence_status':'UNVERIFIED_RESEARCH_INPUT'}
