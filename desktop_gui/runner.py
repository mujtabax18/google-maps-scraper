"""Run the original CLI in a child process with cooperative stop over stdin."""
import _thread
import sys
import threading

from google_maps_scraper.cli import main
from desktop_gui.telemetry import notifications


def listen() -> None:
    for line in sys.stdin:
        if line.strip() == 'stop':
            _thread.interrupt_main()
            return


if __name__ == '__main__':
    threading.Thread(target=listen, daemon=True).start()
    with notifications():
        raise SystemExit(main())
