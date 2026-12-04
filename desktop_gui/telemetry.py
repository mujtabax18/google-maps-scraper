"""Child-process notifications around existing calls; core files stay untouched."""
import json
import threading
from contextlib import contextmanager
from unittest.mock import patch

PREFIX = 'MAPS_EXPLORER_EVENT '
_lock = threading.Lock()


def emit(event):
    with _lock:
        print(PREFIX + json.dumps(event, ensure_ascii=True), flush=True)


@contextmanager
def notifications():
    from google_maps_scraper import engine
    from google_maps_scraper.database import Database
    pending, add, checkpoint = engine._pending_jobs, Database.add_businesses, Database.record_search

    def jobs(*args, **kwargs):
        result = pending(*args, **kwargs)
        emit({'type': 'jobs', 'total': len(result)})
        return result

    def businesses(db, records, query):
        added = add(db, records, query)
        emit({'type': 'found', 'query': query, 'records': [
            {'cid': b.cid, 'name': b.name, 'is_new': b.cid in added} for b in records]})
        return added

    def search(db, query, status, places):
        result = checkpoint(db, query, status, places)
        emit({'type': 'checkpoint', 'query': query, 'status': status})
        return result

    with patch.object(engine, '_pending_jobs', jobs), patch.object(Database, 'add_businesses', businesses), patch.object(Database, 'record_search', search):
        yield
