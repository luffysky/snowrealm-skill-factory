"""Local owner CLI for the shared planning and lifecycle core."""
import argparse
import json
import os as _workspace_os
import sqlite3
import sys
import uuid
from pathlib import Path
from .intake_service import IntakeService
from .audit_store import AuditStore, dispatch_logged
from .planning_gate import approve, scope_digest
from .bootstrap import initialize, setup, load_preferences, preferences
from . import licensing
from .onboarding import MODE_ROUTES, MODULE_ROUTES, task_route


def _finish(root, command, result, *, logged=False, emit=True, human_language=None):
    """One redacted event per parsed command, retaining existing response shapes."""
    ok=result.get('ok') is not False
    if root is not None and not logged:
        code=(result.get('error') or {}).get('code') if not ok else None
        if not ok and code is None: code='CHECK_FAILED'
        try:
            AuditStore(root/'logs').append_command(command,ok,code)
        except (OSError,ValueError,sqlite3.Error):
            result={**result,'audit_warning':'AUDIT_WRITE_FAILED'}
    if emit: print(json.dumps(result,ensure_ascii=False,indent=2))
    if human_language:
        from .presentation import human_summary
        print(human_summary(human_language,result)['text'],file=sys.stderr)
    return 0 if ok else 1


class _ArgumentError(ValueError):
    pass


class _JSONParser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(*args, **kwargs)

    def error(self, message):
        # Do not echo user paths, credentials or malformed arguments.
        raise _ArgumentError('invalid arguments')


# Friendly public names share the same canonical handlers and gates.
ALIASES = {'discover':'research-brief','create':'init','handover':'handover-text',
           'validate':'artifact-verify','test':'acceptance-report','audit':'quality-check',
           'build':'delivery-package','release':'release-package','report':'quality-summary'}


def _parser():
    p=_JSONParser(prog='srf')
    p.add_argument('--workspace',type=Path,help='Explicit workspace; otherwise use absolute SRF_WORKSPACE')
    p.add_argument('--license',type=Path)
    from .locales import LANGUAGES
    p.add_argument('--human-language',choices=tuple(LANGUAGES),help='Localized human summary on stderr; stdout remains JSON')
    sub=p.add_subparsers(dest='cmd',required=True)
    def command(name, **kwargs):
        return sub.add_parser(name, aliases=[k for k,v in ALIASES.items() if v==name], **kwargs)
    for name in ('doctor', 'env'):
        q=command(name)
        q.add_argument('--network', action='store_true', help='Opt-in public HTTPS fixture check (no account required)')
    q=command('language-options'); q.add_argument('--hint')
    command('config')
    q=command('mode-route'); q.add_argument('--idea'); q.add_argument('--references',action='store_true'); q.add_argument('--mode',choices=tuple(MODE_ROUTES)); q.add_argument('--module',choices=tuple(MODULE_ROUTES))
    q=command('setup')
    q.add_argument('--language',required=True)
    for key in ('conversation-language','research-language','product-language','documentation-language','target-market'):
        q.add_argument('--'+key)
    q.add_argument('--interface',choices=['auto','native','gui','cli','config'])
    q.add_argument('--interaction',choices=['guided','expert','auto'])
    q.add_argument('--allow-paid-api',choices=['yes','no'])
    q.add_argument('--github-opt-in',choices=['yes','no'])
    q=command('adapt'); q.add_argument('host'); q.add_argument('--language',required=True); q.add_argument('--module',choices=tuple(MODULE_ROUTES))
    q=command('native-turn'); q.add_argument('--language'); q.add_argument('--hint'); q.add_argument('--message'); q.add_argument('--module',choices=tuple(MODULE_ROUTES)); q.add_argument('--interaction',choices=['guided','expert','auto'],default='guided'); q.add_argument('--profile',type=Path)
    q=command('form-schema'); q.add_argument('operation'); q.add_argument('--language',default='en')
    q=command('form-run'); q.add_argument('file',type=Path)
    q=command('batch-preview'); q.add_argument('file',type=Path)
    q=command('batch-run'); q.add_argument('file',type=Path); q.add_argument('--sha256',required=True)
    q=command('module-open'); q.add_argument('module',choices=tuple(MODULE_ROUTES)); q.add_argument('--language',required=True); q.add_argument('--interaction',choices=['guided','expert','auto'],default='guided')
    q=command('module-status'); q.add_argument('session')
    q=command('module-action'); q.add_argument('session'); q.add_argument('action',choices=['END','SAVE','CONTINUE','CHOOSE_MODULE']); q.add_argument('--revision',type=int,required=True); q.add_argument('--module',choices=tuple(MODULE_ROUTES))
    q=command('module-run'); q.add_argument('session'); q.add_argument('file',type=Path); q.add_argument('--revision',type=int,required=True)
    q=command('host-profile'); q.add_argument('host')
    command('host-matrix')
    q=command('hosts'); q.add_argument('action',choices=['list','add','update','remove']); q.add_argument('host',nargs='?',choices=['codex','claude-code']); q.add_argument('--yes',action='store_true')
    command('mcp')
    q=command('mcp-host'); q.add_argument('action',choices=['add','remove','list']); q.add_argument('host',choices=['codex','claude-code']); q.add_argument('--yes',action='store_true')
    q=command('host-text'); q.add_argument('--language'); q.add_argument('--hint'); q.add_argument('--message'); q.add_argument('--module',choices=tuple(MODULE_ROUTES)); q.add_argument('--interaction',choices=['guided','expert','auto'],default='guided')
    q=command('localized-summary'); q.add_argument('file',type=Path); q.add_argument('--language',required=True)
    q=command('localized-guide'); q.add_argument('--language',required=True)
    command('entitlements')
    command('gui')
    command('list')
    q=command('audit-log'); q.add_argument('--limit',type=int,default=100)
    q=command('commercial-guide'); q.add_argument('language')
    q=command('marketplace-guide'); q.add_argument('platform')
    q=command('commercial-materials'); q.add_argument('job'); q.add_argument('version'); q.add_argument('file',type=Path)
    q=command('github-release-plan'); q.add_argument('job'); q.add_argument('version'); q.add_argument('rights',type=Path); q.add_argument('attestation',type=Path); q.add_argument('archive',type=Path); q.add_argument('repository'); q.add_argument('commit'); q.add_argument('--reviewer-key',type=Path,required=True); q.add_argument('--fingerprint',required=True); q.add_argument('--quality',type=Path,required=True)
    q=command('archive-verify'); q.add_argument('file',type=Path); q.add_argument('--sha256')
    q=command('listing-preview'); q.add_argument('job'); q.add_argument('version'); q.add_argument('file',type=Path)
    q=command('update-preview'); q.add_argument('job'); q.add_argument('current'); q.add_argument('target')
    q=command('catalog-list'); q.add_argument('--job')
    q=command('catalog-recover'); q.add_argument('job'); q.add_argument('version'); q.add_argument('archive',type=Path); q.add_argument('--sha256',required=True)
    q=command('catalog-export'); q.add_argument('job'); q.add_argument('version'); q.add_argument('output',type=Path); q.add_argument('--sha256',required=True)
    q=command('update-export'); q.add_argument('job'); q.add_argument('current'); q.add_argument('target'); q.add_argument('output',type=Path); q.add_argument('backup',type=Path); q.add_argument('--sha256',required=True)
    q=command('feedback-list'); q.add_argument('job')
    q=command('feedback-history'); q.add_argument('id')
    q=command('feedback-add'); q.add_argument('job'); q.add_argument('version'); q.add_argument('category',choices=['bug','feature','documentation','compatibility','other']); q.add_argument('detail')
    q=command('feedback-transition'); q.add_argument('id'); q.add_argument('status',choices=['OPEN','TRIAGED','CLOSED']); q.add_argument('--revision',type=int,required=True); q.add_argument('--note',required=True)
    q=command('repair-brief'); q.add_argument('job'); q.add_argument('version')
    q=command('review-request'); q.add_argument('job'); q.add_argument('version'); q.add_argument('rights',type=Path); q.add_argument('--quality',type=Path)
    for name in ('release-preview','release-package'):
        q=command(name); q.add_argument('job'); q.add_argument('version'); q.add_argument('rights',type=Path); q.add_argument('attestation',type=Path); q.add_argument('--reviewer-key',type=Path,required=True); q.add_argument('--fingerprint',required=True); q.add_argument('--quality',type=Path)
        if name=='release-package': q.add_argument('output',type=Path); q.add_argument('--sha256',required=True)
    q=command('delivery-preview'); q.add_argument('job'); q.add_argument('version')
    q=command('delivery-package'); q.add_argument('job'); q.add_argument('version'); q.add_argument('output',type=Path); q.add_argument('--kind',choices=['buyer','development'],required=True); q.add_argument('--sha256',required=True)
    for name in ('benchmark-plan','quality-score'):
        q=command(name); q.add_argument('job'); q.add_argument('version'); q.add_argument('config',type=Path)
        if name=='quality-score': q.add_argument('observations',type=Path); q.add_argument('benchmark_observations',type=Path)
    for name in ('host-trial-plan','host-trial-register','host-trial-report'):
        q=command(name); q.add_argument('job'); q.add_argument('version'); q.add_argument('spec',type=Path)
        if name=='host-trial-register': q.add_argument('--sha256',required=True)
        if name=='host-trial-report': q.add_argument('observations',type=Path)
    q=command('benchmark-report'); q.add_argument('job'); q.add_argument('version'); q.add_argument('file',type=Path)
    for name in ('acceptance-plan','acceptance-report'):
        q=command(name); q.add_argument('job'); q.add_argument('version')
        if name=='acceptance-report': q.add_argument('file',type=Path)
    for name in ('quality-summary','quality-diagnose'):
        q=command(name); q.add_argument('job'); q.add_argument('version')
    q=command('quality-check'); q.add_argument('job'); q.add_argument('version')
    q=command('task-record'); q.add_argument('job'); q.add_argument('task'); q.add_argument('version'); q.add_argument('--revision',type=int,required=True); q.add_argument('--scope',required=True); q.add_argument('--manifest',required=True); q.add_argument('--status',required=True); q.add_argument('--reason',required=True); q.add_argument('--evidence')
    for name in ('artifact-preview','artifact-write'):
        q=command(name); q.add_argument('job'); q.add_argument('file',type=Path); q.add_argument('--revision',type=int,required=True); q.add_argument('--scope',required=True)
        if name=='artifact-write': q.add_argument('--sha256',required=True)
    for name in ('product-preview','product-write'):
        q=command(name); q.add_argument('job'); q.add_argument('file',type=Path); q.add_argument('--scope',required=True); q.add_argument('--revision',type=int,required=True)
        if name=='product-write':q.add_argument('--sha256',required=True)
    q=command('engineering-report'); q.add_argument('job')
    q=command('product-mode-preview'); q.add_argument('file',type=Path)
    q=command('product-mode-apply'); q.add_argument('file',type=Path); q.add_argument('--sha256',required=True)
    q=command('product-originality'); q.add_argument('job'); q.add_argument('version')
    q=command('test-capture-plan'); q.add_argument('job'); q.add_argument('version')
    for name in ('rights-review','retest-plan','retest-compare'):
        q=command(name); q.add_argument('job'); q.add_argument('version'); q.add_argument('file',type=Path)
        if name=='retest-compare':q.add_argument('prior',type=Path)
    q=command('artifact-zip'); q.add_argument('job'); q.add_argument('version'); q.add_argument('output',type=Path); q.add_argument('--sha256',required=True)
    q=command('artifact-verify'); q.add_argument('job'); q.add_argument('version')
    q=command('blueprint-report'); q.add_argument('job'); q.add_argument('output',type=Path); q.add_argument('--revision',type=int,required=True)
    for name in ('blueprint-preview','blueprint-apply','blueprint-amend-preview','blueprint-amend'):
        q=command(name); q.add_argument('job'); q.add_argument('file',type=Path); q.add_argument('--revision',type=int,required=True)
        if name in ('blueprint-apply','blueprint-amend'): q.add_argument('--sha256',required=True)
    for name in ('research-save','research-history','research-compare','research-promote'):
        q=command(name); q.add_argument('job')
        if name=='research-save': q.add_argument('file',type=Path)
        if name=='research-compare': q.add_argument('left'); q.add_argument('right')
        if name=='research-promote': q.add_argument('candidate'); q.add_argument('--sha256',required=True)
    command('research-portfolio')
    q=command('discovery-start'); q.add_argument('--market',default='global'); q.add_argument('--language',default='en'); q.add_argument('--idea'); q.add_argument('--mode',default='market'); q.add_argument('--profile',type=Path); q.add_argument('--constraints',type=Path)
    q=command('commercial-report'); q.add_argument('file',type=Path)
    q=command('commercial-select'); q.add_argument('file',type=Path); q.add_argument('candidate'); q.add_argument('--sha256',required=True)
    q=command('library-save'); q.add_argument('file',type=Path)
    q=command('library-load'); q.add_argument('sha256')
    command('library-list')
    q=command('research-brief'); q.add_argument('mode'); q.add_argument('market'); q.add_argument('language')
    q=command('research-experiment'); q.add_argument('file',type=Path); q.add_argument('candidate'); q.add_argument('plan',type=Path); q.add_argument('--observations',type=Path)
    q=command('economics-scenarios'); q.add_argument('file',type=Path)
    q=command('economics'); q.add_argument('file',type=Path)
    q=command('research-preview'); q.add_argument('file',type=Path)
    q=command('research-select'); q.add_argument('file',type=Path); q.add_argument('candidate'); q.add_argument('--sha256',required=True)
    q=command('next'); q.add_argument('job')
    q=command('browser-promote'); q.add_argument('job'); q.add_argument('--sha256',required=True)
    q=command('browser-preview'); q.add_argument('file',type=Path)
    q=command('browser-import'); q.add_argument('job'); q.add_argument('file',type=Path); q.add_argument('--sha256',required=True)
    q=command('preview-change'); q.add_argument('job'); q.add_argument('source_root',type=Path); q.add_argument('files',nargs='+'); q.add_argument('--revision',type=int,required=True)
    q=command('handover-text'); q.add_argument('job')
    q=command('handover-text-preview'); q.add_argument('file',type=Path)
    q=command('handover-text-import'); q.add_argument('job'); q.add_argument('file',type=Path); q.add_argument('--sha256',required=True)
    q=command('handover-diff'); q.add_argument('left',type=Path); q.add_argument('right',type=Path); q.add_argument('--base',type=Path)
    q=command('handover-github'); q.add_argument('repository'); q.add_argument('commit')
    q=command('handover-github-verify'); q.add_argument('file',type=Path)
    for name in ('checkpoint','checkpoints','compare','restore'):
        q=command(name); q.add_argument('job')
        if name=='compare': q.add_argument('left'); q.add_argument('right'); q.add_argument('--base')
        if name=='restore': q.add_argument('checkpoint'); q.add_argument('new_job')
    for name in ('export','import'):
        q=command(name); q.add_argument('job'); q.add_argument('archive',type=Path)
    for name in ('init','status','planning','progress','ledger','intake','review','approve','pause','cancel','block','submit-review','start','resume','revise'):
        q=command(name); q.add_argument('job')
        if name=='intake':
            q.add_argument('source_root',type=Path);q.add_argument('files',nargs='+');q.add_argument('--revision',type=int);q.add_argument('--preview-sha256')
        if name=='review': q.add_argument('review_file',type=Path)
        if name in ('review','approve','pause','cancel','block','submit-review','start','resume','revise'): q.add_argument('--revision',type=int,required=True)
        if name in ('approve','start','resume','revise'): q.add_argument('--scope',required=True)
        if name in ('pause','cancel','block','submit-review'): q.add_argument('--reason',required=True)
    return p


def main(argv=None, *, confirm=None):
    try:
        a=_parser().parse_args(argv)
        if a.cmd=='mcp':
            from .mcp_stdio import serve
            return serve(a.workspace)
        if a.cmd=='mcp-host':
            from .mcp_registration import register
            import subprocess
            try:
                result=register(a.host,a.action,a.workspace or _workspace_os.environ.get('SRF_WORKSPACE'),approved=a.yes)
                print(json.dumps(result,ensure_ascii=False)); return 0 if result['ok'] else 1
            except (ValueError,OSError,subprocess.SubprocessError):
                print(json.dumps({'ok':False,'error':{'code':'INVALID_OR_CONFLICT'}})); return 2
        if a.cmd=='hosts':
            from .host_manager import manage
            try:
                result=manage(a.action,a.host,approved=a.yes)
                print(json.dumps(result,ensure_ascii=False)); return 0
            except (ValueError,OSError):
                print(json.dumps({'ok':False,'error':{'code':'INVALID_OR_CONFLICT'}})); return 2
        if a.workspace is None:
            configured=_workspace_os.environ.get('SRF_WORKSPACE')
            if not configured or not Path(configured).is_absolute():
                raise _ArgumentError('explicit workspace or absolute SRF_WORKSPACE required')
            a.workspace=Path(configured)
    except _ArgumentError:
        print(json.dumps({'ok':False,'error':{'code':'INVALID_OR_CONFLICT'}}))
        return 2
    a.cmd=ALIASES.get(a.cmd,a.cmd)
    root=None; logged=False
    try:
        root=a.workspace.resolve();root.mkdir(parents=True,exist_ok=True)
        if a.cmd=='gui':
            from .gui import launch
            launch(root,a.license); return _finish(root,a.cmd,{'ok':True},emit=False,human_language=a.human_language)
        if a.cmd=='audit-log': result={'events':AuditStore(root/'logs').recent(a.limit),'authority':'LOCAL_HISTORY_ONLY'}
        elif a.cmd in ('doctor','env'): result=setup(root,load_preferences(root/'profiles/preferences.json'),network_probe=a.network)
        elif a.cmd=='language-options':
            from .locales import selector
            result=selector(a.hint)
        elif a.cmd=='mode-route':
            result=task_route(a.idea,has_references=a.references,requested_mode=a.mode,requested_module=a.module)
        elif a.cmd in ('localized-summary','localized-guide'):
            from .presentation import human_summary,quickstart,direction
            from .interaction import read_form
            result=human_summary(a.language,read_form(a.file)) if a.cmd=='localized-summary' else {'language':a.language,'direction':direction(a.language),'text':quickstart(a.language),'production_authorized':False}
        elif a.cmd in ('host-profile','host-matrix','host-text'):
            from .host_profiles import profile,compatibility,text_entry
            if a.cmd=='host-profile': result=profile(a.host)
            elif a.cmd=='host-matrix': result={'hosts':compatibility(),'host_acceptance':'NOT_RUN'}
            else: result=text_entry(a.language,hint=a.hint,message=a.message,module=a.module,interaction=a.interaction)
        elif a.cmd=='adapt':
            licensing.require('adapt',a.license)
            from .host_adapter import launch
            result=launch(a.host,confirmed_language=a.language,requested_module=a.module)
            result['adaptation_status']='PLAN_ONLY'
        elif a.cmd in ('native-turn','form-schema','form-run','batch-preview','batch-run','module-open','module-status','module-action','module-run'):
            from .interaction import native_turn,form,read_form,execute_form,batch_preview,batch_run,ModuleSessions
            def consent(proposal):
                if not sys.stdin.isatty(): return False
                print(json.dumps(proposal,ensure_ascii=False,indent=2),file=sys.stderr)
                return input('Type CONFIRM to approve this operation: ')=='CONFIRM'
            if a.cmd=='native-turn':
                result=native_turn(language=a.language,hint=a.hint,message=a.message,module=a.module,interaction=a.interaction,
                                   profile=read_form(a.profile) if a.profile and a.language else None)
            elif a.cmd=='form-schema': result=form(a.operation,a.language)
            elif a.cmd=='form-run':
                proposal=read_form(a.file)
                def authorize(sha):
                    return (confirm or consent)({'proposal':proposal,'sha256':sha}) is True
                result=execute_form(root,proposal,authorize=authorize,confirm=confirm or consent,license_path=a.license)
                result['ok']=result['exit_code']==0
            elif a.cmd=='batch-preview': result=batch_preview(a.file,license_path=a.license)
            elif a.cmd=='batch-run': result=batch_run(root,a.file,expected_sha256=a.sha256,authorize=confirm or consent,license_path=a.license)
            else:
                sessions=ModuleSessions(root)
                if a.cmd=='module-open': result=sessions.open(a.module,a.language,a.interaction)
                elif a.cmd=='module-status': result=sessions.status(a.session)
                elif a.cmd=='module-action': result=sessions.action(a.session,a.action,revision=a.revision,module=a.module)
                else: result=sessions.run(a.session,read_form(a.file),revision=a.revision,license_path=a.license)
        elif a.cmd=='config':
            result=load_preferences(root/'profiles/preferences.json')
        elif a.cmd=='setup':
            saved=load_preferences(root/'profiles/preferences.json')
            overrides={k:getattr(a,k) for k in ('language','conversation_language','research_language','product_language','documentation_language','target_market','interface','interaction') if getattr(a,k) is not None}
            for k in ('allow_paid_api','github_opt_in'):
                if getattr(a,k) is not None: overrides[k]=getattr(a,k)=='yes'
            if not saved['language_confirmed']:
                for k in ('conversation_language','research_language','product_language','documentation_language'):
                    overrides.setdefault(k,a.language)
            selected=preferences({**saved,**overrides,'language_confirmed':True})
            def consent(data):
                if not sys.stdin.isatty(): return False
                print(json.dumps(data,ensure_ascii=False,indent=2),file=sys.stderr)
                return input('Type SETUP to save these preferences: ')=='SETUP'
            if (confirm or consent)(selected.copy()) is not True:
                raise PermissionError('preferences require confirmation')
            result=initialize(root,root/'profiles',selected)
        elif a.cmd=='entitlements':
            d=licensing.verify(a.license);edition=licensing.effective_edition(d['edition']);result={'edition':edition,'licensed_edition':d['edition'],'features':[k for k,v in licensing.FEATURES.items() if v<=licensing.LEVELS[edition]]}
        else:
            service=IntakeService(root)
            if a.cmd=='init': result=service.store.create(a.job)
            elif a.cmd in ('list','next'):
                from .navigation import inventory, next_action
                result=inventory(service) if a.cmd=='list' else next_action(service,a.job)
            elif a.cmd in ('commercial-guide','marketplace-guide','commercial-materials','github-release-plan'):
                from . import commercial_workflow as commercial
                from .release import read_document
                if a.cmd=='commercial-guide': result=commercial.guide(a.language)
                elif a.cmd=='marketplace-guide': result=commercial.marketplace(a.platform)
                elif a.cmd=='commercial-materials':
                    spec=read_document(a.file)
                    if not isinstance(spec,dict) or set(spec)-{'inventory','observations','details','language','platform','public_examples'} or not {'inventory','observations','details','language','platform'}<=set(spec): raise ValueError('invalid commercial materials fields')
                    result=commercial.materials(service,a.job,a.version,**spec,license_path=a.license)
                else: result=commercial.github_draft(service,a.job,a.version,read_document(a.rights),read_document(a.attestation),a.reviewer_key,a.fingerprint,a.archive,a.repository,a.commit,quality=read_document(a.quality),license_path=a.license)
            elif a.cmd=='archive-verify':
                from .commercial_delivery import verify_package
                result=verify_package(a.file,expected_sha256=a.sha256)
            elif a.cmd=='listing-preview':
                from .commercial_delivery import listing_preview
                from .release import read_document
                result=listing_preview(service,a.job,a.version,read_document(a.file),license_path=a.license)
            elif a.cmd=='update-preview':
                from .catalog import Catalog
                result=Catalog(root,a.license).update_preview(a.job,a.current,a.target)
            elif a.cmd in ('catalog-list','feedback-list','feedback-history','feedback-add','feedback-transition','repair-brief'):
                from .catalog import Catalog
                catalog=Catalog(root,a.license)
                if a.cmd=='catalog-list': result=catalog.releases(a.job)
                elif a.cmd=='feedback-list': result=catalog.feedback(a.job)
                elif a.cmd=='feedback-history': result=catalog.feedback_history(a.id)
                elif a.cmd=='feedback-add': result=catalog.add_feedback(a.job,a.version,a.category,a.detail)
                elif a.cmd=='feedback-transition': result=catalog.transition(a.id,a.status,expected_revision=a.revision,note=a.note)
                else: result=catalog.repair_brief(a.job,a.version)
            elif a.cmd in ('catalog-recover','catalog-export','update-export'):
                from .catalog import Catalog
                catalog=Catalog(root,a.license)
                def consent(packet):
                    if not sys.stdin.isatty(): return False
                    print(json.dumps(packet,ensure_ascii=False,indent=2),file=sys.stderr)
                    phrase={'catalog-recover':'RECOVER','catalog-export':'EXPORT','update-export':'UPDATE'}[a.cmd]
                    return input(f'Type {phrase} to confirm local archive operation: ')==phrase
                approved_callback=confirm or consent
                if a.cmd=='catalog-recover': result=catalog.recover_release(a.job,a.version,a.archive,expected_sha256=a.sha256,confirm=approved_callback)
                elif a.cmd=='catalog-export': result=catalog.export_release(a.job,a.version,a.output,expected_sha256=a.sha256,confirm=approved_callback)
                else: result=catalog.export_update(a.job,a.current,a.target,a.output,a.backup,expected_sha256=a.sha256,confirm=approved_callback)
            elif a.cmd in ('review-request','release-preview','release-package'):
                from .release import read_document, review_request, preview, release
                rights=read_document(a.rights)
                quality=read_document(a.quality) if a.quality else None
                if a.cmd=='review-request': result=review_request(service,a.job,a.version,rights,quality=quality,license_path=a.license)
                else:
                    args=(service,a.job,a.version,rights,read_document(a.attestation),a.reviewer_key,a.fingerprint)
                    if a.cmd=='release-preview': result=preview(*args,quality=quality,license_path=a.license)
                    else:
                        def consent(report):
                            if not sys.stdin.isatty(): return False
                            print(json.dumps(report,ensure_ascii=False,indent=2),file=sys.stderr)
                            return input('Type RELEASE to approve local buyer package: ')=='RELEASE'
                        result=release(*args,a.output,expected_sha256=a.sha256,confirm=confirm or consent,license_path=a.license,quality=quality)
            elif a.cmd in ('delivery-preview','delivery-package'):
                from .delivery import preview, package
                if a.cmd=='delivery-preview': result=preview(service,a.job,a.version)
                else:
                    def consent(report):
                        if not sys.stdin.isatty(): return False
                        print(json.dumps(report,ensure_ascii=False,indent=2),file=sys.stderr)
                        return input('Type PACKAGE to confirm draft export: ')=='PACKAGE'
                    result=package(service,a.job,a.version,a.output,kind=a.kind,expected_sha256=a.sha256,confirm=confirm or consent,license_path=a.license)
            elif a.cmd in ('host-trial-plan','host-trial-register','host-trial-report'):
                from . import quality_workflow
                from .release import read_document
                spec=read_document(a.spec)
                if a.cmd=='host-trial-plan': result=quality_workflow.preview(service,a.job,a.version,spec)
                elif a.cmd=='host-trial-report': result=quality_workflow.report(service,a.job,a.version,spec,read_document(a.observations),license_path=a.license)
                else:
                    def consent(packet):
                        if not sys.stdin.isatty(): return False
                        print(json.dumps(packet,ensure_ascii=False,indent=2),file=sys.stderr)
                        return input('Type REGISTER to freeze external trial plan: ')=='REGISTER'
                    result=quality_workflow.register(service,a.job,a.version,spec,expected_sha256=a.sha256,confirm=confirm or consent,license_path=a.license)
            elif a.cmd in ('benchmark-plan','quality-score'):
                from .quality_score import benchmark_plan, score
                from .benchmark import read_suite
                config=read_suite(a.config)
                result=benchmark_plan(service,a.job,a.version,config) if a.cmd=='benchmark-plan' else score(service,a.job,a.version,config,read_suite(a.observations),read_suite(a.benchmark_observations),license_path=a.license)
            elif a.cmd=='benchmark-report':
                from .benchmark import evaluate, read_suite
                result=evaluate(service,a.job,a.version,read_suite(a.file),license_path=a.license)
            elif a.cmd in ('acceptance-plan','acceptance-report'):
                from .acceptance import plan_cases, evaluate
                from .benchmark import read_suite
                result=plan_cases(service,a.job,a.version) if a.cmd=='acceptance-plan' else evaluate(service,a.job,a.version,read_suite(a.file),license_path=a.license)
            elif a.cmd=='quality-diagnose':
                from .benchmark import diagnose
                result=diagnose(service,a.job,a.version)
            elif a.cmd=='quality-summary':
                from .benchmark import summary
                result=summary(service,a.job,a.version)
            elif a.cmd=='quality-check':
                from .quality import inspect
                result=inspect(service,a.job,a.version)
                result['ok']=result['static_status']=='PASS'
            elif a.cmd=='task-record':
                from .quality import record
                def consent(proposal):
                    if not sys.stdin.isatty(): return False
                    print(json.dumps(proposal,ensure_ascii=False,indent=2),file=sys.stderr)
                    return input('Type RECORD to confirm observed outcome: ')=='RECORD'
                result=record(service,a.job,a.task,a.version,expected_revision=a.revision,expected_scope=a.scope,expected_manifest=a.manifest,status=a.status,reason=a.reason,evidence_path=a.evidence,confirm=confirm or consent,license_path=a.license)
            elif a.cmd in ('product-mode-preview','product-mode-apply'):
                from .production_modes import preview,apply
                from .product_blueprint import read_proposal
                request=read_proposal(a.file)
                def consent(report):
                    if not sys.stdin.isatty():return False
                    print(json.dumps(report,ensure_ascii=False,indent=2),file=sys.stderr)
                    return input('Type PLAN to confirm these unapproved plans: ')=='PLAN'
                result=preview(service,request,license_path=a.license) if a.cmd=='product-mode-preview' else apply(service,request,expected_sha256=a.sha256,confirm=confirm or consent,license_path=a.license)
            elif a.cmd=='test-capture-plan':
                from .test_capture import plan
                result=plan(service,a.job,a.version)
            elif a.cmd in ('rights-review','retest-plan','retest-compare'):
                from .release import read_document
                if a.cmd=='rights-review':
                    from .rights_review import review
                    result=review(service,a.job,a.version,read_document(a.file))
                else:
                    from .test_capture import retest_plan,compare_retest
                    if a.cmd=='retest-plan': result=retest_plan(service,a.job,a.version,read_document(a.file),license_path=a.license)
                    else: result=compare_retest(service,a.job,a.version,read_document(a.prior),read_document(a.file),license_path=a.license)
            elif a.cmd=='product-originality':
                from .production_modes import originality
                result=originality(service,a.job,a.version)
            elif a.cmd in ('product-preview','product-write'):
                from .engineering import prepare_product
                from .product_blueprint import read_proposal
                result=prepare_product(service,a.job,read_proposal(a.file),expected_scope=a.scope,expected_revision=a.revision,apply=a.cmd=='product-write',expected_sha256=getattr(a,'sha256',None),license_path=a.license)
            elif a.cmd=='engineering-report':
                from .engineering import contract_report
                directory=service.store.directory(a.job)
                with service.store.locked(directory):result=contract_report(service._read(directory))
            elif a.cmd in ('artifact-preview','artifact-write'):
                from .product_artifacts import prepare_artifacts
                from .product_blueprint import read_proposal
                result=prepare_artifacts(service,a.job,read_proposal(a.file),expected_scope=a.scope,expected_revision=a.revision,apply=a.cmd=='artifact-write',expected_sha256=getattr(a,'sha256',None),license_path=a.license)
            elif a.cmd=='artifact-zip':
                from .product_artifacts import export_draft
                result=export_draft(service,a.job,a.version,a.output,expected_sha256=a.sha256,license_path=a.license)
            elif a.cmd=='artifact-verify':
                from .product_artifacts import verify_artifacts
                result=verify_artifacts(service,a.job,a.version)
            elif a.cmd=='blueprint-report':
                from .product_blueprint import export_report
                result=export_report(service,a.job,a.output,expected_revision=a.revision,license_path=a.license)
            elif a.cmd in ('blueprint-preview','blueprint-apply','blueprint-amend-preview','blueprint-amend'):
                from .product_blueprint import read_proposal, prepare
                result=prepare(service,a.job,read_proposal(a.file),expected_revision=a.revision,apply=a.cmd in ('blueprint-apply','blueprint-amend'),expected_sha256=getattr(a,'sha256',None),license_path=a.license,amend=a.cmd in ('blueprint-amend-preview','blueprint-amend'))
            elif a.cmd in ('discovery-start','commercial-report','commercial-select','library-save','library-load','library-list'):
                from .discovery import start_research, report, select_review, read_dossier, ResearchLibrary
                from .interaction import read_form
                if a.cmd=='discovery-start':
                    result=start_research(market=a.market,language=a.language,idea=a.idea,mode=a.mode,
                        answers=read_form(a.profile) if a.profile else None,limits=read_form(a.constraints) if a.constraints else None)
                elif a.cmd=='commercial-report': result=report(read_dossier(a.file),license_path=a.license)
                elif a.cmd=='commercial-select': result=select_review(read_dossier(a.file),a.candidate,expected_sha256=a.sha256,confirm=confirm or consent,license_path=a.license)
                else:
                    library=ResearchLibrary(root,a.license)
                    if a.cmd=='library-save': result=library.save(read_dossier(a.file))
                    elif a.cmd=='library-load': result=library.load(a.sha256)
                    else: result=library.list()
            elif a.cmd in ('research-portfolio','research-brief','research-experiment','economics-scenarios'):
                from .research_tools import portfolio, brief, experiment, scenarios
                from .product_blueprint import read_proposal
                from .opportunity import read_record
                if a.cmd=='research-portfolio': result=portfolio(service,license_path=a.license)
                elif a.cmd=='research-brief': result=brief(a.mode,a.market,a.language)
                elif a.cmd=='research-experiment':
                    result=experiment(read_record(a.file),a.candidate,read_proposal(a.plan),read_proposal(a.observations) if a.observations else None,license_path=a.license)
                else:
                    data=read_proposal(a.file)
                    if not isinstance(data,dict) or set(data)!={'base','volumes'}: raise ValueError('invalid scenarios')
                    result=scenarios(data['base'],data['volumes'])
            elif a.cmd=='economics':
                from .economics import evaluate
                with a.file.open('rb') as f: raw=f.read(65537)
                if len(raw)>65536: raise ValueError('scenario too large')
                result=evaluate(json.loads(raw))
            elif a.cmd in ('research-save','research-history','research-compare','research-promote'):
                from .research_store import ResearchStore
                research=ResearchStore(service,a.license)
                def consent(proposal):
                    if not sys.stdin.isatty(): return False
                    print(json.dumps(proposal,ensure_ascii=False,indent=2),file=sys.stderr)
                    return input('Type SELECT to confirm: ')=='SELECT'
                if a.cmd=='research-save': result=research.save(a.job,a.file)
                elif a.cmd=='research-history': result=research.history(a.job)
                elif a.cmd=='research-compare': result=research.compare(a.job,a.left,a.right)
                else: result=research.promote(a.job,a.sha256,a.candidate,confirm=confirm or consent)
            elif a.cmd in ('research-preview','research-select'):
                from .opportunity import read_record, validate, select
                research=read_record(a.file)
                if a.cmd=='research-preview': result=validate(research)
                else:
                    def consent(proposal):
                        if not sys.stdin.isatty(): return False
                        print(json.dumps(proposal,ensure_ascii=False,indent=2),file=sys.stderr)
                        return input('Type SELECT to confirm: ')=='SELECT'
                    result=select(research,a.candidate,expected_sha256=a.sha256,confirm=confirm or consent,license_path=a.license)
            elif a.cmd=='browser-promote':
                from .browser_intake import promote_draft
                def consent(sha):
                    if not sys.stdin.isatty(): return False
                    return input(f'Type PROMOTE {sha} to confirm: ')==f'PROMOTE {sha}'
                result=promote_draft(service,a.job,expected_sha256=a.sha256,confirm=confirm or consent)
            elif a.cmd in ('browser-preview','browser-import'):
                from .browser_intake import preview, import_plan
                if a.cmd=='browser-preview': result=preview(a.file)
                else:
                    def consent(sha):
                        if not sys.stdin.isatty(): return False
                        return input(f'Type IMPORT {sha} to confirm: ')==f'IMPORT {sha}'
                    result=import_plan(service,a.file,a.job,expected_sha256=a.sha256,confirm=confirm or consent)
            elif a.cmd in ('handover-github','handover-github-verify'):
                import os
                from .github_handover import GitHubRESTAdapter, create_handover, verify_handover
                from .portable import _strict_json, _read_small
                licensing.require('handover',a.license)
                adapter=GitHubRESTAdapter(os.environ.get('SRF_GITHUB_TOKEN'))
                if a.cmd=='handover-github':
                    def consent(proposal):
                        if not sys.stdin.isatty(): return False
                        print(json.dumps(proposal),file=sys.stderr)
                        return input('Type HANDOVER to create the isolated private branch: ')=='HANDOVER'
                    result=create_handover(adapter,a.repository,a.commit,license_path=a.license,confirm=confirm or consent)
                else:
                    result=verify_handover(adapter,_strict_json(_read_small(a.file)),license_path=a.license)
            elif a.cmd=='handover-diff':
                from .portable import compare_snapshots
                result=compare_snapshots(a.left,a.right,base=a.base,license_path=a.license)
            elif a.cmd in ('handover-text-preview','handover-text-import'):
                from .text_handover import preview, restore
                if a.cmd=='handover-text-preview': result=preview(a.file,license_path=a.license)
                else:
                    def consent(sha):
                        if not sys.stdin.isatty(): return False
                        return input(f'Type IMPORT {sha} to confirm: ')==f'IMPORT {sha}'
                    result=restore(service,a.file,a.job,expected_sha256=a.sha256,confirm=confirm or consent,license_path=a.license)
            elif a.cmd=='handover-text':
                from .text_handover import render
                def share_text():
                    if confirm: return confirm('HANDOVER-TEXT') is True
                    if not sys.stdin.isatty(): return False
                    print('Text includes original requirements and notes. Review private information before sharing.',file=sys.stderr)
                    return input('Type HANDOVER-TEXT to confirm: ') == 'HANDOVER-TEXT'
                result={'text':render(service,a.job,license_path=a.license,confirm=share_text)}
            elif a.cmd in ('checkpoint','checkpoints','compare','restore'):
                from .checkpoints import Checkpoints
                c=Checkpoints(service,a.license)
                def consent():
                    if confirm: return confirm(a.cmd.upper()) is True
                    if not sys.stdin.isatty(): return False
                    print('Snapshot may contain private source files. Restore creates a new job without prior approval.',file=sys.stderr)
                    return input(f'Type {a.cmd.upper()} to confirm: ') == a.cmd.upper()
                if a.cmd=='checkpoint': result=c.create(a.job,confirm=consent)
                elif a.cmd=='checkpoints': result={'checkpoints':c.list(a.job)}
                elif a.cmd=='compare': result=c.compare(a.job,a.left,a.right,base=a.base)
                else: result=c.restore(a.job,a.checkpoint,a.new_job,confirm=consent)
            elif a.cmd in ('export','import'):
                from .portable import export_snapshot, import_snapshot
                if a.cmd=='export':
                    def share():
                        if not sys.stdin.isatty(): return False
                        print('This archive includes original Markdown, planning, source, decisions, next action, assets and test evidence if present. Review for private information before sharing.',file=sys.stderr)
                        return input('Type EXPORT to confirm: ') == 'EXPORT'
                    result=export_snapshot(service,a.job,a.archive,license_path=a.license,confirm=(lambda:confirm('EXPORT')) if confirm else share)
                else:
                    result=import_snapshot(service,a.archive,a.job,license_path=a.license)
            elif a.cmd=='preview-change':
                result=service.preview_change(a.job,a.source_root,a.files,expected_revision=a.revision)
            elif a.cmd=='intake':
                d=service.import_documents(a.job,a.source_root,a.files,expected_revision=a.revision,expected_intake_sha256=a.preview_sha256)
                result={'revision':d['revision'],'documents':len(d['intake']['documents']),'production_authorized':False}
            elif a.cmd=='review':
                data=json.loads(a.review_file.read_text(encoding='utf-8'))
                if set(data)!={'items','tasks'}: raise ValueError('invalid review file')
                d=service.review(a.job,data['items'],data['tasks'],expected_revision=a.revision)
                result={'revision':d['revision'],'scope_sha256':scope_digest(d)}
            elif a.cmd=='approve':
                def prompt(digest):
                    if not sys.stdin.isatty(): return False
                    print('Review the following scope before approving:',file=sys.stderr)
                    data=service._read(service.store.directory(a.job))
                    print(json.dumps(data['review'],ensure_ascii=False,indent=2),file=sys.stderr)
                    print(json.dumps(data['tasks'],ensure_ascii=False,indent=2),file=sys.stderr)
                    return input(f'Type APPROVE {digest} to confirm: ') == f'APPROVE {digest}'
                d=approve(service,a.job,expected_revision=a.revision,expected_digest=a.scope,confirm=confirm or prompt)
                result={'revision':d['revision'],'scope_sha256':scope_digest(d),'scope_approved':True,'production_authorized':False}
            else:
                op={'status':'job.status','planning':'planning.status','progress':'job.progress','ledger':'job.ledger','submit-review':'job.review'}.get(a.cmd,('production.' if a.cmd in ('start','resume','revise') else 'job.')+a.cmd)
                req={'version':1,'request_id':uuid.uuid4().hex,'operation':op,'job_id':a.job}
                if a.cmd in ('pause','cancel','block','submit-review'): req.update(expected_revision=a.revision,reason=a.reason)
                if a.cmd in ('start','resume','revise'): req.update(expected_revision=a.revision,expected_scope=a.scope)
                try:
                    audit=AuditStore(root/'logs')
                except (ValueError,OSError,sqlite3.Error):
                    audit=None
                result=dispatch_logged(service,req,audit,authorize=lambda op,job:job==a.job,license_path=a.license)
                logged=True
        return _finish(root,a.cmd,result,logged=logged,human_language=a.human_language)
    except PermissionError:
        code='FORBIDDEN'
    except FileNotFoundError:
        code='NOT_FOUND'
    except (ValueError,KeyError,TypeError):
        code='INVALID_OR_CONFLICT'
    except (OSError,sqlite3.Error):
        code='IO_ERROR'
    except Exception:
        code='INTERNAL_ERROR'
    return _finish(root,a.cmd,{'ok':False,'error':{'code':code}},logged=logged,human_language=a.human_language)

if __name__=='__main__': raise SystemExit(main())
