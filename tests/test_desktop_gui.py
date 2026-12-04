"""Offline integration checks. Run: QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v"""
import json
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6.QtCore import QProcess, Qt
from PySide6.QtWidgets import QApplication

from desktop_gui.app import Window
from desktop_gui.data import BUSINESS_FIELDS, export_rows, maps_url, read_data
from google_maps_scraper.database import Database
from google_maps_scraper.cli import build_parser


class DesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'state.sqlite3'
        db = Database(self.path)
        db.close()
        with closing(sqlite3.connect(self.path)) as con:
            con.executemany('INSERT INTO places(cid, name, rating, review_count, email, business_status) VALUES(?,?,?,?,?,?)', [
                ('100', 'Alpha Clinic', 4.8, 100, 'hello@example.com', 'OPERATIONAL'),
                ('200', 'Beta Cafe', 3.2, 9, '', 'CLOSED_TEMPORARILY'),
                ('300', '東京 Dental', 4.9, 20, '=HYPERLINK("bad")', 'OPERATIONAL'),
            ])
            con.execute("INSERT INTO reviews(place_cid, review_id, reviewer_name, rating, text) VALUES('100','r1','Sam',5,'Excellent')")

            con.commit()

    def tearDown(self):
        self.temp.cleanup()

    def wait_for(self, condition):
        deadline = time.monotonic() + 10
        while not condition() and time.monotonic() < deadline:
            self.app.processEvents()
            time.sleep(.01)
        self.assertTrue(condition(), 'Timed out waiting for Qt operation')

    def test_graphs_follow_explore_filters_and_theme(self):
        window = Window(self.path)
        window.show()
        try:
            self.wait_for(lambda: window.loader is None)
            page = window.explore_page
            window.pages_nav.setCurrentWidget(page)
            page.tabs.setCurrentWidget(page.graphs)
            self.app.processEvents()
            self.assertEqual(page.tabs.tabText(page.tabs.indexOf(page.area_tools)), 'Statistics')
            self.assertEqual(page.graphs.data['business_count'], 3)
            self.assertEqual(page.graphs.data['saved_reviews'], 1)
            page.search.setText('Beta Cafe')
            self.assertEqual(page.graphs.data['business_count'], page.proxies[0].rowCount())
            self.assertEqual(page.graphs.data['saved_reviews'], page.proxies[1].rowCount())
            self.assertEqual(page.graphs.data['business_count'], 1)
            self.assertEqual(page.graphs.data['reported_reviews'], 9)
            self.assertEqual(page.graphs.data['saved_reviews'], 0)
            self.assertFalse(page.export_button.isEnabled())
            for theme in ('Light', 'Dark'):
                window.theme_choice.setCurrentText(theme)
                window.apply_theme()
                for style in range(page.graphs.trend_style.count()):
                    page.graphs.trend_style.setCurrentIndex(style)
                    self.app.processEvents()
                    self.assertFalse(page.graphs.charts['trend'][1].grab().isNull())
            page.minimum.setValue(5)
            page.maximum.setValue(1)
            self.assertFalse(page.valid)
            self.assertEqual(page.graphs.data['business_count'], 0)
            self.assertIn('Correct', page.graphs.scope.text())
            page.reset()
            self.assertEqual(page.graphs.data['business_count'], 3)
            page.tabs.setCurrentIndex(0)
            self.assertTrue(page.export_button.isEnabled())
        finally:
            window.close()

    def test_start_page_advanced_preserves_arguments(self):
        window = Window(self.path)
        window.show()
        try:
            self.wait_for(lambda: window.loader is None)
            self.assertIs(window.pages_nav.currentWidget(), window.start_page)
            self.assertFalse(window.advanced_panel.isVisible())
            self.assertTrue(window.category.isVisible())
            self.assertTrue(window.location.isVisible())
            self.assertTrue(window.start.isVisible())
            window.category.setText('Dentists')
            window.location.setText('Example City')
            defaults = window.build_arguments()
            window.advanced_toggle.click()
            self.assertTrue(window.workers.isVisible())
            self.assertEqual(defaults, window.build_arguments())
            window.grid.setChecked(True)
            window.pages.setValue(0)
            window.workers.setValue(5)
            window.cell.setValue(3.5)
            window.radius.setValue(12)
            window.details.setChecked(False)
            window.emails.setChecked(False)
            window.reviews.setChecked(True)
            window.research.setChecked(True)
            window.lang.setText('fr')
            window.country.setText('ca')
            window.proxy_file.setText(str(Path(self.temp.name) / 'fictional-proxies.txt'))
            expanded = window.build_arguments()
            window.advanced_toggle.click()
            self.assertFalse(window.advanced_panel.isVisible())
            self.assertEqual(expanded, window.build_arguments())
            ns = build_parser().parse_args(expanded[3:])
            self.assertEqual((ns.workers, ns.max_pages, ns.cell_km, ns.radius_km), (5, 0, 3.5, 12))
            self.assertEqual((ns.lang, ns.gl), ('fr', 'ca'))
            self.assertTrue(ns.no_details and ns.no_emails and ns.reviews and ns.research)
            self.assertEqual(ns.proxy_file, window.proxy_file.text())
        finally:
            window.close()

    def test_fictional_demo_is_temporary_and_cannot_extract(self):
        from desktop_gui.demo import create_demo
        path = Path(self.temp.name) / 'demo.sqlite3'
        create_demo(path)
        window = Window(path, demo=True)
        try:
            self.wait_for(lambda: window.loader is None)
            self.assertEqual(len(window.models[0].rows), 8)
            self.assertEqual(len(window.models[1].rows), 1)
            self.assertTrue(all('Fictional' in row['description'] for row in window.models[0].rows))
            self.assertFalse(window.open_db.isEnabled())
            self.assertFalse(window.planner.isEnabled())
            with patch.object(window.process, 'start') as start:
                window.start_run()
                window.run_plan({'searches': []}, None)
                start.assert_not_called()
            window.start.click()
            self.assertIs(window.pages_nav.currentWidget(), window.explore_page)
        finally:
            window.close()

    def test_area_research_prepares_grid_without_starting_or_reloading(self):
        from desktop_gui.area_geometry import AreaSelection
        from desktop_gui.area_search import runner_area
        window = Window(self.path)
        try:
            self.wait_for(lambda: window.loader is None)
            self.assertNotIn('Area picker', [window.pages_nav.tabText(i) for i in range(window.pages_nav.count())])
            self.assertFalse(hasattr(window, 'area_picker'))
            area = AreaSelection(12, 34, 2)
            with patch.object(window.process, 'start') as start, patch.object(window, 'load_data') as load:
                window.prepare_area_scrape(area, 'Dentists')
                args = window.build_arguments()
                stripped, center, radius = runner_area(args[3:])
                ns = build_parser().parse_args(stripped)
                self.assertEqual(center, '12,34')
                self.assertEqual(float(radius), 2)
                self.assertEqual(ns.radius_km, 2)
                self.assertEqual(ns.category, 'Dentists')
                self.assertTrue(window.grid.isChecked())
                self.assertTrue(window.use_area.isChecked())
                self.assertIs(window.pages_nav.currentWidget(), window.start_page)
                start.assert_not_called()
                load.assert_not_called()
            window.location.setText('Example City')
            with self.assertRaisesRegex(ValueError, 'Location changed'):
                window.build_arguments()
            window.use_area.setChecked(False)
            self.assertNotIn('--gui-area=12,34', window.build_arguments())
        finally:
            window.close()

    def test_start_map_dialog_accept_cancel_and_settings_routing(self):
        from desktop_gui.area_geometry import AreaSelection
        from desktop_gui.area_workspace import GOOGLE
        window = Window(self.path)
        window.show()
        try:
            self.wait_for(lambda: window.loader is None)
            with patch('desktop_gui.geographic_map.GeographicMap.enable_tiles') as tiles, patch.object(window.process, 'start') as start, patch.object(window, 'load_data') as load:
                window.choose_area.click()
                self.assertTrue(window.map_dialog.isVisible())
                tiles.assert_called_once()
                window.map_dialog.set_area(AreaSelection(12, 34, 3), 'Example City')
                window.map_dialog.reject()
                self.assertIsNone(window.selected_scrape_area)
                window.choose_area.click()
                window.map_dialog.set_area(AreaSelection(12, 34, 3), 'Example City')
                window.map_dialog.use_area.click()
                self.assertEqual(window.selected_scrape_area, AreaSelection(12, 34, 3))
                self.assertEqual(window.location.text(), 'Example City')
                self.assertIn('3 km', window.area_hint.text())
                self.assertNotIn('12.0', window.location.text())
                self.assertIs(window.pages_nav.currentWidget(), window.start_page)
                self.assertEqual(window.area_research.area, window.selected_scrape_area)
                window.choose_area.click()
                window.map_dialog.set_area(AreaSelection(20, 40, 4), 'Another place')
                window.map_dialog.reject()
                self.assertEqual(window.selected_scrape_area, AreaSelection(12, 34, 3))
                self.assertEqual(window.location.text(), 'Example City')
                start.assert_not_called()
                load.assert_not_called()
            with patch.object(window.area_research, 'fetch_data') as fetch:
                window.settings_page.provider_source.setCurrentIndex(window.settings_page.provider_source.findData(GOOGLE))
                window.settings_page.google_key.setText('example-session-key')
                fetch.assert_not_called()
                window.settings_page.load_comparison.click()
                fetch.assert_called_once_with('example-session-key', '', window.settings_page.api_accounts.usage)
        finally:
            window.close()

    def test_map_and_settings_string_links_reach_browser_as_qurls(self):
        from PySide6.QtCore import QUrl
        window = Window(self.path)
        try:
            self.wait_for(lambda: window.loader is None)
            with patch('desktop_gui.geographic_map.GeographicMap.enable_tiles'):
                window.open_map_picker()
            with patch('desktop_gui.browser.sys.platform', 'win32'), patch('desktop_gui.browser.QDesktopServices.openUrl', return_value=True) as browser:
                window.map_dialog.credit.linkActivated.emit('https://example.com/attribution')
                window.map_dialog.info.menu().actions()[0].trigger()
                window.settings_page.open_url.emit('https://example.com/api-guide')
                window.area_research.open_url.emit('https://example.com/listing')
                self.assertEqual(browser.call_count, 4)
                self.assertTrue(all(isinstance(call.args[0], QUrl) for call in browser.call_args_list))
        finally:
            window.close()

    def test_merged_explore_is_table_first_and_rows_open_details_dialogs(self):
        from PySide6.QtTest import QTest
        window = Window(self.path)
        window.show()
        try:
            self.wait_for(lambda: window.loader is None)
            page = window.explore_page
            window.pages_nav.setCurrentWidget(page)
            self.app.processEvents()
            self.assertNotIn('Extracted data', [window.pages_nav.tabText(i) for i in range(window.pages_nav.count())])
            self.assertFalse(hasattr(window, 'extracted_data'))
            self.assertFalse(page.advanced_panel.isVisible())
            self.assertFalse(page.minimum.isVisible())
            for button, name in ((page.refresh_selected_button, 'Refresh selected'), (page.refresh_all_button, 'Refresh all')):
                self.assertEqual(button.text(), '')
                self.assertEqual(button.accessibleName(), name)
                self.assertIn(name, button.toolTip())
                self.assertFalse(button.icon().isNull())
            self.assertGreater(page.tables[0].height(), page.height() * .65)
            self.assertTrue(page.tables[0].isColumnHidden(BUSINESS_FIELDS.index('cid')))
            self.assertFalse(page.details_dialog.isVisible())
            table = page.tables[0]
            point = table.visualRect(page.proxies[0].index(0, 0)).center()
            with patch('desktop_gui.app.open_in_default_browser') as browser:
                QTest.mouseClick(table.viewport(), Qt.MouseButton.LeftButton, pos=point)
                self.assertFalse(page.details_dialog.isVisible())
                self.assertEqual(page.current['cid'], '100')
                QTest.mouseDClick(table.viewport(), Qt.MouseButton.LeftButton, pos=point)
                self.assertTrue(page.details_dialog.isVisible())
                self.assertIn('Alpha Clinic', page.info.toPlainText())
                self.assertIn('Cid', page.info.toPlainText())
                browser.assert_not_called()
                page.details_dialog.reject()
                QTest.mouseClick(table.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.ControlModifier,
                                 table.visualRect(page.proxies[0].index(1, 0)).center())
                self.assertFalse(page.details_dialog.isVisible())
                QTest.keyClick(table, Qt.Key.Key_Return)
                self.assertTrue(page.details_dialog.isVisible())
                page.details_dialog.reject()
                page.tabs.setCurrentIndex(1)
                review_table = page.tables[1]
                QTest.mouseClick(review_table.viewport(), Qt.MouseButton.LeftButton,
                                 pos=review_table.visualRect(page.proxies[1].index(0, 0)).center())
                self.assertTrue(page.review_dialog.isVisible())
                self.assertIn('Excellent', page.review_dialog.browser.toPlainText())
                browser.assert_not_called()
            page.review_dialog.reject()
            page.tabs.setCurrentIndex(0)
            page.advanced_toggle.click()
            self.assertTrue(page.advanced_panel.isVisible())
            self.assertTrue(page.minimum.isVisible())
            self.assertTrue(page.maximum.isVisible())
            page.minimum.setValue(4)
            page.locations.setText('Example City')
            page.advanced_toggle.click()
            self.assertFalse(page.advanced_panel.isVisible())
            self.assertEqual(page.locations.text(), 'Example City')
            self.assertTrue(page.active_filters.isVisible())
            self.assertIn('minimum rating', page.active_filters.text())
            self.assertFalse(page.minimum.isVisible())
            page.reset()
            self.assertEqual(page.proxies[0].rowCount(), 3)
            page.tabs.setCurrentIndex(2)
            self.assertEqual(page.export_data(), ([], ()))
            self.assertFalse(page.export_buttons[0].isEnabled())
        finally:
            window.close()

    def test_details_links_follow_theme_and_review_refresh_is_scoped(self):
        from PySide6.QtGui import QPalette
        from desktop_gui.details import RecordDetailsDialog
        from desktop_gui.themes import palette_for
        dialog = RecordDetailsDialog(None, lambda url: None)
        try:
            row = {'cid': 'example', 'name': 'Example', 'website': 'https://example.com'}
            for theme in ('Light', 'Dark'):
                dialog.browser.setPalette(palette_for(theme))
                dialog.set_record(row, BUSINESS_FIELDS)
                cursor = dialog.browser.document().find(row['website'])
                self.assertEqual(cursor.charFormat().foreground().color(), palette_for(theme).color(QPalette.ColorRole.Link))
        finally:
            dialog.close()
        window = Window(self.path)
        try:
            self.wait_for(lambda: window.loader is None)
            page = window.explore_page
            review = window.models[1].rows[0]
            page.review_dialog.open_record(review, window.models[1].fields)
            with patch.object(window, 'load_data') as load:
                page.refresh_review()
                load.assert_called_once_with('100')
            revision = page.review_dialog.browser.document().revision()
            window.accept_data(*read_data(self.path))
            self.assertEqual(page.review_dialog.browser.document().revision(), revision)
        finally:
            window.close()

    def test_read_is_non_destructive_and_complete(self):
        before = self.path.read_bytes()
        rows, reviews = read_data(self.path)
        self.assertEqual(len(rows), 3)
        self.assertEqual(reviews[0]['text'], 'Excellent')
        self.assertEqual(rows[0]['google_maps_url'], 'https://maps.google.com/?cid=100')
        self.assertEqual(self.path.read_bytes(), before)
        missing = self.path.with_name('missing.db')
        self.assertEqual(read_data(missing), ([], []))
        self.assertFalse(missing.exists())

    def test_csv_and_json_preserve_fields(self):
        rows, _ = read_data(self.path)
        target = self.path.with_suffix('.json')
        export_rows(target, rows, BUSINESS_FIELDS)
        self.assertEqual(json.loads(target.read_text()), rows)
        target = self.path.with_suffix('.csv')
        export_rows(target, rows, BUSINESS_FIELDS)
        import csv
        with target.open(encoding='utf-8-sig', newline='') as stream:
            output = list(csv.DictReader(stream))
        self.assertEqual(output[2]['name'], '東京 Dental')
        self.assertTrue(output[2]['email'].startswith("'="))
        self.assertEqual(set(output[0]), set(BUSINESS_FIELDS))

    def test_filter_and_numeric_sort(self):
        window = Window(self.path)
        try:
            self.wait_for(lambda: window.loader is None)
            proxy = window.proxies[0]
            proxy.sort(BUSINESS_FIELDS.index('review_count'), Qt.SortOrder.DescendingOrder)
            self.assertEqual(proxy.data(proxy.index(0, 0)), 'Alpha Clinic')
            self.assertEqual(proxy.data(proxy.index(1, 0)), '東京 Dental')
            window.rating.setValue(4)
            window.explore_page.contacts['email'].setChecked(True)
            self.assertEqual(proxy.rowCount(), 2)
            window.search.setText('alpha')
            self.assertEqual(proxy.rowCount(), 1)
            window.explore_page.status.setCurrentText('CLOSED_TEMPORARILY')
            self.assertEqual(proxy.rowCount(), 0)
            self.assertEqual(window.proxies[1].rowCount(), 0)
        finally:
            window.close()

    def test_category_list_filter_reviews_and_refresh(self):
        with closing(sqlite3.connect(self.path)) as con:
            con.execute("UPDATE places SET categories=' Dentist, Clinic,Dentist ' WHERE cid='100'")
            con.execute("UPDATE places SET categories='Dental clinic' WHERE cid='200'")
            con.execute("UPDATE places SET categories='dentist,Clinic' WHERE cid='300'")
            con.commit()
        window = Window(self.path)
        try:
            self.wait_for(lambda: window.loader is None)
            dropdown = window.category_filter
            def select(key):
                dropdown.clear_filter()
                item = next(dropdown.item(i) for i in range(dropdown.count()) if dropdown.item(i).data(Qt.ItemDataRole.UserRole) == key)
                item.setCheckState(Qt.CheckState.Checked)
                return item
            self.assertEqual(dropdown.count(), 3)
            self.assertEqual(select('dentist').text(), 'Dentist (2)')
            self.assertEqual(window.proxies[0].rowCount(), 2)
            self.assertEqual(window.proxies[1].rowCount(), 1)
            window.search.setText('Alpha')
            self.assertEqual(window.proxies[0].rowCount(), 1)
            window.search.clear()
            window.accept_data(*read_data(self.path))
            self.assertEqual(dropdown.checked(), {'dentist'})
            select('dental clinic')
            self.assertEqual(window.proxies[0].rowCount(), 1)
            self.assertEqual(window.proxies[1].rowCount(), 0)
            dropdown.clear_filter()
            self.assertEqual(window.proxies[0].rowCount(), 3)
            self.assertEqual(window.proxies[1].rowCount(), 1)
            select('dentist')
            window.accept_data([], [])
            self.assertEqual(dropdown.checked(), set())
            self.assertEqual(dropdown.count(), 0)
        finally:
            window.close()

    def test_window_load_selection_and_cli_arguments(self):
        window = Window(self.path)
        try:
            self.wait_for(lambda: window.loader is None)
            self.assertEqual(window.proxies[0].rowCount(), 3)
            window.tables[0].selectRow(0)
            self.assertEqual(window.current['cid'], '100')
            self.assertIn('Alpha Clinic', window.info.toPlainText())
            window.category.setText('dentists')
            window.location.setText('Lahore')
            window.grid.setChecked(True)
            args = window.build_arguments()
            ns = build_parser().parse_args(args[3:])
            self.assertTrue(ns.all_)
            self.assertEqual(ns.category, 'dentists')
            self.assertFalse(ns.no_details)
            self.assertFalse(ns.no_emails)
            self.assertEqual(ns.db, str(self.path))
            window.query.setText('cafes')
            with self.assertRaises(ValueError):
                window.build_arguments()
            window.grid.setChecked(False)
            self.assertIn('--query', window.build_arguments())
        finally:
            window.close()

    def test_manual_refresh_preserves_details_scroll_and_copy_selection(self):
        window = Window(self.path)
        window.pages_nav.setCurrentWidget(window.explore_page)
        window.show()
        try:
            self.wait_for(lambda: window.loader is None)
            window.explore_page.details_dialog.resize(700, 450)
            businesses, reviews = read_data(self.path)
            businesses[0]['description'] = 'First line\n' + ('Business information\n' * 100) + 'City: Lahore'
            window.accept_data(businesses, reviews)
            window.tables[0].selectRow(0)
            self.app.processEvents()
            window.explore_page.details_dialog.show()
            self.app.processEvents()
            cursor = window.info.document().find('Lahore')
            self.assertFalse(cursor.isNull())
            window.info.setTextCursor(cursor)
            scrollbar = window.info.verticalScrollBar()
            self.assertGreater(scrollbar.maximum(), 0)
            scrollbar.setValue(scrollbar.maximum() // 2)
            position = scrollbar.value()
            revision = window.info.document().revision()

            # A manual refresh must not rebuild identical details.
            window.accept_data(businesses, reviews)
            self.assertEqual(window.info.document().revision(), revision)
            self.assertEqual(window.info.textCursor().selectedText(), 'Lahore')
            self.assertEqual(scrollbar.value(), position)

            # Even a real data update must not disrupt copying selected text.
            updated = [dict(record) for record in businesses]
            updated[0]['description'] += '\nNew live information'
            window.accept_data(updated, reviews)
            self.assertEqual(window.info.textCursor().selectedText(), 'Lahore')
            self.assertEqual(scrollbar.value(), position)
            self.assertNotIn('New live information', window.info.toPlainText())
            window.info.copy()
            self.assertEqual(self.app.clipboard().text(), 'Lahore')

            # Once selection ends, live details update at the same scroll position.
            cursor = window.info.textCursor()
            cursor.clearSelection()
            window.info.setTextCursor(cursor)
            scrollbar.setValue(position)
            window.accept_data(updated, reviews)
            self.assertIn('New live information', window.info.toPlainText())
            self.assertEqual(scrollbar.value(), position)

            # Explicitly selecting a different business still loads its details.
            window.tables[0].selectRow(1)
            self.assertIn('Beta Cafe', window.info.toPlainText())
            self.assertEqual(scrollbar.value(), 0)
        finally:
            window.close()

    def test_selected_and_all_refresh_are_manual_and_scoped(self):
        window = Window(self.path)
        try:
            self.wait_for(lambda: window.loader is None)
            self.assertFalse(hasattr(window, 'timer'))
            window.tables[0].selectRow(0)
            with closing(sqlite3.connect(self.path)) as con:
                con.execute("UPDATE places SET phone='111', categories='Clinic' WHERE cid='100'")
                con.execute("UPDATE places SET phone='222' WHERE cid='200'")
                con.execute("INSERT INTO places(cid, name) VALUES('400','Delta Business')")
                con.execute("UPDATE reviews SET text='Updated review' WHERE place_cid='100'")
                con.commit()
            self.assertFalse(window.current.get('phone'))
            window.refresh_selected_button.click()
            self.wait_for(lambda: window.loader is None)
            rows = {row['cid']: row for row in window.models[0].rows}
            self.assertEqual(rows['100']['phone'], '111')
            self.assertFalse(rows['200'].get('phone'))
            self.assertNotIn('400', rows)
            self.assertEqual(window.models[1].rows[0]['text'], 'Updated review')
            self.assertEqual(window.current['cid'], '100')
            self.assertIn('clinic', {window.category_filter.item(i).data(Qt.ItemDataRole.UserRole) for i in range(window.category_filter.count())})
            self.assertTrue(window.refresh_all_button.isEnabled())

            window.refresh_all_button.click()
            self.wait_for(lambda: window.loader is None)
            rows = {row['cid']: row for row in window.models[0].rows}
            self.assertEqual(rows['200']['phone'], '222')
            self.assertIn('400', rows)
            with patch.object(window, 'load_data') as reload_data, patch.object(window, 'read_logs'):
                window.finished(0, QProcess.ExitStatus.NormalExit)
                reload_data.assert_not_called()
        finally:
            window.close()

    def test_original_cli_runs_in_child_process(self):
        window = Window(self.path)
        try:
            self.wait_for(lambda: window.loader is None)
            window.build_arguments = lambda: ['-u', '-m', 'desktop_gui.runner', 'report', '--db', str(self.path), '--direct']
            window.start_run()
            self.wait_for(lambda: window.process.state() == QProcess.ProcessState.NotRunning)
            self.wait_for(lambda: window.loader is None)
            self.assertEqual(window.process.exitCode(), 0)
            self.assertIn('unique places: 3', window.logs.toPlainText())
            self.assertTrue(window.start.isEnabled())
        finally:
            window.close()

    def test_runner_stop_interrupts_without_changing_cli(self):
        script = '''
import runpy, time
import google_maps_scraper.cli as cli
def fake_main():
    print('READY', flush=True)
    try:
        while True: time.sleep(.05)
    except KeyboardInterrupt:
        print('SAVED', flush=True)
        return 130
cli.main = fake_main
runpy.run_module('desktop_gui.runner', run_name='__main__')
'''
        process = subprocess.Popen([sys.executable, '-u', '-c', script], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            self.assertEqual(process.stdout.readline().strip(), 'READY')
            stdout, stderr = process.communicate('stop\n', timeout=5)
            self.assertIn('SAVED', stdout)
            self.assertEqual(process.returncode, 130, stderr)
        finally:
            if process.poll() is None:
                process.kill()
                process.communicate()

    def test_batch_membership_dates_reviews_and_reopen(self):
        from desktop_gui.history import History
        window = Window(self.path)
        try:
            self.wait_for(lambda: window.loader is None)
            history = window.dashboard.history
            key = history.start('Fictional clinics')
            records = [{'cid': '100', 'name': 'Alpha Clinic', 'is_new': True},
                       {'cid': '200', 'name': 'Beta Cafe', 'is_new': False}]
            history.found(key, records, 'Fictional clinics')
            history.found(key, records, 'Repeated page')
            history.finish(key, 'Stopped')
            self.assertEqual(history.rows()[0]['found'], 2)
            self.assertEqual(history.rows()[0]['new'], 1)
            self.assertEqual(History(self.path).cids(key), {'100', '200'})
            window.filter_batch(key)
            self.assertEqual(window.proxies[0].rowCount(), 2)
            self.assertEqual(window.proxies[1].rowCount(), 1)
            window.filter_batch('empty-batch')
            self.assertEqual(window.proxies[0].rowCount(), 0)
            self.assertEqual(window.proxies[1].rowCount(), 0)
            window.filter_batch(None)
            businesses, reviews = read_data(self.path)
            businesses[0]['added'] = '2026-12-04T13:00:00+01:00'
            reviews[0]['added'] = '2026-12-04T12:01:00Z'
            window.accept_data(businesses, reviews)
            window.added_since.setText('2026-12-04 12:00')
            window.added_until.setText('2026-12-04 12:05')
            self.assertEqual(window.proxies[0].rowCount(), 1)
            self.assertEqual(window.proxies[1].rowCount(), 1)
        finally:
            window.close()

    def test_progress_handles_split_notifications_without_reloading(self):
        from desktop_gui.telemetry import PREFIX
        window = Window(self.path)
        try:
            self.wait_for(lambda: window.loader is None)
            window.dashboard.begin('Example search')
            event = PREFIX + json.dumps({'type': 'found', 'query': 'Example search',
                'records': [{'cid': 'new-id', 'name': 'Example New Clinic', 'is_new': True}]}) + '\n'
            with patch.object(window.process, 'readAllStandardOutput', side_effect=[event[:25].encode(), event[25:].encode()]), patch.object(window, 'load_data') as load:
                window.read_logs()
                self.assertNotIn('Example New Clinic', window.dashboard.found.toPlainText())
                window.read_logs()
                self.assertIn('Example New Clinic', window.dashboard.found.toPlainText())
                window.dashboard.accept_event({'type': 'jobs', 'total': 3})
                window.dashboard.accept_event({'type': 'checkpoint', 'query': 'one', 'status': 'done'})
                self.assertEqual(window.dashboard.progress.value(), 1)
                self.assertEqual(window.dashboard.progress.maximum(), 3)
                window.dashboard.finish('Stopped')
                load.assert_not_called()
            self.assertEqual(len(window.models[0].rows), 3)
            self.assertEqual(window.dashboard.history.rows()[0]['status'], 'Stopped')
        finally:
            window.close()

    def test_telemetry_preserves_database_results(self):
        from desktop_gui.telemetry import notifications, PREFIX
        from google_maps_scraper.models import Business
        import io
        from contextlib import redirect_stdout
        db = Database(self.path)
        output = io.StringIO()
        try:
            with redirect_stdout(output), notifications():
                records = [Business(cid='100', name='Alpha Clinic'), Business(cid='400', name='Example New Clinic')]
                self.assertEqual(db.add_businesses(records, 'Example search'), ['400'])
                db.record_search('Example search', 'done', 2)
            events = [json.loads(line[len(PREFIX):]) for line in output.getvalue().splitlines()]
            self.assertEqual([r['is_new'] for r in events[0]['records']], [False, True])
            self.assertEqual(events[1]['status'], 'done')
            self.assertEqual(len(read_data(self.path)[0]), 4)
        finally:
            db.close()

    def test_planner_single_click_validates_and_queue_uses_original_runner(self):
        from test_planning import PLAN
        window = Window(self.path)
        try:
            self.wait_for(lambda: window.loader is None)
            planner = window.planner
            planner.response.setPlainText('incomplete reply')
            with patch.object(window, 'start_run') as start:
                planner.start_button.click()
                start.assert_not_called()
            self.assertIn('complete JSON reply', planner.message.text())
            planner.response.setPlainText(json.dumps(PLAN))
            window.build_arguments = lambda: ['-u', '-m', 'desktop_gui.runner', 'report', '--db', str(self.path), '--direct']
            planner.start_button.click()
            key = planner.plan_id
            self.wait_for(lambda: len(window.dashboard.history.rows()) == 2 and not window.plan_queue and window.process.state() == QProcess.ProcessState.NotRunning)
            self.assertEqual({r['plan_id'] for r in window.dashboard.history.rows()}, {key})
            self.assertEqual({r['search'] for r in window.dashboard.history.rows()}, {'Dentists in Example City', 'bookshops in Example City'})
            self.assertEqual(len(window.models[0].rows), 3)
            self.assertTrue(window.start.isEnabled())
        finally:
            window.close()

    def test_mcp_inbox_import_waits_for_start_button(self):
        from desktop_gui.mcp_inbox import inbox_history
        from test_planning import PLAN
        with patch.dict(os.environ, {'MAPS_EXPLORER_INBOX': str(self.path.with_name('inbox.sqlite3'))}):
            inbox_history().save_plan('MCP', 'Fictional request', json.dumps(PLAN), PLAN)
            window = Window(self.path)
            try:
                self.wait_for(lambda: window.loader is None)
                with patch.object(window, 'start_run') as start:
                    window.planner.load_inbox()
                    window.planner.load_inbox()
                    self.assertEqual(window.planner.saved.count(), 1)
                    window.planner.load_saved()
                    start.assert_not_called()
                    window.planner.start_button.click()
                    start.assert_called_once()
            finally:
                window.close()

    def test_pasted_twenty_search_reply_starts_without_prompt_or_preview(self):
        window = Window(self.path)
        try:
            self.wait_for(lambda: window.loader is None)
            planner = window.planner
            plan = {'searches': [{'category': f'Example category {i}', 'location': 'Example City', 'query': ''} for i in range(20)], 'rationale': 'Fictional coverage example.'}
            raw = ('\\\\\\' + '\n').join(json.dumps(plan, indent=2).splitlines())
            planner.response.setPlainText(raw)
            self.assertFalse(planner.options_toggle.isChecked())
            self.assertFalse(planner.preview.isVisible())
            self.assertEqual(planner.request.toPlainText(), '')
            planner.run_plan.disconnect(window.run_plan)
            with patch.object(window, 'start_run') as start:
                from unittest.mock import Mock
                run = Mock()
                planner.run_plan.connect(run)
                planner.start_button.click()
                start.assert_not_called()
                self.assertEqual(run.call_args.args[0], plan)
                saved = planner.history.plans()[0]
                self.assertEqual(saved['response'], raw)
                self.assertEqual(saved['request'], '')
                self.assertEqual(run.call_args.args[1], saved['id'])
                planner.response.setPlainText('{broken')
                planner.start_button.click()
                self.assertEqual(run.call_count, 1)
        finally:
            window.close()

    def test_incomplete_jobs_cancel_plan_queue_even_with_zero_exit(self):
        window = Window(self.path)
        try:
            self.wait_for(lambda: window.loader is None)
            window.dashboard.begin('Fictional search')
            window.dashboard.accept_event({'type': 'checkpoint', 'query': 'failed cell', 'status': 'failed'})
            window.plan_queue = [({'category': 'Bookshops', 'location': 'Example City', 'query': ''}, 'plan')]
            with patch.object(window, 'read_logs'), patch.object(window, 'next_planned_search') as next_search:
                window.finished(0, QProcess.ExitStatus.NormalExit)
                self.app.processEvents()
                next_search.assert_not_called()
            self.assertFalse(window.plan_queue)
            self.assertIn('incomplete', window.dashboard.history.rows()[0]['status'])
            window.dashboard.begin('Retry example')
            window.dashboard.accept_event({'type': 'checkpoint', 'query': 'one', 'status': 'failed'})
            window.dashboard.accept_event({'type': 'checkpoint', 'query': 'one', 'status': 'done'})
            self.assertFalse(window.dashboard.failed_jobs)
            window.plan_queue = [('pending', 'plan')]
            window.stop_run()
            self.assertFalse(window.plan_queue)
            window.dashboard.finish('Stopped')
        finally:
            window.close()

    def test_explore_combined_filters_reviews_and_exports(self):
        with closing(sqlite3.connect(self.path)) as con:
            con.execute("UPDATE places SET categories='Dentist, Clinic,Dentist', address='1 Sample Road, Example City', neighborhood='North', phone='123', added='2026-12-04T12:00:00Z' WHERE cid='100'")
            con.execute("UPDATE places SET categories='Cafe', address='2 Sample Road, Another City', neighborhood='South', added='2026-12-03T12:00:00Z' WHERE cid='200'")
            con.execute("UPDATE places SET categories='dentist', address='3 Sample Road, Another City', neighborhood='South', added='2026-12-04T12:00:00Z' WHERE cid='300'")
            con.commit()
        window = Window(self.path)
        try:
            self.wait_for(lambda: window.loader is None)
            page = window.explore_page
            def check(choices, key):
                item = next(choices.item(i) for i in range(choices.count()) if choices.item(i).data(Qt.ItemDataRole.UserRole) == key)
                item.setCheckState(Qt.CheckState.Checked)
                return item
            dentist = check(page.category_choices, 'dentist')
            self.assertEqual(dentist.text(), 'Dentist (2)')
            self.assertEqual(page.proxies[0].rowCount(), 2)
            check(page.category_choices, 'cafe')
            self.assertEqual(page.proxies[0].rowCount(), 3)
            page.category_mode.setCurrentIndex(1)
            self.assertEqual(page.proxies[0].rowCount(), 0)
            page.clear_categories()
            check(page.category_choices, 'dentist')
            check(page.category_choices, 'clinic')
            self.assertEqual(page.proxies[0].rowCount(), 1)
            self.assertEqual(page.proxies[1].rowCount(), 1)
            page.locations.setText('EXAMPLE CITY; Missing City')
            check(page.neighborhoods, 'north')
            page.minimum.setValue(4)
            page.review_min.setValue(50)
            page.contacts['email'].setChecked(True)
            page.contacts['phone'].setChecked(True)
            page.status.setCurrentText('OPERATIONAL')
            page.since.setText('2026-12-04 12:00')
            page.until.setText('2026-12-04 12:01')
            self.assertEqual(page.proxies[0].rowCount(), 1)
            self.assertEqual(page.proxies[1].rowCount(), 1)
            self.assertEqual(window.proxies[0].rowCount(), 1)
            self.assertIs(window.proxies, page.proxies)
            page.contacts['website'].setChecked(True)
            self.assertEqual(page.proxies[1].rowCount(), 0)
            page.contacts['website'].setChecked(False)
            page.since.setText('bad date')
            self.assertFalse(page.valid)
            self.assertFalse(page.export_buttons[0].isEnabled())
            self.assertEqual(page.proxies[0].rowCount(), 0)
            page.reset()
            self.assertTrue(page.valid)
            self.assertEqual(page.proxies[0].rowCount(), 3)
            page.minimum.setValue(5)
            page.maximum.setValue(4)
            self.assertFalse(page.valid)
            page.reset()
            page.use_all_columns()
            page.proxies[0].sort(BUSINESS_FIELDS.index('rating'), Qt.SortOrder.DescendingOrder)
            rows, fields = page.export_data()
            self.assertEqual([r['cid'] for r in rows], ['300', '100', '200'])
            page.tables[0].selectRow(1)
            self.assertEqual(page.export_data(True)[0][0]['cid'], '100')
            column = next(page.columns.item(i) for i in range(page.columns.count()) if page.columns.item(i).data(Qt.ItemDataRole.UserRole) == 'email')
            column.setCheckState(Qt.CheckState.Unchecked)
            self.assertNotIn('email', page.export_data(True)[1])
            self.assertNotIn('email', page.export_data(True)[0][0])
            with closing(sqlite3.connect(self.path)) as con:
                con.execute("UPDATE places SET phone='456' WHERE cid='100'")
                con.execute("UPDATE places SET phone='789' WHERE cid='200'")
                con.commit()
            page.refresh_selected()
            self.wait_for(lambda: window.loader is None)
            self.assertEqual(page.current['phone'], '456')
            self.assertFalse(next(r for r in window.models[0].rows if r['cid'] == '200').get('phone'))
            batch = window.dashboard.history.start('Fictional batch')
            window.dashboard.history.found(batch, [{'cid': '100', 'is_new': True, 'name': 'Alpha Clinic'}], 'Example search')
            window.dashboard.history.finish(batch, 'Stopped')
            page.update_data()
            page.batch.setCurrentIndex(page.batch.findData(batch))
            self.assertEqual(page.proxies[0].rowCount(), 1)
            self.assertEqual(page.proxies[1].rowCount(), 1)
            page.search.setText('東京')
            self.assertEqual(page.proxies[0].rowCount(), 0)
        finally:
            window.close()

    def test_tsv_html_exports_and_page_export_formats(self):
        import csv
        rows = [{'name': '<script>alert(1)</script>', 'rating': 4.5, 'email': '=1+2', 'description': 'line one\tline two\nnext line'}]
        fields = ('name', 'rating', 'email', 'description')
        target = self.path.with_suffix('.tsv')
        export_rows(target, rows, fields)
        with target.open(encoding='utf-8-sig', newline='') as stream:
            result = list(csv.DictReader(stream, delimiter='\t'))
        self.assertEqual(result[0]['description'], rows[0]['description'])
        self.assertEqual(result[0]['email'], "'=1+2")
        target = self.path.with_suffix('.html')
        export_rows(target, rows, fields)
        self.assertNotIn('<script>alert', target.read_text())
        self.assertIn('&lt;script&gt;', target.read_text())
        window = Window(self.path)
        try:
            self.wait_for(lambda: window.loader is None)
            page = window.explore_page
            page.search.setText('Alpha')
            for fmt in ('CSV', 'TSV', 'JSON', 'HTML'):
                page.format.setCurrentText(fmt)
                target = self.path.with_name('export.' + fmt.lower())
                with patch('desktop_gui.explore.QFileDialog.getSaveFileName', return_value=(str(target), fmt)):
                    page.export(False)
                if fmt == 'HTML':
                    self.assertIn('Open Google Maps</a>', target.read_text())
                    self.assertIn('Navigate</a>', target.read_text())
                self.assertTrue(target.exists())
                self.assertIn('Alpha Clinic', target.read_text(encoding='utf-8-sig'))
                self.assertNotIn('Beta Cafe', target.read_text(encoding='utf-8-sig'))
            page.tabs.setCurrentIndex(1)
            page.use_all_columns()
            self.assertEqual(page.export_data()[0][0]['place_cid'], '100')
            # A CSV symlink must not be allowed to overwrite the source database.
            alias = self.path.with_name('source.csv')
            alias.symlink_to(self.path)
            page.format.setCurrentText('CSV')
            before = self.path.read_bytes()
            with patch('desktop_gui.explore.QFileDialog.getSaveFileName', return_value=(str(alias), 'CSV')), patch('desktop_gui.explore.QMessageBox.warning') as warning:
                page.export(False)
                warning.assert_called_once()
            self.assertEqual(self.path.read_bytes(), before)
        finally:
            window.close()

    def test_area_filters_the_shared_business_review_export_snapshot(self):
        from desktop_gui.area_geometry import AreaSelection
        from desktop_gui.area_workspace import GOOGLE
        with closing(sqlite3.connect(self.path)) as con:
            con.execute("UPDATE places SET lat=0, lng=0, categories='Clinic', neighborhood='North' WHERE cid='100'")
            con.execute("UPDATE places SET lat=1, lng=1, categories='Cafe', neighborhood='South' WHERE cid='200'")
            con.commit()
        window = Window(self.path)
        try:
            self.wait_for(lambda: window.loader is None)
            page = window.explore_page
            self.assertNotIn('Area research', [window.pages_nav.tabText(i) for i in range(window.pages_nav.count())])
            self.assertIs(page.tabs.widget(3), window.area_research)
            self.assertIs(window.open_db.parent(), window.settings_page.database_label.parent())
            self.assertFalse(page.isAncestorOf(window.open_db))
            self.assertFalse(page.isAncestorOf(window.db_label))
            with patch.object(window, 'load_data') as load, patch.object(window.process, 'start') as start:
                self.assertEqual(len(window.area_research.report.rows), 3)
                self.assertIsNone(window.area_research.report.density)
                self.assertAlmostEqual(window.area_research.report.mean_rating, 4.3)
                self.assertEqual(window.area_research.report.review_total, 129)
                self.assertEqual(dict(window.area_research.report.category_counts), {'Clinic': 1, 'Cafe': 1})
                self.assertFalse(hasattr(window.area_research, 'comparison_table'))
                self.assertFalse(hasattr(window.area_research, 'keep_comparison'))
                self.assertNotIn('\n', window.area_research.stats.text())
                self.assertIn('3 businesses', window.area_research.stats.text())
                self.assertIn('3 rated businesses', window.area_research.stats.toolTip())
                page.set_area(AreaSelection(0, 0, 2), 'Example circle')
                self.assertEqual(page.proxies[0].rowCount(), 1)
                self.assertEqual(page.proxies[1].rowCount(), 1)
                page.use_all_columns()
                self.assertEqual([r['cid'] for r in page.export_data()[0]], ['100'])
                self.assertEqual(window.area_research.report.missing_coordinates, 1)
                self.assertEqual(window.area_research.report.outside, 1)
                self.assertEqual(len(window.area_research.report.rows), page.proxies[0].rowCount())
                self.assertEqual(window.area_research.report.mean_rating, 4.8)
                page.minimum.slider.setValue(49)
                self.assertEqual(page.proxies[0].rowCount(), 0)
                self.assertEqual(page.proxies[1].rowCount(), 0)
                self.assertEqual(len(window.area_research.report.rows), 0)
                page.minimum.setValue(0)
                page.neighborhoods.select('none')
                self.assertEqual(page.proxies[0].rowCount(), 0)
                page.neighborhoods.clear_filter()
                window.settings_page.provider_source.setCurrentIndex(window.settings_page.provider_source.findData(GOOGLE))
                self.assertEqual(page.proxies[0].rowCount(), 1)
                self.assertEqual(page.proxies[1].rowCount(), 1)
                self.assertEqual(len(window.area_research.report.rows), 1)
                page.area_enabled.setChecked(False)
                self.assertEqual(page.proxies[0].rowCount(), 3)
                self.assertEqual(len(window.area_research.report.rows), 3)
                self.assertIsNone(window.area_research.report.density)
                page.search.setText('Dental')
                self.assertEqual(len(window.area_research.report.rows), 1)
                self.assertEqual(window.area_research.report.rows[0]['cid'], '300')
                self.assertEqual(page.proxies[0].rowCount(), 1)
                self.assertEqual(page.proxies[1].rowCount(), 0)
                page.reset()
                self.assertEqual(len(window.area_research.report.rows), 3)
                self.assertFalse(page.area_enabled.isChecked())
                load.assert_not_called()
                start.assert_not_called()
        finally:
            window.close()

    def test_explore_map_selection_preserves_start_and_cancel_preserves_filters(self):
        from desktop_gui.area_geometry import AreaSelection
        window = Window(self.path)
        window.show()
        try:
            self.wait_for(lambda: window.loader is None)
            page = window.explore_page
            window.category.setText('Dentists')
            window.location.setText('Example City')
            window.pages_nav.setCurrentWidget(page)
            with patch('desktop_gui.geographic_map.GeographicMap.enable_tiles'), patch.object(window, 'load_data') as load, patch.object(window.process, 'start') as start:
                page.choose_area.click()
                window.map_dialog.set_area(AreaSelection(0, 0, 2), 'Example circle')
                window.map_dialog.use_area.click()
                self.assertIs(window.pages_nav.currentWidget(), page)
                self.assertEqual(window.location.text(), 'Example City')
                self.assertIsNone(window.selected_scrape_area)
                self.assertTrue(page.area_enabled.isChecked())
                page.choose_area.click()
                window.map_dialog.set_area(AreaSelection(10, 10, 3), 'Canceled circle')
                window.map_dialog.reject()
                self.assertEqual(page.area_tools.area, AreaSelection(0, 0, 2))
                load.assert_not_called()
                start.assert_not_called()
        finally:
            window.close()

    def test_global_date_format_updates_all_views_without_reloading_saved_data(self):
        from PySide6.QtCore import QSettings
        from desktop_gui.date_display import DateDisplay
        from desktop_gui.area_geometry import AreaSelection
        preferences = QSettings(str(self.path.with_suffix('.ini')), QSettings.Format.IniFormat)
        with closing(sqlite3.connect(self.path)) as con:
            con.execute("UPDATE places SET added='2026-12-04T13:30:25+01:00', lat=0, lng=0 WHERE cid='100'")
            con.commit()
        with patch('desktop_gui.app.QSettings', return_value=preferences):
            window = Window(self.path)
        try:
            self.wait_for(lambda: window.loader is None)
            page = window.explore_page
            page.since.setText('2026-12-04T12:30:00Z')
            page.until.setText('2026-12-04T12:31:00Z')
            key = window.dashboard.history.start('Example search')
            window.dashboard.history.finish(key, 'Stopped')
            window.planner.history.save_plan('Manual', 'Example request', '{}', None)
            page.set_details(window.models[0].rows[0])
            with patch.object(window, 'load_data') as load:
                settings = window.settings_page
                settings.date_format.setCurrentIndex(settings.date_format.findData('dd/MM/yyyy'))
                settings.time_format.setCurrentIndex(settings.time_format.findData('h:mm:ss AP'))
                expected = '04/12/2026 12:30:25 PM UTC'
                model = window.models[0]
                self.assertEqual(model.data(model.index(0, BUSINESS_FIELDS.index('added'))), expected)
                self.assertIn(expected, page.info.toPlainText())
                self.assertIn('dd/MM/yyyy', page.since.editor.displayFormat())
                self.assertEqual(page.proxies[0].rowCount(), 1)
                self.assertEqual(page.proxies[1].rowCount(), 1)
                self.assertEqual(window.dashboard.table.item(0, 1).text(), window.date_display.format(window.dashboard.history.rows()[0]['started']))
                self.assertIn(window.date_display.format(window.planner.history.plans()[0]['created']), window.planner.saved.itemText(0))
                self.assertEqual(DateDisplay(preferences).pattern, 'dd/MM/yyyy h:mm:ss AP')
                page.set_area(AreaSelection(0, 0, 2), 'Example area')
                self.assertIn('1 business', window.area_research.stats.text())
                load.assert_not_called()
        finally:
            window.close()

    def test_maps_link_uses_exact_identity(self):
        self.assertEqual(maps_url({'cid': '123'}), 'https://maps.google.com/?cid=123')
        self.assertIn('query_place_id=ChIJ123', maps_url({'name': 'Cafe & Co', 'place_id': 'ChIJ123'}))


if __name__ == '__main__':
    unittest.main()
