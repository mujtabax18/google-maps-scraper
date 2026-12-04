"""Offline geographic, provider-contract and GUI regressions; no live requests."""
import io
import json
import math
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from desktop_gui.area_analysis import analyze, coordinates, distance_km
from desktop_gui.area_geometry import AreaSelection, circle_coordinates, validate_radius, EARTH_RADIUS_KM
from desktop_gui.area_search import grid_center, runner_area
from desktop_gui.area_workspace import AreaWorkspace, GOOGLE, OSM, SAVED, ProviderWorker
from desktop_gui.geographic_map import GeographicMap, world_point, geographic_point
from desktop_gui import map_providers

AREA = AreaSelection(0, 0, 2)


def response(value):
    return io.BytesIO(json.dumps(value).encode())


class AreaAnalysisTests(unittest.TestCase):
    def test_shared_radius_geometry_remains_valid_after_picker_removal(self):
        for invalid in ('', 'bad', 'NaN', 'inf', '-1', '0', '5.01'):
            with self.subTest(value=invalid), self.assertRaises(ValueError):
                validate_radius(invalid)
        lat, lon = 45, 60
        for radius in (.1, 2.75, 5):
            ring = circle_coordinates(lat, lon, radius)
            self.assertEqual(len(ring), 121)
            for dest_lat, dest_lon in ring:
                dlat = math.radians(dest_lat - lat)
                dlon = math.radians(dest_lon - lon)
                h = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat)) * math.cos(math.radians(dest_lat)) * math.sin(dlon / 2) ** 2
                distance = 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(h))
                self.assertAlmostEqual(distance, radius, places=8)

    def test_distance_boundary_duplicates_categories_and_unknown_values(self):
        boundary = circle_coordinates(0, 0, 2)[0]
        rows = [
            {'cid': 'one', 'name': 'Example', 'lat': 0, 'lng': 0, 'categories': 'Cafe,CAFE,Coffee shop', 'rating': 4, 'review_count': 0},
            {'cid': 'one', 'lat': 0, 'lng': 0, 'categories': 'Cafe'},
            {'cid': 'two', 'lat': boundary[0], 'lng': boundary[1], 'categories': 'cafe', 'rating': float('nan'), 'review_count': None},
            {'cid': 'outside', 'lat': .1, 'lng': 0, 'categories': 'Cafe'},
            {'cid': 'missing', 'lat': None, 'lng': None, 'categories': 'Cafe'},
            {'cid': 'invalid', 'lat': 91, 'lng': 0, 'categories': 'Cafe'},
            {'cid': 'other', 'lat': 0, 'lng': 0, 'categories': 'Cafe bar'},
        ]
        report = analyze(rows, AREA, 'CAFE')
        self.assertEqual([row['cid'] for row in report.rows], ['one', 'two'])
        self.assertEqual((report.duplicates, report.missing_coordinates, report.outside), (1, 2, 1))
        self.assertEqual(dict(report.category_counts)['cafe'], 2)
        self.assertEqual(report.mean_rating, 4)
        self.assertEqual(report.missing_ratings, 1)
        self.assertEqual(report.missing_review_counts, 1)
        self.assertEqual(report.review_total, 0)
        self.assertAlmostEqual(report.density, 2 / (math.pi * 4))
        self.assertEqual(len(analyze(rows, AREA).rows), 3)
        self.assertAlmostEqual(distance_km(0, 179.999, 0, -179.999), .22239, places=4)
        for value in (None, '', float('inf'), float('nan'), True, 91):
            with self.assertRaises(ValueError):
                coordinates(value, 0)

    def test_gui_grid_adapter_uses_selected_center_and_restores_core(self):
        from google_maps_scraper import grid
        original = grid.geocode
        args, center, radius = runner_area(['--gui-area=12,34', 'scrape', '--all', '--radius-km', '2'])
        self.assertEqual(args[0], 'scrape')
        with grid_center(center, radius):
            lat, lng, bbox = grid.geocode('unused')
            jobs = grid.make_grid(bbox, 2, radius_km=2)
            self.assertEqual((lat, lng), (12, 34))
            self.assertAlmostEqual(sum(j.lat for j in jobs) / len(jobs), 12, places=5)
            self.assertAlmostEqual(sum(j.lng for j in jobs) / len(jobs), 34, places=5)
        self.assertIs(grid.geocode, original)
        for value in ('NaN,0', '0,180', '86,0', 'bad'):
            with self.assertRaises(ValueError):
                runner_area([f'--gui-area={value}', 'scrape', '--all', '--radius-km', '2'])
        self.assertEqual(runner_area(['report'])[0], ['report'])


class ProviderTests(unittest.TestCase):
    def test_osm_request_and_partial_response(self):
        seen = []
        def opener(request, timeout):
            seen.append(request)
            self.assertEqual(timeout, 35)
            return response({'elements': [
                {'type': 'node', 'id': 1, 'lat': 0, 'lon': 0, 'tags': {'name': 'Example Cafe', 'amenity': 'cafe'}},
                {'type': 'way', 'id': 2, 'center': {'lat': .01, 'lon': 0}, 'tags': {'name': 'Example shop', 'shop': 'books'}},
            ]})
        rows = map_providers.osm_businesses(AREA, opener)
        self.assertEqual(rows[1]['osm_id'], 'way/2')
        self.assertEqual(rows[1]['lat'], .01)
        self.assertIn(b'around%3A2000', seen[0].data)
        self.assertIn('MapsExplorer', seen[0].get_header('User-agent'))
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            map_providers.osm_businesses(AREA, lambda *a, **k: response({'remark': 'timeout', 'elements': []}))

    def test_google_paid_contract_session_key_and_attributions(self):
        def opener(request, timeout):
            self.assertEqual(request.full_url, map_providers.GOOGLE_URL)
            self.assertEqual(request.get_header('X-goog-api-key'), 'example-session-key')
            body = json.loads(request.data)
            self.assertEqual(body['maxResultCount'], 20)
            self.assertEqual(body['includedTypes'], ['dentist'])
            self.assertEqual(body['locationRestriction']['circle']['radius'], 2000)
            return response({'places': [{'id': 'example', 'displayName': {'text': 'Example Dental'},
                                        'location': {'latitude': 0, 'longitude': 0},
                                        'attributions': [{'provider': 'Example provider'}]}]})
        rows = map_providers.google_businesses(AREA, 'example-session-key', 'dentist', opener)
        self.assertEqual(rows[0]['attributions'][0]['provider'], 'Example provider')
        self.assertIsNone(rows[0]['rating'])
        for key in ('', 'bad\nkey'):
            with self.assertRaises(ValueError):
                map_providers.google_businesses(AREA, key, opener=opener)
        with self.assertRaises(ValueError):
            map_providers.google_businesses(AREA, 'example', 'bad type', opener)

    def test_explicit_location_lookup_is_bounded_and_cached(self):
        map_providers._location_cache.clear()
        seen = []
        def opener(request, timeout):
            seen.append(request)
            return response({'features': [{'geometry': {'coordinates': [34, 12]},
                                          'properties': {'name': 'Example City', 'country': 'Example Country'}}]})
        results = map_providers.find_locations('Example City', opener)
        self.assertEqual(results, [('Example City, Example Country', 12, 34)])
        self.assertEqual(map_providers.find_locations('EXAMPLE CITY', opener), results)
        self.assertEqual(len(seen), 1)
        self.assertIn('limit=5', seen[0].full_url)
        with self.assertRaises(ValueError):
            map_providers.find_locations(' ', opener)
        map_providers._location_cache.clear()

    def test_provider_failure_messages_never_echo_secrets_or_raw_bodies(self):
        for code in (403, 429, 500):
            error = HTTPError('https://example.com/secret', code, 'example-secret', {}, None)
            with self.assertRaises(ValueError) as caught:
                map_providers.google_businesses(AREA, 'example-secret', opener=unittest.mock.Mock(side_effect=error))
            self.assertIn(str(code), str(caught.exception))
            self.assertNotIn('example-secret', str(caught.exception))
        for error in (URLError('example-secret'), TimeoutError()):
            with self.assertRaisesRegex(ValueError, 'unavailable'):
                map_providers.osm_businesses(AREA, unittest.mock.Mock(side_effect=error))
        with self.assertRaisesRegex(ValueError, 'invalid response'):
            map_providers.osm_businesses(AREA, lambda *a, **k: io.BytesIO(b'<html>failure</html>'))


class AreaWorkspaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.page = AreaWorkspace()
        self.page.set_area(AREA, 'Example district')

    def tearDown(self):
        self.page.close()
        self.page.deleteLater()
        self.app.processEvents()

    def test_saved_refresh_and_simple_source_separation(self):
        self.page.update_saved([{'cid': 'example', 'lat': 0, 'lng': 0, 'name': 'Example', 'categories': 'Cafe'}])
        self.assertEqual(len(self.page.matches), 1)
        cids, refreshes = [], []
        self.page.refresh_selected.connect(cids.append)
        self.page.refresh_all.connect(lambda: refreshes.append(True))
        self.page.businesses.selectRow(0)
        self.page.refresh_one_business()
        self.page.refresh.click()
        self.assertEqual(cids, ['example'])
        self.assertEqual(refreshes, [True])
        self.assertEqual(self.page.map_rows(), [])
        for obsolete in ('lat', 'lng', 'source', 'api_key', 'fetch', 'canvas'):
            self.assertFalse(hasattr(self.page, obsolete), obsolete)

    def test_provider_staleness_comparison_and_osm_only_pins(self):
        self.page.set_source(OSM)
        self.page.request_context = OSM, self.page.area
        self.page.accept_provider([{'osm_id': 'node/1', 'lat': 0, 'lng': 0, 'name': 'Example', 'categories': 'Cafe'}])
        self.assertEqual(len(self.page.map_rows()), 1)
        self.page.keep_comparison()
        self.assertEqual(len(self.page.comparisons), 1)
        self.assertEqual(self.page.comparisons[0][1], '2 km')
        self.page.set_area(AreaSelection(0, 0, 3))
        self.assertEqual(self.page.matches, [])
        self.assertFalse(self.page.compare_button.isEnabled())
        self.assertEqual(len(self.page.comparisons), 1)
        self.page.accept_provider([{'name': 'Old result', 'lat': 0, 'lng': 0}])
        self.assertEqual(self.page.matches, [])
        self.assertIn('Discarded', self.page.message.text())
        self.page.set_source(GOOGLE)
        self.assertEqual(self.page.map_rows(), [])
        self.assertIn('NOT a total', self.page.coverage.text())

    def test_demo_blocks_provider_requests_and_worker_clears_key(self):
        demo = AreaWorkspace(demo=True)
        demo.set_source(GOOGLE)
        with patch.object(ProviderWorker, 'start') as start:
            demo.fetch_data('example-session-key')
            start.assert_not_called()
        demo.deleteLater()
        worker = ProviderWorker(GOOGLE, AREA, 'example-session-key')
        results = []
        worker.result.connect(results.append)
        with patch.object(map_providers, 'google_businesses', return_value=[]):
            worker.run()
        self.assertEqual(worker.key, '')
        self.assertEqual(results, [[]])


class MapDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from desktop_gui.map_selection import MapSelectionDialog
        self.dialog = MapSelectionDialog(demo=True)
        self.dialog.show()
        self.app.processEvents()
        self.canvas = self.dialog.canvas

    def tearDown(self):
        self.dialog.worker = None
        self.dialog.reject()
        self.dialog.deleteLater()
        self.app.processEvents()

    def test_dialog_search_selects_pin_and_has_no_coordinates_or_provider_controls(self):
        from types import SimpleNamespace
        from PySide6.QtWidgets import QPushButton, QLineEdit
        self.dialog.worker = SimpleNamespace(query='Example City')
        self.dialog.search.setText('Example City')
        with patch.object(self.canvas.manager, 'get') as get:
            self.dialog.accept_locations([('Example City', 12, 34)])
            self.assertEqual(self.canvas.center, (12, 34))
            self.assertEqual(self.dialog.location_name, 'Example City')
            self.dialog.radius.setValue(3)
            self.assertEqual(self.dialog.area, AreaSelection(12, 34, 3))
            get.assert_not_called()
        self.assertFalse(hasattr(self.dialog, 'lat'))
        self.assertFalse(hasattr(self.dialog, 'lng'))
        self.assertIn('seven days', self.dialog.info.toolTip())
        self.assertIn('OpenStreetMap', self.dialog.credit.text())
        for button in self.dialog.findChildren(QPushButton):
            self.assertNotIn('OSM businesses', button.text())
            self.assertNotIn('API', button.text())
        self.assertEqual(self.dialog.search.echoMode(), QLineEdit.EchoMode.Normal)

    def test_map_pan_does_not_move_pin_and_dragging_pin_does(self):
        self.canvas.set_center(0, 0)
        self.canvas.zoom = 14
        original = self.canvas.center
        start = QPointF(self.canvas.width() / 2 + 100, self.canvas.height() / 2 + 50).toPoint()
        QTest.mousePress(self.canvas, Qt.MouseButton.LeftButton, pos=start)
        QTest.mouseMove(self.canvas, start + QPointF(70, 20).toPoint())
        QTest.mouseRelease(self.canvas, Qt.MouseButton.LeftButton, pos=start + QPointF(70, 20).toPoint())
        self.assertEqual(self.canvas.center, original)
        self.assertNotEqual(self.canvas.view_center, original)
        pin = self.canvas.to_pixel(*self.canvas.center).toPoint()
        QTest.mousePress(self.canvas, Qt.MouseButton.LeftButton, pos=pin)
        QTest.mouseMove(self.canvas, pin + QPointF(40, 0).toPoint())
        QTest.mouseRelease(self.canvas, Qt.MouseButton.LeftButton, pos=pin + QPointF(40, 0).toPoint())
        self.assertGreater(self.canvas.center[1], 0)
        before = self.canvas.center
        QTest.keyClick(self.canvas, Qt.Key.Key_Right)
        self.assertEqual(self.canvas.center, before)

    def test_click_wheel_and_double_click_zoom_and_keep_cursor_location(self):
        from PySide6.QtCore import QPoint
        from PySide6.QtGui import QWheelEvent
        self.canvas.zoom = 14
        target = QPointF(self.canvas.width() / 2 + 80, self.canvas.height() / 2 + 30)
        QTest.mouseClick(self.canvas, Qt.MouseButton.LeftButton, pos=target.toPoint())
        self.assertGreater(self.canvas.center[1], 0)
        before = self.canvas.point_at(target)
        zoom = self.canvas.zoom
        event = QWheelEvent(target, target, QPoint(), QPoint(0, 120), Qt.MouseButton.NoButton,
                            Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False)
        QApplication.sendEvent(self.canvas, event)
        self.assertEqual(self.canvas.zoom, zoom + 1)
        after = self.canvas.point_at(target)
        self.assertAlmostEqual(before[0], after[0])
        self.assertAlmostEqual(before[1], after[1])
        QTest.mouseDClick(self.canvas, Qt.MouseButton.LeftButton, pos=target.toPoint())
        self.assertEqual(self.canvas.zoom, zoom + 2)

    def test_open_loads_map_automatically_and_cancel_ignores_late_search(self):
        from desktop_gui.map_selection import MapSelectionDialog
        from types import SimpleNamespace
        dialog = MapSelectionDialog()
        with patch.object(dialog.canvas, 'enable_tiles') as enable:
            dialog.show()
            self.app.processEvents()
            enable.assert_called_once()
        self.assertFalse(dialog.use_area.isEnabled())
        dialog.worker = SimpleNamespace(query='Example')
        dialog.search.setText('Example')
        dialog.reject()
        before = dialog.canvas.center
        dialog.accept_locations([('Example', 12, 34)])
        self.assertEqual(dialog.canvas.center, before)
        dialog.worker = None
        dialog.deleteLater()

    def test_mercator_roundtrip_and_cached_tiles_do_not_request_network(self):
        for lat, lng in ((0, 0), (80, 179), (-70, -179)):
            actual = geographic_point(world_point(lat, lng, 12), 12)
            self.assertAlmostEqual(actual[0], lat)
            self.assertAlmostEqual(actual[1], lng)
        from PySide6.QtGui import QPixmap
        with tempfile.TemporaryDirectory() as folder:
            self.canvas.cache = Path(folder)
            pixmap = QPixmap(256, 256)
            pixmap.fill(Qt.GlobalColor.white)
            pixmap.save(str(self.canvas.cache / '2-1-1.png'))
            with patch.object(self.canvas.manager, 'get') as get:
                self.assertFalse(self.canvas.load_tile((2, 1, 1)).isNull())
                get.assert_not_called()


class MapSettingsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_provider_options_and_session_only_key_live_in_settings(self):
        from PySide6.QtCore import QSettings
        from desktop_gui.planner_ui import SettingsPage
        with tempfile.TemporaryDirectory() as folder:
            preferences = QSettings(str(Path(folder) / 'settings.ini'), QSettings.Format.IniFormat)
            page = SettingsPage(preferences)
            self.assertEqual(page.provider_source.currentData(), SAVED)
            self.assertFalse(page.load_comparison.isEnabled())
            page.provider_source.setCurrentIndex(page.provider_source.findData(GOOGLE))
            self.assertFalse(page.google_box.isHidden())
            page.google_key.setText('example-session-key')
            requests = []
            page.load_area_data.connect(lambda: requests.append(True))
            page.load_comparison.click()
            self.assertEqual(requests, [True])
            self.assertNotIn('example-session-key', str(preferences.allKeys()))
            self.assertFalse(Path(folder, 'settings.ini').exists())
            page.google_key.clear()
            page.deleteLater()
