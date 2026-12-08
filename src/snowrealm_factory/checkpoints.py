"""Local append-only checkpoint history; restore always forks a new job."""
import hashlib
import json
import os
import re
import tempfile
import uuid
from pathlib import Path
from datetime import datetime, timezone
from . import licensing
from .portable import export_snapshot, read_snapshot, _compare_records, _publish_records

ID = re.compile(r'[0-9a-f]{32}')

class Checkpoints:
    def __init__(self, service, license_path=None):
        self.service = service
        self.license_path = license_path
        self.root = service.store.root.parent / 'checkpoints'

    def _directory(self, job):
        self.service.store.directory(job)
        path = self.root / job
        if self.root.is_symlink() or path.is_symlink():
            raise ValueError('unsafe checkpoint directory')
        return path

    def _archive(self, job, checkpoint):
        if not isinstance(checkpoint, str) or not ID.fullmatch(checkpoint):
            raise ValueError('invalid checkpoint id')
        path = self._directory(job) / (checkpoint + '.zip')
        if path.is_symlink() or not path.is_file():
            raise ValueError('checkpoint missing or unsafe')
        return path

    def create(self, job, *, confirm):
        licensing.require('handover', self.license_path)
        directory = self._directory(job)
        directory.mkdir(parents=True, exist_ok=True)
        identifier = uuid.uuid4().hex
        with tempfile.TemporaryDirectory(dir=directory) as tmp:
            stage = Path(tmp) / 'snapshot.zip'
            export_snapshot(self.service, job, stage, license_path=self.license_path, confirm=confirm)
            records = read_snapshot(stage)
            if records['lifecycle.json']['job_id'] != job:
                raise ValueError('checkpoint job mismatch')
            target = directory / (identifier + '.zip')
            # Link publishes complete archive without overwriting another snapshot.
            os.link(stage, target)
        return {'checkpoint_id': identifier, 'job_id':job, 'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}

    def records(self, job, checkpoint):
        licensing.require('handover', self.license_path)
        records = read_snapshot(self._archive(job, checkpoint))
        if records['lifecycle.json']['job_id'] != job:
            raise ValueError('checkpoint job mismatch')
        return records

    def list(self, job):
        licensing.require('handover', self.license_path)
        rows = []
        for path in self._directory(job).glob('*.zip'):
            if not ID.fullmatch(path.stem): continue
            try:
                data = self.records(job,path.stem)
                rows.append({'checkpoint_id':path.stem,'status':'READABLE', 'revision':data['lifecycle.json']['revision'], 'planning_revision':data['planning.json']['revision'], 'modified_at':datetime.fromtimestamp(path.stat().st_mtime,timezone.utc).isoformat()})
            except (ValueError, OSError):
                rows.append({'checkpoint_id':path.stem,'status':'INVALID'})
        return sorted(rows,key=lambda r:(r.get('modified_at',''),r['checkpoint_id']),reverse=True)

    def compare(self, job, left, right, *, base=None):
        a=self.records(job,left);b=self.records(job,right)
        return {**_compare_records(a,b,self.records(job,base) if base else None),
                'left':left,'right':right,'base':base}

    def restore(self, job, checkpoint, new_job, *, confirm):
        licensing.require('handover', self.license_path)
        records=self.records(job,checkpoint)
        if not callable(confirm) or confirm() is not True:
            raise PermissionError('restore requires confirmation')
        licensing.require('handover',self.license_path)
        if records!=self.records(job,checkpoint):
            raise ValueError('checkpoint changed during confirmation')
        return _publish_records(self.service,records,new_job)
