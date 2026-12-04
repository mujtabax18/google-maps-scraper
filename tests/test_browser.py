"""Check OS dispatch without launching a real browser."""
import unittest
from unittest.mock import Mock, patch

from PySide6.QtCore import QProcess, QUrl
from desktop_gui.browser import open_in_default_browser


class BrowserTests(unittest.TestCase):
    def test_linux_uses_os_mime_launcher_with_literal_url(self):
        url = QUrl('https://maps.google.com/?cid=123&query=cafe')
        error = Mock()
        with patch('desktop_gui.browser.sys.platform', 'linux'), patch('desktop_gui.browser.shutil.which', return_value='/usr/bin/gio'), patch('desktop_gui.browser.QProcess') as process_type, patch('desktop_gui.browser.QDesktopServices.openUrl') as qt_open:
            process_type.ExitStatus = QProcess.ExitStatus
            process_type.ProcessError = QProcess.ProcessError
            open_in_default_browser(url, None, error)
            process = process_type.return_value
            process.setProgram.assert_called_once_with('/usr/bin/gio')
            process.setArguments.assert_called_once_with(['open', url.toString()])
            process.start.assert_called_once_with()
            qt_open.assert_not_called()
            process.finished.connect.call_args.args[0](1, QProcess.ExitStatus.NormalExit)
            error.assert_called_once_with()

    def test_linux_falls_back_when_gio_is_missing(self):
        with patch('desktop_gui.browser.sys.platform', 'linux'), patch('desktop_gui.browser.shutil.which', side_effect=[None, '/usr/bin/xdg-open']), patch('desktop_gui.browser.QProcess') as process_type:
            open_in_default_browser(QUrl('https://example.com'), None, Mock())
            process_type.return_value.setProgram.assert_called_once_with('/usr/bin/xdg-open')
            process_type.return_value.setArguments.assert_called_once_with(['https://example.com'])

    def test_other_platforms_use_native_qt_dispatch(self):
        url = QUrl('https://example.com')
        with patch('desktop_gui.browser.sys.platform', 'win32'), patch('desktop_gui.browser.QDesktopServices.openUrl', return_value=True) as qt_open:
            open_in_default_browser(url, None, Mock())
            qt_open.assert_called_once_with(url)

    def test_string_links_use_linux_and_native_dispatch(self):
        for platform in ('linux', 'win32'):
            with self.subTest(platform=platform), patch('desktop_gui.browser.sys.platform', platform), patch('desktop_gui.browser.shutil.which', return_value='/usr/bin/gio'), patch('desktop_gui.browser.QProcess') as process_type, patch('desktop_gui.browser.QDesktopServices.openUrl', return_value=True) as qt_open:
                url = 'https://example.com/map?area=one&radius=2'
                error = Mock()
                open_in_default_browser(url, None, error)
                if platform == 'linux':
                    process_type.return_value.setArguments.assert_called_once_with(['open', url])
                    process_type.return_value.start.assert_called_once_with()
                    qt_open.assert_not_called()
                else:
                    qt_open.assert_called_once_with(QUrl(url))
                    process_type.assert_not_called()
                error.assert_not_called()

    def test_non_web_links_are_rejected(self):
        for url in (QUrl('file:///tmp/test'), 'file:///tmp/test'):
            with self.subTest(url=url), patch('desktop_gui.browser.QProcess') as process_type, patch('desktop_gui.browser.QDesktopServices.openUrl') as qt_open:
                error = Mock()
                open_in_default_browser(url, None, error)
                process_type.assert_not_called()
                qt_open.assert_not_called()
                error.assert_called_once_with()
