#!/usr/bin/env python3
"""Optional desktop interface; the original CLI remains unchanged."""
import sys

if __name__ == "__main__":
    try:
        from desktop_gui.app import main
    except ModuleNotFoundError as exc:
        if exc.name and exc.name.startswith("PySide6"):
            sys.exit("GUI dependency missing. Run: python -m pip install -r requirements-gui.txt")
        raise
    raise SystemExit(main())
