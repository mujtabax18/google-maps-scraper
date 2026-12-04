import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from desktop_gui.updates import version_key, select_release, download_update, asset_name

spec = importlib.util.spec_from_file_location('release_script', Path(__file__).resolve().parents[1] / 'scripts/release.py')
release_script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release_script)


def release(version, *, draft=False, prerelease=False, complete=True):
    name = asset_name(version)
    return {'tag_name': 'v' + version, 'draft': draft, 'prerelease': prerelease,
            'assets': [{'name': item, 'state': 'uploaded'} for item in ([name, name + '.sha256'] if complete else [name])]}


class UpdateTests(unittest.TestCase):
    def test_stable_default_ignores_development_drafts_and_incomplete_builds(self):
        with patch('desktop_gui.updates.platform.system', return_value='Linux'), patch('desktop_gui.updates.platform.machine', return_value='x86_64'):
            stable = release('0.0.2')
            dev = release('0.0.3-dev.10', prerelease=True)
            items = [release('0.0.9', draft=True), release('0.0.8', complete=False), dev, stable]
            self.assertIs(select_release(items, '0.0.1-dev.1'), stable)
            self.assertIs(select_release(items, '0.0.1-dev.1', 'development'), dev)
            self.assertIsNone(select_release([dev], '0.0.1-dev.1'))
            self.assertIsNone(select_release(items, '1.0.0', 'development'))

    def test_semantic_versions_and_automatic_increment(self):
        self.assertGreater(version_key('0.0.1'), version_key('0.0.1-dev.99'))
        self.assertGreater(version_key('0.0.1-dev.10'), version_key('0.0.1-dev.9'))
        self.assertEqual(release_script.next_version([], 'development', 'patch'), '0.0.1-dev.1')
        self.assertEqual(release_script.next_version(['v0.0.1-dev.1'], 'development', 'patch'), '0.0.1-dev.2')
        self.assertEqual(release_script.next_version(['v0.0.1-dev.2'], 'stable', 'patch'), '0.0.1')
        self.assertEqual(release_script.next_version(['v0.0.1'], 'development', 'minor'), '0.1.0-dev.1')
        for value in ('1.0', '../evil', '1.2.3;bad'):
            with self.assertRaises(ValueError):
                version_key(value)

    def test_checksum_rejection_leaves_no_installer(self):
        import io
        from desktop_gui.version import REPOSITORY
        name = asset_name('0.0.2', system='linux', machine='x86_64')
        item = {'tag_name': 'v0.0.2', 'assets': [{'name': part, 'browser_download_url': f'https://github.com/{REPOSITORY}/releases/download/v0.0.2/{part}'} for part in (name, name + '.sha256')]}
        with tempfile.TemporaryDirectory() as directory, patch('desktop_gui.updates.asset_name', return_value=name), patch('desktop_gui.updates.read_url', return_value=('0' * 64 + '  ' + name).encode()), patch('desktop_gui.updates.urlopen', return_value=io.BytesIO(b'corrupt')):
            with self.assertRaisesRegex(ValueError, 'checksum mismatch'):
                download_update(item, directory)
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_frozen_child_dispatch(self):
        from desktop_gui.runtime import child_arguments
        with patch('sys.frozen', True, create=True):
            self.assertEqual(child_arguments(['scrape'], runner=True), ['--run-scraper', 'scrape'])
            self.assertEqual(child_arguments(['--demo']), ['--demo'])

    def test_valid_download_and_foreign_repository_rejection(self):
        import hashlib
        import io
        from desktop_gui.version import REPOSITORY
        name = asset_name('0.0.2', system='linux', machine='x86_64')
        content = b'fictional installer bytes'
        item = {'tag_name': 'v0.0.2', 'assets': [{'name': part, 'browser_download_url': f'https://github.com/{REPOSITORY}/releases/download/v0.0.2/{part}'} for part in (name, name + '.sha256')]}
        checksum = (hashlib.sha256(content).hexdigest() + '  ' + name).encode()
        with tempfile.TemporaryDirectory() as directory, patch('desktop_gui.updates.asset_name', return_value=name), patch('desktop_gui.updates.read_url', return_value=checksum), patch('desktop_gui.updates.urlopen', return_value=io.BytesIO(content)):
            path = download_update(item, directory)
            self.assertEqual(path.read_bytes(), content)
            item['assets'][0]['browser_download_url'] = 'https://example.com/installer'
            with self.assertRaisesRegex(ValueError, 'Unexpected installer URL'):
                download_update(item, directory)

    def test_draft_command_refuses_published_release(self):
        from desktop_gui.version import VERSION
        with patch.object(release_script, 'releases', return_value=[{'tag_name': 'v' + VERSION, 'draft': False}]), patch('sys.argv', ['release.py', 'draft']), patch('sys.stderr'):
            with self.assertRaises(SystemExit) as error:
                release_script.main()
            self.assertEqual(error.exception.code, 2)

    def test_update_preferences_default_stable_and_persist_opt_in(self):
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QApplication
        from desktop_gui.update_ui import UpdatesBox
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as directory:
            preferences = QSettings(str(Path(directory) / 'fictional.ini'), QSettings.Format.IniFormat)
            box = UpdatesBox(preferences)
            self.assertTrue(box.automatic.isChecked())
            self.assertEqual(box.channel.currentData(), 'stable')
            box.channel.setCurrentIndex(1)
            box.automatic.setChecked(False)
            box.pending = Path(directory) / 'fictional-installer'
            box.channel.setCurrentIndex(0)
            self.assertIsNone(box.pending)
            box.channel.setCurrentIndex(1)
            other = UpdatesBox(preferences)
            self.assertEqual(other.channel.currentData(), 'development')
            self.assertFalse(other.automatic.isChecked())
            with patch('desktop_gui.update_ui.find_update') as network:
                other.start_automatic()
                app.processEvents()
                network.assert_not_called()
            box.close()
            other.close()
