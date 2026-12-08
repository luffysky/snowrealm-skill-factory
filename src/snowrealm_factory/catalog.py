"""Local delivery history and feedback. Records are not release authorization."""
import hashlib
import json
import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime, timezone
import uuid
from . import licensing

SHA = re.compile(r'[a-f0-9]{64}')
JOB = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}')
VERSION = re.compile(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-[a-z0-9]+(?:[.-][a-z0-9]+)*)?')


def _match(value, pattern):
    if not isinstance(value, str) or len(value) > 80 or not pattern.fullmatch(value):
        raise ValueError('invalid identifier')
    return value


def _text(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 4000 or '\x00' in value:
        raise ValueError('invalid feedback text')
    return value.strip()


def _now():
    return datetime.now(timezone.utc).isoformat()


class Catalog:
    def __init__(self, workspace, license_path=None):
        self.license_path = license_path
        self.path = Path(workspace).resolve() / 'product-catalog.sqlite3'

    @contextmanager
    def _db(self):
        if self.path.is_symlink():
            raise ValueError('unsafe catalog path')
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            db.execute('PRAGMA foreign_keys=ON')
            db.executescript('''CREATE TABLE IF NOT EXISTS releases (
                job TEXT NOT NULL, version TEXT NOT NULL, archive_sha256 TEXT NOT NULL,
                review_sha256 TEXT NOT NULL, recorded_at TEXT NOT NULL,
                PRIMARY KEY(job, version));
                CREATE TABLE IF NOT EXISTS feedback (
                id TEXT PRIMARY KEY, job TEXT NOT NULL, version TEXT NOT NULL,
                category TEXT NOT NULL, detail TEXT NOT NULL, status TEXT NOT NULL,
                revision INTEGER NOT NULL, note TEXT NOT NULL, updated_at TEXT NOT NULL,
                FOREIGN KEY(job, version) REFERENCES releases(job, version));''')
            with db:
                yield db
        finally:
            db.close()

    def record_release(self, job, version, archive_sha256, review_sha256, archive):
        """Called after successful local release; historical, not a transferable credential."""
        licensing.require('package', self.license_path)
        _match(job, JOB); _match(version, VERSION)
        _match(archive_sha256, SHA); _match(review_sha256, SHA)
        path = Path(archive)
        if not path.name.endswith('-RELEASE.zip') or path.is_symlink() or not path.is_file():
            raise ValueError('invalid archive')
        with path.open('rb') as f:
            raw = f.read(4 * 1048576 + 1)
        if len(raw) > 4 * 1048576 or hashlib.sha256(raw).hexdigest() != archive_sha256:
            raise ValueError('archive hash mismatch')
        from .commercial_delivery import verify_package
        checked=verify_package(path,expected_sha256=archive_sha256,expected_version=version,expected_kind='buyer')
        if checked['status']!='OWNER_APPROVED_LOCAL_RELEASE': raise ValueError('catalog requires release package')
        with self._db() as db:
            db.execute('BEGIN IMMEDIATE')
            old = db.execute('SELECT * FROM releases WHERE job=? AND version=?',(job,version)).fetchone()
            if old:
                if (old['archive_sha256'], old['review_sha256']) != (archive_sha256,review_sha256):
                    raise ValueError('version already recorded with different evidence')
                return dict(old)
            now = _now()
            db.execute('INSERT INTO releases VALUES (?,?,?,?,?)',(job,version,archive_sha256,review_sha256,now))
            return dict(job=job,version=version,archive_sha256=archive_sha256,review_sha256=review_sha256,recorded_at=now)

    def releases(self, job=None):
        if job is not None: _match(job, JOB)
        with self._db() as db:
            rows = db.execute('SELECT * FROM releases WHERE (? IS NULL OR job=?) ORDER BY recorded_at DESC, job, version',(job,job))
            return {'releases':[dict(r) for r in rows], 'authority':'LOCAL_HISTORY_ONLY'}

    def add_feedback(self, job, version, category, detail):
        licensing.require('record', self.license_path)
        _match(job, JOB); _match(version, VERSION); detail=_text(detail)
        if category not in ('bug','feature','documentation','compatibility','other'):
            raise ValueError('invalid feedback category')
        with self._db() as db:
            if not db.execute('SELECT 1 FROM releases WHERE job=? AND version=?',(job,version)).fetchone():
                raise ValueError('unknown released version')
            row=dict(id=uuid.uuid4().hex,job=job,version=version,category=category,detail=detail,status='OPEN',revision=0,note='',updated_at=_now())
            db.execute('INSERT INTO feedback VALUES (:id,:job,:version,:category,:detail,:status,:revision,:note,:updated_at)',row)
            return row

    def feedback(self, job):
        _match(job, JOB)
        with self._db() as db:
            rows=db.execute('SELECT * FROM feedback WHERE job=? ORDER BY updated_at DESC,id',(job,))
            return {'feedback':[dict(r) for r in rows]}

    def transition(self, identifier, status, *, expected_revision, note):
        licensing.require('record', self.license_path)
        _match(identifier,re.compile(r'[a-f0-9]{32}')); note=_text(note)
        if type(expected_revision) is not int or expected_revision<0:
            raise ValueError('invalid feedback revision')
        allowed={'OPEN':{'TRIAGED','CLOSED'},'TRIAGED':{'OPEN','CLOSED'},'CLOSED':{'OPEN'}}
        with self._db() as db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute('SELECT * FROM feedback WHERE id=?',(identifier,)).fetchone()
            if not row or row['revision']!=expected_revision or status not in allowed[row['status']]:
                raise ValueError('invalid or stale feedback transition')
            db.execute('UPDATE feedback SET status=?,revision=revision+1,note=?,updated_at=? WHERE id=?',(status,note,_now(),identifier))
            return dict(db.execute('SELECT * FROM feedback WHERE id=?',(identifier,)).fetchone())

    def repair_brief(self, job, version):
        licensing.require('record', self.license_path)
        _match(job, JOB); _match(version, VERSION)
        with self._db() as db:
            if not db.execute('SELECT 1 FROM releases WHERE job=? AND version=?',(job,version)).fetchone():
                raise ValueError('unknown released version')
            rows=db.execute("SELECT * FROM feedback WHERE job=? AND version=? AND status='TRIAGED' ORDER BY id",(job,version))
            return {'mode':'REPAIR','job_id':job,'base_version':version,'feedback':[dict(r) for r in rows],
                    'next':'REVIEW_REQUIREMENTS','production_authorized':False,'release_authorized':False}

    def update_preview(self, job, current, target):
        """Compare recorded stable versions; neither install nor authorize access."""
        _match(job, JOB); _match(current, VERSION); _match(target, VERSION)
        if '-' in current or '-' in target:
            raise ValueError('stable versions required')
        before=tuple(map(int,current.split('.'))); after=tuple(map(int,target.split('.')))
        if after<=before: raise ValueError('target must be newer')
        with self._db() as db:
            rows={r['version']:dict(r) for r in db.execute('SELECT * FROM releases WHERE job=? AND version IN (?,?)',(job,current,target))}
        if set(rows)!={current,target}: raise ValueError('unknown update version')
        return {'job':job,'current':rows[current],'target':rows[target],
                'policy':'SAME_MAJOR_UPDATE_INCLUDED' if before[0]==after[0] else 'MAJOR_UPGRADE_REVIEW',
                'backup_required':True,'entitlement':'NOT_VERIFIED','automatic_install':False,'release_authorized':False}
