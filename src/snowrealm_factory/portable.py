"""SAHP/3 artifact snapshots with SAHP/2 import compatibility. Imported data never grants execution authority."""
import hashlib
import json
import os
import stat
import tempfile
import zipfile
import unicodedata
from pathlib import Path
from . import licensing
import re
SECRET = re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|(?:sk-[A-Za-z0-9_-]{24,}|ghp_[A-Za-z0-9]{30,})')
from .contracts import validate_record
from .reference_intake import validate_review
from .tasks import validate

LIMIT = 8 * 1024 * 1024
ARTIFACT_ROOTS = {"source", "references", "scripts", "assets", "tests", "evidence"}
MAX_ENTRIES = 512
OPTIONAL_TEXT = {"decisions.md", "next-action.md"}
NAMES = {'manifest.json', 'lifecycle.json', 'planning.json'}


def _encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True).encode('utf-8')


def _strict_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('duplicate snapshot JSON key')
            result[key] = value
        return result
    def reject_constant(value):
        raise ValueError('non-finite snapshot JSON number')
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique,
                      parse_constant=reject_constant)


def _bounded_read(archive, name, remaining):
    if remaining < 0:
        raise ValueError('snapshot too large')
    with archive.open(name) as stream:
        raw = stream.read(remaining + 1)
    if len(raw) > remaining:
        raise ValueError('snapshot too large')
    return raw


def _check_plan(plan):
    if not isinstance(plan, dict) or plan.get('schema_version') != 1 or type(plan.get('revision')) is not int or plan['revision'] < 0:
        raise ValueError('invalid planning record')
    intake = plan['intake']
    if intake.get('schema_version') != 1 or not isinstance(intake.get('documents'), list):
        raise ValueError('invalid intake')
    docs = intake['documents']
    if not 1 <= len(docs) <= 32:
        raise ValueError('invalid document count')
    ids = set()
    for d in docs:
        if d['source_id'] in ids or not isinstance(d['content'], str) or d['line_count'] != len(d['content'].splitlines()):
            raise ValueError('invalid document')
        ids.add(d['source_id'])
    validate(plan['tasks'])
    if plan['review'] is not None:
        validate_review(intake, plan['review']['items'])
    return plan


def _artifact_name(name):
    if name in OPTIONAL_TEXT: return True
    parts = name.split('/')
    if len(parts) < 2 or parts[0] not in ARTIFACT_ROOTS: return False
    reserved = {'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))}
    for part in parts:
        if not part or part.startswith('.') or part != part.strip() or part.endswith('.') or len(part.encode('utf-8')) > 200:
            return False
        if any(c in '<>:"\\|?*' or unicodedata.category(c).startswith('C') for c in part): return False
        if part != unicodedata.normalize('NFC',part): return False
        if part.split('.')[0].upper() in reserved: return False
        if part.lower() in {'license.json','credentials.json','token.json','id_rsa','id_ed25519','__pycache__','node_modules'}: return False
        if part.lower().endswith(('.pem','.key','.p12','.pfx','.pyc')): return False
    return True


def _validate_names(names):
    folded = {}
    files = set(names)
    for name in files:
        if name not in NAMES | {'HANDOVER.md'} and not _artifact_name(name): raise ValueError('unsafe artifact name')
        parts = name.split('/')
        for i in range(1,len(parts)+1):
            prefix = '/'.join(parts[:i]); key = prefix.casefold()
            if key in folded and folded[key] != prefix: raise ValueError('case-insensitive name collision')
            folded[key] = prefix
            if i < len(parts) and prefix in files: raise ValueError('file/directory collision')


def _collect_artifacts(directory):
    payload = {}; total = 0
    def add(p, name):
        nonlocal total
        if p.is_symlink() or not p.is_file() or not _artifact_name(name): raise ValueError('unsafe artifact')
        if name in payload: raise ValueError('normalized name collision')
        with p.open('rb') as f: raw = f.read(LIMIT + 1)
        total += len(raw)
        if total > LIMIT or len(payload) >= MAX_ENTRIES-4: raise ValueError('artifact limit')
        if SECRET.search(raw.decode('utf-8',errors='ignore')): raise ValueError('possible secret in artifact')
        payload[name] = raw
    for name in sorted(OPTIONAL_TEXT):
        p = directory / name
        if p.exists() or p.is_symlink(): add(p,name)
    for root in sorted(ARTIFACT_ROOTS):
        base = directory / root
        if base.is_symlink(): raise ValueError('unsafe artifact root')
        if not base.exists(): continue
        if not base.is_dir(): raise ValueError('invalid artifact root')
        for p in sorted(base.rglob('*')):
            if p.is_symlink(): raise ValueError('symlink artifact')
            name = unicodedata.normalize('NFC',p.relative_to(directory).as_posix())
            if not _artifact_name(name): raise ValueError('unsafe artifact name')
            if p.is_dir(): continue
            add(p,name)
    _validate_names(payload)
    return payload


def _handover(state, plan):
    pending = [t['id'] for t in plan['tasks'] if t['status'] not in {'PASS','N/A'}]
    recheck = [t['id'] for t in plan['tasks'] if t['status'] in {'PASS','N/A'}]
    return ('# Handover (untrusted reference)\n\n'
            'Original job: '+state['job_id']+'\n'
            'Pending task IDs: '+(', '.join(pending) or 'none recorded')+'\n'
            'Recheck on import: '+(', '.join(recheck) or 'none recorded')+'\n\n'
            'Read planning.json, decisions.md and next-action.md if present, and inspect source and evidence. Recheck host permissions, '
            'scope approval and license. Imported evidence is historical, not a verified PASS. '
            'Do not execute imported scripts automatically.\n').encode('utf-8')


def export_snapshot(service, job_id, output, *, license_path=None, confirm=None):
    licensing.require('handover', license_path)
    directory = service.store.directory(job_id)
    output = Path(output).resolve()
    if output.is_relative_to(directory):
        raise ValueError('output must be outside job')
    if not callable(confirm) or confirm() is not True:
        raise PermissionError('confirm document sharing first')
    with service.store.locked(directory):
        state = service.store.read(job_id)
        plan = _check_plan(service._read(directory))
        # No approval or execution authority travels in a snapshot.
        plan = {**plan, 'approval': None, 'production_authorized': False}
        state = {k:v for k,v in state.items() if k not in {'reason','updated_at'}}
        payload = {'lifecycle.json': _encode(state), 'planning.json': _encode(plan)}
        payload.update(_collect_artifacts(directory))
        payload['HANDOVER.md'] = _handover(state, plan)
    _validate_names(payload)
    if any(SECRET.search(b.decode('utf-8', errors='ignore')) for b in payload.values()):
        raise ValueError('possible secret in snapshot')
    if sum(map(len, payload.values())) > LIMIT:
        raise ValueError('snapshot too large')
    manifest = {'protocol':'SAHP/3','files':{n:hashlib.sha256(b).hexdigest() for n,b in payload.items()}}
    with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_STORED) as z:
        z.writestr('manifest.json', _encode(manifest))
        for n,b in payload.items(): z.writestr(n,b)
    return manifest


def _read_snapshot(archive):
    if Path(archive).stat().st_size > LIMIT + 1024 * 1024:
        raise ValueError('archive too large')
    with zipfile.ZipFile(archive) as z:
        infos = z.infolist()
        names = {i.filename for i in infos}
        if not NAMES <= names or len(infos) != len(names) or len(infos) > MAX_ENTRIES:
            raise ValueError('unexpected or duplicate entries')
        _validate_names(names)
        if sum(i.file_size for i in infos) > LIMIT + 1024 * 1024:
            raise ValueError('expanded archive too large')
        if any(i.orig_filename != i.filename or i.is_dir() or stat.S_IFMT(i.external_attr >> 16) not in (0,stat.S_IFREG) or i.flag_bits & 1 or i.compress_type not in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED) for i in infos):
            raise ValueError('unsafe archive entry')
        manifest = _strict_json(_bounded_read(z, 'manifest.json', 1024 * 1024))
        if set(manifest) != {'protocol','files'} or set(manifest['files']) != names - {'manifest.json'}:
            raise ValueError('invalid manifest')
        if manifest['protocol'] == 'SAHP/2' and names != NAMES: raise ValueError('invalid legacy snapshot')
        if manifest['protocol'] not in {'SAHP/2','SAHP/3'} or (manifest['protocol']=='SAHP/3' and 'HANDOVER.md' not in names):
            raise ValueError('invalid manifest')
        records = {}; total = 0
        for name, digest in manifest['files'].items():
            raw = _bounded_read(z, name, LIMIT - total); total += len(raw)
            if total > LIMIT: raise ValueError('snapshot too large')
            if hashlib.sha256(raw).hexdigest() != digest:
                raise ValueError('checksum mismatch')
            if SECRET.search(raw.decode('utf-8',errors='ignore')):
                raise ValueError('possible secret in snapshot')
            records[name] = _strict_json(raw) if name in NAMES else raw
    validate_record('state', records['lifecycle.json'])
    _check_plan(records['planning.json'])
    return records


def read_snapshot(archive):
    try:
        return _read_snapshot(archive)
    except (zipfile.BadZipFile, KeyError, TypeError, AttributeError, NotImplementedError, RuntimeError) as exc:
        raise ValueError('invalid snapshot') from exc


def import_snapshot(service, archive, job_id, *, license_path=None):
    licensing.require('handover', license_path)
    records = read_snapshot(archive)
    destination = service.store.directory(job_id)
    if destination.exists(): raise FileExistsError('job already exists')
    state = {'schema_version':1,'job_id':job_id,'status':'QUEUED','revision':0}
    old = records['planning.json']
    tasks = []
    for t in old['tasks']:
        t = dict(t)
        if t['status'] in {'PASS','N/A'}: t['status'] = 'REVIEW'
        elif t['status'] in {'IN_PROGRESS','TESTING'}: t['status'] = 'TODO'
        t.pop('evidence',None)
        tasks.append(t)
    plan = {'schema_version':1,'revision':0,'intake':{**old['intake'],'production_authorized':False},'review':({**old['review'],'production_authorized':False} if old['review'] else None),
            'tasks':tasks,'approval':None,'production_authorized':False}
    # Retain historical task evidence separately; it never authorizes execution.
    history = _encode({'original_job':records['lifecycle.json']['job_id'], 'tasks':old['tasks'], 'trusted':False})
    history_name = 'evidence/imported-' + hashlib.sha256(history).hexdigest() + '.json'
    if history_name in records and records[history_name] != history: raise ValueError('history collision')
    records[history_name] = history
    # Rebuild the trusted-format summary rather than treating an incoming note as an instruction.
    records['HANDOVER.md'] = _handover(records['lifecycle.json'], old)
    _validate_names(records)
    # Original archive remains with the caller; no imported evidence is trusted.
    with tempfile.TemporaryDirectory(dir=service.store.root) as tmp:
        stage = Path(tmp)/'staged'; stage.mkdir()
        service.store._write(stage,state)
        service._save(stage,plan)
        # Imported files are inert; never import executable permissions.
        for name, raw in records.items():
            if name in NAMES: continue
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        # mkdir reserves the name; never overwrite another job.
        destination.mkdir(exist_ok=False)
        try:
            for entry in stage.iterdir():
                os.replace(entry,destination/entry.name)
        except BaseException:
            import shutil
            shutil.rmtree(destination)
            raise
    return state
