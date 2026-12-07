"""SAHP/2 planning snapshots. Imported data never grants execution authority."""
import hashlib
import json
import os
import stat
import tempfile
import zipfile
from pathlib import Path
from . import licensing
import re
SECRET = re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|(?:sk-[A-Za-z0-9_-]{24,}|ghp_[A-Za-z0-9]{30,})')
from .contracts import validate_record
from .reference_intake import validate_review
from .tasks import validate

LIMIT = 8 * 1024 * 1024
NAMES = {'manifest.json', 'lifecycle.json', 'planning.json'}


def _encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True).encode('utf-8')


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
    if any(SECRET.search(b.decode('utf-8')) for b in payload.values()):
        raise ValueError('possible secret in snapshot')
    if sum(map(len, payload.values())) > LIMIT:
        raise ValueError('snapshot too large')
    manifest = {'protocol':'SAHP/2','files':{n:hashlib.sha256(b).hexdigest() for n,b in payload.items()}}
    with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_STORED) as z:
        z.writestr('manifest.json', _encode(manifest))
        for n,b in payload.items(): z.writestr(n,b)
    return manifest


def _read_snapshot(archive):
    if Path(archive).stat().st_size > LIMIT + 65536:
        raise ValueError('archive too large')
    with zipfile.ZipFile(archive) as z:
        infos = z.infolist()
        if len(infos) != 3 or {i.filename for i in infos} != NAMES:
            raise ValueError('unexpected or duplicate entries')
        if sum(i.file_size for i in infos) > LIMIT + 4096:
            raise ValueError('expanded archive too large')
        if any(i.is_dir() or stat.S_ISLNK(i.external_attr >> 16) or i.flag_bits & 1 for i in infos):
            raise ValueError('unsafe archive entry')
        manifest = json.loads(z.read('manifest.json'))
        if manifest.get('protocol') != 'SAHP/2' or set(manifest['files']) != NAMES - {'manifest.json'}:
            raise ValueError('invalid manifest')
        records = {}
        for name, digest in manifest['files'].items():
            raw = z.read(name)
            if hashlib.sha256(raw).hexdigest() != digest:
                raise ValueError('checksum mismatch')
            if SECRET.search(raw.decode('utf-8')):
                raise ValueError('possible secret in snapshot')
            records[name] = json.loads(raw)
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
        if t['status'] == 'PASS': t['status'] = 'REVIEW'
        t.pop('evidence',None)
        tasks.append(t)
    plan = {'schema_version':1,'revision':0,'intake':old['intake'],'review':old['review'],
            'tasks':tasks,'approval':None,'production_authorized':False}
    # Original archive remains with the caller; no imported evidence is trusted.
    with tempfile.TemporaryDirectory(dir=service.store.root) as tmp:
        stage = Path(tmp)/'staged'; stage.mkdir()
        service.store._write(stage,state)
        service._save(stage,plan)
        # mkdir reserves the name; never overwrite another job.
        destination.mkdir(exist_ok=False)
        try:
            for name in ('lifecycle.json','planning.json'):
                os.replace(stage/name,destination/name)
        except BaseException:
            for name in ('lifecycle.json','planning.json'):
                (destination/name).unlink(missing_ok=True)
            destination.rmdir()
            raise
    return state
