"""Host-neutral entry profiles. Host names are not proof of capabilities."""
from .host_setup import negotiate, first_run

HOSTS = ('chatgpt','codex','claude','claude-code','workbuddy','cursor','gemini-cli',
         'opencode','codebuddy','deepseek','openclaw','antigravity','copilot','cline','other')


def start(host, *, reports=None, probes=None, idea=None, language='en',
          preference='auto', github_opt_in=False):
    if host not in HOSTS: raise ValueError('unknown host; use other')
    # Validate preferences before invoking any trusted callback.
    first_run({},idea=idea,language=language,preference=preference,github_opt_in=github_opt_in)
    probes = dict(probes or {})
    skipped = []
    if not github_opt_in and 'github_write' in probes:
        probes.pop('github_write'); skipped.append('github_write')
    capabilities=negotiate(reports,verified_probes=probes)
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
