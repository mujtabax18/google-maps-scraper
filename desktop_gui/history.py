"""Private GUI sidecar; never migrates or writes the scraper database."""
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import uuid


def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


class History:
    def __init__(self, database, *, sidecar=True):
        self.path = Path(str(database) + '.explorer.sqlite3') if sidecar else Path(database)
        with self.connect() as con:
            con.executescript('''
                CREATE TABLE IF NOT EXISTS batches (
                    id TEXT PRIMARY KEY, search TEXT, started TEXT, ended TEXT,
                    status TEXT, plan_id TEXT, notes TEXT DEFAULT '', quality TEXT DEFAULT 'Unrated');
                CREATE TABLE IF NOT EXISTS discoveries (
                    batch_id TEXT, cid TEXT, name TEXT, query TEXT, found TEXT, is_new INTEGER,
                    PRIMARY KEY(batch_id, cid));
                CREATE TABLE IF NOT EXISTS plans (
                    id TEXT PRIMARY KEY, created TEXT, source TEXT, request TEXT,
                    response TEXT, plan TEXT, quality TEXT DEFAULT 'Unrated', notes TEXT DEFAULT '');
            ''')

    def connect(self):
        # closing commits are explicit so no SQLite handles outlive operations.
        return closing(sqlite3.connect(self.path, timeout=2))

    def start(self, search, plan_id=None):
        key = uuid.uuid4().hex
        with self.connect() as con:
            con.execute('INSERT INTO batches(id,search,started,status,plan_id) VALUES(?,?,?,?,?)',
                        (key, search, now(), 'Running', plan_id))
            con.commit()
        return key

    def finish(self, key, status):
        if key:
            with self.connect() as con:
                con.execute('UPDATE batches SET status=?, ended=? WHERE id=?', (status, now(), key))
                con.commit()

    def found(self, key, records, query):
        with self.connect() as con:
            # Worker notifications can arrive out of insertion order. Preserve
            # the fact that a listing was new anywhere in this batch.
            con.executemany('''INSERT INTO discoveries VALUES(?,?,?,?,?,?)
                ON CONFLICT(batch_id,cid) DO UPDATE SET
                is_new=MAX(discoveries.is_new,excluded.is_new)''',
                            [(key, r['cid'], r['name'], query, now(), int(r['is_new'])) for r in records])
            con.commit()

    def rows(self):
        with self.connect() as con:
            con.row_factory = sqlite3.Row
            return [dict(r) for r in con.execute('''SELECT b.*, COUNT(d.cid) AS found,
                COALESCE(SUM(d.is_new),0) AS new, COUNT(d.cid)-COALESCE(SUM(d.is_new),0) AS existing
                FROM batches b LEFT JOIN discoveries d ON b.id=d.batch_id
                GROUP BY b.id ORDER BY b.started DESC, b.rowid DESC''')]

    def cids(self, key):
        with self.connect() as con:
            return {r[0] for r in con.execute('SELECT cid FROM discoveries WHERE batch_id=?', (key,))}

    def discoveries(self, key):
        with self.connect() as con:
            con.row_factory = sqlite3.Row
            return [dict(r) for r in con.execute('SELECT * FROM discoveries WHERE batch_id=? ORDER BY found, rowid', (key,))]

    def save_plan(self, source, request, response, plan):
        key = uuid.uuid4().hex
        with self.connect() as con:
            con.execute('INSERT INTO plans(id,created,source,request,response,plan) VALUES(?,?,?,?,?,?)',
                        (key, now(), source, request, response, json.dumps(plan)))
            con.commit()
        return key

    def plans(self):
        with self.connect() as con:
            con.row_factory = sqlite3.Row
            return [dict(r) for r in con.execute('SELECT * FROM plans ORDER BY created DESC, rowid DESC')]

    def review(self, table, key, quality, notes):
        if table not in ('plans', 'batches') or quality not in ('Unrated', 'Good', 'Needs work'):
            raise ValueError('Invalid review')
        with self.connect() as con:
            con.execute(f'UPDATE {table} SET quality=?, notes=? WHERE id=?', (quality, notes, key))
            con.commit()
