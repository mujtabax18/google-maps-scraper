"""Local plan inbox shared with a stdio MCP host; no Qt dependency."""
import os
from pathlib import Path
from .history import History


def inbox_history():
    configured = os.environ.get('MAPS_EXPLORER_INBOX')
    if configured:
        path = Path(configured).expanduser().resolve()
    else:
        if os.name == 'nt':
            root = Path(os.environ.get('LOCALAPPDATA', Path.home() / 'AppData' / 'Local'))
        elif __import__('sys').platform == 'darwin':
            root = Path.home() / 'Library' / 'Application Support'
        else:
            root = Path(os.environ.get('XDG_DATA_HOME', Path.home() / '.local' / 'share'))
        path = root / 'maps-explorer' / 'planner-inbox.sqlite3'
    path.parent.mkdir(parents=True, exist_ok=True)
    return History(path, sidecar=False)
