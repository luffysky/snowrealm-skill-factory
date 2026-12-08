"""Pure capability routing; no account, network or filesystem probes here."""
STATUSES = {'VERIFIED', 'REPORTED', 'UNKNOWN', 'UNAVAILABLE'}

def route(capabilities, preference='auto', github_opt_in=False):
    if preference not in {'auto','native','gui','cli','config'}:
        raise ValueError('invalid interface preference')
    for value in capabilities.values():
        if value not in STATUSES:
            raise ValueError('invalid capability status')
    def verified(name):
        return capabilities.get(name) == 'VERIFIED'
    interfaces = ['native']
    if verified('gui'): interfaces.append('gui')
    if verified('cli'): interfaces.append('cli')
    if verified('config'): interfaces.append('config')
    interface = preference if preference in interfaces else 'native'
    if github_opt_in and verified('github_write'):
        storage = 'github'
    elif verified('workspace_write'):
        storage = 'local'
    elif verified('archive_download'):
        storage = 'archive'
    else:
        storage = 'text'
    return {'interface': interface, 'available_interfaces': interfaces,
            'storage': storage, 'github_required': False,
            'can_research_live': verified('network'),
            'can_run_scripts': verified('script_execution'),
            'can_export_files': storage != 'text',
            'preference_fallback': preference != 'auto' and interface != preference}


# The original prototype's modes, plus source-traceable reference intake.
# Routes are advisory. Domain services retain all entitlement and approval gates.
MODE_ROUTES = {
    'DISCOVER': ('OPPORTUNITY_LAB', 'docs/OPPORTUNITY-LAB.md', ()),
    'CREATE': ('REVIEW', 'docs/PRODUCT-ENGINEERING.md', ('product_brief',)),
    'REFERENCE_INTAKE': ('REVIEW', 'docs/REFERENCE-INTAKE.md', ('reference_documents',)),
    'BATCH': ('REVIEW_BATCH_JOBS', 'docs/PRODUCT-ENGINEERING.md', ('approved_jobs',)),
    'CONVERT': ('INSPECT_EXISTING_PRODUCT', 'docs/PRODUCT-ENGINEERING.md', ('existing_product', 'source_rights')),
    'UPGRADE': ('INSPECT_EXISTING_PRODUCT', 'docs/PRODUCT-ENGINEERING.md', ('existing_product', 'base_version')),
    'AUDIT': ('INSPECT_EXISTING_PRODUCT', 'docs/QUALITY-LAB.md', ('existing_product',)),
    'REPAIR': ('DIAGNOSE_FAILURE', 'docs/QUALITY-LAB.md', ('existing_product', 'failure_evidence')),
    'BENCHMARK': ('PLAN_BENCHMARK', 'docs/QUALITY-LAB.md', ('product_version', 'baseline', 'test_cases')),
    'RELEASE': ('REVIEW_RELEASE_GATES', 'docs/DELIVERY.md', ('product_version', 'release_evidence', 'owner_approval')),
    'MAINTAIN': ('REVIEW_FEEDBACK', 'docs/PRODUCT-LIFECYCLE.md', ('product_version', 'feedback')),
}


# Independent objectives are not engineering phases or new paid features.
# Explicit selection routes to the existing domain, never to automatic production.
MODULE_ROUTES = {
    'market-research': ('DISCOVER','RESEARCH_MARKET','docs/OPPORTUNITY-LAB.md',(), 'market'),
    'opportunity': ('DISCOVER','OPPORTUNITY_LAB','docs/OPPORTUNITY-LAB.md',(), None),
    'competitor': ('DISCOVER','RESEARCH_COMPETITORS','docs/OPPORTUNITY-LAB.md',(), 'competitor'),
    'demand-gap': ('DISCOVER','RESEARCH_DEMAND_GAP','docs/OPPORTUNITY-LAB.md',(), 'pain'),
    'commercial-assessment': ('DISCOVER','ASSESS_EXISTING_PRODUCT','docs/OPPORTUNITY-LAB.md',('existing_product',), None),
    'pricing': ('DISCOVER','COMPARE_ECONOMICS','docs/OPPORTUNITY-LAB.md',('cost_assumptions',), 'cost'),
    'quality': ('AUDIT','INSPECT_EXISTING_PRODUCT','docs/QUALITY-LAB.md',('existing_product',), None),
    'repair': ('REPAIR','DIAGNOSE_FAILURE','docs/QUALITY-LAB.md',('existing_product','failure_evidence'), None),
    'upgrade': ('UPGRADE','INSPECT_EXISTING_PRODUCT','docs/PRODUCT-ENGINEERING.md',('existing_product','base_version'), None),
    'convert': ('CONVERT','INSPECT_EXISTING_PRODUCT','docs/PRODUCT-ENGINEERING.md',('existing_product','source_rights'), None),
    'package': ('RELEASE','REVIEW_DRAFT_DELIVERY','docs/DELIVERY.md',('product_version',), None),
    'marketplace-research': ('DISCOVER','RESEARCH_MARKETPLACE','docs/DELIVERY.md',(), None),
    'maintenance': ('MAINTAIN','REVIEW_FEEDBACK','docs/PRODUCT-LIFECYCLE.md',('product_version',), None),
}


def task_route(idea=None, *, has_references=False, requested_mode=None, requested_module=None):
    """Resolve one explicit or inferred task mode without I/O or authority.

    Reference presence is only a hint. The importer verifies actual documents.
    Prerequisites are for later review, never evidence of authorization.
    """
    if type(has_references) is not bool:
        raise ValueError('reference presence must be boolean')
    if idea is not None and (not isinstance(idea, str) or len(idea) > 20000 or '\x00' in idea or
                             any(0xD800 <= ord(c) <= 0xDFFF for c in idea)):
        raise ValueError('invalid product brief')
    if requested_mode is not None and (not isinstance(requested_mode, str) or requested_mode not in MODE_ROUTES):
        raise ValueError('unknown task mode')
    if requested_module is not None:
        if not isinstance(requested_module,str) or requested_module not in MODULE_ROUTES:
            raise ValueError('unknown independent module')
        if requested_mode is not None:
            raise ValueError('select a mode or independent module, not both')
    idea = idea.strip() if idea else ''
    recommended = 'REFERENCE_INTAKE' if has_references else 'CREATE' if idea else 'DISCOVER'
    selected = requested_mode or recommended
    step, resource, prerequisites = MODE_ROUTES[selected]
    if selected == 'CREATE' and has_references:
        step, resource = MODE_ROUTES['REFERENCE_INTAKE'][:2]
        prerequisites += ('reference_documents',)
    module_fields={}
    if requested_module is not None:
        selected,step,resource,prerequisites,research_mode=MODULE_ROUTES[requested_module]
        module_fields={'module':requested_module,'independent':True,'research_mode':research_mode,
                       'completion_actions':['END','SAVE','CONTINUE','CHOOSE_MODULE'],
                       'auto_advance':False,'operation_status':'NOT_RUN'}
    return {'protocol':'SRF-MODE-ROUTE/1', 'mode':selected, 'recommended_mode':recommended,
            'selection':'EXPLICIT' if requested_mode is not None or requested_module is not None else 'INFERRED',
            'next':step, 'resource':resource, 'prerequisites':list(prerequisites),
            'idea':idea or None, 'references_reported':has_references, 'advisory':True,
            'production_authorized':False, 'release_authorized':False, 'write_authorized':False, **module_fields}
