from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QComboBox, QFileDialog, QLineEdit, QMessageBox

from database import finance
from database.database import get_connection
from imports import folder_watch, simplefin
from imports.engine import ImportEngine
from ui import auto_import, theme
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
        self.content.addWidget(self._bank_connection_card())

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

        check = SketchButton("Check folder now")
        check.clicked.connect(self._check_folder)
        settings = SketchButton("Settings")
        settings.clicked.connect(lambda: self.navigate("settings"))
        card.add_layout(row(check, settings, None))
        return card

    def _check_folder(self):
        importer = auto_import.instance()
        message = importer.scan_folder() if importer else ""

        if not message:
            QMessageBox.information(self, "LifeOS", "No new statements in the folder.")

        self.refresh()

    # ------------------------------------------------------------------
    # Automatic: bank connection (SimpleFIN)
    # ------------------------------------------------------------------

    def _bank_connection_card(self):
        card = SketchCard(
            "Automatic: bank connection",
            "No downloading at all: LifeOS fetches new transactions itself when it opens.",
            seed="imports-simplefin",
        )

        if not simplefin.is_connected():
            card.add(label(
                "This uses SimpleFIN Bridge, a small paid service that connects to your banks "
                "with read-only access (it cannot move money). Your transactions pass through SimpleFIN "
                "to reach LifeOS; everything else stays on this computer.",
                "handText", wrap=True,
            ))
            card.add(label("1.  Make an account at bridge.simplefin.org and connect your bank and card there.", "handText", wrap=True))
            card.add(label("2.  Create a setup token there and paste it below. It works once.", "handText", wrap=True))
            card.add(label("3.  Choose which accounts to import. That's it.", "handText", wrap=True))

            token = QLineEdit()
            token.setEchoMode(QLineEdit.Password)
            token.setPlaceholderText("paste setup token")
            connect = SketchButton("Connect", primary=True)
            connect.clicked.connect(lambda: self._connect(token.text()))
            card.add_layout(row(token, connect))
            card.add(note("The access key is kept in Windows Credential Manager, never in the project folder or on GitHub."))
            return card

        previous = simplefin.last_sync()
        importer = auto_import.instance()
        status = "syncing now…" if importer and importer.syncing else (
            f"last synced {previous:%b %d, %I:%M %p}" if previous else "not synced yet")
        card.add(label(f"☑  Connected: {status}. Syncs each time LifeOS opens (at most every 6 hours).", "handText", wrap=True))

        accounts = simplefin.get_simplefin_accounts()
        pending = [a for a in accounts if a["status"] == "pending"]
        linked = [a for a in accounts if a["status"] == "linked"]

        if pending:
            card.add(label("New accounts: where should each one go?", "cardTitle"))
            card.add(note("If you already import an account by CSV, pick it: transactions you already have "
                          "are matched, not duplicated."))
            existing = finance.get_accounts()
            masks = self._account_masks()
            choices = []

            for sf in pending:
                box = QComboBox()
                box.addItem("a new LifeOS account", "new")

                for account in existing:
                    box.addItem(f"same as: {account['name']}", account["id"])

                box.addItem("don't import", "ignore")

                suggestion = simplefin.suggest_link(sf, [dict(a, account_mask=masks.get(a["id"])) for a in existing])

                if suggestion is not None:
                    box.setCurrentIndex(box.findData(suggestion))

                balance = f" ({theme.money(sf['balance'], cents=True)})" if sf["balance"] is not None else ""
                card.add_layout(row(label(f"{sf['org']} · {sf['name']}{balance}", "handText"), box, None))
                choices.append((sf["sf_id"], box))

            save = SketchButton("Save and import", primary=True)
            save.clicked.connect(lambda: self._save_links(choices))
            card.add_layout(row(save, None))

        for sf in linked:
            card.add(label(f"{sf['org']} · {sf['name']}  →  {sf['linked_name']}", "handText", wrap=True))

        sync_now = SketchButton("Sync now", primary=not pending)
        sync_now.clicked.connect(self._sync_now)
        disconnect = SketchButton("Disconnect")
        disconnect.clicked.connect(self._disconnect)
        card.add_layout(row(sync_now, disconnect, None))
        return card

    @staticmethod
    def _account_masks():
        connection = get_connection()

        try:
            return {row["id"]: row["account_mask"] for row in connection.execute("SELECT id, account_mask FROM account")}

        finally:
            connection.close()

    def _connect(self, token):
        if not token.strip():
            QMessageBox.information(self, "LifeOS", "Paste the setup token from SimpleFIN Bridge first.")
            return

        QApplication.setOverrideCursor(Qt.WaitCursor)

        try:
            access_url = simplefin.claim_access_url(token)
            simplefin.save_access_url(access_url)
            simplefin.sync(access_url)

        except Exception as error:
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, "LifeOS", f"Could not connect.\n\n{error}")
            return

        QApplication.restoreOverrideCursor()
        self.refresh()
        QMessageBox.information(self, "LifeOS", "Connected. Now choose where each account should go.")

    def _save_links(self, choices):
        for sf_id, box in choices:
            simplefin.set_link(sf_id, box.currentData())

        self._sync_now()

    def _sync_now(self):
        importer = auto_import.instance()

        if importer is not None:
            importer.start_sync(force=True)

        self.refresh()

    def _disconnect(self):
        answer = QMessageBox.question(
            self, "LifeOS",
            "Disconnect from SimpleFIN? Transactions already imported stay. "
            "You can also revoke LifeOS's access on the SimpleFIN Bridge website.",
        )

        if answer == QMessageBox.Yes:
            simplefin.disconnect()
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
