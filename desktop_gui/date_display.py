"""App-wide UTC presentation; storage and comparisons retain ISO instants."""
from datetime import datetime, timezone
from PySide6.QtCore import QObject, Signal, QDateTime, QTimeZone, Qt
from PySide6.QtWidgets import QWidget, QHBoxLayout, QCheckBox, QDateTimeEdit
from .timefilter import parse_time

DATE_FORMATS = ['yyyy-MM-dd', 'dd/MM/yyyy', 'MM/dd/yyyy', 'dd MMM yyyy']
TIME_FORMATS = ['HH:mm', 'HH:mm:ss', 'h:mm AP', 'h:mm:ss AP']
DATE_FIELDS = {'added', 'date', 'started', 'ended', 'created'}

def utc_datetime(instant):
    # Avoid PySide's Python-datetime conversion, which can discard tzinfo.
    return QDateTime.fromMSecsSinceEpoch(round(instant.timestamp() * 1000), QTimeZone(b'UTC'))


class DateDisplay(QObject):
    changed = Signal()

    def __init__(self, preferences):
        super().__init__()
        self.preferences = preferences
        self.date_format = preferences.value('display/date', DATE_FORMATS[0])
        self.time_format = preferences.value('display/time', TIME_FORMATS[0])
        if self.date_format not in DATE_FORMATS:
            self.date_format = DATE_FORMATS[0]
        if self.time_format not in TIME_FORMATS:
            self.time_format = TIME_FORMATS[0]

    @property
    def pattern(self):
        return self.date_format + ' ' + self.time_format

    def set_formats(self, date, time):
        if date not in DATE_FORMATS or time not in TIME_FORMATS:
            return
        self.date_format, self.time_format = date, time
        self.preferences.setValue('display/date', date)
        self.preferences.setValue('display/time', time)
        self.changed.emit()

    def format(self, value):
        try:
            instant = parse_time(value)
        except (ValueError, AttributeError):
            return str(value) if value is not None else ''
        if instant is None:
            return ''
        return utc_datetime(instant).toString(self.pattern) + ' UTC'

    def field(self, name, value):
        return self.format(value) if name in DATE_FIELDS else value


class DateTimeFilter(QWidget):
    textChanged = Signal(str)

    def __init__(self, display, name):
        super().__init__()
        self.display, self.invalid = display, None
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.enabled = QCheckBox(name)
        self.editor = QDateTimeEdit()
        self.editor.setTimeZone(QTimeZone(b'UTC'))
        self.editor.setCalendarPopup(True)
        self.editor.setDateTime(utc_datetime(datetime.now(timezone.utc)))
        self.editor.setAccessibleName(name + ' date and time UTC')
        self.editor.setEnabled(False)
        layout.addWidget(self.enabled)
        layout.addWidget(self.editor, 1)
        self.enabled.toggled.connect(self.toggle)
        self.editor.dateTimeChanged.connect(self.edited)
        display.changed.connect(self.update_format)
        self.update_format()

    def update_format(self):
        self.editor.setDisplayFormat(self.display.pattern + " 'UTC'")

    def toggle(self, enabled):
        self.editor.setEnabled(enabled)
        self.invalid = None
        self.textChanged.emit(self.text())

    def edited(self, *_):
        self.invalid = None
        if self.enabled.isChecked():
            self.textChanged.emit(self.text())

    def text(self):
        if self.invalid is not None:
            return self.invalid
        return self.editor.dateTime().toUTC().toString(Qt.DateFormat.ISODateWithMs) if self.enabled.isChecked() else ''

    def setText(self, value):
        # ISO setter for imports/tests; users interact with the localized selector.
        self.enabled.blockSignals(True)
        self.editor.blockSignals(True)
        try:
            instant = parse_time(value)
            self.invalid = None
            self.enabled.setChecked(instant is not None)
            if instant:
                self.editor.setDateTime(utc_datetime(instant))
        except ValueError:
            self.invalid = value
            self.enabled.setChecked(True)
        self.editor.setEnabled(self.enabled.isChecked())
        self.enabled.blockSignals(False)
        self.editor.blockSignals(False)
        self.textChanged.emit(self.text())

    def clear(self):
        self.setText('')
