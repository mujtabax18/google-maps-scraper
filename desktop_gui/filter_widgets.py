"""Searchable facet pickers and precise, keyboard-accessible rating sliders."""
from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QDialog, QLineEdit,
    QListWidget, QListWidgetItem, QScrollArea, QSlider, QDoubleSpinBox, QLabel,
)


class FacetPicker(QWidget):
    changed = Signal()

    def __init__(self, name, all_text):
        super().__init__()
        self.name, self.all_text = name, all_text
        self.restricted = False
        self.entries = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        self.button = QPushButton(all_text + ' ▾')
        self.button.setAccessibleName(name)
        self.button.clicked.connect(self.open_picker)
        layout.addWidget(self.button)
        self.tags = QScrollArea()
        self.tags.setWidgetResizable(True)
        self.tags.setFixedHeight(46)
        self.tags.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tag_content = QWidget()
        self.tag_layout = QHBoxLayout(self.tag_content)
        self.tag_layout.setContentsMargins(2, 0, 2, 0)
        self.tags.setWidget(self.tag_content)
        layout.addWidget(self.tags)
        self.tags.hide()
        self.popup = QDialog(self, Qt.WindowType.Popup)
        self.popup.setWindowTitle(name)
        self.popup.resize(470, 440)
        popup_layout = QVBoxLayout(self.popup)
        self.search = QLineEdit()
        self.search.setPlaceholderText('Search ' + name.lower() + '…')
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.search_items)
        popup_layout.addWidget(self.search)
        actions = QHBoxLayout()
        for text, mode in [('Select all', 'all'), ('Select none', 'none'), ('Invert', 'inverse')]:
            button = QPushButton(text)
            button.clicked.connect(lambda _, mode=mode: self.select(mode))
            actions.addWidget(button)
        popup_layout.addLayout(actions)
        self.list = QListWidget()
        self.list.setAccessibleName(name + ' choices')
        self.list.setSpacing(3)
        self.list.itemChanged.connect(self.item_changed)
        popup_layout.addWidget(self.list, 1)
        hint = QLabel('Selection actions apply to the entire list, including hidden matches.')
        hint.setWordWrap(True)
        popup_layout.addWidget(hint)
        footer = QHBoxLayout()
        clear = QPushButton(all_text)
        clear.clicked.connect(self.clear_filter)
        footer.addWidget(clear)
        done = QPushButton('Done')
        done.clicked.connect(self.popup.hide)
        footer.addWidget(done)
        popup_layout.addLayout(footer)

    def count(self):
        return self.list.count()

    def item(self, index):
        return self.list.item(index)

    def checked(self):
        return {self.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.count())
                if self.item(i).checkState() == Qt.CheckState.Checked}

    def populate(self, entries):
        if self.entries == entries:
            return
        selected = self.checked()
        self.list.blockSignals(True)
        self.list.clear()
        for key, text in entries:
            item = QListWidgetItem(text, self.list)
            item.setData(Qt.ItemDataRole.UserRole, key)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if key in selected else Qt.CheckState.Unchecked)
        self.entries = entries
        self.list.blockSignals(False)
        self.search_items(self.search.text())
        self.render_tags()

    def item_changed(self, *_):
        self.restricted = True
        self.render_tags()
        self.changed.emit()

    def select(self, mode):
        self.list.blockSignals(True)
        for i in range(self.count()):
            item = self.item(i)
            checked = mode == 'all' or (mode == 'inverse' and item.checkState() != Qt.CheckState.Checked)
            item.setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
        self.list.blockSignals(False)
        self.restricted = True
        self.render_tags()
        self.changed.emit()

    def clear_filter(self):
        self.list.blockSignals(True)
        for i in range(self.count()):
            self.item(i).setCheckState(Qt.CheckState.Unchecked)
        self.list.blockSignals(False)
        self.restricted = False
        self.render_tags()
        self.changed.emit()

    def remove(self, key):
        for i in range(self.count()):
            if self.item(i).data(Qt.ItemDataRole.UserRole) == key:
                self.item(i).setCheckState(Qt.CheckState.Unchecked)
                break
        if not self.checked():
            self.clear_filter()

    def render_tags(self):
        while self.tag_layout.count():
            child = self.tag_layout.takeAt(0).widget()
            if child:
                child.deleteLater()
        selected = self.checked()
        for key, text in self.entries or []:
            if key in selected:
                tag = QPushButton(text + ' ×')
                tag.setAccessibleName('Remove ' + text)
                tag.clicked.connect(lambda _, key=key: self.remove(key))
                self.tag_layout.addWidget(tag)
        self.tag_layout.addStretch()
        self.tags.setVisible(bool(selected))
        self.button.setText((f'{self.name}: {len(selected)} selected' if selected else
                             'None selected' if self.restricted else self.all_text) + ' ▾')

    def search_items(self, text):
        for i in range(self.count()):
            self.item(i).setHidden(text.casefold() not in self.item(i).text().casefold())

    def open_picker(self):
        screen = self.screen().availableGeometry()
        self.popup.resize(min(470, screen.width()), min(440, screen.height()))
        point = self.mapToGlobal(QPoint(0, self.button.height()))
        point.setX(max(screen.left(), min(point.x(), screen.right() - self.popup.width())))
        point.setY(max(screen.top(), min(point.y(), screen.bottom() - self.popup.height())))
        self.popup.move(point)
        self.popup.show()
        self.search.setFocus()


class RatingSlider(QWidget):
    valueChanged = Signal(float)

    def __init__(self, name, value=0):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self._value = 0
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 50)
        self.slider.setAccessibleName(name)
        self.spin = QDoubleSpinBox()
        self.spin.setRange(0, 5)
        self.spin.setDecimals(1)
        self.spin.setMaximumWidth(90)
        self.spin.setSingleStep(.1)
        self.spin.setAccessibleName(name + ' exact value')
        layout.addWidget(self.slider, 1)
        layout.addWidget(self.spin)
        self.slider.valueChanged.connect(lambda value: self.spin.setValue(value / 10))
        self.spin.valueChanged.connect(self.setValue)
        self.setValue(value)

    def value(self):
        return self.spin.value()

    def setValue(self, value):
        previous = self._value
        self.spin.blockSignals(True)
        self.slider.blockSignals(True)
        self.spin.setValue(value)
        self.slider.setValue(round(self.spin.value() * 10))
        self.spin.blockSignals(False)
        self.slider.blockSignals(False)
        self._value = self.spin.value()
        if previous != self._value:
            self.valueChanged.emit(self._value)
