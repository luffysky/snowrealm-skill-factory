"""Host-neutral entry profiles. Host names are not proof of capabilities."""
from .host_setup import negotiate, first_run

HOSTS = ('chatgpt','codex','claude','claude-code','workbuddy','cursor','gemini-cli','opencode','codebuddy','other')


def start(host, *, reports=None, probes=None, idea=None, language='en'):
    if host not in HOSTS: raise ValueError('unknown host; use other')
    capabilities=negotiate(reports,verified_probes=probes)
    plan=first_run(capabilities,idea=idea,language=language)
    return {**plan,'host':host,'capabilities':capabilities,'production_authorized':False,
            'host_acceptance':'NOT_RUN','mobile_app_required':False}
