"""Palette-aware native Qt charts; requires only the existing Qt Essentials."""
from math import ceil, floor, log10
from datetime import date

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPalette, QPen, QFontMetricsF, QPolygonF
from PySide6.QtWidgets import QWidget, QToolTip


class GraphChart(QWidget):
    def __init__(self, kind='column', parent=None):
        super().__init__(parent)
        self.kind, self.values, self.hits = kind, [], []
        self.denominator = None
        self.setMinimumHeight(218)
        self.setMouseTracking(True)

    def set_data(self, values, denominator=None):
        self.values, self.denominator = list(values), denominator
        self.hits = []
        self.setAccessibleDescription('; '.join(f'{label}: {value:,}' for label, value in self.values) or 'No matching data')
        self.update()

    def set_kind(self, kind):
        self.kind = kind
        self.hits = []
        self.update()

    def mouseMoveEvent(self, event):
        point = event.position()
        for rect, label in reversed(self.hits):
            if rect.contains(point):
                QToolTip.showText(event.globalPosition().toPoint(), label, self)
                return
        QToolTip.hideText()

    def leaveEvent(self, event):
        QToolTip.hideText()
        super().leaveEvent(event)

    def tooltip(self, name, value):
        suffix = f' ({value / self.denominator:.1%})' if self.denominator else ''
        return f'{name}: {value:,}{suffix}'

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        self.hits = []
        pal = self.palette()
        self.ink = pal.color(QPalette.ColorRole.Text)
        self.muted = pal.color(QPalette.ColorRole.PlaceholderText)
        self.grid = pal.color(QPalette.ColorRole.Mid)
        dark = pal.color(QPalette.ColorRole.Base).lightness() < 128
        self.colors = [QColor(c) for c in (('#6ba8fa', '#45c4b0', '#f1b65c', '#b49af5', '#f28592', '#a5b7cc') if dark else ('#2468c7', '#148b80', '#b7791f', '#8056c3', '#c44b64', '#718399'))]
        self.fm = QFontMetricsF(p.font())
        rect = QRectF(4, 5, max(1, self.width()-8), max(1, self.height()-10))
        if not self.values or (not any(v for _, v in self.values) and not self.denominator):
            self.text(p, rect, 'No matching data', self.muted, Qt.AlignmentFlag.AlignCenter)
        elif self.kind in ('bar', 'coverage'):
            self.horizontal(p, rect)
        elif self.kind == 'donut':
            self.donut(p, rect)
        else:
            self.cartesian(p, rect)
        p.end()

    def text(self, p, rect, value, color=None, alignment=None):
        p.setPen(color or self.ink)
        p.drawText(rect, int(alignment if alignment is not None else Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), str(value))

    def elide(self, text, width):
        return self.fm.elidedText(text, Qt.TextElideMode.ElideRight, max(1, int(width)))

    def fill(self, p, rect, color, radius=4):
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color)
        p.drawRoundedRect(rect, radius, radius)

    def horizontal(self, p, r):
        n = len(self.values)
        peak = max(1, self.denominator or max(v for _, v in self.values))
        label_w = min(r.width()*.38, max(self.fm.horizontalAdvance(k) for k, _ in self.values)+8)
        labels = [f'{v:,} · {v/peak:.0%}' if self.kind == 'coverage' else f'{v:,}' for _, v in self.values]
        number_w = max(self.fm.horizontalAdvance(t) for t in labels)+10
        bar_w = max(1, r.width()-label_w-number_w)
        height = min(46, r.height()/n)
        start = r.top() + (r.height()-n*height)/2
        for i, ((name, value), label) in enumerate(zip(self.values, labels)):
            row = QRectF(r.left(), start+i*height, r.width(), height)
            self.text(p, QRectF(row.left(), row.top(), label_w-5, height), self.elide(name, label_w-5))
            track = QRectF(row.left()+label_w, row.center().y()-7, bar_w, 14)
            tint = QColor(self.colors[i % len(self.colors)])
            base = QColor(self.grid); base.setAlpha(65)
            self.fill(p, track, base)
            if value:
                self.fill(p, QRectF(track.x(), track.y(), max(1, bar_w*value/peak), track.height()), tint)
            self.text(p, QRectF(track.right()+5, row.top(), number_w-5, height), label, self.ink, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.hits.append((row, self.tooltip(name, value)))

    def donut(self, p, r):
        total = sum(v for _, v in self.values)
        d = min(r.height()-6, r.width()*.42)
        circle = QRectF(r.left()+3, r.center().y()-d/2, d, d)
        start = 90*16
        remaining = 360*16
        for i, (name, value) in enumerate(self.values):
            sweep = remaining if i == len(self.values)-1 else round(360*16*value/total)
            remaining -= sweep
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(self.colors[i % len(self.colors)])
            p.drawPie(circle, start, -sweep)
            start -= sweep
        inner = circle.adjusted(d*.21, d*.21, -d*.21, -d*.21)
        p.setBrush(self.palette().color(QPalette.ColorRole.Base))
        p.drawEllipse(inner)
        self.text(p, inner.adjusted(0, 0, 0, -14), f'{total:,}', self.ink, Qt.AlignmentFlag.AlignCenter)
        self.text(p, inner.adjusted(0, 21, 0, 0), 'businesses', self.muted, Qt.AlignmentFlag.AlignCenter)
        x = circle.right()+12
        w = max(1, r.right()-x)
        h = min(40, r.height()/len(self.values))
        y = r.center().y()-h*len(self.values)/2
        for i, (name, value) in enumerate(self.values):
            row = QRectF(x, y+i*h, w, h)
            self.fill(p, QRectF(x, row.top()+5, 10, 10), self.colors[i % len(self.colors)], 2)
            self.text(p, QRectF(x+16, row.top(), w-16, 19), self.elide(name, w-16))
            self.text(p, QRectF(x+16, row.top()+18, w-16, 18), f'{value:,} · {value/total:.1%}', self.muted)
            self.hits.append((row, self.tooltip(name, value)))

    def cartesian(self, p, r):
        values = self.values
        maximum = max(1, max(v for _, v in values))
        # Round the scale to readable integer grid steps.
        unit = 10 ** max(0, floor(log10(maximum/4)))
        step = next((n*unit for n in (1, 2, 5, 10) if n*unit >= maximum/4), 10*unit)
        peak = ceil(maximum/step)*step
        left = self.fm.horizontalAdvance(f'{peak:,}')+11
        plot = r.adjusted(left, 15, -8, -32)
        for v in range(0, peak+1, step):
            y = plot.bottom()-plot.height()*v/peak
            p.setPen(QPen(self.grid, 1, Qt.PenStyle.DotLine))
            p.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
            self.text(p, QRectF(r.left(), y-10, left-5, 20), f'{v:,}', self.muted, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        slot = plot.width()/len(values)
        points = []
        for i, (label, value) in enumerate(values):
            x = plot.left()+slot*(i+.5)
            y = plot.bottom()-plot.height()*value/peak
            points.append(QPointF(x, y))
            if self.kind == 'column':
                w = min(40, slot*.60)
                color = self.colors[5] if label == 'Unknown' else self.colors[0]
                if value:
                    self.fill(p, QRectF(x-w/2, y, w, plot.bottom()-y), color, 3)
                if len(values) <= 7 and self.fm.horizontalAdvance(f'{value:,}') <= slot:
                    self.text(p, QRectF(x-slot/2, y-18, slot, 17), f'{value:,}', self.ink, Qt.AlignmentFlag.AlignCenter)
            # Skip alternating crowded time labels, retaining exact values on hover.
            short = label
            if len(label) == 10 and label[4] == '-' and label[7] == '-':
                short = date.fromisoformat(label).strftime('%b %d')
            elif len(label) == 7 and label[4] == '-':
                short = date.fromisoformat(label + '-01').strftime('%b %y')
            stride = max(1, ceil((self.fm.horizontalAdvance(short)+6)/max(1, slot)))
            if i % stride == 0:
                width = min(slot*stride, 2*min(x-r.left(), r.right()-x))
                label_rect = QRectF(x-width/2, plot.bottom()+6, width, 24)
                self.text(p, label_rect, self.elide(short, width-2), self.muted, Qt.AlignmentFlag.AlignCenter)
            self.hits.append((QRectF(x-slot/2, plot.top()-12, slot, plot.height()+44), self.tooltip(label, value)))
        if self.kind in ('line', 'area'):
            if self.kind == 'area' and len(points) > 1:
                path = QPainterPath(points[0]); path.lineTo(points[0])
                for point in points[1:]:
                    path.lineTo(point)
                path.lineTo(points[-1].x(), plot.bottom()); path.lineTo(points[0].x(), plot.bottom()); path.closeSubpath()
                fill = QColor(self.colors[0]); fill.setAlpha(55)
                p.fillPath(path, fill)
            p.setPen(QPen(self.colors[0], 2.5))
            if len(points) > 1:
                p.drawPolyline(QPolygonF(points))
            p.setBrush(self.colors[0])
            for point in points:
                p.drawEllipse(point, 3.5, 3.5)
