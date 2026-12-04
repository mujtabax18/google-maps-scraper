"""Native Qt slippy map: visible tiles only, explicit opt-in, seven-day disk cache."""
from collections import OrderedDict
import math
from pathlib import Path
import time

from PySide6.QtCore import QPointF, QRectF, QStandardPaths, Qt, QUrl, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPalette, QPen, QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import QWidget

from .area_geometry import circle_coordinates
from .map_providers import USER_AGENT


def world_point(lat, lng, zoom):
    lat = max(-85.0511, min(85.0511, lat))
    size = 256 * 2 ** zoom
    return QPointF((lng + 180) / 360 * size,
                   (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * size)


def geographic_point(point, zoom):
    size = 256 * 2 ** zoom
    return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * point.y() / size)))), (point.x() / size * 360) % 360 - 180


class GeographicMap(QWidget):
    center_changed = Signal(float, float)
    pin_selected = Signal(int)
    notice = Signal(str)

    def __init__(self, parent=None, *, demo=False):
        super().__init__(parent)
        self.demo = demo
        self.center = (0., 0.)
        self.view_center = self.center
        self.has_selection = True
        self._press = self._last_mouse = None
        self._dragged = False
        self._drag_pin = False
        self.zoom = 13 if demo else 2
        self.radius_km = 2.
        self.rows, self.selected = [], -1
        self.online = False
        self.tiles = OrderedDict()
        self.inflight, self.failed = {}, set()
        self.manager = QNetworkAccessManager(self)
        self.cache = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.CacheLocation)) / 'maps-explorer-tiles'
        self.setMinimumSize(300, 240)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName('Map: search or click to drop a pin; drag to pan, drag pin to move, wheel to zoom')
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def enable_tiles(self):
        if self.demo:
            return
        self.online = True
        self.failed.clear()
        self.update()

    def stop_tiles(self):
        self.online = False
        for reply in list(self.inflight.values()):
            reply.abort()
        self.update()

    def set_center(self, lat, lng, *, recenter=True):
        self.center = max(-85.0, min(85.0, lat)), (lng + 180) % 360 - 180
        self.has_selection = True
        if recenter:
            self.view_center = self.center
        self.center_changed.emit(*self.center)
        self.update()

    def point_at(self, position):
        return geographic_point(world_point(*self.view_center, self.zoom) + position - QPointF(self.width() / 2, self.height() / 2), self.zoom)

    def change_zoom(self, delta, anchor=None):
        if anchor is None:
            anchor = QPointF(self.width() / 2, self.height() / 2)
        before = self.point_at(anchor)
        self.zoom = max(2, min(18, self.zoom + delta))
        point = world_point(*before, self.zoom) - anchor + QPointF(self.width() / 2, self.height() / 2)
        self.view_center = geographic_point(point, self.zoom)
        self.update()

    def to_pixel(self, lat, lng):
        point, center = world_point(lat, lng, self.zoom), world_point(*self.view_center, self.zoom)
        size = 256 * 2 ** self.zoom
        dx = (point.x() - center.x() + size / 2) % size - size / 2
        return QPointF(self.width() / 2 + dx, self.height() / 2 + point.y() - center.y())

    def pan(self, dx, dy):
        point = world_point(*self.view_center, self.zoom) + QPointF(dx, dy)
        lat, lng = geographic_point(point, self.zoom)
        self.view_center = max(-85., min(85., lat)), lng
        self.update()

    def keyPressEvent(self, event):
        moves = {Qt.Key.Key_Left: (-128, 0), Qt.Key.Key_Right: (128, 0),
                 Qt.Key.Key_Up: (0, -128), Qt.Key.Key_Down: (0, 128)}
        if event.key() in moves:
            self.pan(*moves[event.key()])
        elif event.key() in (Qt.Key.Key_Plus, Qt.Key.Key_Equal):
            self.change_zoom(1)
        elif event.key() == Qt.Key.Key_Minus:
            self.change_zoom(-1)
        elif event.key() == Qt.Key.Key_Home:
            self.view_center = self.center
            self.update()
        elif event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Space):
            self.set_center(*self.view_center, recenter=False)
        else:
            return super().keyPressEvent(event)
        event.accept()

    def wheelEvent(self, event):
        if event.angleDelta().y():
            self.change_zoom(1 if event.angleDelta().y() > 0 else -1, event.position())
        event.accept()

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return super().mousePressEvent(event)
        self.setFocus()
        self._press = self._last_mouse = event.position()
        self._dragged = False
        self._drag_pin = self.has_selection and (self.to_pixel(*self.center) - event.position()).manhattanLength() <= 14
        self.setCursor(Qt.CursorShape.ClosedHandCursor)
        event.accept()

    def mouseMoveEvent(self, event):
        if self._press is None:
            return super().mouseMoveEvent(event)
        if (event.position() - self._press).manhattanLength() > 5:
            self._dragged = True
        if self._dragged:
            if self._drag_pin:
                self.set_center(*self.point_at(event.position()), recenter=False)
            else:
                delta = self._last_mouse - event.position()
                self.pan(delta.x(), delta.y())
            self._last_mouse = event.position()
        event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton or self._press is None:
            return super().mouseReleaseEvent(event)
        dragged = self._dragged
        self._press = self._last_mouse = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        if not dragged:
            for index in reversed(range(len(self.rows))):
                row = self.rows[index]
                if (self.to_pixel(float(row['lat']), float(row['lng'])) - event.position()).manhattanLength() <= 12:
                    self.pin_selected.emit(index)
                    return
            self.set_center(*self.point_at(event.position()), recenter=False)
        event.accept()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.change_zoom(1, event.position())
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)

    def load_tile(self, key):
        if key in self.tiles:
            self.tiles.move_to_end(key)
            return self.tiles[key]
        if key in self.failed or key in self.inflight:
            return None
        path = self.cache / ('-'.join(map(str, key)) + '.png')
        try:
            if time.time() - path.stat().st_mtime < 7 * 86400:
                pixmap = QPixmap(str(path))
                if not pixmap.isNull():
                    self.remember(key, pixmap)
                    return pixmap
        except OSError:
            pass
        if len(self.inflight) >= 4:
            return None
        z, x, y = key
        request = QNetworkRequest(QUrl(f'https://tile.openstreetmap.org/{z}/{x}/{y}.png'))
        request.setRawHeader(b'User-Agent', USER_AGENT.encode())
        request.setTransferTimeout(15000)
        reply = self.manager.get(request)
        self.inflight[key] = reply
        reply.finished.connect(lambda: self.tile_finished(key, path, reply))
        return None

    def remember(self, key, pixmap):
        self.tiles[key] = pixmap
        while len(self.tiles) > 256:
            self.tiles.popitem(last=False)

    def tile_finished(self, key, path, reply):
        self.inflight.pop(key, None)
        data = bytes(reply.readAll()) if reply.error() == QNetworkReply.NetworkError.NoError else b''
        pixmap = QPixmap()
        if data and len(data) < 1024 * 1024 and pixmap.loadFromData(data):
            self.remember(key, pixmap)
            try:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            except OSError:
                self.notice.emit('Tile cache unavailable. Enable map again after fixing cache access.')
                self.stop_tiles()
        else:
            self.failed.add(key)
            if self.online:
                self.notice.emit('Some map tiles unavailable. Check your connection or reopen the map to retry.')
        reply.deleteLater()
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        palette = self.palette()
        painter.fillRect(self.rect(), palette.brush(QPalette.ColorRole.AlternateBase))
        center = world_point(*self.view_center, self.zoom)
        left, top = center.x() - self.width() / 2, center.y() - self.height() / 2
        count = 2 ** self.zoom
        if self.online:
            for x in range(math.floor(left / 256), math.floor((left + self.width()) / 256) + 1):
                for y in range(max(0, math.floor(top / 256)), min(count - 1, math.floor((top + self.height()) / 256)) + 1):
                    tile = self.load_tile((self.zoom, x % count, y))
                    if tile:
                        painter.drawPixmap(round(x * 256 - left), round(y * 256 - top), tile)
        else:
            painter.setPen(QPen(palette.color(QPalette.ColorRole.Mid), 1, Qt.PenStyle.DotLine))
            for x in range(0, self.width(), 80):
                painter.drawLine(x, 0, x, self.height())
            for y in range(0, self.height(), 80):
                painter.drawLine(0, y, self.width(), y)
        accent = QColor('#1262c4') if self.online else palette.color(QPalette.ColorRole.Link)
        if self.radius_km is not None and self.has_selection:
            points = circle_coordinates(*self.center, self.radius_km)
            path = QPainterPath(self.to_pixel(*points[0]))
            for point in points[1:]:
                path.lineTo(self.to_pixel(*point))
            fill = QColor(accent)
            fill.setAlpha(30)
            painter.setBrush(fill)
            painter.setPen(QPen(accent, 2))
            painter.drawPath(path)
        painter.setPen(QPen(palette.color(QPalette.ColorRole.Base), 2))
        for index, row in enumerate(self.rows):
            point = self.to_pixel(float(row['lat']), float(row['lng']))
            painter.setBrush(QColor('#d65b11') if index == self.selected else accent)
            painter.drawEllipse(point, 8 if index == self.selected else 5, 8 if index == self.selected else 5)
        middle = self.to_pixel(*self.center)
        if self.has_selection:
            # A visible draggable location pin, anchored at the selected location.
            painter.setPen(QPen(QColor('white'), 2))
            painter.setBrush(QColor('#d44b35'))
            painter.drawEllipse(middle + QPointF(0, -10), 8, 8)
            painter.drawLine(middle + QPointF(0, -3), middle + QPointF(0, 5))
        if self.demo:
            painter.fillRect(QRectF(5, 5, 205, 25), palette.brush(QPalette.ColorRole.Base))
            painter.setPen(palette.color(QPalette.ColorRole.Text))
            painter.drawText(12, 23, 'FICTIONAL DEMO · Offline preview')
