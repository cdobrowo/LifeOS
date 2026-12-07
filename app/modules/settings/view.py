from pathlib import Path

from PySide6.QtWidgets import QCheckBox, QComboBox, QFileDialog, QLineEdit, QMessageBox

from database import finance
from database.database import DATABASE_PATH, get_setting, set_setting
from imports import folder_watch
from ui import auto_import
from ui.paper_page import PaperPage
from ui.widgets import SketchButton, SketchCard, empty_state, label, note, row


class SettingsPage(PaperPage):
    def __init__(self):
        super().__init__("Settings", "your name, your category rules, where your data lives")

    def build(self):
        # ---- you ------------------------------------------------------------
        you = SketchCard("You", seed="settings-you")
        name = QLineEdit(get_setting("display_name", ""))
        name.setPlaceholderText("what should LifeOS call you?")
        save = SketchButton("Save", primary=True)
        save.clicked.connect(lambda: self._save_name(name.text()))
        you.add_layout(row(name, save, None))
        self.content.addWidget(you)

        # ---- automatic import -----------------------------------------------------
        auto = SketchCard(
            "Automatic import",
            "While LifeOS is open (and each time it starts), bank and card statements saved in this folder "
            "are imported by themselves. Other files are never touched.",
            seed="settings-auto",
        )

        enabled = QCheckBox("watch this folder for statements")
        enabled.setChecked(folder_watch.watch_enabled())
        folder = QLineEdit(str(folder_watch.watch_folder()))
        browse = SketchButton("Browse…")
        browse.clicked.connect(lambda: self._browse(folder))
        move = QCheckBox("move imported statements out of the folder (into LifeOS's private imports folder)")
        move.setChecked(folder_watch.move_after_import())
        save_auto = SketchButton("Save", primary=True)
        save_auto.clicked.connect(lambda: self._save_auto(enabled, folder, move))

        auto.add(enabled)
        auto.add_layout(row(folder, browse))
        auto.add(move)
        auto.add_layout(row(save_auto, None))
        self.content.addWidget(auto)

        # ---- rules --------------------------------------------------------------
        rules = SketchCard(
            "Category rules",
            "If a transaction's description contains the text on the left, it gets that category. "
            "Rules are added automatically when you re-categorize on the Spending page.",
            seed="settings-rules",
        )

        add_text = QLineEdit()
        add_text.setPlaceholderText("text to look for, e.g. COSTCO")
        add_category = QComboBox()

        for c in finance.get_categories():
            add_category.addItem(c["name"], c["id"])

        add = SketchButton("Add rule", primary=True)
        add.clicked.connect(lambda: self._add_rule(add_text.text(), add_category.currentData()))
        rules.add_layout(row(add_text, add_category, add, None))

        rerun = SketchButton("Re-run all rules")
        rerun.clicked.connect(self._rerun)
        rules.add_layout(row(rerun, note("hand-picked categories are never overwritten"), None))

        for rule in finance.get_rules():
            remove = SketchButton("remove")
            remove.clicked.connect(lambda _=False, r=rule: self._remove_rule(r))
            rules.add_layout(row(label(f"{rule['pattern']}  →  {rule['category']}", "handText"), None, remove))

        if not finance.get_rules():
            rules.add(empty_state("No rules yet."))

        self.content.addWidget(rules)

        # ---- data -----------------------------------------------------------------
        data = SketchCard("Your data", style="sticky", seed="settings-data")
        data.add(label(f"Everything is stored in one file on this computer:\n{DATABASE_PATH}", "insight", wrap=True))
        data.add(label("Back it up by copying that file. It is excluded from git, so it never ends up on GitHub.", "insight", wrap=True))
        self.content.addWidget(data)

    def _browse(self, folder_box):
        chosen = QFileDialog.getExistingDirectory(self, "Folder to watch for statements", folder_box.text())

        if chosen:
            folder_box.setText(chosen)

    def _save_auto(self, enabled, folder_box, move):
        path = Path(folder_box.text().strip() or folder_watch.default_folder())

        if enabled.isChecked() and not path.is_dir():
            QMessageBox.warning(self, "LifeOS", f"That folder doesn't exist:\n{path}")
            return

        folder_watch.save_watch_settings(enabled.isChecked(), str(path), move.isChecked())

        importer = auto_import.instance()

        if importer is not None:
            importer.configure()
            importer.scan_folder()

        self.refresh()

    def _save_name(self, text):
        set_setting("display_name", text.strip())
        self.navigate("dashboard")

    def _add_rule(self, text, category_id):
        if not text.strip():
            return

        changed = finance.add_rule(text, category_id)
        self.data_changed()
        self.refresh()
        QMessageBox.information(self, "LifeOS", f"Rule saved. {changed} transactions re-sorted.")

    def _remove_rule(self, rule):
        finance.delete_rule(rule["id"])
        self.refresh()

    def _rerun(self):
        changed = finance.reapply_rules()
        self.data_changed()
        self.refresh()
        QMessageBox.information(self, "LifeOS", f"{changed} transactions re-sorted.")
