"""Optional, filter-aware business intelligence dashboard inside Explore."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QFrame, QGridLayout, QHBoxLayout,
                               QLabel, QScrollArea, QVBoxLayout, QWidget)

from .graph_chart import GraphChart
from .graph_data import build_graph_data


class GraphsPage(QScrollArea):
    def __init__(self):
        super().__init__()
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._records = ([], [], set(), True)
        self._dirty = True
        self._columns = None
        self.data = None
        content = QWidget()
        self.setWidget(content)
        root = QVBoxLayout(content)
        root.setContentsMargins(16, 14, 16, 16)
        root.setSpacing(12)
        title = QLabel('Business analytics')
        title.setStyleSheet('font-size: 23px; font-weight: 700;')
        root.addWidget(title)
        self.scope = self.label('Saved records · current Explore filters')
        root.addWidget(self.scope)
        self.kpis = QGridLayout()
        self.kpis.setSpacing(10)
        root.addLayout(self.kpis)
        self.metrics = []
        for name in ('Matching businesses', 'Average rating', 'Reported reviews', 'Saved review records'):
            card, layout = self.card()
            heading = self.label(name)
            layout.addWidget(heading)
            value = QLabel('—')
            value.setStyleSheet('font-size: 25px; font-weight: 700;')
            layout.addWidget(value)
            detail = self.label('')
            layout.addWidget(detail)
            self.metrics.append((card, value, detail))
        self.charts = {}
        self.chart_grid = QGridLayout()
        self.chart_grid.setSpacing(12)
        root.addLayout(self.chart_grid)
        self.add_chart('categories', 'Top business categories', 'bar', 'Top 7 · businesses may belong to multiple categories.')
        self.add_chart('statuses', 'Business status', 'donut', 'Share of matching businesses by saved status.')
        self.add_chart('ratings', 'Business rating distribution', 'column', 'Number of businesses by rating range.')
        self.add_chart('contacts', 'Contact availability', 'coverage', 'Share with each contact field populated; not verified.')
        self.add_chart('trend', 'Discovery activity', 'area', 'Saved discovery dates (UTC).', selectable=True)
        self.add_chart('districts', 'Top neighborhoods', 'bar', 'Top 7 named neighborhoods.')
        self.add_chart('volumes', 'Reported review volume', 'column', 'Businesses grouped by their reported review count.')
        self.add_chart('review_stars', 'Saved review ratings', 'column', 'Individual saved reviews, not all reported reviews.')
        root.addWidget(self.label('Observed listings only. These charts do not measure revenue, demand, market share or business performance.'))
        root.addStretch(1)
        self.reflow(2)

    @staticmethod
    def label(text):
        label = QLabel(text)
        label.setObjectName('subtitle')
        label.setWordWrap(True)
        label.setTextFormat(Qt.TextFormat.PlainText)
        return label

    @staticmethod
    def card():
        card = QFrame()
        card.setObjectName('graphCard')
        card.setStyleSheet('QFrame#graphCard { background: palette(base); border: 1px solid palette(mid); border-radius: 9px; }')
        layout = QVBoxLayout(card)
        layout.setContentsMargins(13, 10, 13, 10)
        layout.setSpacing(5)
        return card, layout

    def add_chart(self, key, title, kind, description, selectable=False):
        card, layout = self.card()
        row = QHBoxLayout()
        heading = QLabel(title)
        heading.setWordWrap(True)
        heading.setStyleSheet('font-size: 15px; font-weight: 700;')
        row.addWidget(heading, 1)
        chart = GraphChart(kind)
        chart.setAccessibleName(title)
        if selectable:
            style = QComboBox()
            for name, value in (('Area', 'area'), ('Line', 'line'), ('Columns', 'column')):
                style.addItem(name, value)
            style.setAccessibleName('Discovery chart style')
            style.currentIndexChanged.connect(lambda _: chart.set_kind(style.currentData()))
            row.addWidget(style)
            self.trend_style = style
        layout.addLayout(row)
        subtitle = self.label(description)
        layout.addWidget(subtitle)
        layout.addWidget(chart, 1)
        self.charts[key] = (card, chart, subtitle)

    def reflow(self, columns):
        if columns == self._columns:
            return
        self._columns = columns
        metric_cols = 4 if columns == 2 else 2
        for i, (card, _, _) in enumerate(self.metrics):
            self.kpis.removeWidget(card)
            self.kpis.addWidget(card, i//metric_cols, i%metric_cols)
        for i, (card, _, _) in enumerate(self.charts.values()):
            self.chart_grid.removeWidget(card)
            self.chart_grid.addWidget(card, i//columns, i%columns)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Single-column cards remain usable when Advanced filters are open.
        if hasattr(self, 'chart_grid'):
            self.reflow(2 if self.viewport().width() >= 880 else 1)

    def set_records(self, businesses, all_reviews, matching, valid=True):
        self._records = (businesses, all_reviews, matching, valid)
        self._dirty = True
        if self.isVisible():
            self.refresh_charts()

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh_charts()

    def refresh_charts(self):
        if not self._dirty:
            return
        businesses, all_reviews, matching, valid = self._records
        reviews = [row for row in all_reviews if row.get('place_cid') in matching] if valid else []
        d = self.data = build_graph_data(businesses if valid else [], reviews)
        self._dirty = False
        n = d['business_count']
        self.scope.setText('Correct the Explore filters to view graphs.' if not valid else
                           f'{n:,} matching businesses · {d["saved_reviews"]:,} saved reviews · Current Explore filters' if n else
                           'No businesses match the current Explore filters.')
        values = (
            (f'{n:,}', f'{d["category_total"]:,} distinct categories'),
            (f'{d["average_rating"]:.2f} / 5' if d['average_rating'] is not None else '—', f'{d["rated_count"]:,} rated businesses'),
            (f'{d["reported_reviews"]:,}' if d['known_review_counts'] else '—', f'{d["known_review_counts"]:,} businesses with a known count'),
            (f'{d["saved_reviews"]:,}', 'Individual review records stored locally'),
        )
        for (_, value, detail), (text, note) in zip(self.metrics, values):
            value.setText(text if valid else '—')
            detail.setText(note if valid else 'Filters invalid')
        for key, (_, chart, _) in self.charts.items():
            denominator = d['saved_reviews'] if key == 'review_stars' else n if key != 'trend' else None
            chart.set_data(d[key] if valid else [], denominator)
        self.charts['trend'][2].setText(d['trend_note'] + f' {d["missing_dates"]:,} missing/invalid dates.')
        self.charts['districts'][2].setText(f'Top 7 named neighborhoods · {d["district_missing"]:,} without a neighborhood.')
