"""Paths and child commands for source and bundled desktop launches."""
import os
from pathlib import Path
import sys


def data_directory():
    if sys.platform == 'win32':
        base = Path(os.environ.get('LOCALAPPDATA', Path.home() / 'AppData/Local'))
    else:
        base = Path(os.environ.get('XDG_DATA_HOME', Path.home() / '.local/share'))
    path = base / 'MapsExplorer'
    path.mkdir(parents=True, exist_ok=True)
    return path


def child_arguments(arguments, *, runner=False):
    if getattr(sys, 'frozen', False):
        return (['--run-scraper'] if runner else []) + arguments
    return (['-u', '-m', 'desktop_gui.runner'] if runner else [str(Path(__file__).resolve().parents[1] / 'gui.py')]) + arguments
