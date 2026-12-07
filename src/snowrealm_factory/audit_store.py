"""Local, bounded audit persistence; SQLite serializes concurrent writers."""
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from .protocol import dispatch, audit_line

class AuditStore:
    def __init__(self, directory):
        root = Path(directory).resolve()
        root.mkdir(parents=True, exist_ok=True)
        self.path = root / 'audit.sqlite3'
        if self.path.is_symlink():
            raise ValueError('unsafe audit path')
        with closing(self.connect()) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, event TEXT NOT NULL)')
    def connect(self):
        return sqlite3.connect(self.path, timeout=5)
    def append(self, response):
        event = audit_line(response)
        with closing(self.connect()) as db, db:
            db.execute('INSERT INTO events(event) VALUES (?)', (event,))
    def recent(self, limit=100):
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError('invalid limit')
        with closing(self.connect()) as db, db:
            return [json.loads(row[0]) for row in db.execute('SELECT event FROM events ORDER BY id DESC LIMIT ?', (limit,))]
    def export_jsonl(self, limit=100):
        return ''.join(json.dumps(row, ensure_ascii=False)+'\n' for row in reversed(self.recent(limit)))

def dispatch_logged(service, request, audit, *, authorize=None, license_path=None):
    result = dispatch(service, request, authorize=authorize, license_path=license_path)
    try:
        audit.append(result)
    except (OSError, sqlite3.Error):
        # Operation may already have committed: do not falsely report rollback.
        return {**result, 'audit_warning':'AUDIT_WRITE_FAILED'}
    return result
