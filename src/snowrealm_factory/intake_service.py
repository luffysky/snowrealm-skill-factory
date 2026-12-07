"""Shared reference planning service. No model, publication or build side effects."""
import hashlib
import json
import os
import tempfile
from .job_store import JobStore
from .reference_intake import ingest, validate_review
from .tasks import validate, progress, markdown


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':')).encode()).hexdigest()


class IntakeService:
    def __init__(self, workspace):
        self.store = JobStore(workspace)

    def _read(self, directory):
        path = directory / 'planning.json'
        if path.is_symlink():
            raise ValueError('unsafe planning file')
        return json.loads(path.read_text(encoding='utf-8'))

    def _save(self, directory, data):
        fd, name = tempfile.mkstemp(dir=directory, prefix='.planning-')
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                f.flush(); os.fsync(f.fileno())
            os.replace(name, directory / 'planning.json')
        finally:
            if os.path.exists(name): os.unlink(name)

    def import_documents(self, job_id, source_root, paths, *, expected_revision=None):
        intake = ingest(source_root, paths)
        directory = self.store.directory(job_id)
        with self.store.locked(directory):
            path = directory / 'planning.json'
            old = self._read(directory) if path.exists() else None
            if expected_revision != (old['revision'] if old else None):
                raise ValueError('stale planning revision')
            if old and digest(old['intake']) == digest(intake):
                return old
            data = {'schema_version':1, 'revision':old['revision']+1 if old else 0,
                    'intake':intake, 'review':None, 'tasks':[], 'approval':None,
                    'production_authorized':False}
            self._save(directory, data)
            return data

    def review(self, job_id, items, tasks, *, expected_revision):
        directory = self.store.directory(job_id)
        with self.store.locked(directory):
            data = self._read(directory)
            if data['revision'] != expected_revision:
                raise ValueError('stale planning revision')
            review = validate_review(data['intake'], items)
            validate(tasks)
            if not tasks or any(not t['id'].startswith('S') or t['status'] != 'TODO' for t in tasks):
                raise ValueError('new product checklist must contain pending S tasks')
            data.update(review=review, tasks=tasks, revision=expected_revision+1,
                        approval=None, production_authorized=False)
            self._save(directory, data)
            return data

    def status(self, job_id):
        data = self._read(self.store.directory(job_id))
        return {'revision':data['revision'], 'review_ready':data['review'] is not None,
                'production_authorized':False, 'progress':progress(data['tasks']),
                'checklist':markdown(data['tasks'])}
