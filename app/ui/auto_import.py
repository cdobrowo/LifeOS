"""
Runs imports without being asked:

* watches the Downloads folder (or the folder chosen in Settings) while the
  app is open, and checks it once at start-up;
* syncs the SimpleFIN bank connection at start-up, at most every few hours,
  in a background thread so the window never freezes.

Results are announced through the `announce` signal.
"""

import threading
from pathlib import Path

from PySide6.QtCore import QFileSystemWatcher, QObject, QTimer, Signal

from imports import folder_watch, simplefin


_instance = None


def instance():
    return _instance


class AutoImporter(QObject):
    announce = Signal(str)
    sync_state = Signal(bool)  # True while a bank sync is running

    def __init__(self, parent=None):
        super().__init__(parent)

        global _instance
        _instance = self

        self.syncing = False

        self.watcher = QFileSystemWatcher(self)
        self.watcher.directoryChanged.connect(self._folder_changed)

        # Downloads arrive in pieces; wait until the folder settles.
        self.debounce = QTimer(self)
        self.debounce.setSingleShot(True)
        self.debounce.setInterval(4000)
        self.debounce.timeout.connect(self.scan_folder)

        self.configure()

    # --------------------------------------------------------
    # Folder
    # --------------------------------------------------------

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

    # --------------------------------------------------------
    # Bank connection
    # --------------------------------------------------------

    def start_sync(self, force: bool = False):
        if self.syncing or not simplefin.is_connected():
            return

        if not force and not simplefin.sync_due():
            return

        self.syncing = True
        self.sync_state.emit(True)
        threading.Thread(target=self._sync_worker, args=(force,), daemon=True).start()

    def _sync_worker(self, force):
        try:
            message = simplefin.sync().summary()

            if not message and force:
                message = "Bank connection synced: nothing new."

        except Exception as error:
            message = f"Bank sync failed: {error}"

        self.syncing = False
        # Signals emitted from this thread are delivered on the UI thread.
        self.sync_state.emit(False)

        if message:
            self.announce.emit(message)

    # --------------------------------------------------------

    def run_startup(self):
        self.scan_folder()
        self.start_sync()
