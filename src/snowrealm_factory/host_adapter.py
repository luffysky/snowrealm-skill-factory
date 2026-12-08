"""Host-neutral entry profiles. Host names are not proof of capabilities."""
from .host_setup import negotiate, first_run
from .host_probes import probe_operations

HOSTS = ('chatgpt','codex','claude','claude-code','workbuddy','cursor','gemini-cli',
         'opencode','codebuddy','deepseek','openclaw','antigravity','copilot','cline','other')


def start(host, *, reports=None, probes=None, idea=None, language='en',
          preference='auto', github_opt_in=False, operations=None):
    if host not in HOSTS: raise ValueError('unknown host; use other')
    # Validate preferences before invoking any trusted callback.
    first_run({},idea=idea,language=language,preference=preference,github_opt_in=github_opt_in)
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
    plan=first_run(capabilities,idea=idea,language=language,preference=preference,github_opt_in=github_opt_in)
    plan['skipped_probes']=skipped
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
