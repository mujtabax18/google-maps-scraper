"""Planning and settings pages; all extraction requires an explicit user action."""
import json
import sys
from pathlib import Path
from PySide6.QtCore import QThread, Signal, QUrl, Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QPlainTextEdit,
    QLineEdit, QPushButton, QComboBox, QApplication, QGroupBox, QScrollArea,
)
from .planning import browser_prompt, validate_plan, openai_response


class SettingsPage(QWidget):
    open_url = Signal(str)
    load_area_data = Signal()
    open_database = Signal()
    def __init__(self, preferences, display=None):
        super().__init__()
        self.preferences = preferences
        outer = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        layout = QVBoxLayout(content)
        scroll.setWidget(content)
        outer.addWidget(scroll)
        title = QLabel('Settings')
        title.setObjectName('title')
        layout.addWidget(title)
        database_box = QGroupBox('Database')
        database_form = QFormLayout(database_box)
        self.database_label = QLabel()
        self.database_label.setTextFormat(Qt.TextFormat.PlainText)
        self.database_label.setWordWrap(True)
        self.database_button = QPushButton('Open database…')
        self.database_button.clicked.connect(self.open_database.emit)
        database_form.addRow('Current database', self.database_label)
        database_form.addRow(self.database_button)
        database_hint = QLabel('Switch the saved dataset here. Browsing is read-only. Refresh selected / Refresh all in Explore reload saved records; they do not scrape.')
        database_hint.setWordWrap(True)
        database_form.addRow(database_hint)
        layout.addWidget(database_box)
        from .update_ui import UpdatesBox
        self.updates = UpdatesBox(preferences)
        layout.addWidget(self.updates)
        from .date_display import DATE_FORMATS, TIME_FORMATS
        self.date_display = display
        date_box = QGroupBox('Date and time display')
        date_form = QFormLayout(date_box)
        self.date_format, self.time_format = QComboBox(), QComboBox()
        for pattern, example in zip(DATE_FORMATS, ['2026-12-04 (year-month-day)', '04/12/2026 (day/month/year)', '12/04/2026 (month/day/year)', '04 Dec 2026 (day month year)']):
            self.date_format.addItem(example, pattern)
        for pattern, example in zip(TIME_FORMATS, ['16:30 (24 hours)', '16:30:00 (24 hours with seconds)', '4:30 PM (12 hours)', '4:30:00 PM (12 hours with seconds)']):
            self.time_format.addItem(example, pattern)
        if display:
            self.date_format.setCurrentIndex(self.date_format.findData(display.date_format))
            self.time_format.setCurrentIndex(self.time_format.findData(display.time_format))
        date_form.addRow('Date format', self.date_format)
        date_form.addRow('Time format', self.time_format)
        self.date_preview = QLabel()
        date_form.addRow('Preview (UTC)', self.date_preview)
        hint = QLabel('Applies across tables, details, history and date/time selectors. Times use UTC. Stored records and raw exports retain their original values; relative review dates remain as supplied.')
        hint.setWordWrap(True)
        date_form.addRow(hint)
        self.date_format.currentTextChanged.connect(self.save_date_format)
        self.time_format.currentTextChanged.connect(self.save_date_format)
        self.update_date_preview()
        layout.addWidget(date_box)
        map_box = QGroupBox('Maps and optional data providers')
        map_form = QFormLayout(map_box)
        map_hint = QLabel('The map picker uses OpenStreetMap with free Photon location search. No key is needed.\nStart extraction always uses the existing scraper. Optional data sources are configured here only.')
        map_hint.setWordWrap(True)
        map_form.addRow(map_hint)
        from .area_workspace import SAVED, OSM, GOOGLE
        self.provider_source = QComboBox()
        for name in (SAVED, OSM, GOOGLE):
            self.provider_source.addItem(name, name)
        saved_source = str(preferences.value('maps/data_source', SAVED))
        self.provider_source.setCurrentIndex(max(0, self.provider_source.findData(saved_source)))
        map_form.addRow('Area provider data', self.provider_source)
        self.google_box = QGroupBox('Google Places API (optional, paid)')
        google_form = QFormLayout(self.google_box)
        self.google_key = QLineEdit()
        self.google_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.google_key.setPlaceholderText('Enter a key or unlock the local vault')
        google_form.addRow('Google API key', self.google_key)
        self.google_type = QLineEdit()
        self.google_type.setPlaceholderText('Optional: restaurant, dentist, cafe')
        google_form.addRow('Place type', self.google_type)
        paid_hint = QLabel('Enable Places API (New) and billing. Loading provider data makes one paid request, at most 20 results. Responses stay in memory; keys can be saved in the encrypted vault. No automatic requests or retries.')
        paid_hint.setWordWrap(True)
        google_form.addRow(paid_hint)
        google_docs = QPushButton('Google API setup guide ↗')
        google_docs.clicked.connect(lambda: self.open_url.emit('https://developers.google.com/maps/documentation/places/web-service/get-api-key'))
        google_form.addRow(google_docs)
        clear_google = QPushButton('Clear session Google key')
        clear_google.clicked.connect(self.google_key.clear)
        google_form.addRow(clear_google)
        map_form.addRow(self.google_box)
        self.osm_hint = QLabel('OpenStreetMap observations use a free Overpass query for the chosen area. No API key is required. Coverage is incomplete and public services may be unavailable or rate limited.')
        self.osm_hint.setWordWrap(True)
        map_form.addRow(self.osm_hint)
        self.load_comparison = QPushButton('Load provider data for selected area')
        self.load_comparison.clicked.connect(lambda: self.load_area_data.emit())
        map_form.addRow(self.load_comparison)
        save_map = QPushButton('Save data-source preference')
        save_map.clicked.connect(lambda: self.preferences.setValue('maps/data_source', self.provider_source.currentData()))
        map_form.addRow(save_map)
        self.map_message = QLabel('Choose your area from Start → Choose area on map.')
        self.map_message.setWordWrap(True)
        self.map_message.setTextFormat(Qt.TextFormat.PlainText)
        map_form.addRow(self.map_message)
        layout.addWidget(map_box)
        self.provider_source.currentIndexChanged.connect(self.update_provider_controls)
        self.update_provider_controls()
        layout.addWidget(QLabel('Optional AI planning'))
        hint = QLabel('AI prepares search text only. Manual extraction and browser copy/paste work without an API key.\nOpenAI API calls may incur charges. Only your planning request and schema are sent, not your saved businesses.\nKeys can be saved in the password-protected local vault below, or supplied with OPENAI_API_KEY.')
        hint.setWordWrap(True)
        layout.addWidget(hint)
        form = QFormLayout()
        self.model = QLineEdit(str(preferences.value('ai/model', '')))
        self.model.setPlaceholderText('Your OpenAI model supporting structured outputs')
        self.key = QLineEdit()
        self.key.setEchoMode(QLineEdit.EchoMode.Password)
        self.key.setPlaceholderText('Enter a key, unlock vault, or use OPENAI_API_KEY')
        self.browser = QLineEdit(str(preferences.value('ai/browser', 'https://chatgpt.com/')))
        form.addRow('OpenAI model', self.model)
        form.addRow('API key', self.key)
        form.addRow('Browser AI website', self.browser)
        layout.addLayout(form)
        save = QPushButton('Save model and browser preference')
        save.clicked.connect(self.save)
        layout.addWidget(save)
        clear = QPushButton('Clear session API key')
        clear.clicked.connect(self.key.clear)
        layout.addWidget(clear)
        self.message = QLabel()
        layout.addWidget(self.message)
        from .api_settings import ApiSettings
        self.api_accounts = ApiSettings({'openai': self.key, 'google_places': self.google_key})
        layout.addWidget(self.api_accounts)
        layout.addWidget(QLabel('Local MCP connection · optional installation: python -m pip install -r requirements-mcp.txt'))
        self.mcp_config = QPlainTextEdit()
        self.mcp_config.setReadOnly(True)
        self.mcp_config.setPlainText(json.dumps({'mcpServers': {'maps-planner': {
            'command': sys.executable, 'args': ['-m', 'desktop_gui.mcp_server'],
            'cwd': str(Path(__file__).resolve().parents[1])}}}, indent=2))
        layout.addWidget(self.mcp_config)
        hint = QLabel('Copy this configuration into a compatible local MCP host. The server provides the plan schema, validates plans and saves them to a private inbox.\nUse Load MCP inbox on AI planner to review a saved plan. It cannot start scraping or read your business database. Hosted OpenAI remote MCP needs a reachable HTTP server; this local stdio server is for desktop MCP hosts.')
        hint.setWordWrap(True)
        layout.addWidget(hint)
        layout.addStretch()

    def save_date_format(self, *_):
        if self.date_display:
            self.date_display.set_formats(self.date_format.currentData(), self.time_format.currentData())
        self.update_date_preview()

    def update_date_preview(self):
        if self.date_display:
            self.date_preview.setText(self.date_display.format('2026-12-04T16:30:00Z'))

    def update_provider_controls(self):
        from .area_workspace import SAVED, OSM, GOOGLE
        source = self.provider_source.currentData()
        self.google_box.setVisible(source == GOOGLE)
        self.osm_hint.setVisible(source == OSM)
        self.load_comparison.setEnabled(source != SAVED)
        self.load_comparison.setText('Load provider data (paid, up to 20)' if source == GOOGLE else 'Load provider data for selected area')

    def save(self):
        url = QUrl(self.browser.text().strip())
        if url.scheme() != 'https' or not url.host() or url.userInfo():
            self.message.setText('Use an HTTPS browser URL without credentials.')
            return
        self.preferences.setValue('ai/model', self.model.text().strip())
        self.preferences.setValue('ai/browser', url.toString())
        self.message.setText('Saved model and browser preference. Use Save encrypted key below to persist the key.')


class PlannerWorker(QThread):
    result = Signal(str)
    failed = Signal(str)

    def __init__(self, text, model, key, usage=None):
        super().__init__()
        self.text, self.model, self.key = text, model, key
        self.usage = usage

    def run(self):
        try:
            self.result.emit(openai_response(self.text, self.model, self.key, usage_store=self.usage))
        except Exception as exc:
            self.failed.emit(str(exc))
        finally:
            self.key = ''


class PlannerPage(QWidget):
    run_plan = Signal(object, str)
    open_url = Signal(QUrl)

    def __init__(self, history, settings):
        super().__init__()
        self.history, self.settings = history, settings
        self.worker = None
        self.plan_id = None
        self.saved_response = None
        self.saved_request = None
        layout = QVBoxLayout(self)
        title = QLabel('Paste GPT’s reply and start')
        title.setObjectName('title')
        layout.addWidget(title)
        hint = QLabel('Already have a search plan? Paste it below and click Start searches. Your searches are checked and saved automatically.\nUses the extraction settings from Start → Advanced. You can stop the searches from the progress page.')
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.response = QPlainTextEdit()
        self.response.setPlaceholderText('Paste the complete JSON reply from GPT here…')
        layout.addWidget(self.response, 1)
        controls = QHBoxLayout()
        self.start_button = QPushButton('Start searches')
        self.start_button.setObjectName('primary')
        self.start_button.clicked.connect(self.run_reviewed)
        controls.addWidget(self.start_button, 1)
        preview_button = QPushButton('Preview searches (optional)')
        preview_button.clicked.connect(self.validate)
        controls.addWidget(preview_button)
        layout.addLayout(controls)
        self.message = QLabel()
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setMaximumHeight(170)
        self.preview.hide()
        layout.addWidget(self.preview)
        self.options_toggle = QPushButton('Prompt tools and saved plans')
        self.options_toggle.setCheckable(True)
        layout.addWidget(self.options_toggle)
        self.options = QWidget()
        options = QVBoxLayout(self.options)
        options.setContentsMargins(0, 0, 0, 0)
        options.addWidget(QLabel('Need a reply first? Describe your search, copy a prompt for your browser AI, or use the optional API.'))
        self.request = QPlainTextEdit()
        self.request.setPlaceholderText('Optional: describe the businesses and locations you want. Not needed when pasting a reply.')
        self.request.setMaximumHeight(85)
        options.addWidget(self.request)
        buttons = QHBoxLayout()
        for title, callback in [('Copy browser prompt', self.copy_prompt), ('Open AI in browser', self.open_browser), ('Generate with OpenAI API (paid)', self.generate), ('Load MCP inbox', self.load_inbox)]:
            button = QPushButton(title)
            button.clicked.connect(callback)
            buttons.addWidget(button)
            if title.startswith('Generate'):
                self.generate_button = button
        options.addLayout(buttons)
        history_row = QHBoxLayout()
        self.saved = QComboBox()
        history_row.addWidget(self.saved, 1)
        for title, callback in [('Reload plan history', self.reload), ('Load saved response', self.load_saved)]:
            button = QPushButton(title)
            button.clicked.connect(callback)
            history_row.addWidget(button)
        options.addLayout(history_row)
        review = QHBoxLayout()
        self.quality = QComboBox()
        self.quality.addItems(['Unrated', 'Good', 'Needs work'])
        self.notes = QLineEdit()
        self.notes.setPlaceholderText('Your assessment of this plan (optional)')
        save = QPushButton('Save plan assessment')
        save.clicked.connect(self.review)
        review.addWidget(self.quality)
        review.addWidget(self.notes, 1)
        review.addWidget(save)
        options.addLayout(review)
        layout.addWidget(self.options)
        self.options.hide()
        self.options_toggle.toggled.connect(self.options.setVisible)
        self.reload()

    def copy_prompt(self):
        try:
            QApplication.clipboard().setText(browser_prompt(self.request.toPlainText()))
            self.message.setText('Prompt copied. Paste it in your browser AI, then paste its JSON response below.')
        except ValueError as exc:
            self.message.setText(str(exc))

    def open_browser(self):
        url = QUrl(self.settings.browser.text().strip())
        if url.scheme() == 'https' and url.host() and not url.userInfo():
            self.open_url.emit(url)
        else:
            self.message.setText('Set a valid HTTPS AI website in Settings.')

    def validate(self, source='Browser / manual'):
        # clicked(bool) must not become the source label.
        source = source if isinstance(source, str) else 'Browser / manual'
        raw, text = self.response.toPlainText(), self.request.toPlainText()
        if not raw.strip():
            self.message.setText('Paste GPT’s JSON reply in the box above, then click Start searches.')
            self.preview.hide()
            self.plan_id = None
            return None
        try:
            plan = validate_plan(raw)
        except ValueError as exc:
            self.history.save_plan(source, text, raw, None)
            self.message.setText(str(exc) + ' Response saved locally for review.')
            self.preview.clear()
            self.preview.hide()
            self.plan_id = None
            self.reload()
            return None
        self.plan_id = self.history.save_plan(source, text, raw, plan)
        self.saved_response, self.saved_request = raw, text
        self.preview.setPlainText('\n'.join(f"{i}. {s['query'] or s['category'] + ' in ' + s['location']}" for i, s in enumerate(plan['searches'], 1)) + '\n\n' + plan['rationale'])
        self.preview.show()
        self.message.setText(f"{len(plan['searches'])} searches ready. Click Start searches when you want to begin.")
        self.reload(self.plan_id)
        return plan

    def run_reviewed(self):
        # Start is the user's execution action; validation/storage happen here.
        if self.worker:
            self.message.setText('Wait for the AI reply to finish, then click Start searches.')
            return
        if not self.plan_id or self.response.toPlainText() != self.saved_response or self.request.toPlainText() != self.saved_request:
            plan = self.validate()
            if plan is None:
                return
        else:
            plan = validate_plan(self.saved_response)
        self.run_plan.emit(plan, self.plan_id)

    def generate(self):
        if self.worker:
            return
        text = self.request.toPlainText()
        try:
            browser_prompt(text)
        except ValueError as exc:
            self.message.setText(str(exc))
            return
        self.worker = PlannerWorker(text, self.settings.model.text(), self.settings.key.text(), self.settings.api_accounts.usage)
        self.worker.result.connect(self.api_result)
        self.worker.failed.connect(self.api_failed)
        self.worker.finished.connect(self.worker_finished)
        self.generate_button.setEnabled(False)
        self.request.setReadOnly(True)
        self.message.setText('Requesting a search plan from OpenAI… No extraction has started.')
        self.worker.start()

    def api_result(self, raw):
        self.response.setPlainText(raw)
        self.validate('OpenAI API')

    def api_failed(self, message):
        self.history.save_plan('OpenAI API error', self.request.toPlainText(), message, None)
        self.message.setText(message)
        self.reload()

    def worker_finished(self):
        self.worker.deleteLater()
        self.worker = None
        self.generate_button.setEnabled(True)
        self.request.setReadOnly(False)

    def reload(self, preferred=None):
        old = self.saved.currentData()
        selected = preferred if isinstance(preferred, str) else old['id'] if old else None
        self.saved.clear()
        for row in self.history.plans():
            self.saved.addItem(f"{self.settings.date_display.format(row['created']) if self.settings.date_display else row['created']} · {row['source']} · {row['quality']} · {row['request'][:65]}", row)
        for i in range(self.saved.count()):
            if self.saved.itemData(i)['id'] == selected:
                self.saved.setCurrentIndex(i)
                break

    def load_saved(self):
        row = self.saved.currentData()
        if row:
            self.request.setPlainText(row['request'])
            self.response.setPlainText(row['response'])
            self.plan_id = None
            self.preview.clear()
            self.preview.hide()
            self.quality.setCurrentText(row['quality'])
            self.notes.setText(row['notes'])
            self.message.setText('Saved reply loaded. Click Start searches to run it, or preview it first.')

    def review(self):
        row = self.saved.currentData()
        if row:
            self.history.review('plans', row['id'], self.quality.currentText(), self.notes.text())
            self.reload()
            self.message.setText('Plan assessment saved.')

    def load_inbox(self):
        # Imported lazily so ordinary GUI/CLI users never need the MCP package.
        from .mcp_inbox import inbox_history
        incoming = inbox_history().plans()
        known = {(r['request'], r['response']) for r in self.history.plans()}
        count = 0
        for row in incoming:
            if (row['request'], row['response']) not in known:
                plan = validate_plan(row['response'])
                self.history.save_plan('MCP inbox', row['request'], row['response'], plan)
                known.add((row['request'], row['response']))
                count += 1
        self.reload()
        self.message.setText(f'Loaded {count} new MCP plans. Select one in history, load it and click Start searches.')
