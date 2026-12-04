"""Offline interaction and instant-preservation checks for Explore controls."""
from pathlib import Path
import tempfile
import unittest
from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import QApplication
from desktop_gui.filter_widgets import FacetPicker, RatingSlider
from desktop_gui.date_display import DateDisplay, DateTimeFilter
from desktop_gui.timefilter import parse_time


class FilterWidgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_long_facets_search_bulk_actions_tags_and_selection_retention(self):
        picker = FacetPicker('Categories', 'All categories')
        try:
            entries = [(str(i), f'Example category {i}') for i in range(350)]
            picker.populate(entries)
            picker.open_picker()
            self.app.processEvents()
            self.assertGreaterEqual(picker.popup.height(), 400)
            picker.search.setText('category 349')
            self.assertEqual(sum(not picker.item(i).isHidden() for i in range(picker.count())), 1)
            picker.select('all')
            self.assertEqual(len(picker.checked()), 350)  # Includes hidden choices.
            picker.select('inverse')
            self.assertEqual(picker.checked(), set())
            self.assertTrue(picker.restricted)
            picker.item(349).setCheckState(Qt.CheckState.Checked)
            tag = picker.tag_layout.itemAt(0).widget()
            self.assertIn('349', tag.text())
            picker.populate(entries + [('350', 'Another example')])
            self.assertEqual(picker.checked(), {'349'})
            picker.tag_layout.itemAt(0).widget().click()
            self.assertFalse(picker.restricted)
            picker.select('none')
            self.assertTrue(picker.restricted)
            picker.clear_filter()
            self.assertFalse(picker.restricted)
        finally:
            picker.popup.close()
            picker.close()

    def test_rating_slider_and_exact_value_stay_synchronized(self):
        slider = RatingSlider('Minimum rating')
        changes = []
        slider.valueChanged.connect(changes.append)
        slider.slider.setValue(43)
        self.assertEqual(slider.value(), 4.3)
        slider.spin.setValue(4.7)
        self.assertEqual(slider.slider.value(), 47)
        slider.setValue(0)
        self.assertEqual(slider.value(), 0)
        self.assertEqual(changes, [4.3, 4.7, 0])
        slider.close()

    def test_datetime_format_persists_and_preserves_utc_instants(self):
        with tempfile.TemporaryDirectory() as temporary:
            preferences = QSettings(str(Path(temporary) / 'display.ini'), QSettings.Format.IniFormat)
            display = DateDisplay(preferences)
            field = DateTimeFilter(display, 'From')
            try:
                self.assertEqual(field.text(), '')
                field.setText('2026-12-04T13:30:25+01:00')
                instant = parse_time(field.text())
                self.assertEqual(instant, parse_time('2026-12-04T12:30:25Z'))
                for date in ('dd/MM/yyyy', 'MM/dd/yyyy', 'dd MMM yyyy', 'yyyy-MM-dd'):
                    for time in ('h:mm AP', 'HH:mm:ss'):
                        display.set_formats(date, time)
                        self.assertEqual(parse_time(field.text()), instant)
                        self.assertIn(date, field.editor.displayFormat())
                display.set_formats('dd/MM/yyyy', 'h:mm:ss AP')
                self.assertEqual(display.format('2026-12-04T13:30:25+01:00'), '04/12/2026 12:30:25 PM UTC')
                self.assertEqual(DateDisplay(preferences).pattern, 'dd/MM/yyyy h:mm:ss AP')
                self.assertEqual(display.field('date', '3 weeks ago'), '3 weeks ago')
                field.enabled.setChecked(False)
                self.assertEqual(field.text(), '')
                field.enabled.setChecked(True)
                self.assertEqual(parse_time(field.text()), instant)
                field.clear()
                self.assertFalse(field.editor.isEnabled())
            finally:
                field.close()
