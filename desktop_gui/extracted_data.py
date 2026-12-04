"""Independent extracted-data workspace over the explicitly loaded GUI snapshot."""
from __future__ import annotations

import html
from collections import Counter
from pathlib import Path

from PySide6.QtCore import QSortFilterProxyModel, Qt, QUrl
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDoubleSpinBox,
    QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QMessageBox, QPushButton, QScrollArea,
    QSpinBox, QSplitter, QTabWidget, QTableView, QTextBrowser, QVBoxLayout, QWidget,
)

from .data import BUSINESS_FIELDS, REVIEW_FIELDS, export_rows, maps_url
from .timefilter import parse_time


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


class ExtractedDataPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.valid = True
        self.current = None
        self.details_html = None
        layout = QVBoxLayout(self)
        heading = QLabel('Extracted data')
        heading.setObjectName('title')
        layout.addWidget(heading)
        self.source = QLabel('Saved snapshot · use Refresh all to load newly extracted records')
        self.source.setWordWrap(True)
        layout.addWidget(self.source)
        toolbar = QHBoxLayout()
        for text, callback in [('Open database…', window.choose_database), ('Refresh selected', self.refresh_selected), ('Refresh all', window.refresh), ('Reset filters', self.reset)]:
            button = QPushButton(text)
            button.clicked.connect(callback)
            toolbar.addWidget(button)
        toolbar.addStretch()
        layout.addLayout(toolbar)
        split = QSplitter()
        layout.addWidget(split, 1)
        sidebar = QWidget()
        sidebar.setObjectName('sidebar')
        form = QFormLayout(sidebar)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
        self.search = QLineEdit()
        self.search.setPlaceholderText('Search any business field')
        form.addRow('Search', self.search)
        self.category_choices = Choices('Multiple business categories')
        form.addRow('Categories', self.category_choices)
        self.category_mode = QComboBox()
        self.category_mode.addItems(['Match any selected category', 'Match all selected categories'])
        form.addRow(self.category_mode)
        self.all_categories = QPushButton('All categories')
        self.all_categories.clicked.connect(self.clear_categories)
        form.addRow(self.all_categories)
        self.locations = QLineEdit()
        self.locations.setPlaceholderText('Example City; Another City')
        self.locations.setToolTip('Separate locations with semicolons. Matches any term within address or neighborhood, case-insensitively.')
        form.addRow('Locations (any)', self.locations)
        self.neighborhoods = Choices('Multiple neighborhoods')
        form.addRow('Neighborhoods', self.neighborhoods)
        self.minimum = QDoubleSpinBox()
        self.maximum = QDoubleSpinBox()
        for widget in (self.minimum, self.maximum):
            widget.setRange(0, 5)
            widget.setSingleStep(.5)
        self.maximum.setValue(5)
        form.addRow('Minimum rating', self.minimum)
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
        hint = QLabel('Groups combine with AND. Locations and neighborhoods match any chosen value. Reviews belong to matching businesses. Dates use business discovery time.')
        hint.setWordWrap(True)
        form.addRow(hint)
        for combo in (self.category_mode, self.status, self.batch):
            combo.setMinimumContentsLength(12)
            combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        scroll = QScrollArea()
        scroll.setObjectName('sidebarScroll')
        scroll.setWidgetResizable(True)
        scroll.setWidget(sidebar)
        scroll.setMinimumWidth(330)
        split.addWidget(scroll)
        content = QWidget()
        body = QVBoxLayout(content)
        self.summary = QLabel()
        self.summary.setObjectName('summary')
        self.summary.setWordWrap(True)
        body.addWidget(self.summary)
        self.error = QLabel()
        self.error.setWordWrap(True)
        body.addWidget(self.error)
        self.tabs = QTabWidget()
        self.proxies, self.tables = [], []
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
            table.horizontalHeader().setDefaultSectionSize(150)
            table.setColumnWidth(0, 230)
            self.tabs.addTab(table, title)
            self.proxies.append(proxy)
            self.tables.append(table)
        body.addWidget(self.tabs, 3)
        actions = QHBoxLayout()
        self.format = QComboBox()
        self.format.addItems(['CSV', 'TSV', 'JSON', 'HTML'])
        actions.addWidget(QLabel('Export format'))
        actions.addWidget(self.format)
        self.export_buttons = []
        for text, callback in [('Export filtered…', lambda: self.export(False)), ('Export selected…', lambda: self.export(True)), ('Copy selected', self.copy), ('Open Maps', self.open_maps)]:
            button = QPushButton(text)
            button.clicked.connect(callback)
            actions.addWidget(button)
            if text.startswith('Export'):
                self.export_buttons.append(button)
        body.addLayout(actions)
        self.columns_toggle = QCheckBox('Choose visible / exported columns')
        body.addWidget(self.columns_toggle)
        self.columns = Choices('Visible and exported columns')
        self.columns.setVisible(False)
        body.addWidget(self.columns)
        self.column_sets = [set(BUSINESS_FIELDS), set(REVIEW_FIELDS)]
        self.columns_toggle.toggled.connect(self.columns.setVisible)
        self.columns.itemChanged.connect(self.change_columns)
        self.tabs.currentChanged.connect(self.populate_columns)
        self.populate_columns()
        self.info = QTextBrowser()
        self.info.setOpenLinks(False)
        self.info.anchorClicked.connect(window.open_url)
        self.info.setPlaceholderText('Select a business to view its saved details.')
        body.addWidget(self.info, 2)
        split.addWidget(content)
        split.setSizes([340, 1100])
        self.tables[0].selectionModel().selectionChanged.connect(self.show_details)
        self.tables[0].doubleClicked.connect(self.open_maps)
        for widget in (self.search, self.locations, self.since, self.until):
            widget.textChanged.connect(self.apply_filters)
        for widget in (self.minimum, self.maximum, self.review_min):
            widget.valueChanged.connect(self.apply_filters)
        for widget in (self.category_mode, self.status, self.batch):
            widget.currentIndexChanged.connect(self.apply_filters)
        for widget in self.contacts.values():
            widget.toggled.connect(self.apply_filters)
        self.category_choices.itemChanged.connect(self.apply_filters)
        self.neighborhoods.itemChanged.connect(self.apply_filters)

    def populate_columns(self, *_):
        index = self.tabs.currentIndex()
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
        self.column_sets[index] = self.columns.checked()
        for i, field in enumerate(self.window.models[index].fields):
            self.tables[index].setColumnHidden(i, field not in self.column_sets[index])

    def clear_categories(self):
        self.category_choices.blockSignals(True)
        for i in range(self.category_choices.count()):
            self.category_choices.item(i).setCheckState(Qt.CheckState.Unchecked)
        self.category_choices.blockSignals(False)
        self.apply_filters()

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
        self.apply_filters()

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
        self.apply_filters()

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
            self.error.setText(str(exc) + ' Correct the filters to view or export results.')
        else:
            self.valid = True
            self.error.clear()
        selected = self.category_choices.checked()
        neighborhoods = self.neighborhoods.checked()
        terms = [s.strip().casefold() for s in self.locations.text().split(';') if s.strip()]
        text = self.search.text().strip().casefold()
        batch = self.batch.currentData()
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
        for button in self.export_buttons:
            button.setEnabled(self.valid)
        self.summary.setText(f'{self.proxies[0].rowCount():,} / {len(self.window.models[0].rows):,} businesses · {self.proxies[1].rowCount():,} associated reviews · Sort by clicking a column; Ctrl/Shift selects multiple rows')

    def show_details(self, *_):
        rows = self.tables[0].selectionModel().selectedRows()
        if rows:
            self.set_details(self.window.models[0].rows[self.proxies[0].mapToSource(rows[0]).row()])

    def set_details(self, row):
        previous = self.current
        self.current = row
        if row is None:
            self.info.clear()
            self.details_html = None
            return
        content = '<h3>' + html.escape(str(row.get('name') or 'Business')) + '</h3>'
        content += ''.join(f'<p><b>{key.replace("_", " ").title()}</b><br>{html.escape(str(row[key])).replace(chr(10), "<br>")}</p>' for key in BUSINESS_FIELDS if row.get(key) is not None and row.get(key) != '')
        same = previous and previous.get('cid') == row.get('cid')
        if same and (content == self.details_html or self.info.textCursor().hasSelection()):
            return
        position = self.info.verticalScrollBar().value()
        self.info.setHtml(content)
        self.details_html = content
        self.info.verticalScrollBar().setValue(position if same else 0)

    def refresh_selected(self):
        if self.current:
            self.window.load_data(self.current['cid'])
        else:
            self.window.statusBar().showMessage('Select a business on Extracted data first.')

    def open_maps(self, *_):
        if self.current:
            self.window.open_url(QUrl(maps_url(self.current)))

    def export_data(self, selected=False):
        index = self.tabs.currentIndex()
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
