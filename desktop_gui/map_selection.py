"""Simple native map-selection dialog, independent of extraction and provider keys."""
import time

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QAction, QPalette
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDoubleSpinBox, QGridLayout, QHBoxLayout, QLabel,
    QLineEdit, QMenu, QPushButton, QToolButton, QVBoxLayout, QWidget,
)

from .area_geometry import AreaSelection
from .area_search import selected_center
from .geographic_map import GeographicMap
from . import map_providers


class LocationWorker(QThread):
    result = Signal(object)
    failed = Signal(str)

    def __init__(self, query):
        super().__init__()
        self.query = query

    def run(self):
        try:
            self.result.emit(map_providers.find_locations(self.query))
        except ValueError as exc:
            self.failed.emit(str(exc))
        except Exception:
            self.failed.emit('Location search is unavailable. Try again later.')


class MapSelectionDialog(QDialog):
    open_url = Signal(str)

    def __init__(self, parent=None, *, demo=False):
        super().__init__(parent)
        self.setWindowTitle('Choose your search area')
        self.setWindowModality(Qt.WindowModality.WindowModal)
        self.resize(1100, 760)
        self.demo, self.worker, self.last_lookup = demo, None, 0
        self._active = False
        self.location_name = 'Selected map area'
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        search_row = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText('Search for a city, neighborhood or place')
        self.search.setAccessibleName('Search map locations')
        self.search.returnPressed.connect(self.lookup_location)
        search_row.addWidget(self.search, 1)
        self.find = QPushButton('Search')
        self.find.setEnabled(not demo)
        self.find.clicked.connect(self.lookup_location)
        search_row.addWidget(self.find)
        layout.addLayout(search_row)
        self.results = QComboBox()
        self.results.setAccessibleName('Location search results')
        self.results.activated.connect(self.choose_location)
        self.results.hide()
        layout.addWidget(self.results)
        map_container = QWidget()
        grid = QGridLayout(map_container)
        grid.setContentsMargins(0, 0, 0, 0)
        self.canvas = GeographicMap(demo=demo)
        self.canvas.has_selection = demo
        grid.addWidget(self.canvas, 0, 0)
        zoom_controls = QWidget()
        zoom_layout = QVBoxLayout(zoom_controls)
        for text, delta in (('+', 1), ('−', -1)):
            button = QPushButton(text)
            button.setFixedSize(38, 38)
            button.setAccessibleName('Zoom in' if delta > 0 else 'Zoom out')
            button.clicked.connect(lambda checked=False, step=delta: self.canvas.change_zoom(step))
            zoom_layout.addWidget(button)
        grid.addWidget(zoom_controls, 0, 0, Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignRight)
        layout.addWidget(map_container, 1)
        self.message = QLabel('Search, click to drop a pin, or drag the pin. Drag the map to pan; scroll to zoom.')
        self.message.setTextFormat(Qt.TextFormat.PlainText)
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        footer = QHBoxLayout()
        self.info = QToolButton()
        self.info.setText('ⓘ')
        self.info.setAccessibleName('Map attribution, privacy and policies')
        self.info.setToolTip('Map: © OpenStreetMap contributors (ODbL). Tiles: OpenStreetMap Standard.\n'
                             'Location search: Photon / komoot, using OpenStreetMap data.\n'
                             'Opening this map downloads visible tiles. Searching sends the entered text.\n'
                             'Visible tiles are cached for at least seven days; no bulk/offline download.\n'
                             'Public services have usage limits and no availability guarantee.\n'
                             'Click for attribution, provider policies and privacy links.')
        self.info.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(self.info)
        for title, url in (
            ('OpenStreetMap attribution', 'https://www.openstreetmap.org/copyright'),
            ('Map tile policy', 'https://operations.osmfoundation.org/policies/tiles/'),
            ('OpenStreetMap privacy', 'https://osmfoundation.org/wiki/Privacy_Policy'),
            ('Location search provider', 'https://github.com/komoot/photon#demo-server'),
            ('Report a map issue', 'https://www.openstreetmap.org/fixthemap'),
        ):
            action = QAction(title, menu)
            action.triggered.connect(lambda checked=False, link=url: self.open_url.emit(link))
            menu.addAction(action)
        self.info.setMenu(menu)
        footer.addWidget(self.info)
        self.credit = QLabel('<a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a>')
        self.credit.setTextFormat(Qt.TextFormat.RichText)
        self.credit.setOpenExternalLinks(False)
        self.credit.linkActivated.connect(self.open_url.emit)
        footer.addWidget(self.credit)
        footer.addStretch()
        footer.addWidget(QLabel('Radius'))
        self.radius = QDoubleSpinBox()
        self.radius.setRange(.1, 5)
        self.radius.setDecimals(2)
        self.radius.setSingleStep(.25)
        self.radius.setValue(2)
        self.radius.setSuffix(' km')
        self.radius.setAccessibleName('Search radius in kilometres')
        self.radius.valueChanged.connect(self.radius_changed)
        footer.addWidget(self.radius)
        cancel = QPushButton('Cancel')
        cancel.clicked.connect(self.reject)
        footer.addWidget(cancel)
        self.use_area = QPushButton('Use this area')
        self.use_area.setObjectName('primary')
        self.use_area.setEnabled(demo)
        self.use_area.clicked.connect(self.accept)
        footer.addWidget(self.use_area)
        layout.addLayout(footer)
        self.canvas.center_changed.connect(self.pin_changed)
        self.canvas.notice.connect(self.message.setText)

    @property
    def area(self):
        return AreaSelection(*self.canvas.center, self.radius.value())

    def set_area(self, area, name='Selected map area'):
        self.canvas.set_center(area.latitude, area.longitude)
        self.canvas.zoom = 13
        self.radius.setValue(area.radius_km)
        self.location_name = name
        self.update_validity()

    def pin_changed(self, *_):
        self.location_name = 'Selected map area'
        self.update_validity()

    def radius_changed(self):
        self.canvas.radius_km = self.radius.value()
        self.canvas.update()
        self.update_validity()

    def update_validity(self):
        try:
            if not self.canvas.has_selection:
                raise ValueError('Search for a location or click the map to drop a pin.')
            area = self.area
            selected_center(f'{area.latitude},{area.longitude}', area.radius_km)
        except ValueError:
            self.use_area.setEnabled(False)
            self.message.setText('Choose an area away from the poles and date line.' if self.canvas.has_selection else 'Search or click the map to drop a pin.')
        else:
            self.use_area.setEnabled(True)
            self.message.setText(f'{area.radius_km:g} km around your pin · Drag the map to explore, drag the pin to move it.')

    def lookup_location(self):
        if self.demo or self.worker is not None or time.monotonic() - self.last_lookup < 1:
            return
        query = self.search.text().strip()
        if not query:
            self.message.setText('Enter a city, neighborhood or place to search.')
            return
        self.last_lookup = time.monotonic()
        worker = self.worker = LocationWorker(query)
        self.find.setEnabled(False)
        self.results.clear()
        self.results.hide()
        self.message.setText('Searching for locations…')
        worker.result.connect(self.accept_locations)
        worker.failed.connect(self.message.setText)
        worker.finished.connect(self.lookup_finished)
        worker.start()

    def accept_locations(self, results):
        if not self._active or self.worker.query != self.search.text().strip():
            return
        self.results.clear()
        if not results:
            self.message.setText('No location found. Try a nearby city or choose a point on the map.')
            return
        for name, lat, lng in results:
            self.results.addItem(name, (lat, lng))
        self.results.show()
        self.results.setCurrentIndex(0)
        self.choose_location()

    def choose_location(self):
        point = self.results.currentData()
        if point:
            self.canvas.set_center(*point)
            self.canvas.zoom = 13
            self.location_name = self.results.currentText()
            self.canvas.update()

    def lookup_finished(self):
        self.worker.deleteLater()
        self.worker = None
        self.find.setEnabled(not self.demo)

    def showEvent(self, event):
        super().showEvent(event)
        self._active = True
        color = self.palette().color(QPalette.ColorRole.Link).name()
        self.credit.setText(f'<a style="color:{color}" href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a>')
        self.canvas.enable_tiles()

    def done(self, result):
        if result == QDialog.DialogCode.Accepted and not self.use_area.isEnabled():
            return
        self._active = False
        self.canvas.stop_tiles()
        super().done(result)
