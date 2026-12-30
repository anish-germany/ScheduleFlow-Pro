"""SQLite run ledger; only explicit, verified planning attempts are archived."""
import sqlite3, json, os
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

class Archive:
    def __init__(self,path=None): self.path=str(path or os.getenv('SCHEDULEFLOW_DB','runs.sqlite'))
    def _connect(self):
        conn=sqlite3.connect(self.path,timeout=10)
        conn.execute('CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, created TEXT NOT NULL, payload TEXT NOT NULL)')
        return conn
    def save(self,record):
        record=dict(record,id=str(uuid4()),created=datetime.now(timezone.utc).isoformat())
        conn=self._connect()
        try:
            with conn: conn.execute('INSERT INTO runs VALUES (?,?,?)',(record['id'],record['created'],json.dumps(record,ensure_ascii=False)))
        finally: conn.close()
        return record
    def list(self):
        conn=self._connect()
        try: return conn.execute('SELECT id,created FROM runs ORDER BY created DESC').fetchall()
        finally: conn.close()
    def get(self,id):
        conn=self._connect()
        try:
            row=conn.execute('SELECT payload FROM runs WHERE id=?',(id,)).fetchone(); return json.loads(row[0]) if row else None
        finally: conn.close()
