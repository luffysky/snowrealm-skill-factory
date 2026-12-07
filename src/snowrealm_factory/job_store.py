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

    @contextmanager
    def locked(self, directory):
        lock = directory / '.state.lock'
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError as e:
            raise ValueError('job busy; inspect stale lock before recovery') from e
        try:
            os.write(fd, str(os.getpid()).encode())
            yield
        finally:
            os.close(fd)
            lock.unlink()

    def _write(self, directory, state):
        validate_record('state', state)
        fd, name = tempfile.mkstemp(prefix='.state-', dir=directory)
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump(state, f, ensure_ascii=False, sort_keys=True)
                f.flush(); os.fsync(f.fileno())
            os.replace(name, directory / 'lifecycle.json')
        finally:
            if os.path.exists(name): os.unlink(name)

    def create(self, job_id):
        directory = self.directory(job_id)
        directory.mkdir(exist_ok=False)
        state = {'schema_version':1,'job_id':job_id,'status':'QUEUED','revision':0}
        with self.locked(directory):
            self._write(directory, state)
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
        directory = self.directory(job_id)
        with self.locked(directory):
            state = transition(self.read(job_id), action, expected_revision=expected_revision, reason=reason)
            self._write(directory, state)
            return state
