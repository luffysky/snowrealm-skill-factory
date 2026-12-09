"""Standalone evidence-first commercial research. No automatic production.

Source reports are caller-supplied and unverified by this deterministic core.
The actual host researches sources; structural validation never proves truth.
"""
import copy
import json
import os
from pathlib import Path
import re
import tempfile

from . import licensing
from .interaction import optional_profile, interview_profile
from .intake_service import digest
from .job_store import JobStore
from .locales import choose
from .opportunity import validate, _text
from .research_tools import brief, experiment, scenarios

DIMENSIONS=('domain','technical','tools','user','ai','human','resources','cost','safety')
CLAIMS=('demand','pain','gap','competition','saturation','willingness','audience','existing_product','risks')
ACTIONS=('ai_research','knowledge','legal_resource','learning','implementation','testing','human_review')
LIMIT=2*1024*1024
SHA=re.compile(r'[a-f0-9]{64}')
KEY=re.compile(r'[A-Z][0-9]{3,8}')


def _fields(value,keys):
    if not isinstance(value,dict) or set(value)!=set(keys):
        raise ValueError('invalid research fields')
    return value


def _int(value,limit=10**12):
    if type(value) is not int or not 0<=value<=limit: raise ValueError('invalid nonnegative assumption')
    return value


def _refs(values,by,required=False,metrics=None):
    if not isinstance(values,list) or len(values)>200 or len(set(values))!=len(values) or any(not isinstance(v,str) or v not in by for v in values):
        raise ValueError('invalid source references')
    if required and not values: raise ValueError('source required')
    if metrics and any(by[v]['metric'] not in metrics for v in values): raise ValueError('metric does not support claim')
    return values


def constraints(value=None):
    if value is None: value={'budget_minor':None,'currency':'USD','free_ai_only':True}
    _fields(value,('budget_minor','currency','free_ai_only'))
    if value['budget_minor'] is not None: _int(value['budget_minor'])
    if not isinstance(value['currency'],str) or not re.fullmatch('[A-Z]{3}',value['currency']) or type(value['free_ai_only']) is not bool:
        raise ValueError('invalid budget or AI constraint')
    return dict(value)


def start_research(*,market='global',language='en',answers=None,limits=None,idea=None,mode='market',network_verified=False):
    """No idea, no assets, no skills is a valid starting point."""
    choose(language)
    if idea is not None:
        if not isinstance(idea,str) or len(idea)>10000:raise ValueError('invalid idea')
        idea=idea.strip() or None
    if answers is not None and not isinstance(answers,dict):raise ValueError('invalid optional answers')
    answers=dict(answers or {})
    extra={}
    for name in ('consumption','familiar_things'):
        if name in answers:
            item=answers.pop(name)
            # Reuse the same self-report validation, without adding an inferred skill.
            extra[name]=optional_profile({'interests':item})['answers']['interests']
    info=interview_profile(answers)
    info['answers'].update(extra)
    info['unanswered_fields'].extend(name for name in ('consumption','familiar_things') if name not in extra)
    info['answered_fields'].extend(name for name in ('consumption','familiar_things') if name in extra)
    plan=brief(mode,market,language,network_verified=network_verified)
    return {'protocol':'SRF-DISCOVERY/1','route':'MARKET_FIRST' if idea is None else 'IDEA_RESEARCH',
            'idea':idea,'profile':info,'constraints':constraints(limits),'brief':plan,
            'research_status':plan['research_status'],'candidate_hypotheses_only':True,
            'completion_actions':['END','SAVE','CONTINUE','CHOOSE_MODULE'],
            'production_authorized':False,'release_authorized':False,'automatic_spending':False}


def _claim(value,by,metrics=None):
    _fields(value,('status','text','source_ids'))
    if value['status'] not in ('SOURCE_REPORTED','HYPOTHESIS','UNKNOWN'):raise ValueError('invalid claim status')
    _text(value['text'])
    _refs(value['source_ids'],by,required=value['status']=='SOURCE_REPORTED',metrics=metrics if value['status']=='SOURCE_REPORTED' else None)
    if value['status']=='UNKNOWN' and value['source_ids']:raise ValueError('unknown claim cannot assert evidence')
    return value


def _competitors(candidate,details,by):
    if not isinstance(details,list) or len(details)>50:raise ValueError('competitor detail limit')
    expected={(' '.join(a['name'].casefold().split()),a['source_id']):a['pricing'] for a in candidate['alternatives']}
    if len(expected)!=len(candidate['alternatives']):raise ValueError('duplicate alternative')
    seen=set()
    for item in details:
        _fields(item,('name','source_id','pricing','features','price','limitations','difference'))
        key=(' '.join(_text(item['name']).casefold().split()),item['source_id'])
        if key in seen or expected.get(key)!=item['pricing']:raise ValueError('competitor identity mismatch')
        seen.add(key)
        _claim(item['features'],by,{'qualitative'})
        _claim(item['limitations'],by,{'qualitative'})
        _claim(item['difference'],by)
        price=item['price']
        if price is not None:
            _fields(price,('currency','minor','basis','source_id'))
            constraints({'budget_minor':price['minor'],'currency':price['currency'],'free_ai_only':False})
            _int(price['minor'])
            if price['basis'] not in ('one_time','monthly','annual','monthly_billed_annually','free','other'):
                raise ValueError('price basis required')
            _refs([price['source_id']],by,True,{'price'})
            if item['pricing']=='free' and price['minor']!=0:raise ValueError('free price conflict')
    if set(expected)!=seen:raise ValueError('detail every recorded alternative')
    return details


def _matrix(rows,by):
    if not isinstance(rows,list) or not 9<=len(rows)<=100:raise ValueError('capability matrix required')
    seen=set();kinds=set();mandatory_kinds=set();gaps=[]
    for row in rows:
        _fields(row,('id','dimension','requirement','mandatory','user_status','resolution','source_ids','plan'))
        if not isinstance(row['id'],str) or not KEY.fullmatch(row['id']) or row['id'] in seen:raise ValueError('requirement identity')
        seen.add(row['id']);kinds.add(row['dimension'])
        if row['dimension'] not in DIMENSIONS or type(row['mandatory']) is not bool:raise ValueError('invalid capability requirement')
        if row['mandatory']:mandatory_kinds.add(row['dimension'])
        _text(row['requirement'])
        if row['user_status'] not in ('UNKNOWN','NONE','SKIPPED','SELF_REPORTED','NOT_APPLICABLE'):raise ValueError('untrusted capability claim')
        if row['resolution'] not in ('PLAN','UNKNOWN','UNFILLABLE','NOT_REQUIRED'):raise ValueError('invalid capability resolution')
        _refs(row['source_ids'],by)
        if row['mandatory'] and (row['resolution']=='NOT_REQUIRED' or row['user_status']=='NOT_APPLICABLE'):
            raise ValueError('mandatory capability cannot be waived')
        if row['resolution']=='PLAN':
            p=_fields(row['plan'],('method','responsible','prerequisite','minutes','cost_minor','deliverable','acceptance','source_ids','residual_risk'))
            if p['method'] not in ACTIONS or p['responsible'] not in ('AI_ASSISTED','USER','HUMAN_EXPERT'):raise ValueError('invalid gap plan')
            if row['dimension']=='safety' and p['responsible']=='AI_ASSISTED':raise ValueError('AI cannot replace safety responsibility')
            for k in ('prerequisite','deliverable','acceptance','residual_risk'):_text(p[k])
            _int(p['minutes'],10**7)
            if p['cost_minor'] is not None:_int(p['cost_minor'])
            _refs(p['source_ids'],by)
        elif row['plan'] is not None:raise ValueError('unexpected gap plan')
        if row['mandatory'] and row['resolution'] in ('UNKNOWN','UNFILLABLE'):gaps.append(row['id'])
    if kinds!=set(DIMENSIONS):raise ValueError('all nine capability dimensions required')
    if not {'safety','human','cost'}<=mandatory_kinds:raise ValueError('human responsibility, safety and cost must be assessed')
    return gaps


def _assess(record,candidate,item,by,limits,score,license_path):
    _fields(item,('candidate_id','claims','competitors','capabilities','tools','safety','economics','experiment_plan','experiment_observations'))
    if item['candidate_id']!=candidate['id']:raise ValueError('candidate mismatch')
    claims=_fields(item['claims'],CLAIMS)
    for key,value in claims.items():_claim(value,by,{'sales','qualitative'} if key=='willingness' else None)
    _competitors(candidate,item['competitors'],by)
    gaps=_matrix(item['capabilities'],by)
    tools=item['tools']
    if not isinstance(tools,list) or len(tools)>50:raise ValueError('invalid tool constraints')
    names=set();tool_block=False;paid=False
    for tool in tools:
        _fields(tool,('name','mandatory','cost','access','source_ids','limitation'))
        name=_text(tool['name']).casefold()
        if name in names or type(tool['mandatory']) is not bool or tool['cost'] not in ('FREE','PAID','UNKNOWN') or tool['access'] not in ('REPORTED','UNKNOWN','UNAVAILABLE','NOT_REQUIRED'):raise ValueError('invalid tool')
        names.add(name);_refs(tool['source_ids'],by);_text(tool['limitation'])
        if tool['mandatory']:
            tool_block |= tool['access'] in ('UNKNOWN','UNAVAILABLE') or tool['cost']=='UNKNOWN'
            paid |= tool['cost']=='PAID'
    safety=_fields(item['safety'],('domain','qualification','review','jurisdiction','responsibility','restriction','alternative','source_ids'))
    if safety['domain'] not in ('GENERAL','MEDICAL','LEGAL','INVESTMENT','ENGINEERING_SAFETY','OTHER_HIGH_RISK','UNKNOWN') or safety['qualification'] not in ('NOT_REQUIRED','REQUIRED','UNKNOWN') or safety['review'] not in ('NOT_REQUIRED','REQUIRED','UNKNOWN','UNAVAILABLE'):
        raise ValueError('invalid safety classification')
    for k in ('jurisdiction','responsibility','restriction','alternative'):_text(safety[k])
    _refs(safety['source_ids'],by)
    # User-supplied qualification/review claims never certify a regulated use.
    high=safety['domain'] not in ('GENERAL','UNKNOWN')
    if high and safety['review']=='NOT_REQUIRED':raise ValueError('high-risk use requires human review')
    if high and safety['qualification']=='NOT_REQUIRED' and not safety['source_ids']:raise ValueError('qualification assessment needs a source')
    econ=item['economics'];financial=None;budget=None
    if econ is not None:
        _fields(econ,('base','volumes','learning_cost_minor','verification_cost_minor','maintenance_cost_minor','assumptions'))
        for k in ('learning_cost_minor','verification_cost_minor','maintenance_cost_minor'):_int(econ[k])
        _text(econ['assumptions'])
        if not isinstance(econ['base'],dict) or econ['base'].get('currency')!=limits['currency']:raise ValueError('cost currency mismatch')
        scenarios(econ['base'],econ['volumes'])
        if 0 not in econ['volumes'] or len(econ['volumes'])<2:raise ValueError('zero and alternative volume required')
        base=dict(econ['base'])
        base['setup_cost_minor']+=econ['learning_cost_minor']+econ['verification_cost_minor']
        base['fixed_cost_minor']+=econ['maintenance_cost_minor']
        financial=scenarios(base,econ['volumes'])
        costs=[r['plan']['cost_minor'] for r in item['capabilities'] if r['mandatory'] and r['plan'] is not None]
        if all(v is not None for v in costs):
            # Conservative upper bound: separate gap-plan costs, no silent netting.
            budget=base['setup_cost_minor']+base['fixed_cost_minor']+sum(costs)
    trial=experiment(record,candidate['id'],item['experiment_plan'],item['experiment_observations'],license_path=license_path)
    if item['experiment_observations'] is not None and any(s['metric'] not in ('qualitative','sales') for s in item['experiment_observations']['sources']):
        raise ValueError('experiment evidence must not use popularity or price as observed response')
    if trial['plan']['currency']!=limits['currency']:raise ValueError('experiment currency mismatch')
    blockers=[];no_go=[]
    if any(r['mandatory'] and r['resolution']=='UNFILLABLE' for r in item['capabilities']):no_go.append('UNFILLABLE_MANDATORY_CAPABILITY')
    if safety['review']=='UNAVAILABLE':no_go.append('REQUIRED_HUMAN_REVIEW_UNAVAILABLE')
    if high or safety['domain']=='UNKNOWN' or safety['qualification']!='NOT_REQUIRED' or safety['review']!='NOT_REQUIRED':blockers.append('QUALIFICATION_OR_HUMAN_SAFETY_REVIEW')
    if gaps:blockers.append('CAPABILITY_GAPS')
    if tool_block:blockers.append('TOOL_ACCESS_OR_COST_UNKNOWN')
    if limits['free_ai_only'] and paid:no_go.append('PAID_TOOL_REQUIRED')
    if limits['budget_minor'] is None or budget is None:blockers.append('BUDGET_OR_COST_UNKNOWN')
    elif budget+trial['plan']['budget_minor']>limits['budget_minor']:no_go.append('BUDGET_EXCEEDED')
    if trial['decision'] in ('NO_GO_BUDGET','NO_GO_REVIEW'):no_go.append('DEMAND_EXPERIMENT_'+trial['decision'])
    elif trial['decision']!='GO_REVIEW':blockers.append('DEMAND_EXPERIMENT_'+trial['decision'])
    if financial is None or all(r['contribution_per_unit_minor']<=0 for r in financial['results']):blockers.append('POSITIVE_MARGIN_NOT_ESTABLISHED')
    for key in ('demand','pain','gap','competition','saturation','willingness','audience'):
        if claims[key]['status']!='SOURCE_REPORTED':blockers.append('MISSING_'+key.upper())
    if not score['free_alternative_recorded'] or not score['paid_alternative_recorded']:blockers.append('FREE_PAID_COMPARISON_MISSING')
    if any(a['features']['status']!='SOURCE_REPORTED' or a['difference']['status']=='UNKNOWN' or (a['pricing'] in ('paid','mixed') and a['price'] is None) for a in item['competitors']):
        blockers.append('COMPETITOR_COMPARISON_INCOMPLETE')
    if claims['risks']['status']=='UNKNOWN':blockers.append('RISK_ASSESSMENT_MISSING')
    if score['missing']:blockers.append('INCOMPLETE_FACTORS')
    return {'candidate_id':candidate['id'],'score':score['score'],'decision':'NO_GO' if no_go else 'BLOCKED' if blockers else 'GO_REVIEW',
            'hard_blocks':no_go,'missing_evidence':blockers,'capability_gaps':gaps,'economics':financial,
            'budget_upper_bound_minor':budget,'experiment':trial,'alternative':safety['alternative'],
            'evidence_status':'EXTERNAL_UNVERIFIED','production_authorized':False}


def report(dossier,*,license_path=None):
    licensing.require('discover',license_path)
    _fields(dossier,('version','research','constraints','assessments'))
    try:
        if len(licensing.canonical(dossier))>LIMIT:raise ValueError('dossier exceeds limit')
    except RecursionError as exc:raise ValueError('invalid dossier nesting') from exc
    if type(dossier['version']) is not int or dossier['version']!=1:raise ValueError('invalid dossier version')
    record=dossier['research'];v=validate(record);limits=constraints(dossier['constraints'])
    by={s['id']:s for s in record['sources']}
    assessments=dossier['assessments']
    if not isinstance(assessments,list) or len(assessments)!=len(record['candidates']):raise ValueError('assessment per candidate required')
    results=[]
    for c,a,score in zip(record['candidates'],assessments,v['candidates']):
        results.append(_assess(record,c,a,by,limits,score,license_path))
    # Do not use a heuristic score to override a hard gate.
    order={'GO_REVIEW':0,'BLOCKED':1,'NO_GO':2}
    ranked=sorted(results,key=lambda r:(order[r['decision']], -(r['score'] if r['score'] is not None else -1),r['candidate_id']))
    return {'protocol':'SRF-COMMERCIAL-REPORT/1','dossier_sha256':digest(dossier),'research_sha256':v['research_sha256'],
            'market':record['market'],'research_language':record['research_language'],'sources':copy.deepcopy(record['sources']),
            'candidates':ranked,'constraints':limits,'research':copy.deepcopy(record),'assessments':copy.deepcopy(assessments),
            'source_verification':'EXTERNAL_UNVERIFIED','tool_verification':'NOT_RUN','professional_review':'NOT_RUN','production_authorized':False,'release_authorized':False}


def select_review(dossier,candidate_id,*,expected_sha256,confirm,license_path=None):
    result=report(dossier,license_path=license_path)
    if result['dossier_sha256']!=expected_sha256:raise ValueError('dossier changed')
    candidate=next((r for r in result['candidates'] if r['candidate_id']==candidate_id),None)
    if candidate is None:raise ValueError('unknown candidate')
    if candidate['decision']!='GO_REVIEW':raise PermissionError('candidate has unresolved commercial or safety gates')
    if not callable(confirm) or confirm(copy.deepcopy(candidate)) is not True:raise PermissionError('explicit selection required')
    licensing.require('discover',license_path)
    if report(dossier,license_path=license_path)['dossier_sha256']!=expected_sha256:raise ValueError('dossier changed during confirmation')
    return {'dossier_sha256':expected_sha256,'candidate_id':candidate_id,'decision':'GO_REVIEW','next':'REVIEW_REQUIREMENTS',
            'selection':'USER_CONFIRMED_REVIEW_ONLY','production_authorized':False,'release_authorized':False}


def read_dossier(path):
    from .portable import _strict_json
    path=Path(path)
    if path.is_symlink() or not path.is_file():raise ValueError('unsafe dossier file')
    with path.open('rb') as stream:raw=stream.read(LIMIT+1)
    if len(raw)>LIMIT:raise ValueError('dossier exceeds limit')
    try:return _strict_json(raw)
    except (RecursionError,UnicodeError) as exc:raise ValueError('invalid dossier') from exc


class ResearchLibrary:
    """Standalone content-addressed research; no product job required."""
    def __init__(self,workspace,license_path=None):
        self.workspace=Path(workspace).resolve();self.root=self.workspace/'research-library'
        self.license_path=license_path

    def _path(self,sha):
        if not isinstance(sha,str) or not SHA.fullmatch(sha):raise ValueError('invalid dossier hash')
        path=self.root/(sha+'.json')
        if self.root.is_symlink() or path.is_symlink():raise ValueError('unsafe research library')
        return path

    def load(self,sha):
        licensing.require('discover',self.license_path)
        value=read_dossier(self._path(sha))
        r=report(value,license_path=self.license_path)
        if r['dossier_sha256']!=sha:raise ValueError('research integrity mismatch')
        return r

    def save(self,dossier):
        licensing.require('discover',self.license_path)
        r=report(dossier,license_path=self.license_path);sha=r['dossier_sha256']
        path=self._path(sha)
        self.root.mkdir(parents=True,exist_ok=True)
        if len(licensing.canonical(dossier))>LIMIT:raise ValueError('dossier exceeds limit')
        # Existing shared cooperative lock, without creating a product job.
        lock=JobStore(self.workspace)._exclusive
        with lock(self.root/'.library.lock'):
            self._path(sha)
            if path.exists():return self.load(sha)
            if len(list(self.root.glob('*.json')))>=100:raise ValueError('research library limit')
            fd,name=tempfile.mkstemp(dir=self.root,prefix='.dossier-')
            try:
                with os.fdopen(fd,'wb') as stream:
                    stream.write(licensing.canonical(dossier));stream.flush();os.fsync(stream.fileno())
                os.link(name,path)
            finally:
                if os.path.exists(name):os.unlink(name)
        return r

    def list(self):
        licensing.require('discover',self.license_path)
        if self.root.is_symlink():raise ValueError('unsafe research library')
        rows=[]
        for path in sorted(self.root.glob('*.json')):
            if not SHA.fullmatch(path.stem):continue
            try:
                r=self.load(path.stem)
                rows.append({'sha256':path.stem,'market':r['market'],'research_language':r['research_language'],
                             'candidate_count':len(r['candidates']),'status':'READABLE'})
            except (ValueError,OSError,TypeError,KeyError):
                rows.append({'sha256':path.stem,'status':'INVALID'})
        return {'records':rows,'production_authorized':False}
