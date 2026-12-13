"""Exercise the actual Community Factory with the proposed product scope.

Default preview only. Explicit scope confirmation is required for a real local
draft. CI uses an isolated test workspace, not owner approval.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from snowrealm_factory.intake_service import IntakeService
from snowrealm_factory.planning_gate import scope_digest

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

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('workspace',type=Path)
    a=p.parse_args()
    print(json.dumps(preview(a.workspace),ensure_ascii=False,indent=2))
