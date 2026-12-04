"""Offline secrets, persistence and enforcement regressions with fictional keys."""
import json
from pathlib import Path
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import MagicMock, patch
from desktop_gui.api_accounts import KeyVault, UsageStore
from desktop_gui.planning import openai_response


class AccountTests(unittest.TestCase):
    def test_encrypted_round_trip_wrong_password_tamper_delete_and_lock(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'keys.vault'
            vault = KeyVault(path)
            with self.assertRaises(ValueError):
                vault.save('openai', 'example-secret')
            vault.unlock('fictional-password-123')
            for provider in ('openai', 'google_places', 'other'):
                vault.save(provider, 'example-secret-' + provider)
            raw = path.read_bytes()
            self.assertNotIn(b'example-secret', raw)
            self.assertNotIn(b'fictional-password', raw)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            vault.lock()
            self.assertEqual(vault.keys, {})
            with self.assertRaises(ValueError):
                vault.unlock('wrong-password-123')
            self.assertEqual(path.read_bytes(), raw)
            vault.unlock('fictional-password-123')
            self.assertEqual(vault.keys['other'], 'example-secret-other')
            vault.save('other', '')
            vault.unlock('fictional-password-123')
            self.assertNotIn('other', vault.keys)
            path.write_bytes(raw[:-10] + b'tampered!!')
            with self.assertRaises(ValueError):
                vault.unlock('fictional-password-123')
            self.assertIsNone(vault.cipher)

    def test_reservation_limits_unknown_tokens_month_and_provider_isolation(self):
        with tempfile.TemporaryDirectory() as folder:
            store = UsageStore(Path(folder) / 'usage.sqlite3')
            store.set_limits('openai', 2, 100, 20)
            identifier = store.reserve('openai', 80)
            with self.assertRaises(ValueError):
                store.reserve('openai', 21)
            store.complete(identifier, {'input_tokens': 10, 'output_tokens': 5})
            store.reserve('openai', 80)
            self.assertEqual(store.stats('openai'), (2, 10, 5, 80))
            with self.assertRaises(ValueError):
                UsageStore(store.path).reserve('openai', 1)
            store.set_limits('google_places', 0, 0, 1)
            with self.assertRaises(ValueError):
                store.reserve('google_places')
            with patch.object(UsageStore, 'month', return_value='2099-01'):
                store.reserve('openai', 1)
                self.assertEqual(store.stats('openai')[0], 1)

    def test_concurrent_requests_cannot_exceed_request_limit(self):
        with tempfile.TemporaryDirectory() as folder:
            store = UsageStore(Path(folder) / 'usage.sqlite3')
            store.set_limits('google_places', 1, 0, 1)
            def attempt(_):
                try:
                    store.reserve('google_places')
                    return True
                except ValueError:
                    return False
            with ThreadPoolExecutor(max_workers=4) as pool:
                self.assertEqual(sum(pool.map(attempt, range(4))), 1)

    def test_openai_usage_failure_reservation_and_no_network_when_blocked(self):
        with tempfile.TemporaryDirectory() as folder:
            store = UsageStore(Path(folder) / 'usage.sqlite3')
            store.set_limits('openai', 2, 100000, 100)
            opener = MagicMock()
            opener.open.return_value.__enter__.return_value.read.return_value = json.dumps({
                'status': 'incomplete', 'usage': {'input_tokens': 40, 'output_tokens': 100}}).encode()
            with patch('desktop_gui.planning.request.build_opener', return_value=opener):
                with self.assertRaises(ValueError):
                    openai_response('Example plan', 'example-model', 'example-key', usage_store=store)
                self.assertEqual(store.stats('openai'), (1, 40, 100, 0))
                self.assertEqual(json.loads(opener.open.call_args.args[0].data)['max_output_tokens'], 100)
                opener.open.side_effect = TimeoutError()
                with self.assertRaises(ValueError):
                    openai_response('Example plan', 'example-model', 'example-key', usage_store=store)
                self.assertGreater(store.stats('openai')[3], 100)
                opener.reset_mock()
                with self.assertRaises(ValueError):
                    openai_response('Example plan', 'example-model', 'example-key', usage_store=store)
                opener.open.assert_not_called()

    def test_ui_saves_and_reloads_integrated_keys_without_plaintext_preferences(self):
        from PySide6.QtWidgets import QApplication, QLineEdit
        from desktop_gui.api_settings import ApiSettings
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            fields = {'openai': QLineEdit(), 'google_places': QLineEdit()}
            page = ApiSettings(fields, folder)
            page.password.setText('fictional-password-123')
            page.unlock()
            fields['openai'].setText('example-openai-secret')
            page.save_key()
            page.lock()
            self.assertEqual(fields['openai'].text(), '')
            page.password.setText('fictional-password-123')
            page.unlock()
            self.assertEqual(fields['openai'].text(), 'example-openai-secret')
            page.save_key(delete=True)
            self.assertEqual(fields['openai'].text(), '')
            page.deleteLater()

    def test_google_worker_limit_blocks_dispatch(self):
        from desktop_gui.area_workspace import ProviderWorker, GOOGLE
        from desktop_gui.area_geometry import AreaSelection
        with tempfile.TemporaryDirectory() as folder:
            store = UsageStore(Path(folder) / 'usage.sqlite3')
            store.set_limits('google_places', 1, 0, 1)
            worker = ProviderWorker(GOOGLE, AreaSelection(0, 0, 1), 'example-key', usage=store)
            with patch('desktop_gui.map_providers.google_businesses', return_value=[]) as call:
                worker.run()
                self.assertEqual(call.call_count, 1)
                worker.run()
                self.assertEqual(call.call_count, 1)
            self.assertEqual(store.stats('google_places')[0], 1)
            self.assertEqual(worker.key, '')
