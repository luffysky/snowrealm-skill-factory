"""Compile an agent-authored proposal into a traceable, unapproved product plan."""
import json
import re
from pathlib import Path
from . import licensing
from .intake_service import digest
from .planning_gate import scope_digest
from .reference_intake import validate_review
from .tasks import validate, markdown


def read_proposal(path):
    with Path(path).open('rb') as f:
        raw = f.read(1048577)
    if len(raw) > 1048576:
        raise ValueError('proposal too large')
    def unique(pairs):
        result = {}
        for k, v in pairs:
            if k in result:
                raise ValueError('duplicate proposal key')
            result[k] = v
        return result
    try:
        return json.loads(raw.decode('utf-8'), object_pairs_hook=unique)
    except (UnicodeError, RecursionError) as exc:
        raise ValueError('invalid proposal') from exc


def text(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 4000 or '\x00' in value:
        raise ValueError('invalid proposal text')
    return value


def feature_cases(feature):
    """Approved synthetic examples; no generated claim of observed behavior."""
    rid = feature['requirement_id']
    rows = [{'id':rid,'kind':'normal','input':feature['test_input'],
             'expected_output':feature['expected_output']}]
    extra = feature.get('examples', [])
    if not isinstance(extra,list) or len(extra)>8:
        raise ValueError('invalid example count')
    seen=set()
    for case in extra:
        if not isinstance(case,dict) or set(case)-{'level'}!={'id','kind','input','expected_output'}:
            raise ValueError('invalid example fields')
        cid=case['id']
        if not isinstance(cid,str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,31}',cid) or cid in seen or case['kind'] not in ('normal','error','boundary'):
            raise ValueError('invalid or duplicate example id or kind')
        seen.add(cid)
        if 'level' in case and case['level'] not in ('unit','integration'):raise ValueError('invalid test level')
        if not isinstance(case['input'],str) or len(case['input'])>4000 or '\x00' in case['input']:raise ValueError('invalid case input')
        text(case['expected_output'])
        rows.append({**case,'id':rid+'-'+cid})
    return rows[:1]+sorted(rows[1:],key=lambda c:c['id'])


def compile_plan(intake, proposal):
    if not isinstance(proposal, dict) or set(proposal)-{'engineering'} != {'title','audience','goal','product_language','out_of_scope','items','features'}:
        raise ValueError('invalid proposal fields')
    for k in ('title','audience','goal','product_language','out_of_scope'):
        text(proposal[k])
    if not re.fullmatch(r'[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*', proposal['product_language']):
        raise ValueError('invalid language tag')
    items = proposal['items']
    if not isinstance(items, list) or len(items) > 200:
        raise ValueError('review size limit')
    review = validate_review(intake, items)
    required = {r['id'] for r in items if r['kind'] == 'requirement'}
    features = proposal['features']
    if not isinstance(features, list) or not 1 <= len(features) <= 100:
        raise ValueError('invalid features')
    by = {}
    for f in features:
        if not isinstance(f, dict) or set(f)-{'examples'} != {'requirement_id','deliverable','test_input','expected_output'}:
            raise ValueError('invalid feature')
        r = f['requirement_id']
        if r not in required or r in by:
            raise ValueError('feature must map to one unique requirement')
        for k in ('deliverable','test_input','expected_output'):
            text(f[k])
        feature_cases(f)
        by[r] = f
    if set(by) != required:
        raise ValueError('requirements missing acceptance coverage')
    tasks = []
    def task(id, title, acceptance, deps=()):
        tasks.append(dict(id=id,title=title,acceptance=acceptance,depends_on=list(deps),status='TODO'))
    task('S00-T001','Confirm environment and requirements','Record verified host capabilities, user constraints and source citations.')
    task('S01-T001','Research demand and alternatives','Record dated market evidence or an explicit research blocker.',['S00-T001'])
    task('S02-T001','Review PRD and acceptance design','Resolve questions/conflicts and approve scope and feature test expectations.',['S01-T001'])
    task('S03-T001','Design Skill architecture and knowledge','Specify resources, permissions, source rights, constraints and failure behavior.',['S02-T001'])
    tests = []
    for i, r in enumerate(sorted(by),1):
        f = by[r]; build = f'S04-T{i:03}'; test = f'S05-T{i:03}'
        task(build,f'{r}: {f["deliverable"]}',f'Deliver the specified artifact for {r}; no invented execution evidence.',['S03-T001'])
        task(test,f'{r}: acceptance test',f'Input: {f["test_input"]}\nExpected: {f["expected_output"]}\nRecord actual output and versioned evidence.',[build])
        if f.get('examples'):
            tasks[-1]['acceptance'] += '\nAdditional cases: '+json.dumps(feature_cases(f)[1:],ensure_ascii=False,sort_keys=True)
        tests.append(test)
    task('S06-T001','Repair, security, rights and compatibility','Resolve failed tests, inspect dependencies and permissions, retest affected features.',tests)
    task('S07-T001','Documentation and packaging','Provide independent usage instructions, examples and verified package contents.',['S06-T001'])
    task('S08-T001','Independent acceptance and release decision','Verify evidence, compare baseline where applicable and obtain explicit human release approval.',['S07-T001'])
    task('S09-T001','Post-release maintenance','Record feedback, update history and versioned regression plan. Post-release only.',['S08-T001'])
    validate(tasks)
    review['product_blueprint'] = {k: proposal[k] for k in ('title','audience','goal','product_language','out_of_scope','features')}
    if 'engineering' in proposal:
        from .engineering import validate_contract
        validate_contract(intake,items,proposal['engineering'])
        from .product_locales import validate_localization
        validate_localization(proposal)
        review['product_blueprint']['engineering']=proposal['engineering']
    prd = '# '+proposal['title']+'\n\n'+ '\n\n'.join(f'## {k}\n{proposal[k]}' for k in ('audience','goal','product_language','out_of_scope'))
    prd += '\n\n## Reviewed source interpretations\n'+'\n'.join(
        f'- {r["id"]} ({r["kind"]}): {r["text"]}'+
        ''.join(f' [{ref["source_id"]}:{ref["start_line"]}-{ref["end_line"]}]' for ref in r.get('sources',[])) for r in items)
    prd += '\n\n## Feature acceptance\n'+'\n'.join(f'- {r}: {by[r]["deliverable"]}\n  Input: {by[r]["test_input"]}\n  Expected: {by[r]["expected_output"]}' for r in sorted(by))
    if 'engineering' in proposal:
        contract=proposal['engineering']
        prd+='\n\n## Engineering scope and positioning\n'+contract['positioning']+'\n\n'+json.dumps(contract,ensure_ascii=False,indent=2)
    return review,tasks,prd+'\n'


def prepare(service, job, proposal, *, expected_revision, apply=False, expected_sha256=None, license_path=None, amend=False):
    if apply:
        licensing.require('scaffold',license_path)
    directory = service.store.directory(job)
    with service.store.locked(directory):
        state = service.store.read(job)
        old = service._read(directory)
        if type(expected_revision) is not int or old['revision'] != expected_revision:
            raise ValueError('stale planning revision')
        if type(amend) is not bool:raise ValueError('invalid amendment option')
        if amend:
            if state['status'] not in ('QUEUED','PAUSED','BLOCKED','REVIEW'):
                raise ValueError('pause or review before amending scope')
            if 'engineering' in ((old.get('review') or {}).get('product_blueprint') or {}) and 'engineering' not in proposal:
                raise ValueError('cannot drop engineering contract during amendment')
        elif state['status'] != 'QUEUED' or old['review'] is not None or old['tasks']:
            raise ValueError('requires fresh queued intake at expected revision')
        review,tasks,prd = compile_plan(old['intake'],proposal)
        sha = digest({'previous_scope':scope_digest(old),'revision':expected_revision,'lifecycle_revision':state['revision'],'amend':amend,'proposal':proposal})
        data = {**old,'review':review,'tasks':tasks,'approval':None,'revision':expected_revision+1,'production_authorized':False}
        from .production_modes import verify_base
        verify_base(directory,data)
        new_engineering=review.get('product_blueprint',{}).get('engineering',{})
        source=directory/'source'
        if new_engineering.get('version')==2 and new_engineering['lineage']['mode'] in ('CREATE','BATCH','CONVERT') and source.is_dir() and any(source.glob('product-*')):
            raise ValueError('existing product requires upgrade or repair mode')
        old_engineering=(old.get('review') or {}).get('product_blueprint',{}).get('engineering',{})
        if old_engineering.get('version')==2 and review.get('product_blueprint',{}).get('engineering',{}).get('version')!=2:
            raise ValueError('cannot downgrade version-2 contract')
        if apply:
            if sha != expected_sha256:
                raise ValueError('proposal changed since preview')
            if amend:service._archive_plan(directory,old)
            service._save(directory,data)
        from .engineering import contract_report
        return {'engineering':contract_report(data),'approval_revoked':amend and old['approval'] is not None,'proposal_sha256':sha,'scope_sha256':scope_digest(data),'revision':data['revision'],'applied':apply,
                'prd':prd,'checklist':markdown(tasks),'tasks':tasks,'production_authorized':False}


def export_report(service, job, output, *, expected_revision, license_path=None):
    """Export derived planning views; planning.json remains authoritative."""
    licensing.require('scaffold',license_path)
    directory = service.store.directory(job)
    output = Path(output).resolve()
    if output.is_relative_to(service.store.root):
        raise ValueError('report must be outside job storage')
    with service.store.locked(directory):
        service.store.read(job)
        data = service._read(directory)
        if data['revision'] != expected_revision or not data.get('review') or 'product_blueprint' not in data['review']:
            raise ValueError('blueprint or revision unavailable')
        proposal = {**data['review']['product_blueprint'],'items':data['review']['items']}
        _,_,prd = compile_plan(data['intake'],proposal)
        tasks = validate(data['tasks'])
        from .planning_gate import scope_approved
        payload = {'schema_version':1,'job_id':job,'revision':expected_revision,
                   'scope_sha256':scope_digest(data),'scope_approved':scope_approved(data),
                   'production_authorized':False,'derived_report':True}
        files = {'PRD.md':prd,'TODO.md':markdown(tasks),
                 'tasks.json':json.dumps({'schema_version':1,'tasks':tasks},ensure_ascii=False,indent=2),
                 'report.json':json.dumps(payload,ensure_ascii=False,indent=2),
                 'examples.json':json.dumps({'status':'SYNTHETIC_EXPECTATIONS','scope_sha256':scope_digest(data),'cases':[c for f in sorted(proposal['features'],key=lambda f:f['requirement_id']) for c in feature_cases(f)]},ensure_ascii=False,indent=2)}
    if 'engineering' in proposal:
        from .engineering import contract_report
        files['engineering.json']=json.dumps({'contract':proposal['engineering'],'assessment':contract_report(data)},ensure_ascii=False,indent=2)
    output.mkdir(exist_ok=False)
    created = []
    try:
        for name, body in files.items():
            target = output/name
            with target.open('x',encoding='utf-8') as f:
                created.append(target); f.write(body)
    except BaseException:
        for target in created: target.unlink(missing_ok=True)
        output.rmdir()
        raise
    return {**payload,'files':list(files)}
