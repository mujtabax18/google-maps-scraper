"""Unified Explore workspace with simple browsing and optional advanced controls."""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from PySide6.QtCore import QSortFilterProxyModel, Qt, QUrl
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDoubleSpinBox,
    QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMessageBox, QPushButton, QScrollArea,
    QSpinBox, QSplitter, QTabWidget, QTableView, QVBoxLayout, QWidget, QMenu, QToolButton, QHeaderView,
)

from .data import BUSINESS_FIELDS, REVIEW_FIELDS, export_rows, maps_url
from .timefilter import parse_time
from .details import RecordDetailsDialog


def categories(row):
    return {s.strip().casefold(): s.strip() for s in (row.get('categories') or '').split(',') if s.strip()}


class Choices(QListWidget):
    """Checkable, counted facets; an empty selection means every value."""
    def __init__(self, name):
        super().__init__()
        self.setAccessibleName(name)
        self.setMaximumHeight(130)
        self.entries = None

    def checked(self):
        return {self.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.count())
                if self.item(i).checkState() == Qt.CheckState.Checked}

    def populate(self, entries):
        if entries == self.entries:
            return
        selected = self.checked()
        self.blockSignals(True)
        self.clear()
        for key, text in entries:
            item = QListWidgetItem(text, self)
            item.setData(Qt.ItemDataRole.UserRole, key)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if key in selected else Qt.CheckState.Unchecked)
        self.entries = entries
        self.blockSignals(False)


class DataProxy(QSortFilterProxyModel):
    def __init__(self):
        super().__init__()
        self.predicate = lambda row: True
        self.setSortRole(Qt.ItemDataRole.UserRole)
        self.setSortCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)

    def filterAcceptsRow(self, row, parent):
        return self.predicate(self.sourceModel().rows[row])

    def refresh(self):
        if hasattr(self, 'beginFilterChange') and hasattr(self, 'endFilterChange'):
            self.beginFilterChange()
            self.endFilterChange(QSortFilterProxyModel.Direction.Rows)
        else:
            self.invalidateFilter()


class ExplorePage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.valid, self.current = True, None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        toolbar = QHBoxLayout()
        self.source = QLabel('Saved data')
        toolbar.addWidget(self.source, 1)
        self.open_database = QPushButton('Open database…')
        self.open_database.clicked.connect(window.choose_database)
        toolbar.addWidget(self.open_database)
        self.refresh_selected_button = QPushButton('Refresh selected')
        self.refresh_selected_button.clicked.connect(self.refresh_selected)
        toolbar.addWidget(self.refresh_selected_button)
        self.refresh_all_button = QPushButton('Refresh all')
        self.refresh_all_button.clicked.connect(window.refresh)
        toolbar.addWidget(self.refresh_all_button)
        layout.addLayout(toolbar)
        simple = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText('Search businesses…')
        simple.addWidget(self.search, 1)
        self.category_filter = QComboBox()
        self.category_filter.setAccessibleName('Filter by business category')
        self.category_filter.addItem('All categories', '')
        self.category_filter.setMinimumWidth(220)
        simple.addWidget(self.category_filter)
        self.minimum = QDoubleSpinBox()
        self.minimum.setRange(0, 5)
        self.minimum.setSingleStep(.5)
        self.minimum.setPrefix('Rating ≥ ')
        simple.addWidget(self.minimum)
        self.advanced_toggle = QPushButton('Advanced filters ▸')
        self.advanced_toggle.setCheckable(True)
        simple.addWidget(self.advanced_toggle)
        reset = QPushButton('Reset')
        reset.clicked.connect(self.reset)
        simple.addWidget(reset)
        layout.addLayout(simple)
        self.active_filters = QLabel()
        self.active_filters.hide()
        layout.addWidget(self.active_filters)
        self.error = QLabel()
        self.error.setWordWrap(True)
        self.error.hide()
        layout.addWidget(self.error)
        split = QSplitter()
        layout.addWidget(split, 1)
        sidebar = QWidget()
        sidebar.setObjectName('sidebar')
        form = QFormLayout(sidebar)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
        self.category_choices = Choices('Multiple business categories')
        form.addRow('Multiple categories', self.category_choices)
        self.category_mode = QComboBox()
        self.category_mode.addItems(['Match any selected category', 'Match all selected categories'])
        form.addRow(self.category_mode)
        self.all_categories = QPushButton('All categories')
        self.all_categories.clicked.connect(self.clear_categories)
        form.addRow(self.all_categories)
        self.locations = QLineEdit()
        self.locations.setPlaceholderText('Example City; Another City')
        self.locations.setToolTip('Separate locations with semicolons; matches address or neighborhood.')
        form.addRow('Locations (any)', self.locations)
        self.neighborhoods = Choices('Multiple neighborhoods')
        form.addRow('Neighborhoods', self.neighborhoods)
        self.maximum = QDoubleSpinBox()
        self.maximum.setRange(0, 5)
        self.maximum.setSingleStep(.5)
        self.maximum.setValue(5)
        form.addRow('Maximum rating', self.maximum)
        self.review_min = QSpinBox()
        self.review_min.setRange(0, 2147483647)
        form.addRow('Minimum reviews', self.review_min)
        self.contacts = {}
        for field in ('email', 'phone', 'website'):
            checkbox = QCheckBox('Has ' + field)
            self.contacts[field] = checkbox
            form.addRow(checkbox)
        self.status = QComboBox()
        self.status.addItems(['Any status', 'OPERATIONAL', 'CLOSED_TEMPORARILY', 'CLOSED_PERMANENTLY'])
        form.addRow('Business status', self.status)
        self.batch = QComboBox()
        self.batch.addItem('All batches', None)
        form.addRow('Extraction batch', self.batch)
        self.since, self.until = QLineEdit(), QLineEdit()
        for widget in (self.since, self.until):
            widget.setPlaceholderText('YYYY-MM-DD HH:MM (UTC)')
        form.addRow('Discovered from', self.since)
        form.addRow('Discovered until', self.until)
        self.format = QComboBox()
        self.format.addItems(['CSV', 'TSV', 'JSON', 'HTML'])
        form.addRow('Export format', self.format)
        self.columns_toggle = QCheckBox('Choose visible / exported columns')
        form.addRow(self.columns_toggle)
        self.columns = Choices('Visible and exported columns')
        self.columns.hide()
        form.addRow(self.columns)
        self.columns_toggle.toggled.connect(self.columns.setVisible)
        all_columns = QPushButton('Use all fields for this table')
        all_columns.clicked.connect(self.use_all_columns)
        form.addRow(all_columns)
        for combo in (self.category_mode, self.status, self.batch):
            combo.setMinimumContentsLength(12)
            combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.advanced_panel = QScrollArea()
        self.advanced_panel.setWidgetResizable(True)
        self.advanced_panel.setWidget(sidebar)
        self.advanced_panel.setMinimumWidth(310)
        self.advanced_panel.setMaximumWidth(370)
        split.addWidget(self.advanced_panel)
        self.advanced_panel.hide()
        self.advanced_toggle.toggled.connect(self.toggle_advanced)
        self.tabs = QTabWidget()
        split.addWidget(self.tabs)
        split.setStretchFactor(1, 1)
        self.proxies, self.tables = [], []
        self.column_sets = [set(('name', 'categories', 'address', 'phone', 'email', 'rating', 'review_count')),
                            set(('business_name', 'reviewer_name', 'rating', 'text', 'date'))]
        for title, model in zip(('Businesses', 'Associated reviews'), window.models):
            proxy = DataProxy()
            proxy.setSourceModel(model)
            table = QTableView()
            table.setModel(proxy)
            table.setSortingEnabled(True)
            table.sortByColumn(0, Qt.SortOrder.AscendingOrder)
            table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
            table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
            table.setAlternatingRowColors(True)
            table.setWordWrap(False)
            table.verticalHeader().hide()
            table.horizontalHeader().setDefaultSectionSize(155)
            table.horizontalHeader().setStretchLastSection(False)
            for field, width in (('name', 220), ('categories', 175), ('phone', 155), ('email', 190), ('rating', 85), ('review_count', 110), ('business_name', 220), ('reviewer_name', 170), ('date', 150)):
                if field in model.fields:
                    table.setColumnWidth(model.fields.index(field), width)
            stretch = 'address' if 'address' in model.fields else 'text'
            table.horizontalHeader().setSectionResizeMode(model.fields.index(stretch), QHeaderView.ResizeMode.Stretch)
            self.tabs.addTab(table, title)
            self.proxies.append(proxy)
            self.tables.append(table)
        self.tabs.addTab(window.logs, 'Activity')
        self.summary = QLabel()
        self.summary.setObjectName('summary')
        self.summary.setWordWrap(True)
        actions = QHBoxLayout()
        actions.addWidget(self.summary, 1)
        export_button = QToolButton()
        export_button.setText('Export…')
        export_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(export_button)
        self.export_buttons = [menu.addAction('Export matching rows…', lambda: self.export(False)),
                               menu.addAction('Export selected rows…', lambda: self.export(True))]
        export_button.setMenu(menu)
        actions.addWidget(export_button)
        self.copy_button = QPushButton('Copy selected')
        self.copy_button.clicked.connect(self.copy)
        actions.addWidget(self.copy_button)
        layout.addLayout(actions)
        self.details_dialog = RecordDetailsDialog(window, window.open_url, refresh=self.refresh_business, open_maps=self.open_maps)
        self.review_dialog = RecordDetailsDialog(window, window.open_url, refresh=self.refresh_review)
        self.info = self.details_dialog.browser
        self.tables[0].selectionModel().selectionChanged.connect(self.show_details)
        self.tables[0].clicked.connect(self.open_business_details)
        self.tables[0].activated.connect(self.open_business_details)
        self.tables[1].clicked.connect(self.open_review_details)
        self.tables[1].activated.connect(self.open_review_details)
        self.columns.itemChanged.connect(self.change_columns)
        self.tabs.currentChanged.connect(self.populate_columns)
        self.populate_columns()
        for index in range(2):
            self.apply_columns(index)
        for widget in (self.search, self.locations, self.since, self.until):
            widget.textChanged.connect(self.apply_filters)
        for widget in (self.minimum, self.maximum, self.review_min):
            widget.valueChanged.connect(self.apply_filters)
        for widget in (self.category_mode, self.status, self.batch):
            widget.currentIndexChanged.connect(self.apply_filters)
        for widget in self.contacts.values():
            widget.toggled.connect(self.apply_filters)
        self.category_filter.currentIndexChanged.connect(self.choose_category)
        self.category_choices.itemChanged.connect(self.sync_categories)
        self.neighborhoods.itemChanged.connect(self.apply_filters)

    def toggle_advanced(self, expanded):
        self.advanced_panel.setVisible(expanded)
        self.advanced_toggle.setText('Advanced filters ▾' if expanded else 'Advanced filters ▸')

    def choose_category(self):
        key = self.category_filter.currentData()
        if key is None:
            return
        self.category_choices.blockSignals(True)
        for i in range(self.category_choices.count()):
            item = self.category_choices.item(i)
            item.setCheckState(Qt.CheckState.Checked if key and item.data(Qt.ItemDataRole.UserRole) == key else Qt.CheckState.Unchecked)
        self.category_choices.blockSignals(False)
        self.apply_filters()

    def sync_categories(self, *_):
        selected = self.category_choices.checked()
        self.category_filter.blockSignals(True)
        if len(selected) > 1:
            self.category_filter.setPlaceholderText(f'{len(selected)} categories selected')
            self.category_filter.setCurrentIndex(-1)
        else:
            self.category_filter.setCurrentIndex(max(0, self.category_filter.findData(next(iter(selected), ''))))
        self.category_filter.blockSignals(False)
        self.apply_filters()

    def apply_columns(self, index):
        for i, field in enumerate(self.window.models[index].fields):
            self.tables[index].setColumnHidden(i, field not in self.column_sets[index])

    def use_all_columns(self):
        index = self.tabs.currentIndex()
        if index < 2:
            self.column_sets[index] = set(self.window.models[index].fields)
            self.apply_columns(index)
            self.populate_columns()

    def populate_columns(self, *_):
        index = self.tabs.currentIndex()
        if index > 1:
            self.copy_button.setEnabled(False)
            for button in self.export_buttons:
                button.setEnabled(False)
            return
        self.copy_button.setEnabled(self.valid)
        for button in self.export_buttons:
            button.setEnabled(self.valid)
        fields = self.window.models[index].fields
        self.columns.blockSignals(True)
        self.columns.clear()
        for field in fields:
            item = QListWidgetItem(field.replace('_', ' ').title(), self.columns)
            item.setData(Qt.ItemDataRole.UserRole, field)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if field in self.column_sets[index] else Qt.CheckState.Unchecked)
        self.columns.blockSignals(False)

    def change_columns(self, *_):
        index = self.tabs.currentIndex()
        if index < 2:
            self.column_sets[index] = self.columns.checked()
            self.apply_columns(index)

    def clear_categories(self):
        self.category_choices.blockSignals(True)
        for i in range(self.category_choices.count()):
            self.category_choices.item(i).setCheckState(Qt.CheckState.Unchecked)
        self.category_choices.blockSignals(False)
        self.sync_categories()

    def reset(self):
        widgets = [self.search, self.locations, self.since, self.until, self.minimum, self.maximum,
                   self.review_min, self.category_mode, self.status, self.batch, self.category_choices,
                   self.neighborhoods, *self.contacts.values()]
        for widget in widgets:
            widget.blockSignals(True)
        for widget in (self.search, self.locations, self.since, self.until):
            widget.clear()
        self.minimum.setValue(0)
        self.maximum.setValue(5)
        self.review_min.setValue(0)
        for widget in (self.category_mode, self.status, self.batch):
            widget.setCurrentIndex(0)
        for widget in self.contacts.values():
            widget.setChecked(False)
        for widget in (self.category_choices, self.neighborhoods):
            for i in range(widget.count()):
                widget.item(i).setCheckState(Qt.CheckState.Unchecked)
        for widget in widgets:
            widget.blockSignals(False)
        self.sync_categories()

    def update_data(self):
        counts, names, neighborhoods = Counter(), {}, Counter()
        businesses = self.window.models[0].rows
        for row in businesses:
            values = categories(row)
            counts.update(values.keys())
            for key, name in values.items():
                names.setdefault(key, name)
            if row.get('neighborhood'):
                neighborhoods[str(row['neighborhood']).strip().casefold()] += 1
        self.category_choices.populate([(key, f'{names[key]} ({counts[key]:,})') for key in sorted(names)])
        entries = [('All categories', '')] + [(f'{names[key]} ({counts[key]:,})', key) for key in sorted(names)]
        previous = [(self.category_filter.itemText(i), self.category_filter.itemData(i)) for i in range(self.category_filter.count())]
        if entries != previous:
            self.category_filter.blockSignals(True)
            self.category_filter.clear()
            for text, key in entries:
                self.category_filter.addItem(text, key)
            self.category_filter.blockSignals(False)
        self.neighborhoods.populate([(key, f'{key.title()} ({count:,})') for key, count in sorted(neighborhoods.items())])
        selected = self.batch.currentData()
        self.batch.blockSignals(True)
        self.batch.clear()
        self.batch.addItem('All batches', None)
        for row in self.window.dashboard.history.rows():
            self.batch.addItem(f"{row['started']} · {row['search']}", row['id'])
        self.batch.setCurrentIndex(max(0, self.batch.findData(selected)))
        self.batch.blockSignals(False)
        if self.current:
            self.set_details(next((r for r in businesses if r.get('cid') == self.current.get('cid')), None))
        if self.review_dialog.record:
            old = self.review_dialog.record
            row = next((r for r in self.window.models[1].rows if (r.get('place_cid'), r.get('review_id')) == (old.get('place_cid'), old.get('review_id'))), None)
            self.review_dialog.set_record(row, REVIEW_FIELDS)
        self.sync_categories()

    def apply_filters(self, *_):
        since = until = None
        try:
            since, until = parse_time(self.since.text()), parse_time(self.until.text())
            if since and until and since > until:
                raise ValueError('Discovery From must be before Until.')
            if self.minimum.value() > self.maximum.value():
                raise ValueError('Minimum rating must not exceed maximum rating.')
        except ValueError as exc:
            self.valid = False
            self.error.show()
            self.error.setText(str(exc) + ' Correct the filters to view or export results.')
        else:
            self.valid = True
            self.error.clear()
            self.error.hide()
        selected = self.category_choices.checked()
        neighborhoods = self.neighborhoods.checked()
        terms = [s.strip().casefold() for s in self.locations.text().split(';') if s.strip()]
        text = self.search.text().strip().casefold()
        batch = self.batch.currentData()
        self.window.batch_id = batch
        cids = self.window.dashboard.history.cids(batch) if batch else None
        def accepts(row):
            if not self.valid:
                return False
            values = set(categories(row))
            if selected and not (selected <= values if self.category_mode.currentIndex() else selected & values):
                return False
            if neighborhoods and str(row.get('neighborhood') or '').strip().casefold() not in neighborhoods:
                return False
            location = ' '.join(str(row.get(k) or '') for k in ('address', 'neighborhood')).casefold()
            if terms and not any(term in location for term in terms):
                return False
            if text and text not in ' '.join(str(v or '') for v in row.values()).casefold():
                return False
            rating = float(row.get('rating') or 0)
            if not self.minimum.value() <= rating <= self.maximum.value():
                return False
            if int(row.get('review_count') or 0) < self.review_min.value():
                return False
            if any(box.isChecked() and not str(row.get(field) or '').strip() for field, box in self.contacts.items()):
                return False
            if self.status.currentIndex() and row.get('business_status') != self.status.currentText():
                return False
            if cids is not None and row.get('cid') not in cids:
                return False
            if since or until:
                try:
                    added = parse_time(row.get('added'))
                except ValueError:
                    return False
                if not added or (since and added < since) or (until and added > until):
                    return False
            return True
        # Materialize business membership once; reviews inherit every business filter.
        matching = {row.get('cid') for row in self.window.models[0].rows if accepts(row)}
        self.proxies[0].predicate = lambda row: row.get('cid') in matching
        self.proxies[1].predicate = lambda row: row.get('place_cid') in matching
        for proxy in self.proxies:
            proxy.refresh()
        self.copy_button.setEnabled(self.valid and self.tabs.currentIndex() < 2)
        for button in self.export_buttons:
            button.setEnabled(self.valid and self.tabs.currentIndex() < 2)
        active = []
        if len(selected) > 1:
            active.append(f'{len(selected)} categories')
        for enabled, name in ((bool(terms), 'locations'), (bool(neighborhoods), 'neighborhoods'), (self.maximum.value() < 5, 'maximum rating'), (self.review_min.value() > 0, 'minimum reviews'), (self.status.currentIndex() > 0, 'status'), (bool(batch), 'batch'), (bool(self.since.text() or self.until.text()), 'discovery dates')):
            if enabled:
                active.append(name)
        active += [f'has {field}' for field, box in self.contacts.items() if box.isChecked()]
        self.active_filters.setText('Advanced filters active: ' + ', '.join(active))
        self.active_filters.setVisible(bool(active))
        self.summary.setText(f'{self.proxies[0].rowCount():,} / {len(self.window.models[0].rows):,} businesses · {self.proxies[1].rowCount():,} associated reviews · Click a row for details')

    def show_details(self, *_):
        rows = self.tables[0].selectionModel().selectedRows()
        if rows:
            self.set_details(self.window.models[0].rows[self.proxies[0].mapToSource(rows[0]).row()])

    def set_details(self, row):
        self.current = self.window.current = row
        self.details_dialog.set_record(row, BUSINESS_FIELDS)

    def open_business_details(self, index):
        if QApplication.keyboardModifiers() & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier):
            return
        row = self.window.models[0].rows[self.proxies[0].mapToSource(index).row()]
        self.set_details(row)
        self.details_dialog.open_record(row, BUSINESS_FIELDS)

    def open_review_details(self, index):
        if QApplication.keyboardModifiers() & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier):
            return
        row = self.window.models[1].rows[self.proxies[1].mapToSource(index).row()]
        self.review_dialog.open_record(row, REVIEW_FIELDS)

    def refresh_business(self):
        if self.current and self.current.get('cid'):
            self.window.load_data(self.current['cid'])

    def refresh_review(self):
        row = self.review_dialog.record
        if row and row.get('place_cid'):
            self.window.load_data(row['place_cid'])

    def refresh_selected(self):
        if self.tabs.currentIndex() == 1:
            rows = self.tables[1].selectionModel().selectedRows()
            if rows:
                row = self.window.models[1].rows[self.proxies[1].mapToSource(rows[0]).row()]
                self.window.load_data(row['place_cid'])
                return
        if self.current:
            self.refresh_business()
        else:
            self.window.statusBar().showMessage('Select a business or review on Explore first.')

    def open_maps(self, *_):
        if self.current:
            self.window.open_url(QUrl(maps_url(self.current)))

    def export_data(self, selected=False):
        index = self.tabs.currentIndex()
        if index > 1:
            return [], ()
        model, proxy, table = self.window.models[index], self.proxies[index], self.tables[index]
        positions = sorted(i.row() for i in table.selectionModel().selectedRows()) if selected else range(proxy.rowCount())
        fields = tuple(field for field in model.fields if field in self.column_sets[index])
        rows = [{field: model.rows[proxy.mapToSource(proxy.index(i, 0)).row()].get(field) for field in fields} for i in positions]
        return rows, fields

    def copy(self):
        if not self.valid:
            return
        rows, fields = self.export_data(True)
        import csv
        import io
        stream = io.StringIO(newline='')
        writer = csv.writer(stream, delimiter='\t')
        writer.writerow(fields)
        writer.writerows([[row[field] for field in fields] for row in rows])
        QApplication.clipboard().setText(stream.getvalue())

    def export(self, selected):
        if not self.valid:
            return
        rows, fields = self.export_data(selected)
        if not rows or not fields:
            self.window.statusBar().showMessage('Choose rows and at least one export column.')
            return
        suffix = self.format.currentText().lower()
        path, _ = QFileDialog.getSaveFileName(self, f'Export {len(rows):,} rows', f'extracted-{"businesses" if self.tabs.currentIndex() == 0 else "reviews"}.{suffix}', f'{suffix.upper()} (*.{suffix})')
        if not path:
            return
        destination = Path(path)
        if destination.suffix.lower() != '.' + suffix:
            destination = destination.with_suffix('.' + suffix)
            if destination.exists() and QMessageBox.question(self, 'Replace file?', f'Replace {destination.name}?') != QMessageBox.StandardButton.Yes:
                return
        # Protect both source and GUI history, even when choosing another extension via a symlink.
        protected = {self.window.db_path.resolve(), self.window.db_path.with_name(self.window.db_path.name + '.explorer.sqlite3').resolve()}
        from PySide6.QtCore import QProcess
        if self.window.process.state() != QProcess.ProcessState.NotRunning:
            protected.update((self.window.db_path.parent / name).resolve() for name in ('businesses.csv', 'reviews.csv'))
        if destination.resolve() in protected:
            QMessageBox.warning(self, 'Choose another file', 'Choose a separate export file to preserve the database and extraction outputs.')
            return
        try:
            export_rows(destination, rows, fields)
        except OSError as exc:
            QMessageBox.warning(self, 'Export failed', str(exc))
        else:
            self.window.statusBar().showMessage(f'Exported {len(rows):,} rows to {destination}')
