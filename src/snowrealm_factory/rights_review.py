"""Version-bound rights cross-check for extended product contracts.

This validates declarations, inventory and observed document hashes, not
copyright, actual ownership, originality or professional qualification.
"""
from .intake_service import digest
from .product_artifacts import _read_version
from .planning_gate import scope_approved,scope_digest
from .product_locales import generated_paths
from .production_modes import verify_delta


ORIGIN={'ORIGINAL':'original','AI_ASSISTED':'generated','THIRD_PARTY':'third_party','EXISTING':'user_supplied'}


def crosscheck(plan,manifest,buyer,inventory):
    c=(plan.get('review') or {}).get('product_blueprint',{}).get('engineering',{})
    if c.get('version')!=2:
        return {'status':'LEGACY_UNASSESSED','blockers':[],'independent_verification':'NOT_RUN'}
    declared=c['provenance'];generated=generated_paths(c)
    lineage=c['lineage'];baseline=set(lineage['inventory'].values())
    entries={row['path']:row for row in inventory['entries']}
    blockers=[];matches=[]
    for name in sorted(buyer):
        row=entries[name];p=declared.get(name)
        if name in generated:
            if row['origin']!='generated':blockers.append('GENERATED_ORIGIN_MISMATCH:'+name)
            continue
        if p is None:
            blockers.append('MISSING_ENGINEERING_PROVENANCE:'+name);continue
        origin=ORIGIN[p['origin']]
        if row['origin']!=origin: blockers.append('ORIGIN_MISMATCH:'+name)
        if row['source']!=p['source'] or row['license']!=p['terms']:blockers.append('SOURCE_OR_TERMS_MISMATCH:'+name)
        if p['basis'] not in ('ORIGINAL','PERMISSION_RECORDED','PUBLIC_LICENSE'):
            blockers.append('DECLARED_RIGHTS_UNRESOLVED:'+name)
        if manifest['files'][name]['sha256'] in baseline:
            matches.append(name)
            if p['origin'] in ('ORIGINAL','AI_ASSISTED'):
                blockers.append('BASELINE_MATCH_REQUIRES_EXISTING_OR_THIRD_PARTY_ORIGIN:'+name)
    return {'status':'BLOCKED' if blockers else 'DECLARATIONS_CONSISTENT',
            'blockers':sorted(blockers),'exact_baseline_matches':matches,
            'provenance_sha256':digest(declared),'independent_verification':'NOT_RUN'}


def review(service,job,version,inventory):
    """Read-only review using exactly the release rights evaluator."""
    from .release import _rights
    directory=service.store.directory(job)
    with service.store.locked(directory):
        plan=service._read(directory);manifest,payload=_read_version(directory,version)
        if not scope_approved(plan) or manifest['scope_sha256']!=scope_digest(plan):raise ValueError('current approved product required')
        verify_delta(directory,plan,version,manifest['files'])
        buyer={n:b for n,b in payload.items() if not n.startswith('tests/')}
        report={'version':version,'manifest_sha256':digest(manifest)}
        rights=_rights(directory,report,buyer,inventory)
        consistency=crosscheck(plan,manifest,buyer,inventory)
        return {'version':version,'manifest_sha256':report['manifest_sha256'],'rights':rights,
                'provenance':consistency,'blockers':sorted(rights['blockers']+consistency['blockers']),
                'rights_verification':'NOT_RUN','independent_originality':'NOT_RUN','release_authorized':False}
