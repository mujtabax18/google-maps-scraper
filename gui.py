#!/usr/bin/env python3
"""Optional desktop interface; the original CLI remains unchanged."""
import sys

if __name__ == "__main__":
    if '--run-scraper' in sys.argv[1:2]:
        import runpy
        sys.argv.pop(1)
        runpy.run_module('desktop_gui.runner', run_name='__main__')
        raise SystemExit(0)
    try:
        from desktop_gui.app import main
    except ModuleNotFoundError as exc:
        if exc.name and exc.name.startswith("PySide6"):
            sys.exit("GUI dependency missing. Run: python -m pip install -r requirements-gui.txt")
        raise
    raise SystemExit(main())
