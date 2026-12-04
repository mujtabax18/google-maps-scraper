#!/usr/bin/env python3
"""Capture the real GUI using only temporary, fictional demonstration data.

Run from any directory: QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py
Never reads user business data or writes appearance preferences.
"""
from __future__ import annotations

import os
import json
from pathlib import Path
import sys
import tempfile
import time

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QScrollArea
from desktop_gui.app import Window


from desktop_gui.demo import create_demo
from desktop_gui.area_geometry import AreaSelection


def capture_html_exports():
    """Render only fictional exported records in mobile-sized headless Chromium."""
    import shutil
    import subprocess
    from desktop_gui.data import BUSINESS_FIELDS, export_rows, read_data
    browser = shutil.which('chromium')
    if not browser:
        raise RuntimeError('Chromium is required to capture HTML exports.')
    destination = ROOT / 'docs' / 'screenshots'
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='maps-html-demo-') as temporary:
        path = Path(temporary)
        database = path / 'demo.sqlite3'
        create_demo(database)
        rows, _ = read_data(database)
        fields = tuple(field for field in BUSINESS_FIELDS if field in ('name', 'categories', 'address', 'rating', 'review_count'))
        output = path / 'demo.html'
        export_rows(output, rows, fields, navigation_rows=rows)
        for theme in ('light', 'dark'):
            command = [browser, '--headless', '--no-sandbox', '--disable-gpu',
                       '--disable-background-networking', '--no-first-run',
                       '--host-resolver-rules=MAP * ~NOTFOUND', '--hide-scrollbars',
                       '--window-size=430,932', '--virtual-time-budget=1000',
                       '--user-data-dir=' + str(path / theme),
                       '--screenshot=' + str(destination / f'{theme}-html-export.png')]
            if theme == 'dark':
                command.append('--force-dark-mode')
            subprocess.run(command + [output.as_uri()], check=True,
                           capture_output=True, timeout=30)
            print(f'Captured {theme} HTML export with fictional data.')


def main():
    if '--html-export' in sys.argv:
        capture_html_exports()
        return
    app = QApplication([])
    app.setStyle('Fusion')
    destination = ROOT / 'docs' / 'screenshots'
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='maps-explorer-demo-') as temporary:
        path = Path(temporary) / 'demo.sqlite3'
        create_demo(path)
        window = Window(path, demo=True)
        window.resize(1600, 1000)
        window.show()
        deadline = time.monotonic() + 10
        while window.loader is not None:
            if time.monotonic() > deadline:
                raise RuntimeError('Demonstration dataset did not load in time.')
            app.processEvents()
            time.sleep(.01)
        if len(window.models[0].rows) != 8:
            raise RuntimeError('Unexpected demonstration dataset.')
        window.db_label.setText('DEMONSTRATION DATA · All businesses and contact details are fictional')
        window.planner.setEnabled(True)
        window.settings_page.setEnabled(True)
        window.category.setText('Dentists')
        window.location.setText('Example City')
        window.settings_page.provider_source.setCurrentIndex(0)
        window.selected_area_label = 'Example district'
        window.prepare_area_scrape(AreaSelection(0, 0, 2), 'Dentists')
        window.tables[0].selectRow(0)
        window.dashboard.begin('Dentists in Example City')
        window.dashboard.accept_event({'type': 'jobs', 'total': 4})
        window.dashboard.accept_event({'type': 'found', 'query': 'Dentists in Example City', 'records': [
            {'cid': 'demo-1', 'name': 'Example Dental Studio', 'is_new': True},
            {'cid': 'demo-2', 'name': 'Demo Family Dentistry', 'is_new': False}]})
        window.dashboard.accept_event({'type': 'checkpoint', 'query': 'Example cell', 'status': 'done'})
        window.dashboard.finish('Stopped')
        plan = {'searches': [{'category': 'Dentists', 'location': 'Example City', 'query': ''}],
                'rationale': 'One fictional example search. Review coverage after extraction.'}
        window.planner.request.setPlainText('Find dentists in Example City')
        window.planner.response.setPlainText(json.dumps(plan, indent=2))
        # Capture the simple paste-and-start view; optional tools stay collapsed.
        window.settings_page.model.setText('Your structured-output model')
        window.settings_page.mcp_config.setPlainText('Example MCP configuration (replace paths for your computer):\n' + json.dumps({
            'mcpServers': {'maps-planner': {'command': 'python', 'args': ['-m', 'desktop_gui.mcp_server'], 'cwd': '/path/to/project'}}}, indent=2))
        window.statusBar().showMessage('FICTIONAL DEMO · All records are invented. No extraction or provider requests.')
        window.explore_page.area_enabled.setChecked(False)
        window.explore_page.update_data()
        window.explore_page.tables[0].selectRow(0)
        for theme in ('Light', 'Dark'):
            window.theme_choice.blockSignals(True)
            window.theme_choice.setCurrentText(theme)
            window.theme_choice.blockSignals(False)
            window.apply_theme()
            app.processEvents()
            window.pages_nav.setCurrentWidget(window.start_page)
            app.processEvents()
            window.grab().save(str(destination / f'{theme.lower()}-start.png'))
            window.advanced_toggle.setChecked(True)
            app.processEvents()
            window.grab().save(str(destination / f'{theme.lower()}-advanced.png'))
            window.advanced_toggle.setChecked(False)
            window.pages_nav.setCurrentWidget(window.explore_page)
            app.processEvents()
            output = destination / f'{theme.lower()}-theme.png'
            if not window.grab().save(str(output)):
                raise RuntimeError(f'Could not save {output.name}')
            print(f'Captured {output.relative_to(ROOT)} with fictional data.')
            window.explore_page.advanced_toggle.setChecked(True)
            app.processEvents()
            if not window.grab().save(str(destination / f'{theme.lower()}-explore-advanced.png')):
                raise RuntimeError('Could not capture advanced Explore')
            window.explore_page.category_choices.open_picker()
            window.explore_page.category_choices.search.setText('Dent')
            app.processEvents()
            window.explore_page.category_choices.popup.grab().save(str(destination / f'{theme.lower()}-filter-picker.png'))
            window.explore_page.category_choices.popup.hide()
            window.explore_page.category_choices.search.clear()
            picker = window.explore_page.category_choices
            for i in range(picker.count()):
                if picker.item(i).data(Qt.ItemDataRole.UserRole) in ('dentist', 'dental clinic'):
                    picker.item(i).setCheckState(Qt.CheckState.Checked)
            window.explore_page.neighborhoods.select('all')
            app.processEvents()
            window.grab().save(str(destination / f'{theme.lower()}-filter-tags.png'))
            picker.clear_filter()
            window.explore_page.neighborhoods.clear_filter()
            window.explore_page.advanced_toggle.setChecked(False)
            window.explore_page.details_dialog.open_record(window.models[0].rows[0], window.models[0].fields)
            app.processEvents()
            if not window.explore_page.details_dialog.grab().save(str(destination / f'{theme.lower()}-details.png')):
                raise RuntimeError('Could not capture business details')
            window.explore_page.details_dialog.reject()
            window.pages_nav.setCurrentWidget(window.dashboard)
            app.processEvents()
            output = destination / f'{theme.lower()}-batches.png'
            if not window.grab().save(str(output)):
                raise RuntimeError('Could not capture batches')
            for page, name in ((window.planner, 'planner'), (window.settings_page, 'settings')):
                window.pages_nav.setCurrentWidget(page)
                app.processEvents()
                output = destination / f'{theme.lower()}-{name}.png'
                if not window.grab().save(str(output)):
                    raise RuntimeError('Could not capture planner/settings')
            window.pages_nav.setCurrentWidget(window.settings_page)
            window.settings_page.findChild(QScrollArea).ensureWidgetVisible(window.settings_page.api_accounts)
            app.processEvents()
            window.grab().save(str(destination / f'{theme.lower()}-api-settings.png'))
            window.settings_page.findChild(QScrollArea).verticalScrollBar().setValue(0)
            window.pages_nav.setCurrentWidget(window.explore_page)
            window.explore_page.tabs.setCurrentWidget(window.area_research)
            window.explore_page.area_enabled.setChecked(False)
            window.area_research.views.setCurrentIndex(1)
            app.processEvents()
            if not window.grab().save(str(destination / f'{theme.lower()}-statistics.png')):
                raise RuntimeError('Could not capture statistics')
            window.explore_page.tabs.setCurrentWidget(window.explore_page.graphs)
            app.processEvents()
            if not window.grab().save(str(destination / f'{theme.lower()}-graphs.png')):
                raise RuntimeError('Could not capture graphs')
            window.explore_page.tabs.setCurrentIndex(0)
            window.explore_page.area_enabled.setChecked(False)
            window.pages_nav.setCurrentWidget(window.start_page)
            window.open_map_picker()
            window.map_dialog.search.setText('Example district')
            window.map_dialog.set_area(AreaSelection(0, 0, 2), 'Example district')
            app.processEvents()
            if not window.map_dialog.grab().save(str(destination / f'{theme.lower()}-map-dialog.png')):
                raise RuntimeError('Could not capture map dialog')
            window.map_dialog.reject()
        window.close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
