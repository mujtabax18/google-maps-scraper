from __future__ import annotations

import json
import sys
from pathlib import Path

from PySide6.QtCore import (
    QAbstractTableModel, QModelIndex, QProcess,
    Qt, QThread, QUrl, Signal, QSettings, QTimer,
)
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog,
    QFormLayout, QGroupBox, QHBoxLayout, QLabel,
    QLineEdit, QMainWindow, QMessageBox, QPlainTextEdit, QPushButton,
    QScrollArea, QSpinBox, QTabWidget,
    QVBoxLayout, QWidget,
)

from .runtime import data_directory, child_arguments
from .dashboard import Dashboard
from .date_display import DateDisplay
from .planner_ui import PlannerPage, SettingsPage
from .telemetry import PREFIX
from .browser import open_in_default_browser
from .themes import palette_for, stylesheet_for
from .data import BUSINESS_FIELDS, REVIEW_FIELDS, maps_url, read_data

ROOT = Path(__file__).resolve().parent.parent
ROLE = Qt.ItemDataRole.UserRole


def label(key):
    return key.replace('_', ' ').title()


class TableModel(QAbstractTableModel):
    def __init__(self, fields, display=None):
        super().__init__()
        self.fields, self.rows = fields, []
        self.display = display
        if display:
            display.changed.connect(self.reformat)

    def reformat(self):
        if self.rows:
            self.dataChanged.emit(self.index(0, 0), self.index(len(self.rows) - 1, len(self.fields) - 1), [Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.ToolTipRole])

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.fields)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        value = self.rows[index.row()].get(self.fields[index.column()])
        if role == ROLE:
            return value if value is not None else ''
        if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.ToolTipRole):
            if self.fields[index.column()] == 'owner_claimed':
                return 'Yes' if value else 'No'
            value = self.display.field(self.fields[index.column()], value) if self.display else value
            return str(value) if value is not None else ''
        return None

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.DisplayRole:
            return label(self.fields[section]) if orientation == Qt.Orientation.Horizontal else str(section + 1)
        return None

    def replace(self, rows):
        self.beginResetModel()
        self.rows = rows
        self.endResetModel()


class Loader(QThread):
    loaded = Signal(object, object)
    failed = Signal(str)

    def __init__(self, path, cid=None):
        super().__init__()
        self.path = path
        self.cid = cid

    def run(self):
        try:
            self.loaded.emit(*read_data(self.path, self.cid))
        except Exception as exc:
            self.failed.emit(str(exc))


class Window(QMainWindow):
    def __init__(self, db_path=None, *, demo=False):
        super().__init__()
        self.demo = demo
        self.preferences = QSettings('MapsExplorer', 'Desktop')
        self.date_display = DateDisplay(self.preferences)
        self.setWindowTitle('Maps Explorer · Business research')
        self.resize(1500, 940)
        default_root = data_directory() if not db_path and getattr(sys, 'frozen', False) else ROOT
        self.db_path = Path(db_path or default_root / 'state.sqlite3').resolve()
        self.loader = None
        self.current = None
        self._details_key = None
        self._details_html = None
        self.halted = False
        self.stopping = False
        self.output_tail = ''
        self.event_buffer = ''
        self.process = QProcess(self)
        self.process.setWorkingDirectory(str(self.db_path.parent if getattr(sys, 'frozen', False) else ROOT))
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.process.readyReadStandardOutput.connect(self.read_logs)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.process_error)
        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        heading = QLabel('Maps Explorer')
        heading.setObjectName('title')
        title_row = QHBoxLayout()
        title_row.addWidget(heading)
        title_row.addStretch()
        title_row.addWidget(QLabel('Appearance'))
        self.theme_choice = QComboBox()
        self.theme_choice.setAccessibleName('Appearance theme')
        self.theme_choice.addItems(['System', 'Light', 'Dark'])
        saved_theme = self.preferences.value('appearance/theme', 'System')
        self.theme_choice.setCurrentText(saved_theme if saved_theme in ('System', 'Light', 'Dark') else 'System')
        self.theme_choice.setMinimumWidth(110)
        title_row.addWidget(self.theme_choice)
        outer.addLayout(title_row)
        subtitle = QLabel('Find businesses. Explore the details. Export what matters.')
        subtitle.setObjectName('subtitle')
        outer.addWidget(subtitle)
        self.pages_nav = QTabWidget()
        outer.addWidget(self.pages_nav, 1)
        self.dashboard = Dashboard(self.db_path, self.date_display)
        self.dashboard.batch_selected.connect(self.filter_batch)
        self.pages_nav.addTab(self.dashboard, 'Extraction / batches')
        self.selected_scrape_area = None
        self.selected_area_label = 'Selected map area'
        self.map_dialog = None
        self.batch_id = None
        self.plan_queue = []
        self.settings_page = SettingsPage(self.preferences, self.date_display)
        self.settings_page.open_database.connect(self.choose_database)
        self.settings_page.open_url.connect(self.open_url)
        self.planner = PlannerPage(self.dashboard.history, self.settings_page)
        self.planner.open_url.connect(self.open_url)
        self.planner.run_plan.connect(self.run_plan)
        self.pages_nav.addTab(self.planner, 'AI planner')
        self.pages_nav.addTab(self.settings_page, 'Settings')
        sidebar = QWidget()
        sidebar.setObjectName('sidebar')
        side = QVBoxLayout(sidebar)
        box = QGroupBox('Find businesses')
        self.form_box = box
        form = QFormLayout(box)
        self.category = QLineEdit()
        self.category.setPlaceholderText('e.g. dentists, restaurants')
        self.location = QLineEdit()
        self.location.setPlaceholderText('e.g. Example City')
        self.query = QLineEdit()
        self.query.setPlaceholderText('Optional: overrides category + location')
        form.addRow('Category', self.category)
        location_row = QWidget()
        location_layout = QHBoxLayout(location_row)
        location_layout.setContentsMargins(0, 0, 0, 0)
        location_layout.addWidget(self.location, 1)
        self.choose_area = QPushButton('Choose area on map')
        self.choose_area.clicked.connect(self.open_map_picker)
        location_layout.addWidget(self.choose_area)
        form.addRow('Location', location_row)
        self.area_hint = QLabel('Choose a map area, or type a location above.')
        self.area_hint.setWordWrap(True)
        form.addRow(self.area_hint)
        self.advanced_toggle = QPushButton('Advanced ▸')
        self.advanced_toggle.setCheckable(True)
        self.advanced_panel = QWidget()
        advanced = QFormLayout(self.advanced_panel)
        self.advanced_panel.hide()
        self.advanced_toggle.toggled.connect(self.toggle_advanced)
        advanced.addRow('Free search', self.query)
        self.use_area = QCheckBox('Use selected map area')
        advanced.addRow(self.use_area)
        self.location.textEdited.connect(self.clear_map_selection)
        self.grid = QCheckBox('Wider coverage (grid search)')
        self.details = QCheckBox('Get full business details')
        self.emails = QCheckBox('Find emails on business websites')
        self.reviews = QCheckBox('Extract reviews (when available)')
        self.research = QCheckBox('Revisit completed searches')
        self.details.setChecked(True)
        self.emails.setChecked(True)
        for item in (self.grid, self.details, self.emails, self.reviews, self.research):
            advanced.addRow(item)
        self.pages = QSpinBox()
        self.pages.setRange(0, 10000)
        self.pages.setValue(10)
        self.pages.setSpecialValueText('Unlimited')
        self.workers = QSpinBox()
        self.workers.setRange(1, 32)
        self.workers.setValue(2)
        self.cell = QDoubleSpinBox()
        self.cell.setRange(.1, 50)
        self.cell.setValue(2)
        self.radius = QDoubleSpinBox()
        self.radius.setRange(0, 1000)
        self.radius.setSpecialValueText('City boundary')
        self.lang = QLineEdit('en')
        self.country = QLineEdit('us')
        self.proxy_file = QLineEdit()
        self.proxy_file.setPlaceholderText('Optional proxy file; blank = direct')
        for text, widget in [('Pages per search', self.pages), ('Workers', self.workers), ('Grid cell (km)', self.cell), ('Grid radius (km)', self.radius), ('Language code', self.lang), ('Country code', self.country), ('Proxy file', self.proxy_file)]:
            advanced.addRow(text, widget)
        hint = QLabel('No API key or paid Maps API required. Field availability and coverage depend on Google. Grid search increases coverage; it cannot guarantee every listing.')
        hint.setWordWrap(True)
        advanced.addRow(hint)
        side.addWidget(box)
        self.start = QPushButton('Start extraction')
        self.start.setObjectName('primary')
        self.start.clicked.connect(self.start_run)
        self.stop = QPushButton('Stop and save progress')
        self.stop.setEnabled(False)
        self.stop.clicked.connect(self.stop_run)
        side.addWidget(self.start)
        side.addWidget(self.stop)
        side.addWidget(self.advanced_toggle)
        side.addWidget(self.advanced_panel)
        guidance = QLabel('Results are saved locally. Open Explore and choose Refresh all to view newly saved results.')
        guidance.setWordWrap(True)
        side.addWidget(guidance)
        self.demo_button = QPushButton('Open fictional demo')
        self.demo_button.clicked.connect(self.open_demo)
        side.addWidget(self.demo_button)
        self.dashboard_stop = QPushButton('Stop and save progress')
        self.dashboard_stop.setEnabled(False)
        self.dashboard_stop.clicked.connect(self.stop_run)
        self.dashboard.layout().insertWidget(3, self.dashboard_stop)
        side.addStretch()
        scroll = QScrollArea()
        scroll.setObjectName('sidebarScroll')
        scroll.setWidgetResizable(True)
        scroll.setWidget(sidebar)
        scroll.setMinimumWidth(360)
        self.start_page = QWidget()
        entry_layout = QVBoxLayout(self.start_page)
        entry_layout.addWidget(scroll)
        self.pages_nav.insertTab(0, self.start_page, 'Start')
        self.pages_nav.setCurrentWidget(self.start_page)
        self.models = [TableModel(BUSINESS_FIELDS, self.date_display), TableModel(REVIEW_FIELDS, self.date_display)]
        self.logs = QPlainTextEdit()
        self.logs.setReadOnly(True)
        self.logs.setMaximumBlockCount(2500)
        from .explore import ExplorePage
        self.explore_page = ExplorePage(self)
        self.pages_nav.insertTab(1, self.explore_page, 'Explore')
        self.proxies, self.tables = self.explore_page.proxies, self.explore_page.tables
        self.tabs = self.explore_page.tabs
        self.info = self.explore_page.info
        self.db_label = self.settings_page.database_label
        self.open_db = self.settings_page.database_button
        self.refresh_selected_button = self.explore_page.refresh_selected_button
        self.refresh_all_button = self.explore_page.refresh_all_button
        self.search = self.explore_page.search
        self.category_filter = self.explore_page.category_filter
        self.rating = self.explore_page.minimum
        self.added_since, self.added_until = self.explore_page.since, self.explore_page.until
        self.statusBar().showMessage('Ready · saved data stays available between sessions')
        self.theme_choice.currentTextChanged.connect(self.change_theme)
        QApplication.styleHints().colorSchemeChanged.connect(self.system_theme_changed)
        self.area_research = self.explore_page.area_tools
        self.area_research.open_url.connect(self.open_url)
        self.area_research.refresh_all.connect(self.refresh)
        self.area_research.refresh_selected.connect(self.refresh_area_business)
        self.date_display.changed.connect(self.reformat_dates)
        self.settings_page.provider_source.currentIndexChanged.connect(self.configure_area_source)
        self.settings_page.load_area_data.connect(self.load_optional_area_data)
        self.area_research.status_changed.connect(self.settings_page.map_message.setText)
        self.area_research.busy_changed.connect(self.area_provider_busy)
        self.configure_area_source()
        if self.demo:
            self.setWindowTitle('Maps Explorer · Fictional demo')
            self.category.setText('Dentists')
            self.location.setText('Example City')
            guidance.setText('FICTIONAL DEMO · Eight invented businesses and one review. No extraction. Close this window to discard the demo.')
            self.demo_button.hide()
            self.start.setText('View fictional data')
            self.start.clicked.disconnect()
            self.start.clicked.connect(lambda: self.pages_nav.setCurrentWidget(self.explore_page))
            self.db_label.setText('FICTIONAL DEMO · All businesses and reviews are invented')
            self.planner.setEnabled(False)
            self.settings_page.setEnabled(False)
        self.apply_theme()
        self.refresh()

    def reformat_dates(self):
        self.explore_page.update_data()
        self.dashboard.reload()
        self.planner.reload()
        self.render_details()
        dialog = self.explore_page.review_dialog
        if dialog.record:
            dialog.set_record(dialog.record, REVIEW_FIELDS)

    def toggle_advanced(self, expanded):
        self.advanced_panel.setVisible(expanded)
        self.advanced_toggle.setText('Advanced ▾' if expanded else 'Advanced ▸')

    def open_demo(self):
        started, _ = QProcess.startDetached(sys.executable, child_arguments(['--demo']), str(self.db_path.parent))
        if not started:
            QMessageBox.warning(self, 'Demo could not start', 'Run python gui.py --demo from the project folder.')

    def change_theme(self, name):
        self.preferences.setValue('appearance/theme', name)
        self.apply_theme()

    def system_theme_changed(self, *_):
        if self.theme_choice.currentText() == 'System':
            self.apply_theme()

    def apply_theme(self):
        name = self.theme_choice.currentText()
        if name == 'System':
            name = 'Dark' if QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark else 'Light'
        self.active_theme = name
        app = QApplication.instance()
        app.setPalette(palette_for(name))
        app.setStyleSheet(stylesheet_for(name))
        self.explore_page.update_refresh_icons()
        # Rich text links use the same accessible accent as native Qt controls.
        from .themes import THEMES
        for dialog, fields in ((self.explore_page.details_dialog, BUSINESS_FIELDS), (self.explore_page.review_dialog, REVIEW_FIELDS)):
            dialog.browser.document().setDefaultStyleSheet('a { color: ' + THEMES[name]['link'] + '; }')
            if dialog.record:
                dialog.set_record(dialog.record, fields)
        if self.current:
            self.render_details()

    def refresh(self):
        self.load_data()

    def refresh_selected(self):
        self.explore_page.refresh_selected()

    def load_data(self, cid=None):
        if self.loader is not None:
            self.statusBar().showMessage('A refresh is already in progress.')
            return
        self.db_label.setText('FICTIONAL DEMO · No real business data' if self.demo else self.db_path.name)
        self.db_label.setToolTip(str(self.db_path))
        self.refresh_selected_button.setEnabled(False)
        self.refresh_all_button.setEnabled(False)
        self.open_db.setEnabled(False)
        self.loader = Loader(self.db_path, cid)
        if cid is None:
            self.loader.loaded.connect(self.accept_data)
        else:
            self.loader.loaded.connect(lambda businesses, reviews: self.accept_selected(cid, businesses, reviews))
        self.loader.failed.connect(lambda message: self.statusBar().showMessage('Could not read database: ' + message))
        self.loader.finished.connect(self.loader_finished)
        self.loader.start()

    def loader_finished(self):
        self.loader.deleteLater()
        self.loader = None
        self.refresh_selected_button.setEnabled(True)
        self.refresh_all_button.setEnabled(True)
        self.open_db.setEnabled(not self.demo and self.process.state() == QProcess.ProcessState.NotRunning)

    def accept_selected(self, cid, businesses, reviews):
        # Only replace the requested business and its reviews. Other loaded
        # records stay as they were until the user chooses Refresh all.
        merged_businesses = [row for row in self.models[0].rows if row.get('cid') != cid] + businesses
        merged_reviews = [row for row in self.models[1].rows if row.get('place_cid') != cid] + reviews
        self.accept_data(merged_businesses, merged_reviews)
        self.statusBar().showMessage('Selected business refreshed from the database.' if businesses else 'The selected business is no longer in this database.')

    def accept_data(self, businesses, reviews):
        # Browsing and advanced filters share one explicitly refreshed snapshot.
        for model, rows in zip(self.models, (businesses, reviews)):
            if model.rows != rows:
                model.replace(rows)
        self.explore_page.update_data()


    def filter_batch(self, key):
        page = self.explore_page
        page.update_data()
        if key is not None and page.batch.findData(key) < 0:
            page.batch.addItem('Selected batch', key)
        page.batch.setCurrentIndex(max(0, page.batch.findData(key)))
        self.batch_id = key
        page.apply_filters()
        self.pages_nav.setCurrentWidget(page)

    def apply_filters(self, *_):
        self.explore_page.apply_filters()

    def choose_database(self):
        if self.loader is not None or self.planner.worker is not None:
            self.statusBar().showMessage('Wait for database loading or AI planning to finish before switching databases.')
            return
        path, _ = QFileDialog.getOpenFileName(self, 'Open scraper database', str(self.db_path.parent), 'SQLite databases (*.sqlite3 *.sqlite *.db);;All files (*)')
        if path:
            self.db_path = Path(path).resolve()
            from .history import History
            self.dashboard.history = History(self.db_path)
            self.dashboard.reload()
            self.planner.history = self.dashboard.history
            self.planner.plan_id = None
            self.planner.reload()
            self.batch_id = None
            self.current = None
            self._details_key = None
            self._details_html = None
            self.info.clear()
            self.explore_page.set_details(None)
            self.explore_page.review_dialog.set_record(None, REVIEW_FIELDS)
            self.explore_page.reset()
            self.refresh()

    def render_details(self):
        self.explore_page.details_dialog.set_record(self.current, BUSINESS_FIELDS)

    def open_external(self):
        if not self.current:
            self.statusBar().showMessage('Select a business first.')
            return
        self.open_url(QUrl(maps_url(self.current)))

    def open_url(self, url):
        open_in_default_browser(url, self, lambda: self.statusBar().showMessage(
            'Could not open the OS default browser. You can copy the URL from the business details.'))

    def export(self, selected):
        self.explore_page.export(selected)

    def copy_selected(self):
        self.explore_page.copy()

    def refresh_area_business(self, cid):
        if self.loader is None:
            self.load_data(cid)

    def configure_area_source(self):
        self.area_research.set_source(self.settings_page.provider_source.currentData())
        self.area_provider_busy(self.area_research.worker is not None)

    def area_provider_busy(self, busy):
        from .area_workspace import SAVED
        self.settings_page.load_comparison.setEnabled(not self.demo and not busy and self.settings_page.provider_source.currentData() != SAVED)

    def load_optional_area_data(self):
        self.area_research.fetch_data(self.settings_page.google_key.text(), self.settings_page.google_type.text().strip(), self.settings_page.api_accounts.usage)

    def clear_map_selection(self):
        self.use_area.setChecked(False)
        self.selected_scrape_area = None
        self.area_hint.setText('Choose a map area, or type a location above.')

    def open_map_picker(self, *, for_explore=False):
        from .map_selection import MapSelectionDialog
        if self.process.state() != QProcess.ProcessState.NotRunning:
            return
        self.map_for_explore = for_explore
        if self.map_dialog is None:
            self.map_dialog = MapSelectionDialog(self, demo=self.demo)
            self.map_dialog.open_url.connect(self.open_url)
            self.map_dialog.accepted.connect(self.accept_map_selection)
            self.map_dialog.canvas.pin_selected.connect(self.area_research.businesses.selectRow)
        area = self.area_research.area if for_explore else self.selected_scrape_area or self.area_research.area
        if area:
            self.map_dialog.set_area(area, self.area_research.area_name if for_explore else self.selected_area_label)
        self.map_dialog.canvas.rows = self.area_research.map_rows()
        self.map_dialog.open()

    def accept_map_selection(self):
        dialog = self.map_dialog
        if self.map_for_explore:
            self.explore_page.set_area(dialog.area, dialog.location_name)
            self.pages_nav.setCurrentWidget(self.explore_page)
            return
        self.selected_area_label = dialog.location_name
        self.prepare_area_scrape(dialog.area, self.category.text().strip())

    def prepare_area_scrape(self, area, category):
        if self.process.state() != QProcess.ProcessState.NotRunning:
            return
        from .area_search import selected_center
        try:
            selected_center(f'{area.latitude},{area.longitude}', area.radius_km)
        except ValueError as exc:
            self.area_research.notify(str(exc))
            return
        self.selected_scrape_area = area
        self.category.setText(category)
        self.query.clear()
        self.location.setText(self.selected_area_label)
        self.grid.setChecked(True)
        self.radius.setValue(area.radius_km)
        self.use_area.setChecked(True)
        self.area_hint.setText(f'{self.selected_area_label} · {area.radius_km:g} km radius')
        self.explore_page.set_area(area, self.selected_area_label)
        self.pages_nav.setCurrentWidget(self.start_page)
        self.statusBar().showMessage('Area selected. Enter a category and click Start extraction.')

    def build_arguments(self):
        category, location, query = (w.text().strip() for w in (self.category, self.location, self.query))
        if self.grid.isChecked() and (query or not category or not location):
            raise ValueError('Grid search needs a category and location. Clear Free search to use grid coverage.')
        if not query and not (category and location):
            raise ValueError('Enter a category and location, or a free search query.')
        args = ['-u', '-m', 'desktop_gui.runner', 'scrape', '--db', str(self.db_path), '--out', str(self.db_path.with_name('businesses.csv')), '--reviews-out', str(self.db_path.with_name('reviews.csv')), '--max-pages', str(self.pages.value()), '--workers', str(self.workers.value()), '--lang', self.lang.text().strip() or 'en', '--gl', self.country.text().strip() or 'us']
        args += ['--query', query] if query else ['--category', category, '--location', location]
        if self.use_area.isChecked():
            from .area_search import selected_center
            area = self.selected_scrape_area
            if area is None or not self.grid.isChecked() or query:
                raise ValueError('Choose an area from Start, or turn off Use selected map area under Advanced.')
            expected_location = self.selected_area_label
            if location != expected_location:
                raise ValueError('Location changed. Turn off Use selected map area for a regular location search.')
            center = f'{area.latitude},{area.longitude}'
            selected_center(center, self.radius.value())
            args.insert(3, '--gui-area=' + center)
        if self.grid.isChecked():
            args += ['--all', '--cell-km', str(self.cell.value()), '--radius-km', str(self.radius.value())]
        for enabled, flag in [(not self.details.isChecked(), '--no-details'), (not self.emails.isChecked(), '--no-emails'), (self.reviews.isChecked(), '--reviews'), (self.research.isChecked(), '--research')]:
            if enabled:
                args.append(flag)
        proxy = self.proxy_file.text().strip()
        args += ['--proxy-file', str(Path(proxy).expanduser().resolve())] if proxy else ['--direct']
        return args

    def run_plan(self, plan, plan_id):
        if self.demo:
            return
        if self.process.state() != QProcess.ProcessState.NotRunning or self.plan_queue:
            self.planner.message.setText('An extraction is already running. Stop it or wait before running another plan.')
            return
        if self.grid.isChecked() and any(s['query'] for s in plan['searches']):
            self.planner.message.setText('This plan contains free queries. Turn off Wider coverage under Start → Advanced before running it.')
            return
        self.plan_queue = [(search, plan_id) for search in plan['searches']]
        self.next_planned_search()

    def next_planned_search(self):
        if not self.plan_queue:
            return
        search, plan_id = self.plan_queue.pop(0)
        self.clear_map_selection()
        for widget, key in ((self.category, 'category'), (self.location, 'location'), (self.query, 'query')):
            widget.setText(search[key])
        self.start_run(plan_id=plan_id)

    def start_run(self, _checked=False, plan_id=None):
        if self.demo:
            return
        try:
            args = self.build_arguments()
        except ValueError as exc:
            self.plan_queue.clear()
            QMessageBox.information(self, 'Search details needed', str(exc))
            return
        self.halted = self.stopping = False
        self.output_tail = self.event_buffer = ''
        search = self.query.text().strip() or f'{self.category.text().strip()} in {self.location.text().strip()}'
        self.dashboard.begin(search, plan_id)
        self.pages_nav.setCurrentWidget(self.dashboard)
        self.set_running(True)
        self.logs.appendPlainText('\nStarting extraction. Existing data and resume state are retained.\n')
        self.statusBar().showMessage('Extraction running · use Refresh selected or Refresh all to load saved results')
        self.process.start(sys.executable, child_arguments(args[3:], runner=True))

    def set_running(self, running):
        self.start.setEnabled(not running)
        self.planner.start_button.setEnabled(not running)
        self.stop.setEnabled(running)
        self.dashboard_stop.setEnabled(running)
        self.form_box.setEnabled(not running)
        self.advanced_panel.setEnabled(not running)
        self.advanced_toggle.setEnabled(not running)
        self.choose_area.setEnabled(not running)
        self.open_db.setEnabled(not running and self.loader is None)

    def stop_run(self):
        self.plan_queue.clear()
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.stopping = True
            self.process.write(b'stop\n')
            self.stop.setEnabled(False)
            self.dashboard_stop.setEnabled(False)
            self.statusBar().showMessage('Stopping · waiting for the current requests to finish and save')

    def read_logs(self):
        text = bytes(self.process.readAllStandardOutput()).decode('utf-8', errors='replace')
        self.logs.moveCursor(self.logs.textCursor().MoveOperation.End)
        self.logs.insertPlainText(text)
        self.output_tail = (self.output_tail + text)[-4096:]
        self.halted = self.halted or 'HALTING RUN:' in self.output_tail
        self.event_buffer += text
        while '\n' in self.event_buffer:
            line, self.event_buffer = self.event_buffer.split('\n', 1)
            if line.startswith(PREFIX):
                try:
                    self.dashboard.accept_event(json.loads(line[len(PREFIX):]))
                except (ValueError, KeyError, TypeError) as exc:
                    self.statusBar().showMessage('Could not read extraction notification: ' + str(exc))

    def finished(self, code, exit_status):
        self.read_logs()
        self.set_running(False)
        message = 'Stopped · saved progress can be resumed' if self.stopping else 'Extraction finished'
        if self.halted:
            message = 'Extraction halted · see Activity for the reason; saved progress can be resumed'
        elif code and not (self.stopping and code == 130):
            message = f'Extraction exited with code {code} · see Activity for details'
        if exit_status == QProcess.ExitStatus.CrashExit and not self.stopping:
            message = 'Extraction process crashed · see Activity'
        incomplete = bool(self.dashboard.failed_jobs)
        if incomplete and not self.stopping and not self.halted and not code:
            message = 'Extraction incomplete · unfinished searches; see Activity'
        if self.dashboard.active:
            self.dashboard.finish(message)
        self.statusBar().showMessage(message + ' · use Refresh all to load saved results')
        if code == 0 and exit_status == QProcess.ExitStatus.NormalExit and not self.stopping and not self.halted and not incomplete and self.plan_queue:
            QTimer.singleShot(0, self.next_planned_search)
        else:
            self.plan_queue.clear()

    def process_error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.plan_queue.clear()
            self.set_running(False)
            if self.dashboard.active:
                self.dashboard.finish('Failed to start')
            self.statusBar().showMessage('Could not start scraper: ' + self.process.errorString())

    def closeEvent(self, event):
        if self.settings_page.updates.busy:
            self.statusBar().showMessage('Update download in progress; close again after it finishes.')
            event.ignore()
            return
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.stop_run()
            QMessageBox.information(self, 'Saving extraction', 'Stop requested. Wait for extraction to finish saving, then close the window.')
            event.ignore()
        elif self.area_research.worker is not None or (self.map_dialog is not None and self.map_dialog.worker is not None):
            self.statusBar().showMessage('Waiting for the area provider request to finish (35 second timeout). Close again afterwards.')
            event.ignore()
        elif self.planner.worker is not None:
            self.statusBar().showMessage('Waiting for the AI request to finish (network timeout is 45 seconds). Close again afterwards.')
            event.ignore()
        elif self.loader is not None:
            self.statusBar().showMessage('Finishing database read; close again in a moment.')
            event.ignore()
        else:
            self.explore_page.details_dialog.reject()
            self.explore_page.review_dialog.reject()
            self.settings_page.api_accounts.lock()
            if self.map_dialog is not None:
                self.map_dialog.reject()
            event.accept()


def main(argv=None):
    import argparse
    import tempfile

    parser = argparse.ArgumentParser(description='Optional Maps Explorer desktop GUI')
    parser.add_argument('--demo', action='store_true', help='Browse temporary fictional data without extraction')
    parser.add_argument('--smoke-test', action='store_true', help='With --demo, verify startup and exit automatically')
    args = parser.parse_args(argv)
    if args.smoke_test and not args.demo:
        parser.error('--smoke-test requires --demo')
    app = QApplication([sys.argv[0]])
    app.setStyle('Fusion')
    with tempfile.TemporaryDirectory(prefix='maps-explorer-launch-') as temporary:
        path = None
        if args.demo:
            from .demo import create_demo
            path = Path(temporary) / 'demo.sqlite3'
            create_demo(path)
        window = Window(path, demo=args.demo)
        screen = app.primaryScreen()
        if screen:
            area = screen.availableGeometry()
            window.resize(min(1500, int(area.width() * .95)), min(940, int(area.height() * .92)))
        window.show()
        if not args.demo:
            window.settings_page.updates.start_automatic()
        if args.smoke_test:
            def loaded():
                if window.loader is not None:
                    return
                timer.stop()
                success = len(window.models[0].rows) == 8 and len(window.models[1].rows) == 1
                print('Fictional demo startup: ' + ('OK' if success else 'FAILED'), flush=True)
                window.close()
                app.exit(0 if success else 1)
            timer = QTimer(window)
            timer.timeout.connect(loaded)
            timer.start(20)
            QTimer.singleShot(10000, lambda: app.exit(1))
        return app.exec()
