"""Credential vault and explicit per-provider usage controls."""
from pathlib import Path
from PySide6.QtCore import QStandardPaths, Qt
from PySide6.QtWidgets import QGroupBox, QFormLayout, QLineEdit, QPushButton, QComboBox, QSpinBox, QLabel
from .api_accounts import KeyVault, UsageStore


class ApiSettings(QGroupBox):
    def __init__(self, key_fields, directory=None):
        super().__init__('Local API vault, usage and limits')
        directory = Path(directory or QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation))
        self.vault = KeyVault(directory / 'api-keys.vault')
        self.usage = UsageStore(directory / 'api-usage.sqlite3')
        self.key_fields = key_fields
        form = QFormLayout(self)
        hint = QLabel('Create/unlock with a password (12+ characters). The password is never saved.\nLimits apply to this app, per UTC calendar month; 0 blocks requests.\nOther providers can store keys here; usage tracking requires an app integration.')
        hint.setWordWrap(True)
        form.addRow(hint)
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow('Vault password', self.password)
        unlock = QPushButton('Create / unlock vault')
        unlock.clicked.connect(self.unlock)
        form.addRow(unlock)
        lock = QPushButton('Lock vault and clear key fields')
        lock.clicked.connect(self.lock)
        form.addRow(lock)
        self.provider = QComboBox()
        self.provider.setEditable(True)
        self.provider.addItems(['openai', 'google_places'])
        form.addRow('Provider (or enter another)', self.provider)
        self.key = QLineEdit()
        self.key.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow('Key to save / replace', self.key)
        save = QPushButton('Save encrypted key')
        save.clicked.connect(self.save_key)
        form.addRow(save)
        delete = QPushButton('Delete saved key for provider')
        delete.clicked.connect(lambda: self.save_key(delete=True))
        form.addRow(delete)
        self.requests, self.tokens, self.output = QSpinBox(), QSpinBox(), QSpinBox()
        for spin, value in ((self.requests, 100), (self.tokens, 100000), (self.output, 4000)):
            spin.setRange(0, 1000000000)
            spin.setValue(value)
        self.output.setRange(1, 32000)
        form.addRow('Monthly request attempts', self.requests)
        form.addRow('Monthly tokens (OpenAI)', self.tokens)
        form.addRow('Max output tokens per OpenAI call', self.output)
        limits = QPushButton('Save limits for provider')
        limits.clicked.connect(self.save_limits)
        form.addRow(limits)
        refresh = QPushButton('Read saved usage / limits')
        refresh.clicked.connect(self.refresh)
        form.addRow(refresh)
        self.stats = QLabel('Read saved usage to view this month. Defaults: 100 attempts, 100,000 tokens, 4,000 output tokens.')
        self.stats.setWordWrap(True)
        form.addRow(self.stats)
        self.message = QLabel()
        self.message.setTextFormat(Qt.TextFormat.PlainText)
        self.message.setWordWrap(True)
        form.addRow(self.message)
        self.provider.currentTextChanged.connect(self.refresh)

    def name(self):
        name = self.provider.currentText().strip().casefold()
        if not name or len(name) > 80:
            raise ValueError('Enter a provider name of 1–80 characters.')
        return name

    def action(self, callback):
        try:
            callback()
        except ValueError as exc:
            self.message.setText(str(exc))
        except OSError:
            self.message.setText('Local API storage is unavailable. Check directory permissions.')
        except Exception:
            self.message.setText('Local API storage could not be read or updated.')

    def unlock(self):
        def apply():
            self.vault.unlock(self.password.text())
            for name, field in self.key_fields.items():
                field.setText(self.vault.keys.get(name, ''))
            for name in self.vault.keys:
                if self.provider.findText(name) < 0:
                    self.provider.addItem(name)
            self.message.setText('Vault unlocked. Saved integrated keys loaded for this session.')
        self.action(apply)
        self.password.clear()

    def lock(self):
        self.vault.lock()
        self.password.clear()
        self.key.clear()
        for field in self.key_fields.values():
            field.clear()
        self.message.setText('Vault locked. Environment keys remain available to the OpenAI integration.')

    def save_key(self, checked=False, delete=False):
        def apply():
            name = self.name()
            key = '' if delete else self.key.text().strip() or (self.key_fields[name].text().strip() if name in self.key_fields else '')
            if not delete and not key:
                raise ValueError('Enter a key to save.')
            self.vault.save(name, key)
            if name in self.key_fields:
                self.key_fields[name].setText(key)
            self.key.clear()
            self.message.setText('Saved key deleted.' if delete else 'Key saved encrypted locally.')
        self.action(apply)

    def save_limits(self):
        def apply():
            self.usage.set_limits(self.name(), self.requests.value(), self.tokens.value(), self.output.value())
            self.refresh()
            self.message.setText('Provider limits saved locally.')
        self.action(apply)

    def refresh(self):
        def apply():
            name = self.name()
            for spin, value in zip((self.requests, self.tokens, self.output), self.usage.limits(name)):
                spin.setValue(value)
            count, incoming, outgoing, reserved = self.usage.stats(name)
            self.stats.setText(f'{self.usage.month()} UTC · {count} attempts · {incoming} input / {outgoing} output tokens reported · {reserved} tokens reserved or unknown.\nApp-local totals only; check the provider dashboard for billing. Token reservations are estimates, not a guaranteed billing cap.')
        self.action(apply)
