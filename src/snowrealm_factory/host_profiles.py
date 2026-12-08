"""Host delivery profiles, not assertions about current account access.

Native packages are generated from reviewed local sources. Actual host
installation/trigger and tool tests are separate P04/P09 acceptance.
"""
from .host_adapter import HOSTS
from .locales import choose
from .interaction import menu, native_turn

NAME='snowrealm-skill-factory'
PROFILE_VERSION=1
SOURCES={
    'codex': 'https://developers.openai.com/api/reference/cli',
    'claude-code': 'https://code.claude.com/docs/en/skills',
    'claude': 'https://support.claude.com/en/articles/12512198-how-to-create-custom-skills',
    'chatgpt': 'https://help.openai.com/en/articles/20001066-skills-in-chatgpt',
    'workbuddy': 'https://cloud.tencent.com/document/product/1831/134432',
    'codebuddy': 'https://cloud.tencent.com/document/product/1831/137452',
}
# All paths are relative to a caller-selected project. No automatic install to
# home, global settings or MCP configuration. No inferred account permissions.
PROJECT_DIRS={
    'codex': '.agents/skills',
    'claude-code': '.claude/skills',
    'codebuddy': '.codebuddy/skills',
}
UPLOADS={
    'claude': 'NAMED_FOLDER_ZIP',
    'chatgpt': 'ROOT_SKILL_CANDIDATE',
    'workbuddy': 'ROOT_SKILL_CANDIDATE',
}


def profile(host):
    if host not in HOSTS: raise ValueError('unknown host')
    route='PROJECT_DIRECTORY' if host in PROJECT_DIRS else 'MANUAL_UPLOAD' if host in UPLOADS else 'MANUAL_FILE_OR_TEXT'
    return {'version':PROFILE_VERSION,'host':host,'skill_name':NAME,
            'delivery':route,'project_parent':PROJECT_DIRS.get(host),
            'upload_layout':UPLOADS.get(host),'reference_url':SOURCES.get(host),
            'documentation_scope':'DOCUMENTED_ROUTE' if host in SOURCES else 'UNVERIFIED_MANUAL_FALLBACK',
            'host_acceptance':'NOT_RUN','installation_status':'NOT_RUN',
            'trigger_status':'NOT_RUN','script_status':'NOT_RUN','output_status':'NOT_RUN',
            'requires_account_verification':True,'automatic_install':False,
            'automatic_upload':False,'paid_api_required':False,'production_authorized':False}


def text_entry(language=None, *, hint=None, message=None, module=None, interaction='guided'):
    """No shell, network, filesystem or account requirement. Pure presentation."""
    if language is None:
        return native_turn(hint=hint)
    language=choose(language)
    view=native_turn(language=language,message=message,module=module,interaction=interaction)
    data=menu(language)
    if not isinstance(data,dict): raise ValueError('invalid menu resource')
    return {**view,'presentation':'text','host_tools':'UNAVAILABLE',
            'file_creation':'NOT_RUN','script_execution':'NOT_RUN','live_research':'NOT_RUN',
            'persistence':'NOT_RUN','archive_download':'NOT_RUN','production_authorized':False,
            'release_authorized':False,'host_acceptance':'NOT_RUN'}


def compatibility():
    return [profile(host) for host in sorted(HOSTS)]
