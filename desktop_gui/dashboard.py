"""Extraction activity and explicit batch-history controls."""
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar, QPlainTextEdit,
    QPushButton, QTableWidget, QTableWidgetItem, QAbstractItemView, QComboBox, QLineEdit,
)
from .history import History
from .timefilter import parse_time
from .date_display import DateTimeFilter


class Dashboard(QWidget):
    batch_selected = Signal(object)

    def __init__(self, database, display):
        super().__init__()
        self.display = display
        self.history = History(database)
        self.active = None
        self.total = None
        self.done = set()
        self.failed_jobs = set()
        layout = QVBoxLayout(self)
        title = QLabel('Extraction overview')
        title.setObjectName('title')
        layout.addWidget(title)
        self.summary = QLabel('Ready · start a search from Explore. Saved results remain available there.')
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        self.progress = QProgressBar()
        self.progress.setRange(0, 1)
        self.progress.setValue(0)
        layout.addWidget(self.progress)
        self.found = QPlainTextEdit()
        self.found.setReadOnly(True)
        self.found.setMaximumBlockCount(1000)
        self.found.setPlaceholderText('Listings appear as pages are saved. Full details are available through manual Refresh all in Explore.')
        layout.addWidget(self.found, 1)
        layout.addWidget(QLabel('Batch history · UTC date/time · select a row to review or filter Explore'))
        filters = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText('Filter batch searches or status')
        self.since = DateTimeFilter(display, 'From')
        self.until = DateTimeFilter(display, 'Until')
        for field in (self.search, self.since, self.until):
            filters.addWidget(field)
            field.textChanged.connect(self.reload)
        layout.addLayout(filters)
        self.error = QLabel()
        layout.addWidget(self.error)
        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(['Search', 'Started UTC', 'Ended UTC', 'Status', 'Found', 'New', 'Existing', 'Quality'])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.itemSelectionChanged.connect(self.select_row)
        layout.addWidget(self.table, 1)
        actions = QHBoxLayout()
        for title, callback in [('Reload history', self.reload), ('Show selected batch in Explore', self.show_batch), ('Show all batches in Explore', lambda: self.batch_selected.emit(None))]:
            button = QPushButton(title)
            button.clicked.connect(callback)
            actions.addWidget(button)
        layout.addLayout(actions)
        self.quality = QComboBox()
        self.quality.addItems(['Unrated', 'Good', 'Needs work'])
        self.notes = QLineEdit()
        self.notes.setPlaceholderText('Your assessment of the results')
        save = QPushButton('Save batch assessment')
        save.clicked.connect(self.save_review)
        review = QHBoxLayout()
        review.addWidget(self.quality)
        review.addWidget(self.notes, 1)
        review.addWidget(save)
        layout.addLayout(review)
        self.reload()

    def selected(self):
        index = self.table.currentRow()
        return self.rows[index] if 0 <= index < len(self.rows) else None

    def select_row(self):
        row = self.selected()
        if row:
            self.quality.setCurrentText(row['quality'])
            self.notes.setText(row['notes'])
            if not self.active:
                self.found.setPlainText('\n'.join(
                    f"{'NEW' if r['is_new'] else 'EXISTING'} · {r['name']} · {r['query']}" for r in self.history.discoveries(row['id'])))

    def save_review(self):
        row = self.selected()
        if row:
            self.history.review('batches', row['id'], self.quality.currentText(), self.notes.text())
            self.reload()

    def show_batch(self):
        row = self.selected()
        if row:
            self.batch_selected.emit(row['id'])

    def reload(self):
        selected = self.selected()['id'] if hasattr(self, 'rows') and self.selected() else None
        try:
            since, until = parse_time(self.since.text()), parse_time(self.until.text())
            if since and until and since > until:
                raise ValueError('From must be before Until.')
        except ValueError as exc:
            self.error.setText(str(exc))
            return
        self.error.clear()
        text = self.search.text().casefold()
        self.rows = [r for r in self.history.rows()
                     if text in (r['search'] + ' ' + r['status']).casefold()
                     and (not since or parse_time(r['started']) >= since)
                     and (not until or parse_time(r['started']) <= until)]
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.rows))
        for i, row in enumerate(self.rows):
            for j, key in enumerate(('search', 'started', 'ended', 'status', 'found', 'new', 'existing', 'quality')):
                self.table.setItem(i, j, QTableWidgetItem(str(self.display.field(key, row[key])) if row[key] is not None else ''))
        self.table.resizeColumnsToContents()
        self.table.blockSignals(False)
        if selected:
            for i, row in enumerate(self.rows):
                if row['id'] == selected:
                    self.table.selectRow(i)
                    break

    def begin(self, search, plan_id=None):
        self.active = self.history.start(search, plan_id)
        self.current_search = search
        self.total = None
        self.done = set()
        self.failed_jobs = set()
        self.found.clear()
        self.progress.setRange(0, 0)
        self.summary.setText(search + ' · Starting · waiting for the search plan. You can keep browsing Explore.')
        self.reload()

    def accept_event(self, event):
        if not self.active:
            return
        kind = event.get('type')
        if kind == 'jobs':
            self.total = event['total']
            self.progress.setRange(0, max(1, self.total))
        elif kind == 'checkpoint':
            if event['status'] == 'done':
                self.done.add(event['query'])
                self.failed_jobs.discard(event['query'])
            else:
                self.failed_jobs.add(event['query'])
        elif kind == 'found':
            self.history.found(self.active, event['records'], event['query'])
            for row in event['records']:
                self.found.appendPlainText(f"{'NEW' if row['is_new'] else 'EXISTING'} · {row['name']} · {event['query']}")
        self.progress.setValue(len(self.done))
        rows = self.history.discoveries(self.active)
        new = sum(r['is_new'] for r in rows)
        self.summary.setText(f"{self.current_search} · {len(self.done)} / {self.total if self.total is not None else '?'} jobs completed · {len(rows)} unique listings encountered · {new} new · {len(rows)-new} already saved · {len(self.failed_jobs)} unfinished/retrying jobs. Enrichment may still be running.")
        self.reload()

    def finish(self, status):
        self.history.finish(self.active, status)
        self.active = None
        self.progress.setRange(0, max(1, self.total or 1))
        self.summary.setText(status + ' · ' + self.summary.text().replace(' Enrichment may still be running.', '') + ' · Refresh all in Explore to load saved details.')
        self.reload()
