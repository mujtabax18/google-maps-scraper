"""Area picking, source-separated observations, pins and descriptive statistics."""
from datetime import datetime, timezone

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget, QTabWidget, QHeaderView,
)

from .area_analysis import analyze, categories, summarize
from .area_geometry import AreaSelection
from . import map_providers

SAVED, OSM, GOOGLE = 'Saved scraper data', 'OpenStreetMap (free)', 'Google Places API (paid)'


def text_label(text):
    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    return label


def table(headers):
    widget = QTableWidget(0, len(headers))
    widget.setHorizontalHeaderLabels(headers)
    widget.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    widget.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    widget.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    widget.setAlternatingRowColors(True)
    widget.verticalHeader().hide()
    widget.horizontalHeader().setMinimumSectionSize(95)
    widget.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
    return widget


def fill_table(widget, rows):
    widget.blockSignals(True)
    widget.setRowCount(len(rows))
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            item = QTableWidgetItem(str(value))
            item.setToolTip(str(value))
            widget.setItem(i, j, item)
    for column in range(1, widget.columnCount()):
        widget.resizeColumnToContents(column)
    widget.blockSignals(False)


class ProviderWorker(QThread):
    result = Signal(object)
    failed = Signal(str)

    def __init__(self, source, area, key='', place_type='', usage=None):
        super().__init__()
        self.source, self.area, self.key, self.place_type = source, area, key, place_type
        self.usage = usage

    def run(self):
        try:
            if self.source == GOOGLE and self.usage is not None:
                self.usage.reserve('google_places')
            call = (lambda: map_providers.osm_businesses(self.area)) if self.source == OSM else (lambda: map_providers.google_businesses(self.area, self.key, self.place_type))
            self.result.emit(call())
        except ValueError as exc:
            self.failed.emit(str(exc))
        except Exception:
            self.failed.emit('Provider response could not be read. Try again later.')
        finally:
            self.key = ''


class AreaWorkspace(QWidget):
    """Explore statistics and separate optional provider observations."""
    open_url = Signal(str)
    refresh_all = Signal()
    refresh_selected = Signal(str)
    status_changed = Signal(str)
    busy_changed = Signal(bool)

    def __init__(self, parent=None, *, demo=False, display=None, embedded=False):
        super().__init__(parent)
        self.demo, self.worker = demo, None
        self.display, self.embedded = display, embedded
        self.explore_report = summarize([])
        self.explore_area = None
        if display:
            display.changed.connect(self.render)
        self._area = AreaSelection(0, 0, 2) if demo else None
        self.area_name = 'Example district' if demo else 'No area selected'
        self.data_source = SAVED
        self.saved_rows, self.provider_rows, self.matches = [], [], []
        self.fetched_area, self.fetched_at = None, ''
        self.request_context = None
        layout = QVBoxLayout(self)
        heading = text_label('Area research')
        heading.setObjectName('title')
        layout.addWidget(heading)
        self.area_summary = text_label('')
        layout.addWidget(self.area_summary)
        controls = QHBoxLayout()
        self.category = QComboBox()
        self.category.addItem('All categories', '')
        controls.addWidget(self.category, 1)
        self.refresh = QPushButton('Refresh all saved data')
        self.refresh.clicked.connect(lambda: self.refresh_all.emit())
        controls.addWidget(self.refresh)
        layout.addLayout(controls)
        self.coverage = text_label('')
        layout.addWidget(self.coverage)
        self.google_credit = text_label('Google Maps')
        self.google_credit.setStyleSheet('color: #1f1f1f; background: white; font-size: 13px; font-weight: 400; padding: 6px;')
        layout.addWidget(self.google_credit)
        self.stats = text_label('')
        layout.addWidget(self.stats)
        self.views = QTabWidget()
        layout.addWidget(self.views, 1)
        business_view, stats_view = QWidget(), QWidget()
        business_layout, stats_layout = QVBoxLayout(business_view), QVBoxLayout(stats_view)
        self.views.addTab(business_view, 'Businesses')
        self.views.addTab(stats_view, 'Statistics')
        self.businesses = table(['Business', 'Category', 'Distance km', 'Rating', 'Review count'])
        self.businesses.itemSelectionChanged.connect(self.row_selected)
        business_layout.addWidget(self.businesses, 1)
        self.selected_text = text_label('')
        business_layout.addWidget(self.selected_text)
        buttons = QHBoxLayout()
        open_business = QPushButton('Open selected listing ↗')
        open_business.clicked.connect(self.open_selected)
        buttons.addWidget(open_business)
        self.refresh_one = QPushButton('Refresh selected saved business')
        self.refresh_one.clicked.connect(self.refresh_one_business)
        buttons.addWidget(self.refresh_one)
        business_layout.addLayout(buttons)
        self.category_table = table(['Category', 'Businesses', 'Share'])
        stats_layout.addWidget(self.category_table, 1)
        self.message = text_label('')
        self.message.hide()
        layout.addWidget(self.message)
        self.category.currentIndexChanged.connect(self.render)
        self.update_categories()
        if embedded:
            heading.hide()
            controls.removeWidget(self.category)
            business_layout.insertWidget(0, self.category)
            for widget in (self.coverage, self.google_credit, self.message):
                layout.removeWidget(widget)
                business_layout.addWidget(widget)
            self.area_summary.hide()
            self.category.hide()
            self.refresh.hide()
            self.refresh_one.hide()
            self.views.setTabText(0, 'Optional provider listings')
            self.views.setCurrentIndex(1)

    def update_explore(self, rows, area=None, geography=None):
        """Explore supplies its final table rows; never reapply a hidden circle."""
        self.saved_rows = rows
        self.explore_area = area
        self.explore_report = summarize(
            rows, area=area,
            missing=geography.missing_coordinates if geography else 0,
            outside=geography.outside if geography else 0,
            duplicates=geography.duplicates if geography else 0,
        )
        self.render()

    @property
    def area(self):
        return self._area

    def notify(self, message):
        self.message.setText(message)
        self.message.setVisible(bool(message))
        self.status_changed.emit(message)

    def set_area(self, area, name='Selected map area'):
        if (self._area, self.area_name) == (area, name):
            return
        self._area, self.area_name = area, name
        self.render()

    def set_source(self, source):
        if source not in (SAVED, OSM, GOOGLE) or source == self.data_source:
            return
        self.data_source = source
        self.provider_rows = []
        self.fetched_area, self.fetched_at = None, ''
        self.update_categories()

    def update_saved(self, rows):
        if rows == self.saved_rows:
            return
        self.saved_rows = rows
        if self.data_source == SAVED:
            self.update_categories()

    def update_categories(self):
        current = self.category.currentData() or ''
        rows = self.saved_rows if self.data_source == SAVED else self.provider_rows
        names = {}
        for row in rows:
            names.update(categories(row))
        self.category.blockSignals(True)
        self.category.clear()
        self.category.addItem('All categories', '')
        for key in sorted(names):
            self.category.addItem(names[key], key)
        self.category.setCurrentIndex(max(0, self.category.findData(current)))
        self.category.blockSignals(False)
        self.render()

    def fetch_data(self, key='', place_type='', usage=None):
        if self.demo or self.worker is not None or self.data_source == SAVED:
            return
        if self.area is None:
            self.notify('First choose an area from Start → Choose area on map.')
            return
        source, area = self.data_source, self.area
        self.provider_rows = []
        self.fetched_area = None
        self.render()
        self.request_context = source, area
        worker = self.worker = ProviderWorker(source, area, key, place_type, usage)
        worker.result.connect(self.accept_provider)
        worker.failed.connect(self.notify)
        worker.finished.connect(self.worker_finished)
        self.busy_changed.emit(True)
        self.notify('Loading provider data…')
        worker.start()

    def accept_provider(self, rows):
        if self.request_context != (self.data_source, self.area):
            self.notify('Area or source changed. Discarded the old request; load current data from Settings.')
            return
        self.provider_rows = rows
        self.fetched_area = self.area
        self.fetched_at = datetime.now(timezone.utc).isoformat()
        self.update_categories()
        self.notify('Provider data loaded.')

    def worker_finished(self):
        self.worker.deleteLater()
        self.worker = None
        self.busy_changed.emit(False)

    def render(self):
        source = self.data_source
        area = self.area
        rows = self.saved_rows if source == SAVED else self.provider_rows if self.fetched_area == area else []
        listings = analyze(rows if area else [], area or AreaSelection(0, 0, 2), self.category.currentData() or '') if not self.embedded or source != SAVED else self.explore_report
        report = self.report = self.explore_report if self.embedded else listings
        self.matches = listings.rows
        stale = area is None or (source != SAVED and self.fetched_area != area)
        self.area_summary.setText(f'{self.area_name} · {area.radius_km:g} km radius' if area else 'Choose an area on the map to see its statistics.')
        coverage = ('Saved snapshot · Refresh reads SQLite; it does not search again.' if source == SAVED else
                    'Nearby Search sample, at most 20 results; NOT a total business count.' if source == GOOGLE else
                    'OpenStreetMap contributors / ODbL · selected named commercial features only; feature centers and coverage vary.')
        self.coverage.setText(f'{source} · {coverage}' + ('\nLoad provider data in Settings for the current area.' if stale and source != SAVED else ('\n' + (self.display.format(self.fetched_at) if self.display else self.fetched_at) if self.fetched_at else '')))
        self.google_credit.setVisible(source == GOOGLE)
        credits = '; '.join(str(a.get('provider', '')) + ' ' + str(a.get('providerUri', '')) for row in rows for a in row.get('attributions', []) if isinstance(a, dict))
        self.google_credit.setText('Google Maps' + (' · ' + credits if credits else ''))
        if self.embedded:
            self.category.setVisible(source != SAVED)
            self.views.setTabVisible(0, source != SAVED)
            self.views.tabBar().setVisible(source != SAVED)
        self.refresh.setVisible(source == SAVED and not self.embedded)
        self.refresh_one.setVisible(source == SAVED and not self.embedded)
        mean = f'{report.mean_rating:.2f} avg rating' if report.mean_rating is not None else 'No ratings'
        count = len(report.rows)
        metrics = [f'{count:,} ' + ('business' if count == 1 else 'businesses'), mean, f'{report.review_total:,} reviews']
        if report.density is not None:
            metrics.append(f'{report.density:.2f}/km²')
        self.stats.setText(' · '.join(metrics))
        details = (f'{report.rated_count:,} rated businesses; {report.missing_ratings:,} missing ratings; '
                   f'{report.missing_review_counts:,} missing review counts.\n'
                   f'Map exclusions: {report.missing_coordinates:,} missing/invalid coordinates, '
                   f'{report.outside:,} outside circle; {report.duplicates:,} duplicate IDs removed.\n'
                   'Statistics follow the filtered business table. A business can belong to several categories, '
                   'so category shares may total more than 100%. These are observed records, not a business census.')
        self.stats.setToolTip(details)
        self.stats.setAccessibleDescription(details)
        self.category_table.setToolTip('Businesses can belong to several categories; shares may total more than 100%.')
        fill_table(self.businesses, [[row.get('name', ''), row.get('categories', ''), f"{row['distance_km']:.3f}" if 'distance_km' in row else '—', row.get('rating') if row.get('rating') is not None else '—', row.get('review_count') if row.get('review_count') is not None else '—'] for row in listings.rows])
        fill_table(self.category_table, [[name, count, f'{100 * count / len(report.rows):.1f}%'] for name, count in report.category_counts])
        self.selected_text.clear()

    def map_rows(self):
        # Google records must never be displayed on the OSM map.
        return self.matches if self.data_source == OSM or self.demo else []

    def selected(self):
        index = self.businesses.currentRow()
        return self.matches[index] if 0 <= index < len(self.matches) else None

    def row_selected(self):
        row = self.selected()
        if row:
            self.selected_text.setText(f"{row.get('name', '')} · {row.get('source', self.data_source)}")

    def refresh_one_business(self):
        row = self.selected()
        if self.data_source == SAVED and row and row.get('cid'):
            self.refresh_selected.emit(str(row['cid']))

    def open_selected(self):
        row = self.selected()
        if not row:
            return
        if self.data_source == OSM:
            self.open_url.emit('https://www.openstreetmap.org/' + row['osm_id'])
        else:
            from .data import maps_url
            self.open_url.emit(maps_url(row))
