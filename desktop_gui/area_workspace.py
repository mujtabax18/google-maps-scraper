"""Area picking, source-separated observations, pins and descriptive statistics."""
from datetime import datetime, timezone

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget, QTabWidget, QHeaderView,
)

from .area_analysis import analyze, categories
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
    """Results only. Selection lives on Start; provider controls live in Settings."""
    open_url = Signal(str)
    refresh_all = Signal()
    refresh_selected = Signal(str)
    status_changed = Signal(str)
    busy_changed = Signal(bool)

    def __init__(self, parent=None, *, demo=False, display=None, embedded=False):
        super().__init__(parent)
        self.demo, self.worker = demo, None
        self.display, self.embedded = display, embedded
        self.filter_description = ''
        if display:
            display.changed.connect(self.reformat_times)
        self._area = AreaSelection(0, 0, 2) if demo else None
        self.area_name = 'Example district' if demo else 'No area selected'
        self.data_source = SAVED
        self.saved_rows, self.provider_rows, self.matches = [], [], []
        self.fetched_area, self.fetched_at = None, ''
        self.comparisons = []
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
        self.views.addTab(stats_view, 'Statistics / compare areas')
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
        self.category_table = table(['Category', 'Businesses', 'Share of matches'])
        stats_layout.addWidget(text_label('Businesses by category · each business can belong to several categories'))
        stats_layout.addWidget(self.category_table, 1)
        compare_controls = QHBoxLayout()
        self.compare_name = QLineEdit()
        self.compare_name.setPlaceholderText('Name this area for comparison')
        compare_controls.addWidget(self.compare_name, 1)
        self.compare_button = QPushButton('Keep comparison')
        self.compare_button.clicked.connect(self.keep_comparison)
        compare_controls.addWidget(self.compare_button)
        clear = QPushButton('Clear comparisons')
        clear.clicked.connect(self.clear_comparisons)
        compare_controls.addWidget(clear)
        stats_layout.addLayout(compare_controls)
        self.comparison_table = table(['Area / source / category / time', 'Radius', 'Matches', 'Per km²', 'Mean rating'])
        stats_layout.addWidget(self.comparison_table, 1)
        self.message = text_label('Choose your area using Start → Choose area on map.')
        layout.addWidget(self.message)
        layout.addWidget(text_label('Counts describe available records, not all businesses. Missing coordinates are excluded. These figures do not measure demand, profitability or market saturation.'))
        self.category.currentIndexChanged.connect(self.render)
        self.update_categories()
        if embedded:
            heading.hide()
            self.category.hide()
            self.refresh.hide()
            self.refresh_one.hide()
            self.views.setTabText(0, 'Optional provider listings')
            self.views.setCurrentIndex(1)

    def reformat_times(self):
        self.render()
        # Comparisons keep raw instants, reformatted whenever preferences change.
        fill_table(self.comparison_table, self.formatted_comparisons())

    def formatted_comparisons(self):
        return [[description + ' / ' + (self.display.format(instant) if self.display and instant else instant or 'saved snapshot'), *values]
                for description, instant, values in self.comparisons] if self.embedded else self.comparisons

    @property
    def area(self):
        return self._area

    def notify(self, message):
        self.message.setText(message)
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
        self.notify('Loading comparison data… No automatic retry; timeout is 35 seconds.')
        worker.start()

    def accept_provider(self, rows):
        if self.request_context != (self.data_source, self.area):
            self.notify('Area or source changed. Discarded the old request; load current data from Settings.')
            return
        self.provider_rows = rows
        self.fetched_area = self.area
        self.fetched_at = datetime.now(timezone.utc).isoformat()
        self.update_categories()
        self.notify('Comparison data loaded. View Explore → Area statistics / comparisons for results; data stays in memory.')

    def worker_finished(self):
        self.worker.deleteLater()
        self.worker = None
        self.busy_changed.emit(False)

    def render(self):
        source = self.data_source
        area = self.area
        rows = self.saved_rows if source == SAVED else self.provider_rows if self.fetched_area == area else []
        report = self.report = analyze(rows if area else [], area or AreaSelection(0, 0, 2), self.category.currentData() or '')
        self.matches = report.rows
        stale = area is None or (source != SAVED and self.fetched_area != area)
        self.area_summary.setText((f'{self.area_name} · {area.radius_km:g} km radius' + (' · Statistics describe this circle; use the checkbox above to restrict table results.' if self.embedded else '')) if area else 'Choose an area on the map to see its statistics.')
        coverage = ('Saved snapshot · Refresh reads SQLite; it does not search again.' if source == SAVED else
                    'Nearby Search sample, at most 20 results; NOT a total business count.' if source == GOOGLE else
                    'OpenStreetMap contributors / ODbL · selected named commercial features only; feature centers and coverage vary.')
        self.coverage.setText(f'{source} · {coverage}' + ('\nLoad comparison data in Settings for the current area.' if stale and source != SAVED else ('\n' + (self.display.format(self.fetched_at) if self.display else self.fetched_at) if self.fetched_at else '')))
        self.google_credit.setVisible(source == GOOGLE)
        credits = '; '.join(str(a.get('provider', '')) + ' ' + str(a.get('providerUri', '')) for row in rows for a in row.get('attributions', []) if isinstance(a, dict))
        self.google_credit.setText('Google Maps' + (' · ' + credits if credits else ''))
        if self.embedded:
            self.category.setVisible(source != SAVED)
            self.views.setTabVisible(0, source != SAVED)
            self.views.tabBar().setVisible(source != SAVED)
        self.refresh.setVisible(source == SAVED and not self.embedded)
        self.refresh_one.setVisible(source == SAVED and not self.embedded)
        mean = f'{report.mean_rating:.2f} ({report.rated_count} rated)' if report.mean_rating is not None else 'Unavailable'
        self.stats.setText(f'{len(report.rows)} matching records · {report.density:.2f} records/km² · Mean rating: {mean}\n'
                           f'Review total: {report.review_total} · Missing ratings: {report.missing_ratings} · Missing review counts: {report.missing_review_counts}\n'
                           f'Excluded: {report.missing_coordinates} missing/invalid coordinates, {report.outside} outside circle · {report.duplicates} duplicate IDs removed')
        fill_table(self.businesses, [[row.get('name', ''), row.get('categories', ''), f"{row['distance_km']:.3f}", row.get('rating') if row.get('rating') is not None else '—', row.get('review_count') if row.get('review_count') is not None else '—'] for row in report.rows])
        fill_table(self.category_table, [[name, count, f'{100 * count / len(report.rows):.1f}%'] for name, count in report.category_counts])
        self.selected_text.clear()
        self.compare_button.setEnabled(not stale)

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

    def keep_comparison(self):
        if not self.compare_button.isEnabled():
            return
        report, area = self.report, self.area
        mean = '—' if report.mean_rating is None else f'{report.mean_rating:.2f}'
        name = self.compare_name.text().strip() or self.area_name
        description = f'{name} / {self.data_source} / {self.category.currentText()} / {self.fetched_at or "saved snapshot"}'
        values = [f'{area.radius_km:g} km', len(report.rows), f'{report.density:.2f}', mean]
        if self.embedded:
            description = f'{name} / {self.data_source} / {self.filter_description if self.data_source == SAVED else self.category.currentText()}'
            self.comparisons.append((description, self.fetched_at, values))
        else:
            self.comparisons.append([description, *values])
        self.comparisons = self.comparisons[-10:]
        self.views.setCurrentIndex(1)
        fill_table(self.comparison_table, self.formatted_comparisons())
        self.notify('Comparison kept in memory (latest 10). Compare equivalent sources, categories and collection times.')

    def clear_comparisons(self):
        self.comparisons.clear()
        fill_table(self.comparison_table, [])
