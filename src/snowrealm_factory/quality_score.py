"""Approved-case paired benchmark planning and fail-closed readiness scoring."""
from . import licensing
from .acceptance import plan_cases, _evaluate as functional
from .benchmark import _evaluate as paired, summary, _keys, _text
from .intake_service import digest
from .quality import _evidence


def benchmark_plan(service, job, version, config):
    _keys(config, 'profile baseline repetitions')
    _keys(config['profile'], 'model toolset settings')
    _keys(config['baseline'], 'kind name version')
    for value in config['profile'].values(): _text(value)
    for value in config['baseline'].values(): _text(value)
    if config['baseline']['kind'] not in ('no_skill','free_competitor','previous_version'):
        raise ValueError('invalid baseline kind')
    n = config['repetitions']
    if type(n) is not int or not 2 <= n <= 10: raise ValueError('require 2-10 repetitions')
    suite = plan_cases(service, job, version)
    if len(suite['cases']) > 50 or len(suite['cases'])*n > 200:
        raise ValueError('benchmark exceeds bounded trial limit')
    base = {'protocol':'SRF-BENCHMARK/1','manifest_sha256':suite['manifest_sha256'],
            'profile':config['profile'],'baseline':config['baseline'],
            'cases':[{k:c[k] for k in ('id','input','expected_output')} | {'repetitions':n} for c in suite['cases']]}
    identity = digest({'acceptance_suite_sha256':suite['suite_sha256'],'benchmark':base})
    return {'plan_sha256':identity,'acceptance_suite_sha256':suite['suite_sha256'],
            'benchmark':base,'expected_pairs':len(base['cases'])*n,'execution':'NOT_RUN',
            'release_authorized':False}


def score(service, job, version, config, observations, benchmark_observations, *, license_path=None):
    """Recompute from evidence files; never trust an imported PASS/score report."""
    licensing.require('record',license_path)
    licensing.require('benchmark',license_path)
    return _score(service, job, version, config, observations, benchmark_observations)


def _score(service, job, version, config, observations, benchmark_observations):
    plan = benchmark_plan(service, job, version, config)
    _keys(benchmark_observations, 'plan_sha256 trials')
    if benchmark_observations['plan_sha256'] != plan['plan_sha256']:
        raise ValueError('benchmark plan changed')
    before = summary(service, job, version)
    a = functional(service, job, version, observations)
    b = paired(service, job, version, {**plan['benchmark'],'trials':benchmark_observations['trials']})
    after = summary(service, job, version)
    if digest(before) != digest(after) or a['manifest_sha256'] != after['manifest_sha256'] or b['manifest_sha256'] != after['manifest_sha256']:
        raise ValueError('product or evidence changed during assessment')
    directory = service.store.directory(job)
    evidence = [r['evidence'] for r in a['results']] + [row[arm]['evidence'] for row in b['rows'] for arm in ('baseline','candidate')]
    paths = [e['path'] for e in evidence if e is not None]
    if len(set(paths)) != len(paths): raise ValueError('output evidence reused across assessments')
    with service.store.locked(directory):
        if service._read(directory)['revision'] != after['revision']:
            raise ValueError('planning revision changed during assessment')
        for e in evidence:
            if e is not None and e != _evidence(directory,e['path'],e['version']):
                raise ValueError('output changed during assessment')
    if a['suite_sha256'] != plan['acceptance_suite_sha256']:
        raise ValueError('functional suite changed')
    blockers = []
    if after['static']['static_status'] != 'PASS': blockers.append('STATIC_FAILED')
    if after['static']['security']['status'] != 'NO_MATCHES': blockers.append('SECURITY_REVIEW_REQUIRED')
    if after['stale_tasks']: blockers.append('STALE_TASK_EVIDENCE')
    if a['status'] != 'MATCH': blockers.append('FUNCTIONAL_NOT_MATCHED')
    if b['status'] != 'COMPLETE': blockers.append('PAIRED_INCOMPLETE')
    elif b['candidate_score_percent'] != 100: blockers.append('CANDIDATE_NOT_ALL_PASS')
    if any(r['baseline']['status']=='ERROR' for r in b['rows']): blockers.append('BASELINE_EXECUTION_ERROR')
    if b['delta_percentage_points'] is not None and b['delta_percentage_points'] < 0:
        blockers.append('BASELINE_REGRESSION')
    total = sum(a['counts'].values())
    complete = not a['counts']['NOT_RUN'] and b['status']=='COMPLETE'
    # Transparent equal weighting of recorded functional and paired candidate results.
    value = round((100*a['counts']['PASS']/total + b['candidate_score_percent'])/2,2) if complete and total else None
    repairs = [{'case_id':r['id'],'task_id':r['task_id'],'status':r['status'],
                'action':'Run missing case' if r['status']=='NOT_RUN' else 'Inspect failure, repair and retest a new version'}
               for r in a['results'] if r['status']!='PASS']
    repairs += [{'case_id':r['case_id'],'repetition':r['repetition'],'arm':arm,'status':r[arm]['status'],
                 'action':'Run missing arm' if r[arm]['status']=='NOT_RUN' else 'Inspect recorded candidate failure and retest'}
                for r in b['rows'] for arm in ('baseline','candidate')
                if r[arm]['status']=='NOT_RUN' or (arm=='candidate' and r[arm]['status']!='PASS')]
    return {'protocol':'SRF-QUALITY-SCORE/1','manifest_sha256':after['manifest_sha256'],
            'planning_revision':after['revision'],'plan_sha256':plan['plan_sha256'],
            'recorded_score_percent':value,'blockers':blockers,'repairs':repairs,
            'status':'BLOCKED' if blockers else 'READY_FOR_INDEPENDENT_REVIEW',
            'functional':a,'benchmark':b,'observations':'EXTERNAL_UNVERIFIED',
            'independent_review':'NOT_VERIFIED','release_authorized':False}
