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
from .security_scan import CREDENTIAL as SECRET
from .contracts import validate_record
from .reference_intake import validate_review
from .tasks import validate
from .locales import choose
from .bootstrap import preferences

LIMIT = 8 * 1024 * 1024
ARTIFACT_ROOTS = {"source", "references", "scripts", "assets", "tests", "evidence"}
MAX_ENTRIES = 512
OPTIONAL_TEXT = {"decisions.md", "next-action.md", "handover-context.json"}
LANGUAGE_KEYS = ('language','conversation_language','research_language','product_language','documentation_language')
PRIVATE_PARTS = frozenset({'private','private-data','private_data','customer-data','customer_data',
                           'personal-data','personal_data','credentials','secrets','tokens','profiles',
                           'license.json','credentials.json','token.json','id_rsa','id_ed25519',
                           '__pycache__','node_modules'})
PRIVATE_SUFFIXES = ('.pem','.key','.p12','.pfx','.pyc','.db','.sqlite','.sqlite3',
                    '.zip','.7z','.rar','.tar','.gz','.bak')
PRIVATE_MARKER = re.compile(r'(?im)^\s*(?:<!--\s*)?SRF[-_]PRIVATE(?:\s*[:>]|[\s-]*$)')
ASSIGNED_SECRET = re.compile(r'''(?ix)\b(?:api[_-]?key|access[_-]?token|client[_-]?secret|password)\s*["']?\s*[:=]\s*["']([^\s"'<>]{12,})["']''')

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


def _private_part(part):
    value = unicodedata.normalize('NFC',part).casefold()
    return value in PRIVATE_PARTS or value.startswith('.') or value.endswith(PRIVATE_SUFFIXES)


def _check_private_text(raw):
    # Refuse known opaque containers even if the filename has been disguised.
    if isinstance(raw,bytes) and raw.startswith((b'PK\x03\x04',b'PK\x05\x06',b'SQLite format 3\x00',b'\x1f\x8b',b'7z\xbc\xaf\x27\x1c',b'Rar!\x1a\x07')):
        raise ValueError('opaque archive or database cannot be shared')
    text = raw.decode('utf-8', errors='ignore') if isinstance(raw,bytes) else raw
    if SECRET.search(text) or PRIVATE_MARKER.search(text) or ASSIGNED_SECRET.search(text):
        raise ValueError('possible secret or private content in handover')


def _check_private_values(value):
    if isinstance(value,dict):
        for k,v in value.items():
            _check_private_text(k)
            _check_private_values(v)
    elif isinstance(value,list):
        for item in value: _check_private_values(item)
    elif isinstance(value,str): _check_private_text(value)


def _safe_document_path(path):
    if not isinstance(path,str) or not path.lower().endswith('.md'):
        raise ValueError('invalid shared document path')
    if not _artifact_name('references/'+path):
        raise ValueError('private or unsafe shared document path')
    return path


def _context(raw):
    if not isinstance(raw,dict) or set(raw)!={'protocol','languages','requires_confirmation'}:
        raise ValueError('invalid handover context')
    if raw['protocol']!='SRF-HANDOVER-CONTEXT/1' or raw['requires_confirmation'] is not True:
        raise ValueError('invalid handover context authority')
    if not isinstance(raw['languages'],dict) or set(raw['languages'])!=set(LANGUAGE_KEYS):
        raise ValueError('invalid handover languages')
    for value in raw['languages'].values(): choose(value)
    return raw


def _read_small(path, limit=65536):
    if path.is_symlink() or not path.is_file():
        raise ValueError('unsafe handover file')
    with path.open('rb') as stream: raw=stream.read(limit+1)
    if len(raw)>limit: raise ValueError('handover file too large')
    return raw


def _language_context(service,directory):
    previous=directory/'handover-context.json'
    if previous.exists() or previous.is_symlink():
        return _context(_strict_json(_read_small(previous)))
    folder=service.store.root.parent/'profiles'
    path=folder/'preferences.json'
    if folder.is_symlink(): raise ValueError('unsafe preferences folder')
    if not path.exists() and not path.is_symlink(): return None
    value=preferences(_strict_json(_read_small(path)))
    if not value['language_confirmed']: return None
    return _context({'protocol':'SRF-HANDOVER-CONTEXT/1',
                     'languages':{k:value[k] for k in LANGUAGE_KEYS},
                     'requires_confirmation':True})


def _check_plan(plan):
    if not isinstance(plan, dict) or plan.get('schema_version') != 1 or type(plan.get('revision')) is not int or plan['revision'] < 0:
        raise ValueError('invalid planning record')
    intake = plan['intake']
    if intake.get('schema_version') != 1 or not isinstance(intake.get('documents'), list):
        raise ValueError('invalid intake')
    docs = intake['documents']
    if not 1 <= len(docs) <= 32:
        raise ValueError('invalid document count')
    if set(plan)!={'schema_version','revision','intake','review','tasks','approval','production_authorized'}:
        raise ValueError('unexpected planning fields')
    if set(intake)!={'schema_version','mode','documents','status','production_authorized'}:
        raise ValueError('unexpected intake fields')
    if intake['mode']!='REFERENCE_INTAKE' or intake['status']!='REVIEW_REQUIRED':
        raise ValueError('invalid intake state')
    ids=set();paths=set()
    for d in docs:
        if not isinstance(d,dict) or set(d)!={'source_id','path','sha256','line_count','content'}:
            raise ValueError('unexpected document fields')
        name=_safe_document_path(d['path']).casefold()
        if (not isinstance(d['source_id'],str) or not re.fullmatch(r'D[0-9]{3,}',d['source_id'])
                or d['source_id'] in ids or name in paths or not isinstance(d['content'],str)
                or not d['content'].strip() or '\x00' in d['content']
                or type(d['line_count']) is not int or d['line_count']!=len(d['content'].splitlines())
                or not isinstance(d['sha256'],str) or not re.fullmatch(r'[a-f0-9]{64}',d['sha256'])):
            raise ValueError('invalid document')
        raw=d['content'].encode('utf-8')
        if d['sha256'] not in {hashlib.sha256(raw).hexdigest(),hashlib.sha256(b'\xef\xbb\xbf'+raw).hexdigest()}:
            raise ValueError('document content digest mismatch')
        ids.add(d['source_id']);paths.add(name)
    if plan['review'] is not None:
        required={'schema_version','items','status','production_authorized'}
        if not required<=set(plan['review']) or set(plan['review'])-required-{'product_blueprint'}:
            raise ValueError('unexpected review fields')
        for item in plan['review']['items']:
            if not isinstance(item,dict) or set(item)-{'id','kind','text','sources'}:
                raise ValueError('unexpected review item fields')
            for source in item.get('sources',[]):
                if set(source)!={'source_id','start_line','end_line'}: raise ValueError('unexpected source fields')
    _check_private_values(plan)
    validate(plan['tasks'])
    if plan['review'] is not None:
        validate_review(intake, plan['review']['items'])
        blueprint=plan['review'].get('product_blueprint') or {}
        if 'engineering' in blueprint:
            from .product_blueprint import compile_plan
            compile_plan(intake,{**blueprint,'items':plan['review']['items']})
    return plan


def _artifact_name(name):
    if name in OPTIONAL_TEXT: return True
    parts = name.split('/')
    if len(parts) < 2 or parts[0] not in ARTIFACT_ROOTS: return False
    reserved = {'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))}
    for part in parts:
        if SECRET.search(part): return False
        if not part or part.startswith('.') or part != part.strip() or part.endswith('.') or len(part.encode('utf-8')) > 200:
            return False
        if any(c in '<>:"\\|?*' or unicodedata.category(c).startswith('C') for c in part): return False
        if part != unicodedata.normalize('NFC',part): return False
        if part.split('.')[0].upper() in reserved: return False
        if _private_part(part): return False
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
        _check_private_text(raw)
        payload[name] = raw
    for name in sorted(OPTIONAL_TEXT-{'handover-context.json'}):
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
    output = Path(output)
    if output.is_symlink(): raise ValueError('unsafe snapshot output')
    output = output.resolve()
    if output.is_relative_to(directory):
        raise ValueError('output must be outside job')
    if not callable(confirm) or confirm() is not True:
        raise PermissionError('confirm document sharing first')
    licensing.require('handover',license_path)
    with service.store.locked(directory):
        state = service.store.read(job_id)
        plan = _check_plan(service._read(directory))
        # No approval or execution authority travels in a snapshot.
        plan = {**plan, 'approval': None, 'production_authorized': False,
                'intake':{**plan['intake'],'production_authorized':False},
                'review':{**plan['review'],'production_authorized':False} if plan['review'] else None}
        state = {k:v for k,v in state.items() if k not in {'reason','updated_at'}}
        payload = {'lifecycle.json': _encode(state), 'planning.json': _encode(plan)}
        payload.update(_collect_artifacts(directory))
        context=_language_context(service,directory)
        if context is not None: payload['handover-context.json']=_encode(context)
        payload['HANDOVER.md'] = _handover(state, plan)
    _validate_names(payload)
    for raw in payload.values(): _check_private_text(raw)
    if sum(map(len, payload.values())) > LIMIT:
        raise ValueError('snapshot too large')
    manifest = {'protocol':'SAHP/3','files':{n:hashlib.sha256(b).hexdigest() for n,b in payload.items()}}
    if output.exists() or output.is_symlink(): raise FileExistsError('snapshot already exists')
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/'snapshot.zip'
        with zipfile.ZipFile(stage,'x',compression=zipfile.ZIP_STORED) as z:
            z.writestr('manifest.json',_encode(manifest))
            for n,b in payload.items(): z.writestr(n,b)
        read_snapshot(stage)
        # Windows FlushFileBuffers requires a writable file handle.
        with stage.open('r+b') as stream: os.fsync(stream.fileno())
        os.link(stage,output)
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
            _check_private_text(raw)
            records[name] = _strict_json(raw) if name in NAMES else raw
    validate_record('state', records['lifecycle.json'])
    _check_plan(records['planning.json'])
    if 'handover-context.json' in records: _context(_strict_json(records['handover-context.json']))
    return records


def read_snapshot(archive):
    try:
        return _read_snapshot(archive)
    except (zipfile.BadZipFile, KeyError, TypeError, AttributeError, NotImplementedError, RuntimeError, RecursionError) as exc:
        raise ValueError('invalid snapshot') from exc


def import_snapshot(service, archive, job_id, *, license_path=None):
    licensing.require('handover', license_path)
    return _publish_records(service,read_snapshot(archive),job_id)


def _publish_records(service,records,job_id):
    records=dict(records)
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
    validate(tasks)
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
    with service.store.new_job(job_id) as (stage, state):
        service._save(stage,plan)
        # Imported files are inert; never import executable permissions.
        for name, raw in records.items():
            if name in NAMES: continue
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
    return state


def _record_hash(value):
    return hashlib.sha256(value if isinstance(value,bytes) else _encode(value)).hexdigest()


def _diff_map(left,right,base=None):
    a={k:_record_hash(v) for k,v in left.items()}
    b={k:_record_hash(v) for k,v in right.items()}
    changed=sorted(k for k in a.keys() & b.keys() if a[k]!=b[k])
    result={'added':sorted(b.keys()-a.keys()),'removed':sorted(a.keys()-b.keys()),'changed':changed}
    if base is not None:
        original={k:_record_hash(v) for k,v in base.items()}
        result['conflicts']=sorted(k for k in a.keys()|b.keys()|original.keys()
            if a.get(k)!=b.get(k) and a.get(k)!=original.get(k) and b.get(k)!=original.get(k))
    return result


def _compare_records(left,right,base=None):
    def section(records,key):
        plan=records['planning.json']
        if key=='documents': return {d['path']:d for d in plan['intake']['documents']}
        if key=='requirements': return {r['id']:r for r in (plan['review'] or {}).get('items',[])}
        return {t['id']:t for t in plan['tasks']}
    report=_diff_map(left,right,base)
    for key in ('documents','requirements','tasks'):
        report[key]=_diff_map(section(left,key),section(right,key),section(base,key) if base is not None else None)
    report.update(comparison='THREE_WAY' if base is not None else 'TWO_WAY',
                  auto_merge=False, production_authorized=False)
    return report


def compare_snapshots(left,right,*,base=None,license_path=None):
    licensing.require('handover',license_path)
    return _compare_records(read_snapshot(left),read_snapshot(right),
                            read_snapshot(base) if base is not None else None)
