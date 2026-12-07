from PySide6.QtWidgets import QFileDialog, QMessageBox

import reminders
from database.database import get_connection
from imports import assisted, folder_watch
from imports.engine import ImportEngine
from ui import auto_import
from imports.registry import SUPPORTED_INSTITUTIONS
from imports.schedule import get_import_status
from ui.paper_page import PaperPage
from ui.widgets import SketchButton, SketchCard, empty_state, label, note, row


DISPLAY_NAMES = {
    "capital_one": "Capital One (credit card)",
    "advia": "Advia (checking / savings)",
    "webull": "Webull",
    "vanguard": "Vanguard",
    "transamerica": "Transamerica",
    "coinbase": "Coinbase",
    "other": "Other bank",
}

STATUS_TEXT = {
    "never_imported": "never imported",
    "overdue": "overdue",
    "due": "due now",
    "current": "up to date",
}


class ImportsPage(PaperPage):
    """Bring bank and card statements in. Everything stays on this computer."""

    def __init__(self):
        super().__init__(
            "Imports",
            "bank & card statements in, nothing out: files are read here and never uploaded",
        )

    def build(self):
        engine = ImportEngine()

        # ---- assisted download -----------------------------------------------
        fetch = SketchCard(
            "Download statements",
            "Opens your banks one after another in LifeOS's own browser window. Log in as usual "
            "and click Download / Export → CSV; a yellow LifeOS bar on each page says what to pick. "
            "Every CSV you download goes straight into LifeOS. Your password is typed into the "
            "bank's own page and never seen or stored by LifeOS.",
            style="sticky",
            seed="imports-fetch",
        )
        window = self.window()
        busy = hasattr(window, "downloading") and window.downloading()
        go = SketchButton("Bank browser is open…" if busy else "Download statements", primary=True)
        go.setEnabled(not busy)
        go.clicked.connect(self._start_download)
        fetch.add_layout(row(go, None))
        fetch.add(note("The browser remembers your login and “remember this device” between visits. "
                       f"Its profile is kept in {assisted.profile_dir()}, outside the project."))
        self.content.addWidget(fetch)

        # ---- import -------------------------------------------------------
        card = SketchCard("Add statements", seed="imports-add")
        card.add(label(
            "Download transactions as CSV from online banking, then pick the files here. "
            "Overlapping date ranges are fine: transactions already imported are skipped.",
            "handText", wrap=True,
        ))

        choose = SketchButton("Choose CSV files…", primary=True)
        choose.clicked.connect(self._choose_files)

        inbox = SketchButton("Import inbox folder")
        inbox.clicked.connect(self._import_inbox)
        card.add_layout(row(choose, inbox, None))

        card.add(note(f"Inbox folder: {engine.incoming_dir}. Drop CSVs there and press the inbox button; "
                      "they're moved to 'processed' afterwards."))
        self.content.addWidget(card)

        self.content.addWidget(self._automatic_card())

        # ---- how to download -------------------------------------------------
        howto = SketchCard("Where to find the CSV", style="sticky", seed="imports-howto")
        howto.add(label("In online banking, open the account's transactions and look for Download or Export. "
                        "Choose CSV and the widest date range offered.", "insight", wrap=True))
        howto.add(label("Recognised automatically: Capital One card exports and Advia checking/savings exports.",
                        "insight", wrap=True))
        howto.add(label("Any other bank: export CSV with a date, description and amount (or debit/credit) column. "
                        "Name the file after the account, e.g. chase-checking.csv.", "insight", wrap=True))
        self.content.addWidget(howto)

        # ---- schedule ---------------------------------------------------------
        schedule = SketchCard("Statement schedule", "how often each account should be brought up to date", seed="imports-schedule", style="outline")

        for item in get_import_status():
            supported = item["institution"] in SUPPORTED_INSTITUTIONS
            name = DISPLAY_NAMES.get(item["institution"], item["institution"])

            if supported:
                status = STATUS_TEXT.get(item["status"], item["status"])
                mark = "☑" if item["status"] == "current" else "☐"
                text = f"{mark}  {name}: {status} ({item['frequency']})"

                if item["last_successful_import"]:
                    text += f", last {item['last_successful_import']}"
            else:
                text = f"–  {name}: importer not built yet (add its balance by hand on Overview)"

            widget = label(text, "insight" if supported and item["status"] != "current" else "handText", wrap=True)

            if supported and item["status"] != "current":
                widget.setProperty("tone", "warn")

            schedule.add(widget)

        self.content.addWidget(schedule)

        # ---- history -----------------------------------------------------------
        history = SketchCard("Import history", seed="imports-history", style="outline")
        rows = self._history()

        for item in rows:
            line = f"{item['imported_at'][:16]}  ·  {item['file_name']}  ·  "

            if item["status"] == "imported":
                line += f"{item['records_imported']} new, {item['records_skipped']} skipped"
            else:
                line += f"{item['status']}: {item['error_message'] or ''}"

            history.add(label(line, "bodyText", wrap=True))

        if not rows:
            history.add(empty_state("Nothing imported yet."))

        self.content.addWidget(history)

    # ------------------------------------------------------------------
    # Automatic: watched folder
    # ------------------------------------------------------------------

    def _automatic_card(self):
        card = SketchCard("Automatic: your Downloads folder", seed="imports-auto", style="outline")
        importer = auto_import.instance()
        watching = importer.watching() if importer else None

        if watching:
            text = (f"☑  Watching {watching}. Download a statement CSV from your bank and it's imported "
                    "within a few seconds while LifeOS is open, or the next time it starts.")
        elif folder_watch.watch_enabled():
            text = f"☐  The folder {folder_watch.watch_folder()} doesn't exist. Pick another one in Settings."
        else:
            text = "☐  Turned off. Switch it on in Settings."

        card.add(label(text, "handText", wrap=True))

        if folder_watch.move_after_import():
            card.add(note("Imported statements are moved out of the folder into LifeOS's private imports folder."))

        if reminders.supported() and reminders.reminder_enabled():
            card.add(note(f"Weekly reminder: {reminders.reminder_day()}s at {reminders.reminder_time()}, "
                          "only when a statement is due."))
        elif reminders.supported():
            card.add(note("Tip: turn on the weekly reminder in Settings so you never forget to download."))

        check = SketchButton("Check folder now")
        check.clicked.connect(self._check_folder)
        settings = SketchButton("Settings")
        settings.clicked.connect(lambda: self.navigate("settings"))
        card.add_layout(row(check, settings, None))
        return card

    def _start_download(self):
        window = self.window()

        if hasattr(window, "start_download"):
            window.start_download()

    def _check_folder(self):
        importer = auto_import.instance()
        message = importer.scan_folder() if importer else ""

        if not message:
            QMessageBox.information(self, "LifeOS", "No new statements in the folder.")

        self.refresh()

    @staticmethod
    def _history():
        connection = get_connection()

        try:
            return [
                dict(r) for r in connection.execute(
                    """
                    SELECT imported_at, file_name, status, records_imported, records_skipped, error_message
                    FROM finance_import ORDER BY imported_at DESC LIMIT 15
                    """
                )
            ]

        finally:
            connection.close()

    # ------------------------------------------------------------------

    def _choose_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Choose statement CSV files", "", "CSV files (*.csv);;All files (*)")

        if files:
            engine = ImportEngine()
            self._report([engine.process_file(path) for path in files])

    def _import_inbox(self):
        results = ImportEngine().process_inbox()

        if not results:
            QMessageBox.information(self, "LifeOS", "The inbox folder is empty.")
            return

        self._report(results)

    def _report(self, results):
        self.data_changed()
        self.refresh()

        text = "\n".join(result.summary() for result in results)
        failed = any(result.status == "failed" for result in results)
        (QMessageBox.warning if failed else QMessageBox.information)(self, "LifeOS: import finished", text)
