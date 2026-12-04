"""Background update checks; installation waits for explicit restart and idle work."""
import subprocess
import sys
from PySide6.QtCore import QThread, Signal, QTimer, QProcess, Qt
from PySide6.QtWidgets import QCheckBox, QComboBox, QFormLayout, QGroupBox, QLabel, QPushButton, QMessageBox, QApplication
from .runtime import data_directory
from .updates import find_update, download_update
from .version import VERSION


class UpdateWorker(QThread):
    completed = Signal(object)
    failed = Signal(str)

    def __init__(self, channel, parent=None):
        super().__init__(parent)
        self.channel = channel

    def run(self):
        try:
            release = find_update(VERSION, self.channel)
            path = download_update(release, data_directory() / 'updates') if release else None
            self.completed.emit(path)
        except Exception as exc:
            self.failed.emit('Update check failed: ' + str(exc))


class UpdatesBox(QGroupBox):
    def __init__(self, preferences):
        super().__init__('Application updates')
        self.preferences = preferences
        self.worker = None
        self.pending = None
        form = QFormLayout(self)
        form.addRow('Installed version', QLabel(VERSION))
        self.automatic = QCheckBox('Automatically check and download updates at startup')
        self.automatic.setChecked(str(preferences.value('updates/automatic', 'true')).lower() == 'true')
        self.automatic.toggled.connect(lambda value: preferences.setValue('updates/automatic', value))
        form.addRow(self.automatic)
        self.channel = QComboBox()
        self.channel.addItem('Stable releases only (recommended)', 'stable')
        self.channel.addItem('Development releases (may be buggy)', 'development')
        self.channel.setCurrentIndex(max(0, self.channel.findData(preferences.value('updates/channel', 'stable'))))
        self.channel.currentIndexChanged.connect(self.change_channel)
        form.addRow('Update channel', self.channel)
        self.status = QLabel('Updates install after you approve a restart. Your saved data is retained.')
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        form.addRow(self.status)
        self.check = QPushButton('Check for updates')
        self.check.clicked.connect(self.check_now)
        form.addRow(self.check)
        self.install = QPushButton('Install downloaded update and close')
        self.install.hide()
        self.install.clicked.connect(self.install_now)
        form.addRow(self.install)

    @property
    def busy(self):
        return self.worker is not None

    def change_channel(self):
        self.preferences.setValue('updates/channel', self.channel.currentData())
        self.pending = None
        self.install.hide()

    def start_automatic(self):
        if self.automatic.isChecked() and getattr(sys, 'frozen', False):
            QTimer.singleShot(1500, self.check_now)

    def check_now(self):
        if self.busy:
            return
        if not getattr(sys, 'frozen', False):
            self.status.setText('Source checkout: use Git to update. Automatic installers are available in packaged builds.')
            return
        self.check.setEnabled(False)
        self.channel.setEnabled(False)
        self.status.setText('Checking GitHub and downloading any newer compatible update…')
        self.worker = UpdateWorker(self.channel.currentData(), self)
        self.worker.completed.connect(self.downloaded)
        self.worker.failed.connect(self.status.setText)
        self.worker.finished.connect(self.finished)
        self.worker.start()

    def finished(self):
        self.worker.deleteLater()
        self.worker = None
        self.check.setEnabled(True)
        self.channel.setEnabled(True)

    def downloaded(self, path):
        self.pending = path
        self.install.setVisible(path is not None)
        self.status.setText('Update downloaded and SHA-256 checked. Ready to install.' if path else 'No newer compatible release in this channel.')
        if path:
            QTimer.singleShot(0, self.offer_restart)

    def offer_restart(self):
        if QMessageBox.question(self, 'Update ready', 'Install the downloaded update and close Maps Explorer? Reopen it after installation.') == QMessageBox.StandardButton.Yes:
            self.install_now()

    def install_now(self):
        if not self.pending or self.busy:
            return
        window = self.window()
        if (window.process.state() != QProcess.ProcessState.NotRunning or window.loader is not None
                or window.planner.worker is not None or window.plan_queue
                or window.area_research.worker is not None
                or (window.map_dialog is not None and window.map_dialog.worker is not None)):
            self.status.setText('Finish or stop current work before installing the update.')
            return
        command = [str(self.pending)] if sys.platform == 'win32' else ['/bin/sh', str(self.pending)]
        try:
            subprocess.Popen(command, cwd=str(self.pending.parent), start_new_session=True)
        except OSError as exc:
            self.status.setText('Could not start installer: ' + str(exc))
            return
        window.close()
        QApplication.instance().quit()
