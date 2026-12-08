"""Read-only opportunity portfolio, scenario comparison and validation results."""
from . import licensing
from .economics import evaluate
from .opportunity import validate, MODES
from .research_store import ResearchStore
from .intake_service import digest
import unicodedata

QUESTIONS = {
    'market': 'Which segment shows observable demand?',
    'pain': 'Which recurring problem costs time or money?',
    'competitor': 'Which free and paid alternatives leave a gap?',
    'trend': 'What changed over comparable periods?',
    'capability': 'What can the verified host and user actually deliver?',
    'asset': 'Which authorized assets can be reused?',
    'industry': 'Which industry workflow is repeated?',
    'occupation': 'Which role needs a repeated deliverable?',
    'combination': 'Which complementary capabilities solve one problem?',
    'cost': 'Which cost or time friction can be reduced?',
    'innovation': 'Which new capability solves a previously hard task?',
    'audience': 'Which specific audience is underserved?',
}


def brief(mode, market, language, *, network_verified=False):
    if mode not in MODES or type(network_verified) is not bool:
        raise ValueError('invalid research mode or capability')
    if any(not isinstance(s, str) or not s.strip() or len(s)>120 for s in (market, language)):
        raise ValueError('market and research language required')
    return {'mode':mode,'market':market,'research_language':language,'question':QUESTIONS[mode],
            'research_status':'READY_TO_RESEARCH' if network_verified else 'BLOCKED_LIVE_RESEARCH',
            'required_evidence':['dated sources','free alternatives','paid alternatives','demand gap','limitations'],
            'production_authorized':False}


def _normal(value):
    return ' '.join(unicodedata.normalize('NFKC',value).casefold().split())


def portfolio(service, *, license_path=None):
    """Group identical normalized candidate names within a market; retain all observations."""
    licensing.require('discover',license_path)
    from .navigation import inventory
    store=ResearchStore(service,license_path)
    groups={}; invalid=[]; count=0
    jobs=inventory(service)
    for row in jobs['jobs']:
        job=row['job_id']
        directory=service.store.directory(job)
        with service.store.locked(directory):
            for path in sorted(store._root(job).glob('*.json')):
                count+=1
                if count>500: raise ValueError('portfolio snapshot limit')
                try:
                    data=store._get(job,path.stem);report=validate(data)
                except (ValueError,OSError,TypeError,KeyError):
                    invalid.append({'job_id':job,'research_sha256':path.stem});continue
                for c,a in zip(data['candidates'],report['candidates'],strict=True):
                    key=(_normal(data['market']),_normal(c['name']))
                    group=groups.setdefault(key,{'market':data['market'],'name':c['name'],'observations':[]})
                    group['observations'].append({'job_id':job,'research_sha256':path.stem,'candidate_id':c['id'],
                        'mode':data['mode'],'research_language':data['research_language'],'assessment':a})
    return {'groups':[groups[k] for k in sorted(groups)],'invalid_records':invalid,
            'invalid_jobs':jobs['invalid_jobs'],'production_authorized':False,'identity_rule':'NORMALIZED_NAME_AND_MARKET_ONLY'}


def scenarios(base, volumes):
    if not isinstance(base,dict) or 'units' in base or not isinstance(volumes,list) or not 1<=len(volumes)<=20:
        raise ValueError('scenario base and volumes required')
    if any(type(n) is not int or n<0 for n in volumes) or len(set(volumes))!=len(volumes):
        raise ValueError('invalid or duplicate volumes')
    return {'scenario':'HYPOTHETICAL','assumptions':base,'results':[evaluate({**base,'units':n}) for n in sorted(volumes)],
            'production_authorized':False}


def experiment(record, candidate_id, plan, observations=None, *, license_path=None):
    """A declared demand experiment, not verified sales or authorization."""
    licensing.require('discover',license_path)
    report=validate(record)
    candidate=next((c for c in report['candidates'] if c['id']==candidate_id),None)
    if candidate is None: raise ValueError('unknown candidate')
    keys={'method','minimum_sample','minimum_positive','budget_minor','currency'}
    if not isinstance(plan,dict) or set(plan)!=keys or plan['method'] not in ('interviews','landing_page','waitlist','manual_demo'):
        raise ValueError('invalid experiment plan')
    n,k,b=plan['minimum_sample'],plan['minimum_positive'],plan['budget_minor']
    if any(type(x) is not int for x in (n,k,b)) or not 1<=k<=n<=1000000 or not 0<=b<=10**12:
        raise ValueError('invalid experiment thresholds')
    evaluate(dict(currency=plan['currency'],price_minor=0,fee_bps=0,unit_cost_minor=0,setup_cost_minor=b,fixed_cost_minor=0,units=0))
    identity=digest({'research_sha256':report['research_sha256'],'candidate_id':candidate_id,'plan':plan})
    result={'experiment_sha256':identity,'candidate_id':candidate_id,'plan':plan,'decision':'NOT_RUN',
            'evidence_status':'EXTERNAL_UNVERIFIED','production_authorized':False}
    if observations is None: return result
    if not isinstance(observations,dict) or set(observations)!={'experiment_sha256','sample','positive','spent_minor','sources'} or observations['experiment_sha256']!=identity:
        raise ValueError('experiment mismatch')
    sample,positive,spent=(observations[k] for k in ('sample','positive','spent_minor'))
    if any(type(x) is not int for x in (sample,positive,spent)) or not 0<=positive<=sample<=1000000 or not 0<=spent<=10**12:
        raise ValueError('invalid observations')
    sources=observations['sources']
    if not isinstance(sources,list) or not sources:
        raise ValueError('observation evidence required')
    # New observations are separate from the frozen research snapshot.
    validate({**record,'sources':record['sources']+sources})
    result['decision']='NO_GO_BUDGET' if spent>b else 'INCONCLUSIVE' if sample<n else 'GO_REVIEW' if positive>=k else 'NO_GO_REVIEW'
    result['observations']=observations
    return result
