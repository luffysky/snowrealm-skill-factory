"""Local, bounded audit persistence; SQLite serializes concurrent writers."""
import json
import sqlite3
import re
from datetime import datetime, timezone
from contextlib import closing
from pathlib import Path
from .protocol import dispatch, audit_line

class AuditStore:
    def __init__(self, directory):
        if Path(directory).is_symlink(): raise ValueError('unsafe audit directory')
        root = Path(directory).resolve()
        root.mkdir(parents=True, exist_ok=True)
        self.path = root / 'audit.sqlite3'
        if self.path.is_symlink():
            raise ValueError('unsafe audit path')
        with closing(self.connect()) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, event TEXT NOT NULL)')
    def connect(self):
        if self.path.is_symlink(): raise ValueError('unsafe audit path')
        return sqlite3.connect(self.path, timeout=5)
    def append(self, response):
        self._insert(audit_line(response))
    def _insert(self, event):
        with closing(self.connect()) as db, db:
            db.execute('INSERT INTO events(event) VALUES (?)', (event,))
    def append_command(self, command, ok, error_code=None):
        if not isinstance(command,str) or not re.fullmatch(r'[a-z][a-z-]{0,63}',command) or type(ok) is not bool:
            raise ValueError('invalid command event')
        if error_code not in (None,'FORBIDDEN','NOT_FOUND','INVALID_OR_CONFLICT','IO_ERROR','LOCAL_OPERATION_FAILED','INTERNAL_ERROR','CHECK_FAILED'):
            raise ValueError('invalid command error')
        self._insert(json.dumps({'timestamp':datetime.now(timezone.utc).isoformat(),
                                 'operation':'cli.'+command,'ok':ok,'error_code':error_code},
                                ensure_ascii=False,separators=(',',':'))+'\n')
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
        if audit is None:
            raise OSError('audit unavailable')
        audit.append(result)
    except (OSError, ValueError, sqlite3.Error):
        # Operation may already have committed: do not falsely report rollback.
        return {**result, 'audit_warning':'AUDIT_WRITE_FAILED'}
    return result
