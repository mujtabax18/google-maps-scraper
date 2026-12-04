from __future__ import annotations

import html
import json
import sys
from collections import Counter
from pathlib import Path

from PySide6.QtCore import (
    QAbstractTableModel, QModelIndex, QProcess, QSortFilterProxyModel,
    Qt, QThread, QUrl, Signal, QSettings, QTimer,
)
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog,
    QFormLayout, QGroupBox, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QMainWindow, QMessageBox, QPlainTextEdit, QPushButton,
    QScrollArea, QSpinBox, QSplitter, QTabWidget, QTableView, QTextBrowser,
    QVBoxLayout, QWidget, QAbstractItemView,
)

from .dashboard import Dashboard
from .planner_ui import PlannerPage, SettingsPage
from .telemetry import PREFIX
from .timefilter import parse_time
from .browser import open_in_default_browser
from .themes import palette_for, stylesheet_for
from .data import BUSINESS_FIELDS, REVIEW_FIELDS, export_rows, maps_url, read_data

ROOT = Path(__file__).resolve().parent.parent
ROLE = Qt.ItemDataRole.UserRole


def category_names(record):
    # The scraper stores individual categories as a comma-separated string.
    return {name.strip().casefold(): name.strip()
            for name in (record.get('categories') or '').split(',') if name.strip()}


def label(key):
    return key.replace('_', ' ').title()


class TableModel(QAbstractTableModel):
    def __init__(self, fields):
        super().__init__()
        self.fields, self.rows = fields, []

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


class FilterModel(QSortFilterProxyModel):
    def __init__(self):
        super().__init__()
        self.text, self.minimum, self.contact, self.status = '', 0, 'Any contact', 'Any status'
        self.category = ''
        self.place_cids = None
        self.business_cids = None
        self.since = self.until = None
        self.setSortRole(ROLE)
        self.setSortCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)

    def refresh_filter(self):
        # Qt 6.10 replaces invalidateFilter; retain support for Qt 6.8/6.9.
        if hasattr(self, 'beginFilterChange') and hasattr(self, 'endFilterChange'):
            self.beginFilterChange()
            self.endFilterChange(QSortFilterProxyModel.Direction.Rows)
        else:
            self.invalidateFilter()

    def filterAcceptsRow(self, row, parent):
        record = self.sourceModel().rows[row]
        if self.business_cids is not None and record.get('cid') not in self.business_cids:
            return False
        if self.since or self.until:
            try:
                added = parse_time(record.get('added'))
            except ValueError:
                return False
            if not added or (self.since and added < self.since) or (self.until and added > self.until):
                return False
        if self.category and self.category not in category_names(record):
            return False
        if self.place_cids is not None and record.get('place_cid') not in self.place_cids:
            return False
        if self.text and self.text not in ' '.join(str(v or '') for v in record.values()).casefold():
            return False
        if float(record.get('rating') or 0) < self.minimum:
            return False
        if self.contact != 'Any contact' and not record.get(self.contact.lower().replace('has ', '')):
            return False
        return self.status == 'Any status' or record.get('business_status') == self.status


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
    def __init__(self, db_path=None):
        super().__init__()
        self.preferences = QSettings('MapsExplorer', 'Desktop')
        self.setWindowTitle('Maps Explorer · Business research')
        self.resize(1500, 940)
        self.db_path = Path(db_path or ROOT / 'state.sqlite3').resolve()
        self.loader = None
        self.current = None
        self._details_key = None
        self._details_html = None
        self.halted = False
        self.stopping = False
        self.output_tail = ''
        self.event_buffer = ''
        self.process = QProcess(self)
        self.process.setWorkingDirectory(str(ROOT))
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
        explore = QWidget()
        explore_layout = QVBoxLayout(explore)
        split = QSplitter()
        explore_layout.addWidget(split)
        self.pages_nav.addTab(explore, 'Explore')
        self.dashboard = Dashboard(self.db_path)
        self.dashboard.batch_selected.connect(self.filter_batch)
        self.pages_nav.addTab(self.dashboard, 'Extraction / batches')
        self.batch_id = None
        self.plan_queue = []
        self.settings_page = SettingsPage(self.preferences)
        self.planner = PlannerPage(self.dashboard.history, self.settings_page)
        self.planner.open_url.connect(self.open_url)
        self.planner.run_plan.connect(self.run_plan)
        self.pages_nav.addTab(self.planner, 'AI planner')
        self.pages_nav.addTab(self.settings_page, 'Settings')
        sidebar = QWidget()
        sidebar.setObjectName('sidebar')
        side = QVBoxLayout(sidebar)
        box = QGroupBox('NEW EXTRACTION')
        self.form_box = box
        form = QFormLayout(box)
        self.category = QLineEdit()
        self.category.setPlaceholderText('e.g. dentists, restaurants')
        self.location = QLineEdit()
        self.location.setPlaceholderText('e.g. Lahore, Pakistan')
        self.query = QLineEdit()
        self.query.setPlaceholderText('Optional: overrides category + location')
        form.addRow('Category', self.category)
        form.addRow('Location', self.location)
        form.addRow('Free search', self.query)
        self.grid = QCheckBox('Wider coverage (grid search)')
        self.details = QCheckBox('Get full business details')
        self.emails = QCheckBox('Find emails on business websites')
        self.reviews = QCheckBox('Extract reviews (when available)')
        self.research = QCheckBox('Revisit completed searches')
        self.details.setChecked(True)
        self.emails.setChecked(True)
        for item in (self.grid, self.details, self.emails, self.reviews, self.research):
            form.addRow(item)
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
            form.addRow(text, widget)
        hint = QLabel('No API key or paid Maps API required. Field availability and coverage depend on Google. Grid search increases coverage; it cannot guarantee every listing.')
        hint.setWordWrap(True)
        form.addRow(hint)
        side.addWidget(box)
        self.start = QPushButton('Start extraction')
        self.start.setObjectName('primary')
        self.start.clicked.connect(self.start_run)
        self.stop = QPushButton('Stop and save progress')
        self.stop.setEnabled(False)
        self.stop.clicked.connect(self.stop_run)
        side.addWidget(self.start)
        side.addWidget(self.stop)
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
        split.addWidget(scroll)
        content = QWidget()
        body = QVBoxLayout(content)
        tools = QHBoxLayout()
        self.db_label = QLabel()
        self.db_label.setWordWrap(True)
        self.open_db = QPushButton('Open database…')
        self.open_db.clicked.connect(self.choose_database)
        self.refresh_selected_button = QPushButton('Refresh selected')
        self.refresh_selected_button.setToolTip('Reload the selected business and its reviews from the saved database.')
        self.refresh_selected_button.clicked.connect(self.refresh_selected)
        self.refresh_all_button = QPushButton('Refresh all')
        self.refresh_all_button.setToolTip('Reload all businesses, reviews, and categories from the saved database.')
        self.refresh_all_button.clicked.connect(self.refresh)
        tools.addWidget(self.db_label, 1)
        tools.addWidget(self.open_db)
        tools.addWidget(self.refresh_selected_button)
        tools.addWidget(self.refresh_all_button)
        body.addLayout(tools)
        filters = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText('Search all fields: business, address, phone, email…')
        self.rating = QDoubleSpinBox()
        self.rating.setRange(0, 5)
        self.rating.setSingleStep(.5)
        self.rating.setPrefix('Rating ≥ ')
        self.contact = QComboBox()
        self.contact.addItems(['Any contact', 'Has email', 'Has phone', 'Has website'])
        self.status_filter = QComboBox()
        self.status_filter.addItems(['Any status', 'OPERATIONAL', 'CLOSED_TEMPORARILY', 'CLOSED_PERMANENTLY'])
        for widget in (self.search, self.rating, self.contact, self.status_filter):
            filters.addWidget(widget)
        body.addLayout(filters)
        categories_row = QHBoxLayout()
        self.categories_label = QLabel('Categories')
        categories_row.addWidget(self.categories_label)
        self.category_filter = QComboBox()
        self.category_filter.setAccessibleName('Filter by business category')
        self.category_filter.addItem('All categories', '')
        self.category_filter.setMaxVisibleItems(20)
        self.category_filter.setMinimumContentsLength(28)
        self.category_filter.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.category_filter.setToolTip('All categories in the selected database, with business counts. Type a category name while the menu is open to jump to it.')
        categories_row.addWidget(self.category_filter, 1)
        body.addLayout(categories_row)
        dates = QHBoxLayout()
        self.added_since, self.added_until = QLineEdit(), QLineEdit()
        self.added_since.setPlaceholderText('Added from UTC: YYYY-MM-DD HH:MM')
        self.added_until.setPlaceholderText('Added until UTC: YYYY-MM-DD HH:MM')
        for field in (self.added_since, self.added_until):
            dates.addWidget(field)
            field.textChanged.connect(self.apply_filters)
        body.addLayout(dates)
        self.batch_label = QLabel('All batches · date filters use first discovery time; blank = any date')
        self.batch_label.setWordWrap(True)
        body.addWidget(self.batch_label)
        self.stats = QLabel('')
        self.stats.setObjectName('summary')
        body.addWidget(self.stats)
        self.tabs = QTabWidget()
        body.addWidget(self.tabs, 1)
        self.models, self.proxies, self.tables = [], [], []
        for title, fields in [('Businesses', BUSINESS_FIELDS), ('Reviews', REVIEW_FIELDS)]:
            model = TableModel(fields)
            proxy = FilterModel()
            proxy.setSourceModel(model)
            table = QTableView()
            table.setModel(proxy)
            table.setSortingEnabled(True)
            table.sortByColumn(0, Qt.SortOrder.AscendingOrder)
            table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
            table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
            table.setAlternatingRowColors(True)
            table.setWordWrap(False)
            table.verticalHeader().setVisible(False)
            table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
            table.horizontalHeader().setDefaultSectionSize(155)
            table.setColumnWidth(0, 240)
            self.models.append(model)
            self.proxies.append(proxy)
            self.tables.append(table)
            self.tabs.addTab(table, title)
        self.tables[0].selectionModel().selectionChanged.connect(self.show_details)
        self.tables[0].doubleClicked.connect(lambda _: self.open_external())
        self.logs = QPlainTextEdit()
        self.logs.setReadOnly(True)
        self.logs.setMaximumBlockCount(2500)
        self.tabs.addTab(self.logs, 'Activity')
        actions = QHBoxLayout()
        for title, callback in [('Export filtered…', lambda: self.export(False)), ('Export selected…', lambda: self.export(True)), ('Copy selected', self.copy_selected), ('Open externally', self.open_external)]:
            button = QPushButton(title)
            button.clicked.connect(callback)
            actions.addWidget(button)
        body.addLayout(actions)
        self.info = QTextBrowser()
        self.info.setOpenExternalLinks(False)
        self.info.setOpenLinks(False)
        self.info.anchorClicked.connect(self.open_url)
        self.info.setHtml('<h3>Business details</h3><p>Select a business to inspect every available field.</p>')
        body.addWidget(self.info, 1)
        split.addWidget(content)
        split.setSizes([360, 1140])
        self.category_filter.currentIndexChanged.connect(self.apply_filters)
        self.search.textChanged.connect(self.apply_filters)
        self.rating.valueChanged.connect(self.apply_filters)
        self.contact.currentTextChanged.connect(self.apply_filters)
        self.status_filter.currentTextChanged.connect(self.apply_filters)
        self.tabs.currentChanged.connect(self.update_stats)
        self.statusBar().showMessage('Ready · saved data stays available between sessions')
        self.theme_choice.currentTextChanged.connect(self.change_theme)
        QApplication.styleHints().colorSchemeChanged.connect(self.system_theme_changed)
        from .extracted_data import ExtractedDataPage
        self.extracted_data = ExtractedDataPage(self)
        self.pages_nav.addTab(self.extracted_data, "Extracted data")
        self.apply_theme()
        self.refresh()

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
        # Rich text links use the same accessible accent as native Qt controls.
        from .themes import THEMES
        self.info.document().setDefaultStyleSheet('a { color: ' + THEMES[name]['link'] + '; }')
        if self.current:
            self.render_details()

    def refresh(self):
        self.load_data()

    def refresh_selected(self):
        if not self.current or not self.current.get('cid'):
            self.statusBar().showMessage('Select a business to refresh its saved data.')
            return
        self.load_data(self.current['cid'])

    def load_data(self, cid=None):
        if self.loader is not None:
            self.statusBar().showMessage('A refresh is already in progress.')
            return
        self.db_label.setText('Data: ' + str(self.db_path))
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
        self.open_db.setEnabled(self.process.state() == QProcess.ProcessState.NotRunning)

    def accept_selected(self, cid, businesses, reviews):
        # Only replace the requested business and its reviews. Other loaded
        # records stay as they were until the user chooses Refresh all.
        merged_businesses = [row for row in self.models[0].rows if row.get('cid') != cid] + businesses
        merged_reviews = [row for row in self.models[1].rows if row.get('place_cid') != cid] + reviews
        self.accept_data(merged_businesses, merged_reviews)
        self.statusBar().showMessage('Selected business refreshed from the database.' if businesses else 'The selected business is no longer in this database.')

    def accept_data(self, businesses, reviews):
        # Avoid rebuilding unchanged tables and detail text on manual refresh.
        selected_cid = self.current.get('cid') if self.current else None
        for model, rows in zip(self.models, (businesses, reviews)):
            if model.rows != rows:
                model.replace(rows)
        if selected_cid:
            record = next((r for r in businesses if r.get('cid') == selected_cid), None)
            if record:
                self.current = record
                self.render_details()
            else:
                self.current = None
                self._details_key = self._details_html = None
                self.info.clear()
        self.update_categories(businesses)
        self.apply_filters()
        self.extracted_data.update_data()

    def update_categories(self, businesses):
        counts = Counter()
        names = {}
        for record in businesses:
            categories = category_names(record)
            counts.update(categories.keys())
            for key, name in categories.items():
                names.setdefault(key, name)
        entries = [('All categories', '')] + [
            (f'{names[key]} ({counts[key]:,})', key) for key in sorted(names)
        ]
        current_entries = [(self.category_filter.itemText(i), self.category_filter.itemData(i))
                           for i in range(self.category_filter.count())]
        self.categories_label.setText(f'Categories ({len(names):,})')
        if entries == current_entries:
            return
        selected = self.category_filter.currentData()
        self.category_filter.blockSignals(True)
        self.category_filter.clear()
        for text, key in entries:
            self.category_filter.addItem(text, key)
        position = self.category_filter.findData(selected)
        self.category_filter.setCurrentIndex(max(0, position))
        self.category_filter.blockSignals(False)

    def filter_batch(self, key):
        self.batch_id = key
        self.batch_label.setText('Selected batch · use Refresh all to load saved records' if key else 'All batches')
        self.apply_filters()
        self.pages_nav.setCurrentIndex(0)

    def apply_filters(self, *_):
        try:
            since, until = parse_time(self.added_since.text()), parse_time(self.added_until.text())
            if since and until and since > until:
                raise ValueError('From must be before Until.')
        except ValueError as exc:
            self.statusBar().showMessage(str(exc))
            return
        batch_cids = self.dashboard.history.cids(self.batch_id) if self.batch_id else None
        self.proxies[0].business_cids = batch_cids
        self.proxies[0].since, self.proxies[0].until = since, until
        category = self.category_filter.currentData() or ''
        self.proxies[0].category = category
        self.proxies[1].place_cids = {
            record.get('cid') for record in self.models[0].rows
            if (not category or category in category_names(record))
            and (batch_cids is None or record.get('cid') in batch_cids)
        } if category or batch_cids is not None else None
        self.proxies[1].since, self.proxies[1].until = since, until
        for index, proxy in enumerate(self.proxies):
            proxy.text = self.search.text().strip().casefold()
            proxy.minimum = self.rating.value()
            proxy.contact = self.contact.currentText() if index == 0 else 'Any contact'
            proxy.status = self.status_filter.currentText() if index == 0 else 'Any status'
            proxy.refresh_filter()
        self.update_stats()

    def update_stats(self, *_):
        self.stats.setText(f'{self.proxies[0].rowCount():,} / {len(self.models[0].rows):,} businesses  ·  {self.proxies[1].rowCount():,} / {len(self.models[1].rows):,} reviews  ·  Click a column to sort; double-click a business for Maps')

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
            self.batch_label.setText('All batches')
            self.current = None
            self._details_key = None
            self._details_html = None
            self.info.clear()
            self.extracted_data.set_details(None)
            self.extracted_data.reset()
            self.refresh()

    def show_details(self, *_):
        rows = self.tables[0].selectionModel().selectedRows()
        if not rows:
            return
        self.current = self.models[0].rows[self.proxies[0].mapToSource(rows[0]).row()]
        self.render_details()

    def render_details(self):
        row = self.current
        parts = [f'<h2>{html.escape(str(row.get("name") or "Business"))}</h2>']
        for key in BUSINESS_FIELDS:
            value = row.get(key)
            if value is None or value == '':
                continue
            text = html.escape(str(value)).replace('|', '<br>').replace('\n', '<br>')
            if key in ('website', 'google_maps_url', 'reviews_url') and QUrl(str(value)).scheme() in ('http', 'https'):
                text = f'<a href="{html.escape(str(value), quote=True)}">{text}</a>'
            parts.append(f'<p><b>{label(key)}</b><br>{text}</p>')
        content = ''.join(parts)
        key = row.get('cid') or (row.get('place_id'), row.get('name'), row.get('address'))
        same_business = key == self._details_key
        if same_business and content == self._details_html:
            return
        # Do not replace text under an active copy selection. Refresh again
        # after clearing the selection to display updated details.
        if same_business and self.info.textCursor().hasSelection():
            return
        vertical = self.info.verticalScrollBar().value()
        horizontal = self.info.horizontalScrollBar().value()
        position = self.info.textCursor().position()
        self.info.setHtml(content)
        self._details_key, self._details_html = key, content
        if same_business:
            cursor = self.info.textCursor()
            cursor.setPosition(min(position, self.info.document().characterCount() - 1))
            self.info.setTextCursor(cursor)
            self.info.verticalScrollBar().setValue(vertical)
            self.info.horizontalScrollBar().setValue(horizontal)

    def open_external(self):
        if not self.current:
            self.statusBar().showMessage('Select a business first.')
            return
        self.open_url(QUrl(maps_url(self.current)))

    def open_url(self, url):
        open_in_default_browser(url, self, lambda: self.statusBar().showMessage(
            'Could not open the OS default browser. You can copy the URL from the business details.'))

    def export(self, selected):
        index = self.tabs.currentIndex()
        if index > 1:
            self.statusBar().showMessage('Choose the Businesses or Reviews tab to export.')
            return
        proxy, model, table = self.proxies[index], self.models[index], self.tables[index]
        positions = sorted(i.row() for i in table.selectionModel().selectedRows()) if selected else range(proxy.rowCount())
        rows = [model.rows[proxy.mapToSource(proxy.index(i, 0)).row()] for i in positions]
        if not rows:
            self.statusBar().showMessage('No rows to export. Select rows or change the filters.')
            return
        path, chosen = QFileDialog.getSaveFileName(self, f'Export {len(rows):,} rows', 'businesses.csv' if index == 0 else 'reviews.csv', 'CSV (*.csv);;JSON (*.json)')
        if not path:
            return
        destination = Path(path)
        if destination.suffix.lower() not in ('.csv', '.json'):
            destination = destination.with_suffix('.json' if 'JSON' in chosen else '.csv')
            if destination.exists() and QMessageBox.question(self, 'Replace file?', f'Replace {destination}?') != QMessageBox.StandardButton.Yes:
                return
        # Never overwrite a database or a live scraper output.
        protected = {self.db_path, self.db_path.with_name('businesses.csv'), self.db_path.with_name('reviews.csv')}
        if destination.resolve() == self.db_path or (self.process.state() != QProcess.ProcessState.NotRunning and destination.resolve() in protected):
            QMessageBox.warning(self, 'Choose another file', 'Choose a separate export file to preserve the database and active extraction outputs.')
            return
        try:
            export_rows(destination, rows, model.fields)
            self.statusBar().showMessage(f'Exported {len(rows):,} rows to {destination}')
        except OSError as exc:
            QMessageBox.warning(self, 'Export failed', str(exc))

    def copy_selected(self):
        index = self.tabs.currentIndex()
        if index > 1:
            return
        model, proxy = self.models[index], self.proxies[index]
        rows = self.tables[index].selectionModel().selectedRows()
        text = '\n'.join('\t'.join(str(model.rows[proxy.mapToSource(i).row()].get(k) if model.rows[proxy.mapToSource(i).row()].get(k) is not None else '').replace('\n', ' ').replace('\t', ' ') for k in model.fields) for i in rows)
        QApplication.clipboard().setText(text)
        self.statusBar().showMessage(f'Copied {len(rows)} rows.')

    def build_arguments(self):
        category, location, query = (w.text().strip() for w in (self.category, self.location, self.query))
        if self.grid.isChecked() and (query or not category or not location):
            raise ValueError('Grid search needs a category and location. Clear Free search to use grid coverage.')
        if not query and not (category and location):
            raise ValueError('Enter a category and location, or a free search query.')
        args = ['-u', '-m', 'desktop_gui.runner', 'scrape', '--db', str(self.db_path), '--out', str(self.db_path.with_name('businesses.csv')), '--reviews-out', str(self.db_path.with_name('reviews.csv')), '--max-pages', str(self.pages.value()), '--workers', str(self.workers.value()), '--lang', self.lang.text().strip() or 'en', '--gl', self.country.text().strip() or 'us']
        args += ['--query', query] if query else ['--category', category, '--location', location]
        if self.grid.isChecked():
            args += ['--all', '--cell-km', str(self.cell.value()), '--radius-km', str(self.radius.value())]
        for enabled, flag in [(not self.details.isChecked(), '--no-details'), (not self.emails.isChecked(), '--no-emails'), (self.reviews.isChecked(), '--reviews'), (self.research.isChecked(), '--research')]:
            if enabled:
                args.append(flag)
        proxy = self.proxy_file.text().strip()
        args += ['--proxy-file', str(Path(proxy).expanduser().resolve())] if proxy else ['--direct']
        return args

    def run_plan(self, plan, plan_id):
        if self.process.state() != QProcess.ProcessState.NotRunning or self.plan_queue:
            self.planner.message.setText('An extraction is already running. Stop it or wait before running another plan.')
            return
        if self.grid.isChecked() and any(s['query'] for s in plan['searches']):
            self.planner.message.setText('This plan contains free queries. Turn off Wider coverage in Explore before running it.')
            return
        self.plan_queue = [(search, plan_id) for search in plan['searches']]
        self.next_planned_search()

    def next_planned_search(self):
        if not self.plan_queue:
            return
        search, plan_id = self.plan_queue.pop(0)
        for widget, key in ((self.category, 'category'), (self.location, 'location'), (self.query, 'query')):
            widget.setText(search[key])
        self.start_run(plan_id=plan_id)

    def start_run(self, _checked=False, plan_id=None):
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
        self.pages_nav.setCurrentIndex(1)
        self.set_running(True)
        self.logs.appendPlainText('\nStarting extraction. Existing data and resume state are retained.\n')
        self.statusBar().showMessage('Extraction running · use Refresh selected or Refresh all to load saved results')
        self.process.start(sys.executable, args)

    def set_running(self, running):
        self.start.setEnabled(not running)
        self.planner.start_button.setEnabled(not running)
        self.stop.setEnabled(running)
        self.dashboard_stop.setEnabled(running)
        self.form_box.setEnabled(not running)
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
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.stop_run()
            QMessageBox.information(self, 'Saving extraction', 'Stop requested. Wait for extraction to finish saving, then close the window.')
            event.ignore()
        elif self.planner.worker is not None:
            self.statusBar().showMessage('Waiting for the AI request to finish (network timeout is 45 seconds). Close again afterwards.')
            event.ignore()
        elif self.loader is not None:
            self.statusBar().showMessage('Finishing database read; close again in a moment.')
            event.ignore()
        else:
            event.accept()


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    window = Window()
    screen = app.primaryScreen()
    if screen:
        area = screen.availableGeometry()
        window.resize(min(1500, int(area.width() * .95)), min(940, int(area.height() * .92)))
    window.show()
    return app.exec()
