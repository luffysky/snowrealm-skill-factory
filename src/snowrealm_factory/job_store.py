"""Isolated job directories and revision-checked, atomic lifecycle updates."""
import json
import os
import re
import tempfile
from contextlib import contextmanager
from pathlib import Path
from .job_state import transition
from .contracts import validate_record

JOB_ID = re.compile(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}')

class JobStore:
    def __init__(self, workspace):
        self.root = Path(workspace).resolve() / 'jobs'
        if self.root.is_symlink():
            raise ValueError('symlink jobs root')
        self.root.mkdir(parents=True, exist_ok=True)

    def directory(self, job_id):
        if not isinstance(job_id, str) or not JOB_ID.fullmatch(job_id):
            raise ValueError('invalid job id')
        p = self.root / job_id
        if self.root.is_symlink() or p.is_symlink() or p.resolve().parent != self.root:
            raise ValueError('unsafe job directory')
        return p

    def _checked_directory(self, directory):
        directory = Path(directory)
        if directory != self.directory(directory.name) or not directory.is_dir():
            raise ValueError('directory outside job store or missing')
        return directory

    @contextmanager
    def locked(self, directory):
        directory = self._checked_directory(directory)
        with self._exclusive(directory / '.state.lock'):
            yield

    @contextmanager
    def _exclusive(self, lock):
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError as e:
            raise ValueError('job busy; inspect stale lock before recovery') from e
        identity = os.fstat(fd)
        try:
            os.write(fd, str(os.getpid()).encode())
            yield
        finally:
            os.close(fd)
            # Do not delete a replacement lock during explicit stale-lock recovery.
            try:
                current = lock.lstat()
                if (current.st_dev, current.st_ino) == (identity.st_dev, identity.st_ino):
                    lock.unlink()
            except FileNotFoundError:
                pass

    def _write(self, directory, state):
        directory = self._checked_directory(directory)
        self._atomic_write_state(directory, state)

    @staticmethod
    def _atomic_write_state(directory, state):
        validate_record('state', state)
        if state['job_id'] != directory.name:
            raise ValueError('state belongs to another job')
        fd, name = tempfile.mkstemp(prefix='.state-', dir=directory)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump(state, f, ensure_ascii=False, sort_keys=True)
                f.flush(); os.fsync(f.fileno())
            os.replace(name, directory / 'lifecycle.json')
        finally:
            if os.path.exists(name): os.unlink(name)

    @contextmanager
    def new_job(self, job_id):
        """Publish a complete new job atomically among cooperating core processes."""
        destination = self.directory(job_id)
        with self._exclusive(self.root / ('.reserve-' + job_id + '.lock')):
            if destination.exists() or destination.is_symlink():
                raise FileExistsError('job already exists')
            with tempfile.TemporaryDirectory(prefix='.srf-stage-', dir=self.root) as tmp:
                stage = Path(tmp) / job_id
                stage.mkdir()
                state = {'schema_version':1,'job_id':job_id,'status':'QUEUED','revision':0}
                self._atomic_write_state(stage, state)
                yield stage, state
                if self.directory(job_id) != destination or destination.exists() or destination.is_symlink():
                    raise FileExistsError('job already exists')
                if stage.is_symlink() or not stage.is_dir():
                    raise ValueError('unsafe staged job')
                stage.rename(destination)

    def create(self, job_id):
        with self.new_job(job_id) as (_, state):
            pass
        return state

    def read(self, job_id):
        path = self.directory(job_id) / 'lifecycle.json'
        if path.is_symlink(): raise ValueError('unsafe lifecycle file')
        state = json.loads(path.read_text(encoding='utf-8'))
        validate_record('state', state)
        if state['job_id'] != job_id:
            raise ValueError('invalid lifecycle record')
        return state

    def apply(self, job_id, action, *, expected_revision, reason=None):
        """Public lifecycle control cannot start, resume or revise production."""
        if action not in ('pause','block','review','cancel'):
            raise PermissionError('production transition requires production_gate.begin')
        return self._apply(job_id,action,expected_revision=expected_revision,reason=reason)

    def _apply(self, job_id, action, *, expected_revision, reason=None):
        """Internal storage primitive. Trusted local code, not an entitlement API."""
        directory = self.directory(job_id)
        with self.locked(directory):
            state = transition(self.read(job_id), action, expected_revision=expected_revision, reason=reason)
            self._write(directory, state)
            return state
