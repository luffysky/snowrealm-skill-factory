"""Host-neutral entry profiles. Host names are not proof of capabilities."""
from .host_setup import negotiate, first_run
from .host_probes import HostBindings, probe_operations

HOSTS = ('chatgpt','codex','claude','claude-code','workbuddy','cursor','gemini-cli',
         'opencode','codebuddy','deepseek','openclaw','antigravity','copilot','cline','other')


def start(host, *, reports=None, probes=None, idea=None, language='en',
          preference='auto', github_opt_in=False, operations=None, bindings=None,
          has_references=False, requested_mode=None, requested_module=None):
    if host not in HOSTS: raise ValueError('unknown host; use other')
    # Validate preferences before invoking any trusted callback.
    first_run({},idea=idea,language=language,preference=preference,github_opt_in=github_opt_in,
              has_references=has_references,requested_mode=requested_mode,requested_module=requested_module)
    if bindings is not None:
        if type(bindings) is not HostBindings or operations is not None:
            raise ValueError('trusted bindings required; choose one operation interface')
        operations = bindings.operations()
    if probes is not None and not isinstance(probes, dict):
        raise ValueError('invalid probe mapping')
    probes = dict(probes or {})
    skipped = []
    if not github_opt_in and 'github_write' in probes:
        probes.pop('github_write'); skipped.append('github_write')
    if operations is not None and (not isinstance(operations, dict) or set(operations) & set(probes)):
        raise ValueError('invalid or overlapping operation probes')
    # Validate generic reports/callback names before operation-specific I/O.
    from .host_setup import CAPABILITIES
    negotiate(reports)
    if any(k not in CAPABILITIES or not callable(v) for k,v in probes.items()):
        raise ValueError('invalid probe')
    observed, omitted = probe_operations(operations or {}, github_opt_in=github_opt_in)
    skipped.extend(omitted)
    capabilities=negotiate(reports,verified_probes=probes)
    capabilities.update(observed)
    plan=first_run(capabilities,idea=idea,language=language,preference=preference,github_opt_in=github_opt_in,
                   has_references=has_references,requested_mode=requested_mode,requested_module=requested_module)
    plan['skipped_probes']=skipped
    if bindings is not None:
        scopes = {'network':'PINNED_PUBLIC_HTTPS_FIXTURE_ONLY',
                  'archive_download':'SYNTHETIC_ARCHIVE_READBACK_ONLY',
                  'mcp':'AUTHORIZED_SESSION_PING_ONLY',
                  'github_write':'PRIVATE_REPOSITORY_PERMISSION_METADATA_ONLY'}
        plan['probe_scope'] = {name: scopes[name] for name in observed}
    return {**plan,'host':host,'capabilities':capabilities,'production_authorized':False,
            'host_acceptance':'NOT_RUN','mobile_app_required':False}


def launch(host, *, confirmed_language=None, locale_hint=None, **kwargs):
    """First-use language choice precedes capability probes."""
    from .locales import selector, choose
    if host not in HOSTS: raise ValueError('unknown host; use other')
    if confirmed_language is None:
        return {**selector(locale_hint), 'host': host, 'host_acceptance': 'NOT_RUN'}
    if 'language' in kwargs:
        raise ValueError('use confirmed_language')
    return start(host, language=choose(confirmed_language), **kwargs)


def native_entry(host, *, confirmed_language=None, locale_hint=None, message=None,
                 module=None, interaction='guided', profile=None, **trusted_probe_options):
    """Native presentation follows actual trusted capability probes, not imported claims."""
    from .interaction import native_turn
    if confirmed_language is None:
        return launch(host,locale_hint=locale_hint)
    view=native_turn(language=confirmed_language,message=message,module=module,
                     interaction=interaction,profile=profile)
    plan=launch(host,confirmed_language=confirmed_language,
                requested_module=view.get('route',{}).get('module'),**trusted_probe_options)
    return {**view,'host':host,'presentation':'native_forms' if plan['capabilities']['native_forms']=='VERIFIED' else 'text',
            'capabilities':plan['capabilities'],'host_acceptance':'NOT_RUN'}
