"""On-demand record details with stable scrolling and copy selections."""
import html

from PySide6.QtCore import QUrl
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QHBoxLayout, QPushButton, QTextBrowser, QVBoxLayout


class RecordDetailsDialog(QDialog):
    def __init__(self, parent, open_url, *, refresh=None, open_maps=None):
        super().__init__(parent)
        self.resize(780, 680)
        self.record = None
        self._key = self._html = None
        layout = QVBoxLayout(self)
        self.browser = QTextBrowser()
        self.browser.setOpenExternalLinks(False)
        self.browser.setOpenLinks(False)
        self.browser.anchorClicked.connect(open_url)
        layout.addWidget(self.browser, 1)
        actions = QHBoxLayout()
        if refresh:
            button = QPushButton('Refresh saved details')
            button.clicked.connect(refresh)
            actions.addWidget(button)
        if open_maps:
            button = QPushButton('Open Google Maps ↗')
            button.clicked.connect(open_maps)
            actions.addWidget(button)
        actions.addStretch()
        close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close.rejected.connect(self.reject)
        actions.addWidget(close)
        layout.addLayout(actions)

    def set_record(self, row, fields):
        self.record = row
        if row is None:
            self._key = self._html = None
            self.browser.clear()
            self.reject()
            return
        review = 'review_id' in fields
        key = ('review', row.get('place_cid'), row.get('review_id')) if review else (
            'business', row.get('cid') or row.get('place_id') or (row.get('name'), row.get('address')))
        heading = 'Review details' if review else str(row.get('name') or 'Business details')
        self.setWindowTitle(heading)
        parts = ['<h2>' + html.escape(heading) + '</h2>']
        for field in fields:
            value = row.get(field)
            if value is None or value == '':
                continue
            display = getattr(self.parent(), 'date_display', None)
            value = display.field(field, value) if display else value
            text = html.escape(str(value)).replace('|', '<br>').replace('\n', '<br>')
            if field in ('website', 'google_maps_url', 'reviews_url') and QUrl(str(value)).scheme() in ('http', 'https'):
                color = self.browser.palette().color(QPalette.ColorRole.Link).name()
                text = f'<a style="color:{color}" href="{html.escape(str(value), quote=True)}">{text}</a>'
            parts.append(f'<p><b>{field.replace("_", " ").title()}</b><br>{text}</p>')
        content = ''.join(parts)
        same = key == self._key
        if same and (content == self._html or self.browser.textCursor().hasSelection()):
            return
        vertical, horizontal = self.browser.verticalScrollBar().value(), self.browser.horizontalScrollBar().value()
        position = self.browser.textCursor().position()
        self.browser.setHtml(content)
        self._key, self._html = key, content
        if same:
            cursor = self.browser.textCursor()
            cursor.setPosition(min(position, self.browser.document().characterCount() - 1))
            self.browser.setTextCursor(cursor)
            self.browser.verticalScrollBar().setValue(vertical)
            self.browser.horizontalScrollBar().setValue(horizontal)

    def open_record(self, row, fields):
        self.set_record(row, fields)
        if row is not None:
            self.show()
            self.raise_()
