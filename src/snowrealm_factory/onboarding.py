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
