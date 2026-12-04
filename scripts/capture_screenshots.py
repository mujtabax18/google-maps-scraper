#!/usr/bin/env python3
"""Capture the real GUI using only temporary, fictional demonstration data.

Run from any directory: QT_QPA_PLATFORM=offscreen python scripts/capture_screenshots.py
Never reads user business data or writes appearance preferences.
"""
from __future__ import annotations

import os
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import time

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PySide6.QtWidgets import QApplication
from desktop_gui.app import Window
from google_maps_scraper.database import Database


def create_demo(path):
    database = Database(path)
    database.close()
    connection = sqlite3.connect(path)
    try:
        samples = [
            ('Example Dental Studio', 'Dentist,Dental clinic', 4.8, 120),
            ('Demo Family Dentistry', 'Dentist,Dental clinic', 4.6, 85),
            ('Sample Health Centre', 'Medical clinic', 4.7, 64),
            ('Example Coffee House', 'Cafe,Coffee shop', 4.5, 210),
            ('Demo Design Office', 'Design agency', 4.9, 42),
            ('Sample Bookshop', 'Book store', 4.8, 150),
            ('Example City Dental', 'Dentist', 4.4, 97),
            ('Demo Corner Cafe', 'Cafe', 4.6, 73),
        ]
        for index, (name, categories, rating, review_count) in enumerate(samples, 1):
            connection.execute('''INSERT INTO places
                (cid, name, categories, address, phone, phone_intl, email, website,
                 rating, review_count, business_status, hours, description,
                 neighborhood, owner_claimed, query, added)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''', (
                f'demo-{index}', name, categories,
                f'{index} Example Street, Example City',
                f'+1 202-555-{100 + index:04d}', f'+1202555{100 + index:04d}',
                f'demo{index}@example.com', f'https://example.com/business-{index}',
                rating, review_count, 'OPERATIONAL',
                'Monday–Friday: 09:00–17:00|Saturday: 10:00–14:00|Sunday: Closed',
                'Fictional listing created solely to demonstrate the interface. No real business or customer data is shown.',
                'Example District', 1, 'Demonstration dataset', '2026-12-04T12:00:00+00:00',
            ))
        connection.execute('''INSERT INTO reviews
            (place_cid, review_id, reviewer_name, rating, text, date, owner_reply, added)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)''', (
            'demo-1', 'demo-review-1', 'Demo reviewer', 5,
            'Fictional review for interface demonstration.', 'Demo date',
            'Fictional owner reply.', '2026-12-04T12:00:00+00:00',
        ))
        connection.commit()
    finally:
        connection.close()


def main():
    app = QApplication([])
    app.setStyle('Fusion')
    destination = ROOT / 'docs' / 'screenshots'
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='maps-explorer-demo-') as temporary:
        path = Path(temporary) / 'demo.sqlite3'
        create_demo(path)
        window = Window(path)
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
        window.category.setText('Dentists')
        window.location.setText('Example City')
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
        window.extracted_data.source.setText('DEMONSTRATION DATA · All businesses and contact details are fictional')
        window.extracted_data.update_data()
        window.extracted_data.tables[0].selectRow(0)
        for theme in ('Light', 'Dark'):
            window.theme_choice.blockSignals(True)
            window.theme_choice.setCurrentText(theme)
            window.theme_choice.blockSignals(False)
            window.apply_theme()
            app.processEvents()
            output = destination / f'{theme.lower()}-theme.png'
            if not window.grab().save(str(output)):
                raise RuntimeError(f'Could not save {output.name}')
            print(f'Captured {output.relative_to(ROOT)} with fictional data.')
            window.pages_nav.setCurrentIndex(1)
            app.processEvents()
            output = destination / f'{theme.lower()}-batches.png'
            if not window.grab().save(str(output)):
                raise RuntimeError('Could not capture batches')
            for index, name in ((2, 'planner'), (3, 'settings'), (4, 'data')):
                window.pages_nav.setCurrentIndex(index)
                app.processEvents()
                output = destination / f'{theme.lower()}-{name}.png'
                if not window.grab().save(str(output)):
                    raise RuntimeError('Could not capture planner/settings')
            window.pages_nav.setCurrentIndex(0)
        window.close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
