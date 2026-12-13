"""Build a deterministic, manual-load AI Native DEVELOPMENT kit from one source."""
import argparse
import hashlib
import json
import os
import shutil
import tempfile
import sys
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from snowrealm_factory.host_profiles import profile, NAME, PROJECT_DIRS, UPLOADS
from snowrealm_factory.security_scan import CREDENTIAL
HOSTS = frozenset('chatgpt codex claude claude-code workbuddy cursor gemini-cli opencode codebuddy deepseek openclaw antigravity copilot cline other'.split())
DOCS = ('DELIVERY', 'COMMERCIAL-DOSSIER', 'FIRST-RUN', 'MOBILE-I18N', 'OPPORTUNITY-LAB', 'PRODUCT-CONTRACT',
        'USER-GUIDE', 'TROUBLESHOOTING', 'PRODUCT-ENGINEERING', 'ENGINEERING-CONTRACT', 'PRODUCT-MODES', 'PRODUCT-MODULES', 'INTERFACES', 'HOST-DELIVERY', 'HOST-ACCEPTANCE', 'PRODUCT-LIFECYCLE', 'QUALITY-LAB', 'REFERENCE-INTAKE', 'SAHP', 'TOKEN-EFFICIENCY')
MODULES = ('__init__ acceptance audit_store benchmark bootstrap browser_intake catalog change_impact checkpoints commercial_delivery commercial_workflow '
           'contracts core_cli delivery discovery economics engineering github_handover gui host_adapter host_manager mcp_registration mcp_stdio host_profiles host_probes host_setup intake_service interaction '
           'job_state job_store licensing locales navigation onboarding operations opportunity paired_capture planning_gate '
           'portable presentation product_artifacts product_blueprint product_locales production_modes production_gate protocol python_runtime quality quality_score quality_workflow reference_intake '
           'release research_store research_tools rights_review security_scan static_contract tasks test_capture text_handover workbench').split()


def _read(root, name):
    p = root
    for part in Path(name).parts:
        p = p / part
        if p.is_symlink():
            raise ValueError('symlink source')
    if not p.is_file():
        raise ValueError('required source missing: ' + name)
    with p.open('rb') as f:
        raw = f.read(1048577)
    if len(raw) > 1048576:
        raise ValueError('source exceeds limit')
    text=raw.decode('utf-8')
    if '\x00' in text or CREDENTIAL.search(text): raise ValueError('possible restricted source')
    return raw


def build(host, output, *, root=ROOT, mode='files'):
    if host not in HOSTS or mode not in ('files', 'text'):
        raise ValueError('unsupported host or mode')
    root = Path(root).resolve()
    output = Path(output)
    if output.is_symlink(): raise ValueError('unsafe output')
    output=output.resolve()
    if output.is_relative_to(root) or not output.name.endswith('-DEVELOPMENT.zip'):
        raise ValueError('output must be external and labeled DEVELOPMENT')
    names = ['README.md', 'SKILL.md'] + ['docs/' + d + '.md' for d in DOCS]
    if mode == 'files':
        names += ['pyproject.toml', 'packaging/requirements-runtime-linux-py313.lock', 'packaging/requirements-runtime.lock', 'packaging/requirements-build-backend.lock'] + ['src/snowrealm_factory/' + m + '.py' for m in MODULES]
    names += ['tools/community-skill-packager.html']
    files = {name: _read(root, name) for name in names}
    start = ('# SnowRealm Skill Factory - development kit\n\n'
             f'Target host: {host}. Delivery mode: {mode}.\n\n'
             'Manual file loading only. Native installation and activation have NOT been verified. '
             'Read SKILL.md first and select the language before checking actual host tools. '
             'Never infer execution capability from a device or host name. '
             'No license, issuer trust anchor, paid assets, customer data or release authorization is included. '
             'Use the available host file tools or the text fallback; do not run untrusted scripts automatically.\n')
    files['START.md'] = start.encode('utf-8')
    files['host-profile.json']=json.dumps(profile(host),sort_keys=True,ensure_ascii=False,indent=2).encode('utf-8')
    if mode == 'text':
        files['START-TEXT.md'] = (start + '\nLoad only the current task resource separately; do not paste every document.\n\n' +
            '## Reference: SKILL.md\n\n' + files['SKILL.md'].decode('utf-8')).encode('utf-8')
    manifest = {'protocol': 'SRF-HOST-KIT/1', 'host': host, 'mode': mode,
                'status': 'DEVELOPMENT', 'host_acceptance': 'NOT_RUN', 'release_authorized': False,
                'files': {name: {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw)}
                          for name, raw in sorted(files.items())}}
    files['manifest.json'] = json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2).encode('utf-8')
    with output.open('xb') as f:
        try:
            with zipfile.ZipFile(f, 'w', compression=zipfile.ZIP_STORED) as archive:
                for name, raw in sorted(files.items()):
                    archive.writestr(zipfile.ZipInfo(name), raw)
        except BaseException:
            f.close()
            output.unlink(missing_ok=True)
            raise
    return {**manifest, 'archive_sha256': hashlib.sha256(output.read_bytes()).hexdigest()}


def _native_payload(host,root):
    """Only known local skill resources. Never reads customer/workspace files."""
    settings=profile(host)
    if host not in PROJECT_DIRS and host not in UPLOADS:
        raise ValueError('native format not documented; use files or text mode')
    # For uploaded skills ship instructions and resources, without Python
    # runtime. A user may separately choose the reviewed file kit.
    names=['README.md','SKILL.md']+['docs/'+d+'.md' for d in DOCS]
    if host in PROJECT_DIRS:
        names+=['pyproject.toml','packaging/requirements-runtime.lock',
                'packaging/requirements-build-backend.lock']+['src/snowrealm_factory/'+m+'.py' for m in MODULES]
    files={name:_read(root,name) for name in names}
    entry=files['SKILL.md'].decode()
    if not entry.startswith('---\nname: '+NAME+'\n') or len(files['SKILL.md'])>6144:
        raise ValueError('invalid or oversized common skill entry')
    # OpenClaw's authoring guide recommends a concise single-line discovery
    # description. Keep the shared entry body identical; adapt metadata only.
    if host=='openclaw':
        lines=entry.splitlines(keepends=True)
        if not lines[2].startswith('description: '): raise ValueError('missing skill description')
        lines[2]='description: Research, create, audit, price, package and maintain Skill products. Use for independent market research, product engineering or handover.\n'
        files['SKILL.md']=''.join(lines).encode('utf-8')
    if len(files['SKILL.md'])>6144: raise ValueError('oversized host skill entry')
    files['host-profile.json']=json.dumps(settings,sort_keys=True,ensure_ascii=False,indent=2).encode()
    files['START.md']=(
        '# Development skill — '+host+'\n\n'
        'Review SKILL.md and docs/HOST-DELIVERY.md. Explicitly select a language and scope. '
        'Installation, triggering and tool availability have not been verified for your account. '
        'Do not assume script, network, file or paid API access. Do not publish this development package. '
        'No production key, customer data, automatic hook, shell startup or upload instruction is included.\n'
    ).encode()
    files['manifest.json']=json.dumps({'protocol':'SRF-NATIVE-CANDIDATE/1','host':host,
        'status':'DEVELOPMENT','host_acceptance':'NOT_RUN','release_authorized':False,
        'files':{n:{'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)} for n,b in sorted(files.items())}},
        ensure_ascii=False,sort_keys=True,indent=2).encode()
    return files


def _validate_payload(files,host):
    if not isinstance(files,dict) or 'manifest.json' not in files: raise ValueError('missing manifest')
    manifest=json.loads(files['manifest.json'])
    if (manifest.get('protocol')!='SRF-NATIVE-CANDIDATE/1' or manifest.get('host')!=host
            or manifest.get('status')!='DEVELOPMENT' or manifest.get('host_acceptance')!='NOT_RUN'
            or manifest.get('release_authorized') is not False):
        raise ValueError('invalid development manifest')
    expected={n:{'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)} for n,b in sorted(files.items()) if n!='manifest.json'}
    if manifest.get('files')!=expected: raise ValueError('payload hash mismatch')
    if 'SKILL.md' not in expected or not files['SKILL.md'].startswith(('---\\nname: '+NAME+'\\n').replace('\\n','\n').encode()):
        raise ValueError('invalid skill entry')
    return manifest


def stage_upload(host,parent,*,confirm,root=ROOT):
    """Create a reviewed upload folder, not a provider upload or activation."""
    if host not in UPLOADS: raise ValueError('upload staging unsupported')
    parent=Path(parent)
    if parent.is_symlink() or not parent.is_dir(): raise ValueError('select a real staging directory')
    parent=parent.resolve();root=Path(root).resolve()
    if parent==root or parent.is_relative_to(root): raise ValueError('use a separate staging directory')
    target=parent/NAME
    if target.exists() or target.is_symlink(): raise FileExistsError('staging folder exists')
    files=_native_payload(host,root);_validate_payload(files,host)
    proposal={'host':host,'destination':str(target),'manifest_sha256':hashlib.sha256(files['manifest.json']).hexdigest(),'create_only':True}
    if not callable(confirm) or confirm(dict(proposal)) is not True: raise PermissionError('staging confirmation required')
    if target.exists() or target.is_symlink() or parent.is_symlink() or _native_payload(host,root)!=files:
        raise ValueError('staging source or destination changed')
    target.mkdir()
    for name,raw in files.items():
        path=target/name;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as stream:stream.write(raw)
    _validate_payload({n:(target/n).read_bytes() for n in files},host)
    return {**proposal,'status':'FILES_PLACED','upload_status':'NOT_RUN','host_acceptance':'NOT_RUN','release_authorized':False}


def build_portable_upload(host,output,*,root=ROOT):
    """Standard self-contained skill archive; not a provider-specific manifest.

    WorkBuddy documents OpenClaw-community package compatibility; ChatGPT
    documents upload/editor, but its exact upload envelope is not established.
    Internal QA manifests deliberately remain outside the upload.
    """
    if host not in UPLOADS: raise ValueError('portable upload route unsupported')
    root=Path(root).resolve();output=Path(output)
    if output.is_symlink():raise ValueError('unsafe output')
    output=output.resolve()
    if output.is_relative_to(root) or not output.name.endswith('-DEVELOPMENT.zip'):
        raise ValueError('external DEVELOPMENT zip required')
    files={name:_read(root,name) for name in ['README.md','SKILL.md']+['docs/'+d+'.md' for d in DOCS]}
    entry=files['SKILL.md'].decode('utf-8')
    if not entry.startswith('---\nname: '+NAME+'\n') or len(files['SKILL.md'])>6144:
        raise ValueError('invalid shared skill entry')
    if host=='workbuddy':
        lines=entry.splitlines(keepends=True)
        lines[2]='description: Research, create, audit, price, package and maintain Skill products. Use for independent market research, product engineering or handover.\n'
        files['SKILL.md']=''.join(lines).encode()
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/'candidate.zip'
        with zipfile.ZipFile(stage,'x',compression=zipfile.ZIP_STORED) as z:
            for name,raw in sorted(files.items()):
                z.writestr(zipfile.ZipInfo(NAME+'/'+name),raw)
        with zipfile.ZipFile(stage) as z:
            if z.testzip() or set(z.namelist())!={NAME+'/'+n for n in files}:raise ValueError('invalid portable archive')
            if any(z.read(NAME+'/'+n)!=raw for n,raw in files.items()):raise ValueError('archive readback mismatch')
        os.link(stage,output)
    return {**profile(host),'status':'DEVELOPMENT','archive_layout':'STANDARD_NAMED_FOLDER',
            'archive_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),
            'files':{n:{'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)} for n,b in sorted(files.items())},
            'upload_status':'NOT_RUN','release_authorized':False}


def build_native(host,output,*,root=ROOT):
    """Generate a deterministic host candidate, not a host installation."""
    root=Path(root).resolve()
    output=Path(output)
    if output.is_symlink(): raise ValueError('unsafe output')
    output=output.resolve()
    if output.is_relative_to(root) or not output.name.endswith('-DEVELOPMENT.zip'):
        raise ValueError('output must be external and labeled DEVELOPMENT')
    files=_native_payload(host,root)
    _validate_payload(files,host)
    prefix=NAME+'/' if host=='claude' or host in PROJECT_DIRS else ''
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/'candidate.zip'
        with zipfile.ZipFile(stage,'x',compression=zipfile.ZIP_STORED) as z:
            for name,raw in sorted(files.items()): z.writestr(zipfile.ZipInfo(prefix+name),raw)
        with zipfile.ZipFile(stage) as z:
            if z.testzip() is not None or set(z.namelist())!={prefix+n for n in files}:
                raise ValueError('candidate archive verification failed')
            if any(z.read(prefix+n)!=raw for n,raw in files.items()):
                raise ValueError('candidate bytes changed')
        os.link(stage,output)
    return {**profile(host),'status':'DEVELOPMENT','archive_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),
            'archive_layout':'NAMED_FOLDER' if prefix else 'ROOT_SKILL_CANDIDATE','release_authorized':False}


def install_project(host,project,*,confirm,root=ROOT,user_scope=False):
    """Explicit create-only installation into a selected local project.

    Generates from the trusted reviewed source, not an imported archive. This
    verifies placement of files, not an actual agent discovery/trigger.
    """
    if host not in PROJECT_DIRS: raise ValueError('project installation unsupported')
    original=Path(project)
    if original.is_symlink() or not original.is_dir(): raise ValueError('select a real project directory')
    project=original.resolve();root=Path(root).resolve()
    if project==root or project.is_relative_to(root): raise ValueError('use a separate project')
    if user_scope and host not in ('codex','claude-code'):
        raise ValueError('unsupported user scope')
    parts=({'codex':'.agents/skills','claude-code':'.claude/skills'}[host] if user_scope else PROJECT_DIRS[host]).split('/')+[NAME]
    def checked():
        path=project
        if path.is_symlink() or not path.is_dir(): raise ValueError('project changed')
        for part in parts:
            path=path/part
            if path.is_symlink() or (path.exists() and not path.is_dir()):
                raise ValueError('unsafe installation path')
        if path.exists(): raise FileExistsError('skill already installed; no overwrite')
        return path
    destination=checked()
    files=_native_payload(host,root)
    manifest_sha=hashlib.sha256(files['manifest.json']).hexdigest()
    proposal={'host':host,'destination':str(destination),'manifest_sha256':manifest_sha,'create_only':True,'scope':'user' if user_scope else 'project'}
    if not callable(confirm) or confirm(dict(proposal)) is not True: raise PermissionError('installation confirmation required')
    if checked()!=destination or _native_payload(host,root)!=files: raise ValueError('installation source changed')
    parent=destination.parent
    parent.mkdir(parents=True,exist_ok=True)
    # Cooperating installer lock; never delete existing skill directories.
    lock=parent/('.'+NAME+'.install-lock')
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    identity=os.fstat(fd)
    try:
        with tempfile.TemporaryDirectory(prefix='.srf-install-',dir=parent) as tmp:
            stage=Path(tmp)/NAME;stage.mkdir()
            for name,raw in files.items():
                target=stage/name;target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(raw)
            if checked()!=destination: raise ValueError('destination changed')
            # Reserve final directory atomically; move only own staged bytes.
            destination.mkdir()
            try:
                for path in sorted(stage.iterdir()): shutil.move(str(path),str(destination/path.name))
                if any((destination/n).read_bytes()!=raw for n,raw in files.items()):
                    raise ValueError('installed bytes changed')
            except BaseException:
                # Keep partial directory for inspection; never erase another
                # process's data or retry over a conflicting installation.
                raise
    finally:
        os.close(fd)
        try:
            current=lock.lstat()
            if (current.st_dev,current.st_ino)==(identity.st_dev,identity.st_ino): lock.unlink()
        except FileNotFoundError: pass
    return {**proposal,'status':'FILES_PLACED','host_acceptance':'NOT_RUN',
            'installation_status':'FILES_PLACED','trigger_status':'NOT_RUN','release_authorized':False}


def user_status(host, home, *, root=ROOT):
    """Inspect only the managed user skill directory; never follow symlinks."""
    folders={'codex':'.agents','claude-code':'.claude'}
    if host not in folders: raise ValueError('unsupported user scope')
    path=Path(home)
    for part in (folders[host],'skills',NAME):
        if path.is_symlink() or not path.is_dir():
            return {'host':host,'status':'CONFLICT' if path.exists() or path.is_symlink() else 'ABSENT'}
        path=path/part
    result={'host':host,'destination':str(path),'host_acceptance':'NOT_RUN'}
    if path.is_symlink(): return {**result,'status':'CONFLICT'}
    if not path.exists(): return {**result,'status':'ABSENT'}
    if not path.is_dir(): return {**result,'status':'CONFLICT'}
    expected=_native_payload(host,Path(root))
    actual={}
    for item in path.rglob('*'):
        if item.is_symlink(): return {**result,'status':'CONFLICT'}
        if item.is_file():
            name=item.relative_to(path).as_posix()
            if name not in expected or item.stat().st_size!=len(expected[name]):
                return {**result,'status':'CONFLICT'}
            actual[name]=item.read_bytes()
        elif not item.is_dir(): return {**result,'status':'CONFLICT'}
    return {**result,'status':'CURRENT' if actual==expected else 'CONFLICT'}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('host', choices=sorted(HOSTS))
    p.add_argument('output', type=Path)
    p.add_argument('--mode', choices=['files', 'text','native','install-project','install-user','user-status','stage-upload','portable-upload'], default='files')
    args = p.parse_args()
    if args.mode=='user-status':
        if args.output.resolve()!=Path.home().resolve(): raise ValueError('select current user home')
        result=user_status(args.host,args.output)
    elif args.mode in ('install-project','install-user','stage-upload'):
        def consent(proposal):
            if not sys.stdin.isatty(): return False
            print(json.dumps(proposal,ensure_ascii=False,indent=2),file=sys.stderr)
            return input('Type INSTALL to create the reviewed local skill folder: ')=='INSTALL'
        if args.mode=='install-user':
            if args.output.resolve()!=Path.home().resolve(): raise ValueError('select current user home')
            result=install_project(args.host,args.output,confirm=consent,user_scope=True)
        else:
            result=(install_project if args.mode=='install-project' else stage_upload)(args.host,args.output,confirm=consent)
    else:
        if args.mode=='portable-upload':result=build_portable_upload(args.host,args.output)
        else:result=build_native(args.host,args.output) if args.mode=='native' else build(args.host,args.output,mode=args.mode)
    print(json.dumps(result,ensure_ascii=False,indent=2))
