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
    'cursor': 'https://docs.grok.com/build/agents-window/skills',
    'gemini-cli': 'https://geminicli.com/docs/cli/using-agent-skills/',
    'opencode': 'https://opencode.ai/docs/skills/',
    'openclaw': 'https://docs.openclaw.ai/skills',
    'antigravity': 'https://antigravity.google/docs/skills/?tab=ide',
    'copilot': 'https://code.visualstudio.com/docs/agents/reference/agent-skills-reference',
    'cline': 'https://docs.cline.bot/customization/skills',
}
# All paths are relative to a caller-selected project. No automatic install to
# home, global settings or MCP configuration. No inferred account permissions.
PROJECT_DIRS={
    'codex': '.agents/skills',
    'claude-code': '.claude/skills',
    'codebuddy': '.codebuddy/skills',
    'cursor': '.cursor/skills',
    'gemini-cli': '.gemini/skills',
    'opencode': '.opencode/skills',
    'openclaw': 'skills',
    'antigravity': '.agents/skills',
    'copilot': '.github/skills',
    'cline': '.cline/skills',
}
UPLOADS={
    'claude': 'NAMED_FOLDER_ZIP',
    'chatgpt': 'ROOT_SKILL_CANDIDATE',
    'workbuddy': 'ROOT_SKILL_CANDIDATE',
}


# Account and provider capabilities must be checked by the recipient.
# Documentation describes intended installation, not tested product access.
NOTES={
    'codex': ('Codex project skills; restart/refresh as needed.', 'User or project trust and tool policies apply.'),
    'claude-code': ('Claude Code project skill discovery.', 'Check permission mode and allowed tools.'),
    'claude': ('Named-folder upload in Skills when offered.', 'Account eligibility, scanning and file/tool availability vary.'),
    'chatgpt': ('Native Skills for eligible Business, Enterprise, Healthcare and Edu workspaces; Plugins > Skills > Add > upload or editor.', 'Workspace policy and scanning apply. Editor route and portable package are prepared; native upload acceptance remains unverified. Manual chat attachment or text is a separate route.'),
    'workbuddy': ('Enterprise skill panel supports local package import; international official guide confirms OpenClaw community skill compatibility. Use reviewed portable package.', 'Account security scanning and administrator restrictions apply. Exact proprietary ZIP schema and consumer marketplace acceptance remain unverified.'),
    'cursor': ('Legacy target ID; previous official Cursor skills documentation redirects to Grok Build Agents Window. Current successor documentation retains .cursor/skills.', 'Check installed product/version and project discovery. Terminal UI may use a different root; do not infer cloud sync or old-version compatibility.'),
    'gemini-cli': ('Workspace .gemini/skills; use /skills list or /skills reload.', 'Workspace trust required; .agents/skills alias may override.'),
    'opencode': ('Project .opencode/skills; explicit skill ID.', 'Agent skill permissions and higher-precedence config can override; check duplicate IDs.'),
    'codebuddy': ('CodeBuddy IDE project .codebuddy/skills.', 'IDE/CLI/workspace differences and actual permissions must be checked.'),
    'openclaw': ('Selected agent workspace skills directory; use openclaw skills list.', 'Only the actual workspace, eligible agent and install policy; do not change Gateway config or upload settings.'),
    'antigravity': ('Repository .agents/skills for supported IDE/remote project discovery.', 'Local-only files are not automatically available remotely; do not sync or publish automatically.'),
    'copilot': ('VS Code Copilot harness project .github/skills.', 'Check harness and managed settings; other harnesses can use different directories.'),
    'cline': ('Project .cline/skills; Skills menu and explicit slash invocation.', 'Global skill may take precedence; inspect enable/disable and model permissions.'),
    'deepseek': ('Manual text/file workflow if the actual interface supports files.', 'No assumed tools, storage, code execution or native skill installer.'),
    'other': ('Manual text/file workflow.', 'Local model or agent capability and native format unknown.'),
}


def profile(host):
    if host not in HOSTS: raise ValueError('unknown host')
    route='PROJECT_DIRECTORY' if host in PROJECT_DIRS else 'MANUAL_UPLOAD' if host in UPLOADS else 'MANUAL_FILE_OR_TEXT'
    return {'version':PROFILE_VERSION,'host':host,'skill_name':NAME,
            'delivery':route,'project_parent':PROJECT_DIRS.get(host),
            'upload_layout':UPLOADS.get(host),'reference_url':SOURCES.get(host),
            'checked_date':'2026-12-08','installation_guidance':NOTES[host][0],'limitations':NOTES[host][1],
            'manual_file_supported':True,'text_fallback_supported':True,
            'portable_upload_supported':host in ('workbuddy','chatgpt','claude'),
            'editor_route_documented':host=='chatgpt',
            'native_layout_verified_by_host':False,
            'documentation_scope':'SUCCESSOR_DOCUMENTED_LEGACY_UNVERIFIED' if host=='cursor' else 'DOCUMENTED_ROUTE' if host in SOURCES else 'UNVERIFIED_MANUAL_FALLBACK',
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
