"""Conservative Markdown change impact; never infer semantic equivalence."""
from difflib import SequenceMatcher
from .reference_intake import ingest
from .tasks import validate


def analyze(old, new_intake):
    before = {d['path']:d for d in old['intake']['documents']}
    after = {d['path']:d for d in new_intake['documents']}
    changed = []
    for path in sorted(before.keys() | after.keys()):
        a, b = before.get(path), after.get(path)
        if a and b and a['sha256']==b['sha256']:
            continue
        kind = 'modified' if a and b else 'removed' if a else 'added'
        x = a['content'].splitlines() if a else []
        y = b['content'].splitlines() if b else []
        # Limit quadratic work on repetitive or adversarial documents.
        if len(x)*len(y)>2_000_000:
            hunks = [{'kind':'replace','old_start':1,'old_end':len(x),'new_start':1,'new_end':len(y)}]
        else:
            hunks = [{'kind':tag,'old_start':i+1,'old_end':j,'new_start':k+1,'new_end':l}
                     for tag,i,j,k,l in SequenceMatcher(None,x,y,autojunk=True).get_opcodes() if tag!='equal']
        changed.append({'path':path,'kind':kind,'old_sha256':a['sha256'] if a else None,
                        'new_sha256':b['sha256'] if b else None,'hunks':hunks})
    changed_paths={c['path'] for c in changed}
    source_paths={d['source_id']:d['path'] for d in before.values()}
    items=(old.get('review') or {}).get('items',[])
    direct=[]
    for item in items:
        refs=item.get('sources',[])
        if changed and (not refs or any(source_paths.get(r['source_id']) in changed_paths or r['source_id'] not in source_paths for r in refs)):
            direct.append(item['id'])
    # Document-level candidates are useful, but other requirements can be affected
    # by newly introduced constraints. Never use this hint to carry a PASS forward.
    requires_review=bool(changed) or old['intake']!=new_intake
    return {'schema_version':1,'documents':changed,'candidate_requirement_ids':sorted(direct),
            'all_requirements_need_review':requires_review,
            'tasks_to_recheck':sorted(t['id'] for t in old['tasks']) if requires_review else [],
            'approval_revoked_on_apply':requires_review,'semantic_equivalence_verified':False}


def reopen(tasks):
    """Keep task identity, structure and history separately, not active PASS claims."""
    validate(tasks)
    out=[]
    for task in tasks:
        t={k:v for k,v in task.items() if k not in ('evidence','reason')}
        t['status']='TODO' if task['status']=='TODO' else 'REVIEW'
        out.append(t)
    return validate(out)
