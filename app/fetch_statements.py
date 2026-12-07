"""
Assisted statement download (started from LifeOS's Imports page or the
weekly reminder).

Opens Google Chrome (Edge if Chrome is missing) with LifeOS's own profile, visits each
bank in turn and shows a LifeOS guide bar at the top of the page. You
log in and click Download / Export -> CSV; every CSV the browser
downloads is saved straight into LifeOS's private imports/incoming folder,
and LifeOS imports it when this window closes.

    python app/fetch_statements.py                 all banks
    python app/fetch_statements.py capital_one     just one
"""

import json
import sys
import traceback
from datetime import datetime

from database.database import PROJECT_ROOT, initialize_database
from imports import assisted
from imports.detectors import detect_importer


INCOMING = PROJECT_ROOT / "imports" / "incoming"
LOG = PROJECT_ROOT / "imports" / "last-download.log"
WAIT_PER_BANK_SECONDS = 20 * 60


# The guide bar. Its text comes from Python through lifeosState(), so it
# survives the bank moving between pages.
BANNER_SCRIPT = """
(() => {
  if (window.top !== window) return;
  const make = () => {
    if (document.getElementById('lifeos-bar') || !document.body) return;
    const bar = document.createElement('div');
    bar.id = 'lifeos-bar';
    bar.style.cssText = [
      'position:fixed', 'left:12px', 'right:12px', 'bottom:12px', 'z-index:2147483647',
      'background:#F4E28C', 'color:#2E2A26', 'border:1px solid #6A6258',
      'box-shadow:0 4px 14px rgba(0,0,0,.25)', 'padding:10px 14px',
      'font:15px "Ink Free","Segoe Print","Comic Sans MS",sans-serif',
      'display:flex', 'gap:14px', 'align-items:center'
    ].join(';');
    bar.innerHTML =
      '<b style="font-size:17px">LifeOS</b>' +
      '<span id="lifeos-text" style="flex:1"></span>' +
      '<button id="lifeos-done">Done, next bank</button>' +
      '<button id="lifeos-skip">Skip this bank</button>' +
      '<button id="lifeos-hide" title="Hide for a moment">_</button>';
    for (const b of bar.querySelectorAll('button')) {
      b.style.cssText = 'font:inherit;background:transparent;border:1.5px solid #2E2A26;padding:4px 10px;cursor:pointer';
    }
    document.body.appendChild(bar);
    bar.querySelector('#lifeos-done').onclick = () => window.lifeosAction('done');
    bar.querySelector('#lifeos-skip').onclick = () => window.lifeosAction('skip');
    bar.querySelector('#lifeos-hide').onclick = () => {
      bar.style.display = 'none';
      setTimeout(() => { bar.style.display = 'flex'; }, 15000);
    };
  };
  const refresh = async () => {
    make();
    const text = document.getElementById('lifeos-text');
    if (!text || !window.lifeosState) return;
    try {
      const s = JSON.parse(await window.lifeosState());
      text.textContent = s.text;
    } catch (e) {}
  };
  setInterval(refresh, 1000);
  document.addEventListener('DOMContentLoaded', refresh);
})();
"""


class Session:
    def __init__(self, banks):
        self.banks = banks
        self.index = 0
        self.action = None
        self.pending_downloads = []
        self.saved = []  # (bank name, file name, recognised?)
        self.notice = ""
        self.closed = False

    # ---- called from the page --------------------------------------

    def state(self, *_):
        bank = self.banks[self.index]
        got = [f for b, f, ok in self.saved if b == bank.name and ok]
        text = f"Bank {self.index + 1} of {len(self.banks)}: {bank.name}. {self.instructions[bank.key]}"

        if got:
            text += f"  ✓ Got {len(got)} file{'s' if len(got) != 1 else ''}."

        if self.notice:
            text += f"  {self.notice}"

        return json.dumps({"text": text})

    def act(self, _source, what):
        self.action = what

    # ---- downloads -----------------------------------------------------

    def queue(self, download):
        self.pending_downloads.append(download)

    def save_pending(self):
        while self.pending_downloads:
            download = self.pending_downloads.pop(0)
            bank = self.banks[self.index]
            name = download.suggested_filename or "download.csv"

            if not name.lower().endswith(".csv"):
                self.notice = f"That download ({name}) isn't a CSV: choose CSV as the format and try again."
                download.cancel()
                continue

            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            target = INCOMING / assisted.safe_filename(bank.key, name, stamp)
            download.save_as(target)

            try:
                importer = detect_importer(target)
                recognised = True
                self.notice = f"Saved {name} ({importer.display_name})."
            except Exception:
                recognised = False
                self.notice = f"Saved {name}, but LifeOS doesn't recognise its columns. It will be listed on the Imports page."

            self.saved.append((bank.name, target.name, recognised))


def launch(playwright, user_data_dir, headless=False):
    """Prefer the installed Chrome, then Edge, then Playwright's own Chromium."""

    last_error = None

    for channel in ("chrome", "msedge", None):
        try:
            return playwright.chromium.launch_persistent_context(
                str(user_data_dir),
                channel=channel,
                headless=headless,
                accept_downloads=True,
                no_viewport=True,
                args=["--start-maximized"],
                # Hides the "controlled by automated test software" bar.
                ignore_default_args=["--enable-automation"],
            )
        except Exception as error:
            last_error = error

    raise RuntimeError(f"Could not start a browser: {last_error}")


def run(bank_keys=None, headless=False, banks=None, on_ready=None):
    from playwright.sync_api import sync_playwright

    initialize_database()
    INCOMING.mkdir(parents=True, exist_ok=True)

    banks = banks or [b for b in assisted.BANKS if not bank_keys or b.key in bank_keys]
    session = Session(banks)
    session.instructions = {b.key: assisted.instructions_for(b) for b in banks}

    with sync_playwright() as playwright:
        context = launch(playwright, assisted.profile_dir(), headless)
        context.on("close", lambda: setattr(session, "closed", True))
        context.expose_function("lifeosState", session.state)
        context.expose_binding("lifeosAction", session.act)
        context.add_init_script(BANNER_SCRIPT)

        def watch(page):
            page.on("download", session.queue)

        for page in context.pages:
            watch(page)

        context.on("page", watch)
        page = context.pages[0] if context.pages else context.new_page()

        for index, bank in enumerate(banks):
            session.index, session.action, session.notice = index, None, ""

            try:
                page.goto(bank.url, wait_until="domcontentloaded", timeout=45_000)
            except Exception:
                session.notice = "The page was slow to load; carry on when it appears."

            waited = 0.0

            if on_ready:
                on_ready(page, session)

            while session.action is None and not session.closed and waited < WAIT_PER_BANK_SECONDS:
                if page.is_closed():
                    if not context.pages:
                        break
                    page = context.pages[0]

                try:
                    page.wait_for_timeout(400)
                except Exception:
                    if session.closed:
                        break

                session.save_pending()
                waited += 0.4

            session.save_pending()

            if session.closed:
                break

        if not session.closed:
            context.close()

    return session.saved


def main():
    LOG.parent.mkdir(parents=True, exist_ok=True)

    try:
        saved = run(sys.argv[1:])
        LOG.write_text(
            json.dumps({"ok": True, "files": [{"bank": b, "file": f, "recognised": ok} for b, f, ok in saved]}),
            encoding="utf-8",
        )
    except Exception as error:
        LOG.write_text(
            json.dumps({"ok": False, "error": str(error), "trace": traceback.format_exc()}),
            encoding="utf-8",
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
