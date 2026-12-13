"""Exercise the actual Community Factory with the proposed product scope.

Default preview only. Explicit scope confirmation is required for a real local
draft. CI uses an isolated test workspace, not owner approval.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from snowrealm_factory.intake_service import IntakeService
from snowrealm_factory.planning_gate import scope_digest, approve
from snowrealm_factory.production_gate import begin
from snowrealm_factory.product_artifacts import prepare_artifacts, verify_artifacts, export_draft
from p09_market_proposal import proposal
from snowrealm_factory.tasks import save, load, markdown
from snowrealm_factory import licensing

def preview(workspace):
    service=IntakeService(workspace)
    job='market-intelligence-pro'
    service.store.create(job)
    source=ROOT/'docs'
    name='P09-MARKET-INTELLIGENCE-SCOPE.md'
    scan='evidence/P09-market-intelligence-pro-scan.md'
    service.import_documents(job,source,[name,scan])
    lines=(source/name).read_text(encoding='utf-8').splitlines()
    items=[]; tasks=[]
    for index,line in enumerate(lines,1):
        if line.startswith(tuple('R%03d:'%i for i in range(1,7))):
            identifier,desc=line.split(':',1)
            items.append(dict(id=identifier,kind='requirement',text=desc.strip(),sources=[dict(source_id='D001',start_line=index,end_line=index)]))
            tasks.append(dict(id='S04-T'+identifier[1:],title=desc.strip(),acceptance='Review actual output against '+identifier,depends_on=[],status='TODO'))
    assert len(items)==6
    data=service.review(job,items,tasks,expected_revision=0)
    return {'job':job,'scope_sha256':scope_digest(data),'planning_revision':data['revision'],'checklist':service.status(job)['checklist'],'production_authorized':False,'release_authorized':False}

def generate(workspace, output, *, expected_scope, confirm):
    service=IntakeService(workspace)
    job='market-intelligence-pro'
    data=service._read(service.store.directory(job))
    if scope_digest(data)!=expected_scope:
        raise ValueError('scope digest changed')
    approve(service,job,expected_revision=data['revision'],expected_digest=expected_scope,confirm=confirm)
    begin(service,job,action='start',expected_revision=0,expected_scope=expected_scope,authorize=lambda *_:True)
    candidate=proposal()
    preview_result=prepare_artifacts(service,job,candidate,expected_scope=expected_scope,expected_revision=1)
    result=prepare_artifacts(service,job,candidate,expected_scope=expected_scope,expected_revision=1,apply=True,expected_sha256=preview_result['proposal_sha256'])
    verified=verify_artifacts(service,job,candidate['version'])
    archive=export_draft(service,job,candidate['version'],output,expected_sha256=verified['manifest_sha256'])
    directory=service.store.directory(job)
    plan=service._read(directory)
    # Export views of the authoritative planning ledger; no PASS is awarded
    # for merely generating the draft or checking its bytes.
    ledger=directory/'tasks.json'
    save(ledger,plan['tasks'])
    checklist=markdown(load(ledger))
    (directory/'TODO.md').write_text(checklist,encoding='utf-8')
    evidence={'scope_sha256':expected_scope,'version':candidate['version'],
              'manifest_sha256':verified['manifest_sha256'],
              'archive_sha256':archive['archive_sha256'],
              'tasks_sha256':hashlib.sha256(ledger.read_bytes()).hexdigest(),
              'artifact_integrity':'MATCH','behavioral_tests':'NOT_RUN',
              'release_authorized':False}
    (directory/'draft-evidence.json').write_text(json.dumps(evidence,indent=2),encoding='utf-8')
    return {'job':job,'scope_sha256':expected_scope,'artifact':result,'verification':verified,'archive':archive,'checklist':checklist,'evidence':evidence,'release_authorized':False}

def resume_preview(workspace, output):
    service=IntakeService(workspace)
    job='market-intelligence-pro'
    directory=service.store.directory(job)
    plan=service._read(directory)
    record=json.loads((directory/'draft-evidence.json').read_text(encoding='utf-8'))
    verified=verify_artifacts(service,job,record['version'])
    if (record['scope_sha256']!=scope_digest(plan) or
            record['manifest_sha256']!=verified['manifest_sha256'] or
            record['archive_sha256']!=hashlib.sha256(Path(output).read_bytes()).hexdigest() or
            record['tasks_sha256']!=hashlib.sha256((directory/'tasks.json').read_bytes()).hexdigest() or
            load(directory/'tasks.json')!=plan['tasks'] or
            (directory/'TODO.md').read_text(encoding='utf-8')!=markdown(plan['tasks'])):
        raise ValueError('draft evidence or task view changed')
    try:
        licensing.require('handover')
    except PermissionError:
        handover='BLOCKED_PAID_ENTITLEMENT'
    else:
        handover='AVAILABLE_NOT_RUN'
    return {'job':job,'scope_sha256':record['scope_sha256'],'version':record['version'],
            'integrity':'MATCH','pending_tasks':[x['id'] for x in plan['tasks'] if x['status']!='PASS'],
            'handover':handover,'production_authorized':False,'release_authorized':False}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('workspace',type=Path)
    p.add_argument('--generate',type=Path,help='external DRAFT ZIP output')
    p.add_argument('--scope',help='exact preview scope digest')
    a=p.parse_args()
    if a.generate:
        if not a.scope:p.error('explicit preview scope required')
        def confirm(digest):
            return input('Confirm development draft scope '+digest+' by typing APPROVE: ')=='APPROVE'
        result=generate(a.workspace,a.generate,expected_scope=a.scope,confirm=confirm)
    else:
        result=preview(a.workspace)
    print(json.dumps(result,ensure_ascii=False,indent=2))
