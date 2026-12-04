"""Run the original CLI in a child process with cooperative stop over stdin."""
import _thread
import sys
import threading

from google_maps_scraper.cli import main
from desktop_gui.telemetry import notifications
from desktop_gui.area_search import grid_center, runner_area


def listen() -> None:
    for line in sys.stdin:
        if line.strip() == 'stop':
            _thread.interrupt_main()
            return


if __name__ == '__main__':
    threading.Thread(target=listen, daemon=True).start()
    arguments, center, radius = runner_area(sys.argv[1:])
    sys.argv[1:] = arguments
    with grid_center(center, radius), notifications():
        raise SystemExit(main())
