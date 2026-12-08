"""Local immutable-by-convention research history and confirmed planning intake."""
import hashlib
import json
import os
import re
import tempfile
from . import licensing
from .opportunity import read_record, validate, select

SHA = re.compile(r'[a-f0-9]{64}')


class ResearchStore:
    def __init__(self, service, license_path=None):
        self.service = service
        self.license_path = license_path

    def _root(self, job):
        directory = self.service.store.directory(job)
        root = directory / 'references' / 'research'
        if root.parent.is_symlink() or root.is_symlink():
            raise ValueError('unsafe research directory')
        return root

    def _get(self, job, sha):
        if not isinstance(sha, str) or not SHA.fullmatch(sha):
            raise ValueError('invalid research digest')
        path = self._root(job) / (sha + '.json')
        if path.is_symlink():
            raise ValueError('unsafe research record')
        record = read_record(path)
        if validate(record)['research_sha256'] != sha:
            raise ValueError('research integrity mismatch')
        return record

    def save(self, job, path):
        licensing.require('discover', self.license_path)
        record = read_record(path)
        report = validate(record)
        sha = report['research_sha256']
        directory = self.service.store.directory(job)
        with self.service.store.locked(directory):
            self.service.store.read(job)
            root = self._root(job)
            root.mkdir(parents=True, exist_ok=True)
            target = root / (sha + '.json')
            if target.exists() or target.is_symlink():
                self._get(job, sha)
                return report
            if len(list(root.glob('*.json'))) >= 100:
                raise ValueError('research history limit')
            fd, tmp = tempfile.mkstemp(dir=root, prefix='.research-')
            try:
                with os.fdopen(fd, 'w', encoding='utf-8') as f:
                    json.dump(record, f, ensure_ascii=False, separators=(',', ':'))
                    f.flush(); os.fsync(f.fileno())
                os.replace(tmp, target)
            finally:
                if os.path.exists(tmp): os.unlink(tmp)
        return report

    def history(self, job):
        licensing.require('discover', self.license_path)
        directory = self.service.store.directory(job)
        with self.service.store.locked(directory):
            self.service.store.read(job)
            rows = []
            for path in sorted(self._root(job).glob('*.json')):
                if not SHA.fullmatch(path.stem): continue
                try:
                    record = self._get(job, path.stem)
                    rows.append({'sha256':path.stem,'market':record['market'],'mode':record['mode'],
                                 'candidate_count':len(record['candidates']),'status':'READABLE'})
                except (ValueError, OSError, KeyError, TypeError):
                    rows.append({'sha256':path.stem,'status':'INVALID'})
            return {'research':rows}

    def compare(self, job, left, right):
        licensing.require('discover', self.license_path)
        directory = self.service.store.directory(job)
        with self.service.store.locked(directory):
            a,b = self._get(job,left), self._get(job,right)
        if (a['market'],a['mode'],a['research_language']) != (b['market'],b['mode'],b['research_language']):
            raise ValueError('compare matching market, mode and language')
        def index(r):
            scores = {c['id']:c for c in validate(r)['candidates']}
            return {' '.join(c['name'].casefold().split()):{'candidate':c,'assessment':scores[c['id']]} for c in r['candidates']}
        x,y = index(a),index(b)
        return {'added':sorted(y.keys()-x.keys()),'removed':sorted(x.keys()-y.keys()),
                'changed':sorted(k for k in x.keys()&y.keys() if x[k]!=y[k]),
                'sources_changed':a['sources']!=b['sources'],'left':left,'right':right,'production_authorized':False}

    def promote(self, job, sha, candidate, *, confirm):
        licensing.require('discover', self.license_path)
        directory = self.service.store.directory(job)
        def ready():
            plan = directory / 'planning.json'
            if self.service.store.read(job)['status']!='QUEUED' or plan.exists() or plan.is_symlink():
                raise ValueError('requires queued job without planning')
        with self.service.store.locked(directory):
            ready(); record=self._get(job,sha)
        result=select(record,candidate,expected_sha256=sha,confirm=confirm,license_path=self.license_path)
        licensing.require('discover', self.license_path)
        with self.service.store.locked(directory):
            ready(); record=self._get(job,sha)
            chosen=next(c for c in record['candidates'] if c['id']==candidate)
            refs={a['source_id'] for a in chosen['alternatives']}
            for f in chosen['factors'].values():
                if f is not None: refs.update(f['source_ids'])
            content='# Selected research candidate (unverified input)\n\n'+json.dumps({
                'research_sha256':sha,'market':record['market'],'research_language':record['research_language'],
                'candidate':chosen,'sources':[s for s in record['sources'] if s['id'] in refs]},ensure_ascii=False,indent=2)
            raw=content.encode('utf-8')
            if len(raw)>1024*1024: raise ValueError('selected candidate exceeds intake limit')
            intake={'schema_version':1,'mode':'REFERENCE_INTAKE','documents':[{
                'source_id':'D001','path':'selected-candidate.md','content':content,
                'sha256':hashlib.sha256(raw).hexdigest(),'line_count':len(content.splitlines())}],
                'status':'REVIEW_REQUIRED','production_authorized':False}
            self.service._save(directory,{'schema_version':1,'revision':0,'intake':intake,
                                          'review':None,'tasks':[],'approval':None,'production_authorized':False})
        return {**result,'job_id':job,'next':'REVIEW_REQUIREMENTS','revision':0}
