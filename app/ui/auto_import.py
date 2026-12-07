"""
Imports statements without being asked: watches the Downloads folder (or
the folder chosen in Settings) while the app is open, and checks it once
at start-up. Results are announced through the `announce` signal.
"""

from pathlib import Path

from PySide6.QtCore import QFileSystemWatcher, QObject, QTimer, Signal

from imports import folder_watch


_instance = None


def instance():
    return _instance


class AutoImporter(QObject):
    announce = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)

        global _instance
        _instance = self

        self.watcher = QFileSystemWatcher(self)
        self.watcher.directoryChanged.connect(self._folder_changed)

        # Downloads arrive in pieces; wait until the folder settles.
        self.debounce = QTimer(self)
        self.debounce.setSingleShot(True)
        self.debounce.setInterval(4000)
        self.debounce.timeout.connect(self.scan_folder)

        self.configure()

    def configure(self):
        """(Re)start watching according to the settings."""

        if self.watcher.directories():
            self.watcher.removePaths(self.watcher.directories())

        folder = folder_watch.watch_folder()

        if folder_watch.watch_enabled() and folder.is_dir():
            self.watcher.addPath(str(folder))

    def watching(self):
        directories = self.watcher.directories()
        return Path(directories[0]) if directories else None

    def _folder_changed(self, _path):
        self.debounce.start()

    def scan_folder(self) -> str:
        if not folder_watch.watch_enabled():
            return ""

        folder = folder_watch.watch_folder()
        message = folder_watch.summarize(folder_watch.import_folder(folder), folder.name or str(folder))

        if message:
            self.announce.emit(message)

        return message

    def run_startup(self):
        self.scan_folder()
