#!/usr/bin/env bash
# Linux launcher: setup once, then reuse the same optional GUI environment.
set -euo pipefail
project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd -- "$project_dir"
if [[ ! -x .venv/bin/python ]]; then
    echo 'Creating the optional GUI environment (Python 3.11+ required)…'
    python3 -m venv .venv || {
        echo 'Could not create .venv. Install Python 3.11+ and your distribution’s python3-venv package.' >&2
        exit 1
    }
fi
.venv/bin/python -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' || {
    echo 'The .venv environment needs Python 3.11 or newer.' >&2
    exit 1
}
requirements_stamp="$(cat requirements.txt requirements-gui.txt | sha256sum | cut -d ' ' -f 1)"
if [[ ! -f .venv/.gui-requirements ]] || [[ "$(cat .venv/.gui-requirements)" != "$requirements_stamp" ]] || ! .venv/bin/python -c 'import PySide6.QtWidgets, curl_cffi, requests' 2>/dev/null; then
    echo 'Installing optional GUI dependencies (internet required on first setup)…'
    .venv/bin/python -m pip install -r requirements-gui.txt
    echo "$requirements_stamp" > .venv/.gui-requirements
fi
exec .venv/bin/python gui.py "$@"
