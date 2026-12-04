"""Complete Qt palettes and shared styling for the optional desktop frontend."""
from pathlib import Path

from PySide6.QtGui import QColor, QPalette

THEMES = {
    'Light': {
        'window': '#f3f6fb', 'surface': '#ffffff', 'alternate': '#f0f5fb',
        'text': '#1b2b42', 'muted': '#52647d', 'border': '#c5d1e0',
        'hover': '#e7effb', 'header': '#e8eff8', 'accent': '#1762c4',
        'accent_hover': '#104eaa', 'selection': '#d7e7ff', 'selected_text': '#102e57',
        'disabled_bg': '#e9eef5', 'disabled_text': '#63738a',
        'scroll': '#a9b8cc', 'link': '#145cc0',
    },
    'Dark': {
        'window': '#111827', 'surface': '#1c2738', 'alternate': '#223047',
        'text': '#e6edf7', 'muted': '#acbdd3', 'border': '#41536c',
        'hover': '#2a3c56', 'header': '#25344b', 'accent': '#2568cf',
        'accent_hover': '#3279e5', 'selection': '#244e80', 'selected_text': '#ffffff',
        'disabled_bg': '#202c3e', 'disabled_text': '#91a2ba',
        'scroll': '#576c89', 'link': '#8dbbff',
    },
}


def palette_for(name):
    c = THEMES[name]
    palette = QPalette()
    colors = {
        'Window': 'window', 'WindowText': 'text', 'Base': 'surface',
        'AlternateBase': 'alternate', 'ToolTipBase': 'surface', 'ToolTipText': 'text',
        'Text': 'text', 'Button': 'surface', 'ButtonText': 'text',
        'BrightText': 'selected_text', 'Highlight': 'selection',
        'HighlightedText': 'selected_text', 'Link': 'link', 'LinkVisited': 'link',
        'PlaceholderText': 'muted', 'Light': 'border', 'Midlight': 'header',
        'Mid': 'border', 'Dark': 'border', 'Shadow': 'window', 'Accent': 'accent',
    }
    for role, token in colors.items():
        palette.setColor(getattr(QPalette.ColorRole, role), QColor(c[token]))
    for role in ('WindowText', 'Text', 'ButtonText', 'PlaceholderText'):
        palette.setColor(QPalette.ColorGroup.Disabled, getattr(QPalette.ColorRole, role), QColor(c['disabled_text']))
    for role in ('Base', 'Button'):
        palette.setColor(QPalette.ColorGroup.Disabled, getattr(QPalette.ColorRole, role), QColor(c['disabled_bg']))
    return palette


def stylesheet_for(name):
    c = dict(THEMES[name])
    icons = Path(__file__).resolve().parent / 'icons'
    c['check_icon'] = (icons / 'check.svg').as_posix()
    c['down_icon'] = (icons / f'down-{name.lower()}.svg').as_posix()
    c['up_icon'] = (icons / f'up-{name.lower()}.svg').as_posix()
    return '''
        QWidget { color: %(text)s; font-size: 13px; }
        QMainWindow, QDialog, QMessageBox { background: %(window)s; }
        QWidget#sidebar, QScrollArea#sidebarScroll { background: %(surface)s; }
        QLabel, QCheckBox, QGroupBox { background: transparent; }
        QLabel#title { font-size: 28px; font-weight: 700; }
        QLabel#subtitle, QLabel#summary { color: %(muted)s; }
        QScrollArea#sidebarScroll { border: 1px solid %(border)s; border-radius: 8px; }
        QGroupBox { font-weight: 600; border: 1px solid %(border)s; border-radius: 8px; margin-top: 14px; padding: 16px 8px 8px; }
        QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 5px; color: %(muted)s; }
        QPushButton, QToolButton { background: %(surface)s; color: %(text)s; border: 1px solid %(border)s; border-radius: 6px; padding: 8px 12px; }
        QPushButton:hover, QToolButton:hover { background: %(hover)s; border-color: %(accent)s; }
        QPushButton:pressed, QToolButton:pressed { background: %(selection)s; }
        QPushButton:focus, QToolButton:focus { border: 2px solid %(accent)s; padding: 7px 11px; }
        QToolButton { padding: 5px; }
        QToolButton:focus { padding: 4px; }
        QPushButton#primary { background: %(accent)s; color: #ffffff; border-color: %(accent)s; font-weight: 600; }
        QPushButton#primary:hover { background: %(accent_hover)s; }
        QPushButton:disabled, QPushButton#primary:disabled, QToolButton:disabled { background: %(disabled_bg)s; color: %(disabled_text)s; border-color: %(border)s; }
        QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateTimeEdit { background: %(surface)s; color: %(text)s; border: 1px solid %(border)s; border-radius: 5px; padding: 6px; selection-background-color: %(selection)s; selection-color: %(selected_text)s; }
        QLineEdit { placeholder-text-color: %(muted)s; }
        QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus { border-color: %(accent)s; }
        QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled { background: %(disabled_bg)s; color: %(disabled_text)s; }
        QComboBox QAbstractItemView { background: %(surface)s; color: %(text)s; border: 1px solid %(border)s; selection-background-color: %(selection)s; selection-color: %(selected_text)s; }
        QComboBox { padding-right: 26px; }
        QComboBox::drop-down { subcontrol-origin: padding; subcontrol-position: top right; width: 24px; border: none; }
        QComboBox::down-arrow { image: url("%(down_icon)s"); width: 12px; height: 12px; }
        QSpinBox, QDoubleSpinBox { padding-right: 24px; }
        QSpinBox::up-button, QDoubleSpinBox::up-button { subcontrol-origin: border; subcontrol-position: top right; width: 22px; border: none; background: transparent; }
        QSpinBox::down-button, QDoubleSpinBox::down-button { subcontrol-origin: border; subcontrol-position: bottom right; width: 22px; border: none; background: transparent; }
        QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover, QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover { background: %(hover)s; }
        QSpinBox::up-arrow, QDoubleSpinBox::up-arrow { image: url("%(up_icon)s"); width: 10px; height: 10px; }
        QSpinBox::down-arrow, QDoubleSpinBox::down-arrow { image: url("%(down_icon)s"); width: 10px; height: 10px; }
        QSlider::groove:horizontal { height: 6px; background: %(border)s; border-radius: 3px; }
        QSlider::sub-page:horizontal { background: %(accent)s; border-radius: 3px; }
        QSlider::handle:horizontal { background: %(accent)s; border: 2px solid %(surface)s; width: 16px; margin: -6px 0; border-radius: 9px; }
        QSlider::handle:horizontal:focus { border-color: %(link)s; }
        QCheckBox::indicator, QListWidget::indicator { width: 15px; height: 15px; border: 1px solid %(border)s; border-radius: 3px; background: %(surface)s; }
        QCheckBox::indicator:hover, QListWidget::indicator:hover { border-color: %(accent)s; }
        QCheckBox::indicator:checked, QListWidget::indicator:checked { background: %(accent)s; border-color: %(accent)s; image: url("%(check_icon)s"); }
        QCheckBox::indicator:disabled, QListWidget::indicator:disabled { background: %(disabled_bg)s; border-color: %(border)s; }
        QCheckBox::indicator:checked:disabled, QListWidget::indicator:checked:disabled { background: %(disabled_text)s; }
        QCheckBox { spacing: 7px; padding: 3px 0; }
        QCheckBox:disabled, QLabel:disabled, QGroupBox:disabled { color: %(disabled_text)s; }
        QTableView, QTextBrowser, QPlainTextEdit, QListWidget { background: %(surface)s; color: %(text)s; alternate-background-color: %(alternate)s; border: 1px solid %(border)s; gridline-color: %(border)s; selection-background-color: %(selection)s; selection-color: %(selected_text)s; }
        QTableView::item { padding: 4px; }
        QTableView::item:selected { background: %(selection)s; color: %(selected_text)s; }
        QHeaderView, QHeaderView::section, QTableCornerButton::section { background: %(header)s; color: %(text)s; }
        QHeaderView::section { padding: 9px 8px; border: none; border-right: 1px solid %(border)s; border-bottom: 1px solid %(border)s; font-weight: 600; }
        QTabWidget::pane { border: 1px solid %(border)s; background: %(surface)s; }
        QTabBar::tab { background: %(header)s; color: %(muted)s; padding: 9px 18px; border: 1px solid %(border)s; border-bottom: none; border-top-left-radius: 5px; border-top-right-radius: 5px; margin-right: 3px; }
        QTabBar::tab:selected { background: %(surface)s; color: %(text)s; border-top: 3px solid %(accent)s; padding-top: 7px; }
        QTabBar::tab:hover:!selected { background: %(hover)s; color: %(text)s; }
        QScrollBar:vertical { background: %(window)s; width: 12px; margin: 0; }
        QScrollBar:horizontal { background: %(window)s; height: 12px; margin: 0; }
        QScrollBar::handle:vertical { background: %(scroll)s; border-radius: 5px; min-height: 24px; margin: 2px; }
        QScrollBar::handle:horizontal { background: %(scroll)s; border-radius: 5px; min-width: 24px; margin: 2px; }
        QScrollBar::handle:hover { background: %(muted)s; }
        QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
        QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
        QSplitter::handle { background: %(window)s; }
        QSplitter::handle:hover { background: %(border)s; }
        QStatusBar { background: %(window)s; color: %(muted)s; }
        QStatusBar::item { border: none; }
        QToolTip { background: %(surface)s; color: %(text)s; border: 1px solid %(border)s; padding: 5px; }
        QMenu { background: %(surface)s; color: %(text)s; border: 1px solid %(border)s; }
        QMenu::item:selected { background: %(selection)s; color: %(selected_text)s; }
    ''' % c
