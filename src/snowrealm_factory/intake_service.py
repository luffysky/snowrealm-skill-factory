"""Shared reference planning service. No model, publication or build side effects."""
import hashlib
import json
import os
import tempfile
from .job_store import JobStore
from .reference_intake import ingest, validate_review
from .tasks import validate, progress, markdown
from .change_impact import analyze, reopen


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

    def preview_change(self, job_id, source_root, paths, *, expected_revision):
        intake = ingest(source_root, paths)
        directory = self.store.directory(job_id)
        with self.store.locked(directory):
            old = self._read(directory)
            if old['revision'] != expected_revision:
                raise ValueError('stale planning revision')
            return {**analyze(old, intake), "intake_sha256":digest(intake), "revision":old["revision"]}

    def _archive_plan(self, directory, old):
        # Local historical records never participate in approval or release.
        history = directory / 'planning-history'
        if history.is_symlink(): raise ValueError('unsafe planning history')
        history.mkdir(exist_ok=True)
        record = {**old, 'approval':None, 'production_authorized':False}
        name = f"{old['revision']}-{digest(record)}.json"
        target = history / name
        if target.is_symlink(): raise ValueError('unsafe history record')
        if target.exists():
            if json.loads(target.read_text(encoding='utf-8')) != record:
                raise ValueError('history record mismatch')
            return
        fd, tmp = tempfile.mkstemp(dir=history,prefix='.history-')
        try:
            with os.fdopen(fd,'w',encoding='utf-8') as f:
                json.dump(record,f,ensure_ascii=False,indent=2); f.flush(); os.fsync(f.fileno())
            os.replace(tmp,target)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)

    def import_documents(self, job_id, source_root, paths, *, expected_revision=None, expected_intake_sha256=None):
        intake = ingest(source_root, paths)
        if expected_intake_sha256 is not None and digest(intake) != expected_intake_sha256:
            raise ValueError("documents changed since preview")
        directory = self.store.directory(job_id)
        with self.store.locked(directory):
            path = directory / 'planning.json'
            old = self._read(directory) if path.exists() else None
            if expected_revision != (old['revision'] if old else None):
                raise ValueError('stale planning revision')
            if old and digest(old['intake']) == digest(intake):
                return old
            if old: self._archive_plan(directory, old)
            data = {'schema_version':1, 'revision':old['revision']+1 if old else 0,
                    'intake':intake, 'review':None, 'tasks':reopen(old['tasks']) if old else [], 'approval':None,
                    'production_authorized':False}
            self._save(directory, data)
            return data

    def review(self, job_id, items, tasks, *, expected_revision):
        directory = self.store.directory(job_id)
        with self.store.locked(directory):
            data = self._read(directory)
            if data['revision'] != expected_revision:
                raise ValueError('stale planning revision')
            if 'engineering' in ((data.get('review') or {}).get('product_blueprint') or {}):
                raise ValueError('use engineering blueprint amendment to preserve scope contract')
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
