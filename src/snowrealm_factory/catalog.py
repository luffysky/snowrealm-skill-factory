"""Local product lifecycle records and safe owner-side archive recovery/export.

The catalog is local history, never a customer entitlement or release authority.
"""
import hashlib
import os
import re
import sqlite3
import tempfile
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from . import licensing
from .portable import _check_private_text

SHA = re.compile(r'[a-f0-9]{64}')
JOB = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}')
VERSION = re.compile(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-[a-z0-9]+(?:[.-][a-z0-9]+)*)?')
MAX_ARCHIVE = 4 * 1024 * 1024


def _match(value, pattern):
    if not isinstance(value, str) or len(value) > 80 or not pattern.fullmatch(value):
        raise ValueError('invalid identifier')
    return value


def _text(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 4000 or '\x00' in value:
        raise ValueError('invalid feedback text')
    _check_private_text(value)
    return value.strip()


def _now():
    return datetime.now(timezone.utc).isoformat()


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


class Catalog:
    def __init__(self, workspace, license_path=None):
        supplied = Path(workspace)
        if supplied.is_symlink():
            raise ValueError('unsafe catalog workspace')
        self.workspace = supplied.resolve()
        self.license_path = license_path
        self.path = self.workspace / 'product-catalog.sqlite3'
        self.archive_root = self.workspace / 'product-releases'

    @contextmanager
    def _db(self):
        self.workspace.mkdir(parents=True, exist_ok=True)
        if self.path.is_symlink() or self.archive_root.is_symlink():
            raise ValueError('unsafe catalog path')
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            try:
                os.chmod(self.path, 0o600)
            except OSError:
                pass
            db.execute('PRAGMA foreign_keys=ON')
            db.executescript('''CREATE TABLE IF NOT EXISTS releases (
                job TEXT NOT NULL, version TEXT NOT NULL, archive_sha256 TEXT NOT NULL,
                review_sha256 TEXT NOT NULL, recorded_at TEXT NOT NULL,
                archive_relpath TEXT, archive_bytes INTEGER,
                PRIMARY KEY(job, version));
                CREATE TABLE IF NOT EXISTS feedback (
                id TEXT PRIMARY KEY, job TEXT NOT NULL, version TEXT NOT NULL,
                category TEXT NOT NULL, detail TEXT NOT NULL, status TEXT NOT NULL,
                revision INTEGER NOT NULL, note TEXT NOT NULL, updated_at TEXT NOT NULL,
                FOREIGN KEY(job, version) REFERENCES releases(job, version));
                CREATE TABLE IF NOT EXISTS feedback_events (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                feedback_id TEXT NOT NULL, revision INTEGER NOT NULL,
                from_status TEXT, to_status TEXT NOT NULL, note TEXT NOT NULL,
                changed_at TEXT NOT NULL,
                FOREIGN KEY(feedback_id) REFERENCES feedback(id));
                CREATE UNIQUE INDEX IF NOT EXISTS feedback_event_revision ON feedback_events(feedback_id,revision);
                CREATE TRIGGER IF NOT EXISTS feedback_events_no_update BEFORE UPDATE ON feedback_events
                BEGIN SELECT RAISE(ABORT,'feedback history is append-only'); END;
                CREATE TRIGGER IF NOT EXISTS feedback_events_no_delete BEFORE DELETE ON feedback_events
                BEGIN SELECT RAISE(ABORT,'feedback history is append-only'); END;''')
            columns = {r['name'] for r in db.execute('PRAGMA table_info(releases)')}
            if 'archive_relpath' not in columns:
                db.execute('ALTER TABLE releases ADD COLUMN archive_relpath TEXT')
            if 'archive_bytes' not in columns:
                db.execute('ALTER TABLE releases ADD COLUMN archive_bytes INTEGER')
            db.execute('''INSERT OR IGNORE INTO feedback_events
                (feedback_id,revision,from_status,to_status,note,changed_at)
                SELECT f.id,f.revision,NULL,f.status,'legacy state; prior transitions unavailable',f.updated_at
                FROM feedback f WHERE NOT EXISTS
                (SELECT 1 FROM feedback_events e WHERE e.feedback_id=f.id)''')
            db.commit()
            with db:
                yield db
        finally:
            db.close()

    def _managed_path(self, job, version, archive_sha256, *, create=False):
        _match(job, JOB); _match(version, VERSION); _match(archive_sha256, SHA)
        if self.archive_root.is_symlink():
            raise ValueError('unsafe archive store')
        folder = self.archive_root / job
        if folder.is_symlink():
            raise ValueError('unsafe archive folder')
        if create:
            folder.mkdir(parents=True, exist_ok=True, mode=0o700)
            try:
                os.chmod(self.archive_root, 0o700)
                os.chmod(folder, 0o700)
            except OSError:
                pass
        return folder / f'{version}-{archive_sha256}.zip'

    def _read_archive(self, path, version, expected_sha256):
        path = Path(path)
        if path.is_symlink() or not path.is_file():
            raise ValueError('release archive unavailable')
        with path.open('rb') as stream:
            raw = stream.read(MAX_ARCHIVE + 1)
        if len(raw) > MAX_ARCHIVE or _sha(raw) != expected_sha256:
            raise ValueError('release archive hash mismatch')
        from .commercial_delivery import verify_package
        checked = verify_package(path, expected_sha256=expected_sha256,
                                 expected_version=version, expected_kind='buyer')
        if checked['status'] != 'OWNER_APPROVED_LOCAL_RELEASE':
            raise ValueError('catalog requires approved buyer release package')
        return raw

    def _store_archive(self, job, version, archive_sha256, raw):
        target = self._managed_path(job, version, archive_sha256, create=True)
        if target.is_symlink():
            raise ValueError('unsafe stored archive')
        if target.exists():
            existing = self._read_archive(target, version, archive_sha256)
            if existing != raw:
                raise ValueError('stored archive conflict')
            return target, False
        fd, temporary = tempfile.mkstemp(prefix='.catalog-', suffix='.tmp', dir=target.parent)
        temp = Path(temporary)
        try:
            try:
                os.chmod(temp, 0o600)
            except OSError:
                pass
            with os.fdopen(fd, 'wb') as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            if _sha(temp.read_bytes()) != archive_sha256:
                raise ValueError('staged archive hash mismatch')
            from .commercial_delivery import verify_package
            checked = verify_package(temp, expected_sha256=archive_sha256,
                                     expected_version=version, expected_kind='buyer')
            if checked['status'] != 'OWNER_APPROVED_LOCAL_RELEASE':
                raise ValueError('staged archive is not an approved buyer package')
            try:
                os.link(temp, target)
                created = True
            except FileExistsError:
                existing = self._read_archive(target, version, archive_sha256)
                if existing != raw:
                    raise ValueError('stored archive conflict')
                created = False
            return target, created
        finally:
            try:
                temp.unlink()
            except FileNotFoundError:
                pass

    def _stored_path(self, row):
        """Resolve only the canonical path; database path values are untrusted."""
        expected = f'product-releases/{row["job"]}/{row["version"]}-{row["archive_sha256"]}.zip'
        if row['archive_relpath'] != expected:
            return None
        path = self._managed_path(row['job'], row['version'], row['archive_sha256'])
        if path.is_symlink() or not path.is_file():
            return None
        return path

    def _public_release(self, row):
        path = self._stored_path(row)
        available = False
        if path is not None:
            try:
                self._read_archive(path, row['version'], row['archive_sha256'])
                available = True
            except (OSError, ValueError):
                available = False
        return {k: row[k] for k in ('job', 'version', 'archive_sha256', 'review_sha256', 'recorded_at', 'archive_bytes')} | {
            'archive_available': available
        }

    def record_release(self, job, version, archive_sha256, review_sha256, archive):
        """Store a verified buyer ZIP locally; this receipt is not transferable authority."""
        licensing.require('package', self.license_path)
        _match(job, JOB); _match(version, VERSION)
        _match(archive_sha256, SHA); _match(review_sha256, SHA)
        raw = self._read_archive(archive, version, archive_sha256)
        relpath = f'product-releases/{job}/{version}-{archive_sha256}.zip'
        stored, created = self._store_archive(job, version, archive_sha256, raw)
        try:
            with self._db() as db:
                db.execute('BEGIN IMMEDIATE')
                old = db.execute('SELECT * FROM releases WHERE job=? AND version=?', (job, version)).fetchone()
                if old:
                    if (old['archive_sha256'], old['review_sha256']) != (archive_sha256, review_sha256):
                        raise ValueError('version already recorded with different evidence')
                    old_path = self._stored_path(old)
                    if old_path is not None:
                        self._read_archive(old_path, version, archive_sha256)
                    db.execute('UPDATE releases SET archive_relpath=?,archive_bytes=? WHERE job=? AND version=?',
                               (relpath, len(raw), job, version))
                    row = db.execute('SELECT * FROM releases WHERE job=? AND version=?', (job, version)).fetchone()
                    return self._public_release(row)
                now = _now()
                db.execute('''INSERT INTO releases
                    (job,version,archive_sha256,review_sha256,recorded_at,archive_relpath,archive_bytes)
                    VALUES (?,?,?,?,?,?,?)''', (job, version, archive_sha256, review_sha256, now, relpath, len(raw)))
                row = db.execute('SELECT * FROM releases WHERE job=? AND version=?', (job, version)).fetchone()
                return self._public_release(row)
        except Exception:
            if created:
                try:
                    stored.unlink()
                except OSError:
                    pass
            raise

    def releases(self, job=None):
        if job is not None: _match(job, JOB)
        with self._db() as db:
            rows = db.execute('SELECT * FROM releases WHERE (? IS NULL OR job=?) ORDER BY recorded_at DESC, job, version', (job, job))
            return {'releases': [self._public_release(r) for r in rows], 'authority': 'LOCAL_HISTORY_ONLY'}

    def recover_release(self, job, version, archive, *, expected_sha256, confirm):
        """Rehydrate a missing local archive from an exact already-recorded receipt."""
        licensing.require('package', self.license_path)
        _match(job, JOB); _match(version, VERSION); _match(expected_sha256, SHA)
        with self._db() as db:
            row = db.execute('SELECT * FROM releases WHERE job=? AND version=?', (job, version)).fetchone()
        if not row or row['archive_sha256'] != expected_sha256:
            raise ValueError('matching catalog receipt required')
        raw = self._read_archive(archive, version, expected_sha256)
        packet = {'job': job, 'version': version, 'archive_sha256': expected_sha256,
                  'review_sha256': row['review_sha256'], 'operation': 'REHYDRATE_LOCAL_COPY',
                  'authority': 'LOCAL_HISTORY_ONLY', 'release_authorized': False}
        if not callable(confirm) or confirm(packet) is not True:
            raise PermissionError('explicit recovery confirmation required')
        licensing.require('package', self.license_path)
        with self._db() as db:
            latest = db.execute('SELECT * FROM releases WHERE job=? AND version=?', (job, version)).fetchone()
        if not latest or latest['archive_sha256'] != expected_sha256 or latest['review_sha256'] != row['review_sha256']:
            raise ValueError('catalog receipt changed during recovery')
        target, _ = self._store_archive(job, version, expected_sha256, raw)
        relpath = f'product-releases/{job}/{version}-{expected_sha256}.zip'
        with self._db() as db:
            db.execute('BEGIN IMMEDIATE')
            current = db.execute('SELECT * FROM releases WHERE job=? AND version=?', (job, version)).fetchone()
            if not current or current['archive_sha256'] != expected_sha256 or current['review_sha256'] != row['review_sha256']:
                raise ValueError('catalog receipt changed during recovery')
            db.execute('UPDATE releases SET archive_relpath=?,archive_bytes=? WHERE job=? AND version=?',
                       (relpath, len(raw), job, version))
        self._read_archive(target, version, expected_sha256)
        return {**packet, 'status': 'RECOVERED', 'archive_available': True}

    def export_release(self, job, version, output, *, expected_sha256, confirm):
        """Export a locally held buyer archive; never installs or grants customer access."""
        licensing.require('package', self.license_path)
        _match(job, JOB); _match(version, VERSION); _match(expected_sha256, SHA)
        with self._db() as db:
            row = db.execute('SELECT * FROM releases WHERE job=? AND version=?', (job, version)).fetchone()
        if not row or row['archive_sha256'] != expected_sha256:
            raise ValueError('matching catalog receipt required')
        source = self._stored_path(row)
        if source is None:
            raise FileNotFoundError('catalog archive missing; recover before export')
        raw = self._read_archive(source, version, expected_sha256)
        packet = {'job': job, 'version': version, 'archive_sha256': expected_sha256,
                  'operation': 'OWNER_LOCAL_EXPORT_ONLY', 'customer_entitlement': 'NOT_VERIFIED',
                  'automatic_install': False, 'release_authorized': False}
        if not callable(confirm) or confirm(packet) is not True:
            raise PermissionError('explicit export confirmation required')
        licensing.require('package', self.license_path)
        with self._db() as db:
            latest = db.execute('SELECT * FROM releases WHERE job=? AND version=?', (job, version)).fetchone()
        if not latest or latest['archive_sha256'] != expected_sha256 or latest['review_sha256'] != row['review_sha256']:
            raise ValueError('catalog receipt changed during export')
        source = self._stored_path(latest)
        if source is None or self._read_archive(source, version, expected_sha256) != raw:
            raise ValueError('catalog archive changed during export')
        self._write_external(output, raw)
        return {**packet, 'status': 'EXPORTED', 'bytes': len(raw), 'readback_sha256': _sha(Path(output).read_bytes())}

    def _write_external(self, output, raw):
        path = Path(output)
        if path.suffix.lower() != '.zip':
            raise ValueError('ZIP destination required')
        if path.is_symlink() or path.exists():
            raise FileExistsError('refuse overwrite or symlink destination')
        parent = path.parent.resolve()
        if not parent.is_dir():
            raise ValueError('destination directory must exist')
        destination = parent / path.name
        if destination.is_relative_to(self.archive_root.resolve()):
            raise ValueError('export destination cannot be inside managed archive store')
        fd, temporary = tempfile.mkstemp(prefix='.srf-export-', suffix='.tmp', dir=parent)
        temp = Path(temporary)
        created = False
        try:
            try:
                os.chmod(temp, 0o600)
            except OSError:
                pass
            with os.fdopen(fd, 'wb') as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            if temp.read_bytes() != raw:
                raise ValueError('export readback mismatch')
            os.link(temp, destination)
            created = True
            if destination.read_bytes() != raw:
                raise ValueError('published export readback mismatch')
        except Exception:
            if created:
                try:
                    destination.unlink()
                except FileNotFoundError:
                    pass
            raise
        finally:
            try:
                temp.unlink()
            except FileNotFoundError:
                pass
        return destination

    def add_feedback(self, job, version, category, detail):
        licensing.require('record', self.license_path)
        _match(job, JOB); _match(version, VERSION); detail = _text(detail)
        if category not in ('bug', 'feature', 'documentation', 'compatibility', 'other'):
            raise ValueError('invalid feedback category')
        with self._db() as db:
            if not db.execute('SELECT 1 FROM releases WHERE job=? AND version=?', (job, version)).fetchone():
                raise ValueError('unknown released version')
            row = dict(id=uuid.uuid4().hex, job=job, version=version, category=category, detail=detail,
                       status='OPEN', revision=0, note='', updated_at=_now())
            db.execute('INSERT INTO feedback VALUES (:id,:job,:version,:category,:detail,:status,:revision,:note,:updated_at)', row)
            db.execute('INSERT INTO feedback_events (feedback_id,revision,from_status,to_status,note,changed_at) VALUES (?,?,?,?,?,?)',
                       (row['id'], 0, None, 'OPEN', 'created', row['updated_at']))
            return row

    def feedback(self, job):
        _match(job, JOB)
        with self._db() as db:
            rows = db.execute('SELECT * FROM feedback WHERE job=? ORDER BY updated_at DESC,id', (job,))
            return {'feedback': [dict(r) for r in rows]}

    def feedback_history(self, identifier):
        _match(identifier, re.compile(r'[a-f0-9]{32}'))
        with self._db() as db:
            if not db.execute('SELECT 1 FROM feedback WHERE id=?', (identifier,)).fetchone():
                raise ValueError('unknown feedback item')
            rows = db.execute('SELECT revision,from_status,to_status,note,changed_at FROM feedback_events WHERE feedback_id=? ORDER BY revision', (identifier,))
            return {'feedback_id': identifier, 'events': [dict(r) for r in rows], 'history': 'APPEND_ONLY_LOCAL'}

    def transition(self, identifier, status, *, expected_revision, note):
        licensing.require('record', self.license_path)
        _match(identifier, re.compile(r'[a-f0-9]{32}')); note = _text(note)
        if type(expected_revision) is not int or expected_revision < 0:
            raise ValueError('invalid feedback revision')
        allowed = {'OPEN': {'TRIAGED', 'CLOSED'}, 'TRIAGED': {'OPEN', 'CLOSED'}, 'CLOSED': {'OPEN'}}
        with self._db() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT * FROM feedback WHERE id=?', (identifier,)).fetchone()
            if not row or row['revision'] != expected_revision or status not in allowed[row['status']]:
                raise ValueError('invalid or stale feedback transition')
            changed = _now()
            db.execute('UPDATE feedback SET status=?,revision=revision+1,note=?,updated_at=? WHERE id=?',
                       (status, note, changed, identifier))
            db.execute('INSERT INTO feedback_events (feedback_id,revision,from_status,to_status,note,changed_at) VALUES (?,?,?,?,?,?)',
                       (identifier, expected_revision + 1, row['status'], status, note, changed))
            return dict(db.execute('SELECT * FROM feedback WHERE id=?', (identifier,)).fetchone())

    def repair_brief(self, job, version):
        licensing.require('record', self.license_path)
        _match(job, JOB); _match(version, VERSION)
        with self._db() as db:
            if not db.execute('SELECT 1 FROM releases WHERE job=? AND version=?', (job, version)).fetchone():
                raise ValueError('unknown released version')
            rows = db.execute("SELECT * FROM feedback WHERE job=? AND version=? AND status='TRIAGED' ORDER BY id", (job, version))
            items = [dict(r) for r in rows]
            history = {item['id']: self.feedback_history(item['id'])['events'] for item in items}
            return {'mode': 'REPAIR', 'job_id': job, 'base_version': version,
                    'feedback': [{**item, 'history': history[item['id']]} for item in items],
                    'next': 'REVIEW_REQUIREMENTS', 'production_authorized': False, 'release_authorized': False}

    def update_preview(self, job, current, target):
        """Compare stored stable versions; no customer authorization or installation."""
        _match(job, JOB); _match(current, VERSION); _match(target, VERSION)
        if '-' in current or '-' in target:
            raise ValueError('stable versions required')
        before = tuple(map(int, current.split('.'))); after = tuple(map(int, target.split('.')))
        if after <= before:
            raise ValueError('target must be newer')
        with self._db() as db:
            rows = {r['version']: r for r in db.execute('SELECT * FROM releases WHERE job=? AND version IN (?,?)', (job, current, target))}
        if set(rows) != {current, target}:
            raise ValueError('unknown update version')
        before_view = self._public_release(rows[current]); after_view = self._public_release(rows[target])
        return {'job': job, 'current': before_view, 'target': after_view,
                'policy': 'SAME_MAJOR_UPDATE_INCLUDED' if before[0] == after[0] else 'MAJOR_UPGRADE_REVIEW',
                'backup_required': True, 'backup_available': before_view['archive_available'],
                'update_available': after_view['archive_available'], 'entitlement': 'NOT_VERIFIED',
                'customer_access': 'NOT_IMPLEMENTED', 'automatic_install': False, 'release_authorized': False}

    def export_update(self, job, current, target, output, backup, *, expected_sha256, confirm):
        """Owner-side update export: first preserve current ZIP, then export target ZIP."""
        licensing.require('package', self.license_path)
        _match(expected_sha256, SHA)
        plan = self.update_preview(job, current, target)
        if not plan['backup_available'] or not plan['update_available']:
            raise FileNotFoundError('both current and target archives must be available')
        if plan['target']['archive_sha256'] != expected_sha256:
            raise ValueError('stale update archive digest')
        output_value = Path(output)
        backup_value = Path(backup)
        output_path = output_value.parent.resolve() / output_value.name
        backup_path = backup_value.parent.resolve() / backup_value.name
        if output_path == backup_path:
            raise ValueError('backup and update destinations must differ')
        packet = {k: plan[k] for k in ('job', 'current', 'target', 'policy', 'backup_required', 'entitlement', 'customer_access')}
        packet.update({'operation': 'OWNER_LOCAL_UPDATE_EXPORT', 'automatic_install': False,
                       'release_authorized': False, 'requires_backup_first': True})
        if not callable(confirm) or confirm(packet) is not True:
            raise PermissionError('explicit update export confirmation required')
        licensing.require('package', self.license_path)
        with self._db() as db:
            rows = {r['version']: r for r in db.execute('SELECT * FROM releases WHERE job=? AND version IN (?,?)', (job, current, target))}
        current_path = self._stored_path(rows[current]); target_path = self._stored_path(rows[target])
        if current_path is None or target_path is None:
            raise FileNotFoundError('catalog archive missing; recover before export')
        current_raw = self._read_archive(current_path, current, rows[current]['archive_sha256'])
        target_raw = self._read_archive(target_path, target, expected_sha256)
        # Re-check catalog digests after consent, before writing any external bytes.
        latest = self.update_preview(job, current, target)
        if latest['target']['archive_sha256'] != expected_sha256 or not latest['backup_available'] or not latest['update_available']:
            raise ValueError('catalog changed during update export')
        backup_path = self._write_external(backup, current_raw)
        output_path = self._write_external(output, target_raw)
        return {**packet, 'status': 'EXPORTED_WITH_BACKUP',
                'backup_sha256': _sha(backup_path.read_bytes()), 'update_sha256': _sha(output_path.read_bytes()),
                'backup_bytes': len(current_raw), 'update_bytes': len(target_raw),
                'customer_entitlement': 'NOT_VERIFIED', 'installation': 'NOT_PERFORMED'}
