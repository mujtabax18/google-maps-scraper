"""Open web links using the operating system's registered browser."""
import shutil
import sys

from PySide6.QtCore import QProcess, QUrl
from PySide6.QtGui import QDesktopServices


def open_in_default_browser(url: QUrl | str, parent, on_error):
    # Rich-text links emit QUrl; map/settings signals emit plain URL strings.
    url = QUrl(url)
    if url.scheme().lower() not in ('http', 'https'):
        on_error()
        return
    if sys.platform.startswith('linux'):
        # GIO resolves the current x-scheme-handler MIME association directly.
        # Qt's desktop portal may retain a different browser on KDE/Wayland.
        gio = shutil.which('gio')
        launcher = gio or shutil.which('xdg-open')
        if not launcher:
            on_error()
            return
        process = QProcess(parent)
        process.setProgram(launcher)
        process.setArguments((['open'] if gio else []) + [url.toString()])

        def finished(code, status):
            if code != 0 or status == QProcess.ExitStatus.CrashExit:
                on_error()
            process.deleteLater()

        def failed(error):
            if error == QProcess.ProcessError.FailedToStart:
                on_error()
                process.deleteLater()

        process.finished.connect(finished)
        process.errorOccurred.connect(failed)
        process.start()
    elif not QDesktopServices.openUrl(url):
        on_error()
