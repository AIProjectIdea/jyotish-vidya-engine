"""Capture the local web app and audit every reachable state with axe."""

import json
import os
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.request import urlopen

PAGES = ("panchang", "match", "kundli", "rashifal", "ask")
SIZES = {"desktop": (1280, 800), "phone": (390, 844)}
OUTPUT = Path(__file__).resolve().parents[1] / "docs" / "screenshots"
BIRTH = {"date": "1990-08-15", "time": "06:30", "lat": 28.6139, "lon": 77.209, "tz": "Asia/Kolkata"}
RESULTS = {
    "panchang": ".kv",
    "match": "table",
    "kundli": "svg",
    "rashifal": ".cite",
    "ask": ".answer .cite",
}


def states(page):
    if page not in ("panchang", "rashifal"):
        yield "empty"
    yield "loading"
    yield "error"
    yield "result"


def wait_for_health(process, url):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Server exited with code {process.returncode}")
        try:
            with urlopen(url + "/api/health", timeout=1) as response:
                if json.load(response)["ok"]:
                    return
        except OSError:
            time.sleep(0.1)
    raise TimeoutError(f"Server failed to start at {url}")


@contextmanager
def server():
    # Keep the Ollama port reserved without ever listening on it.
    with socket.socket() as closed:
        closed.bind(("127.0.0.1", 0))
        with socket.socket() as free:
            free.bind(("127.0.0.1", 0))
            port = free.getsockname()[1]
        url = f"http://127.0.0.1:{port}"
        env = dict(os.environ, JYOTISH_OLLAMA_URL=f"http://127.0.0.1:{closed.getsockname()[1]}")
        cmd = [sys.executable, "-m", "jyotish_vidya.cli", "serve", "--port", str(port)]
        process = subprocess.Popen(cmd, env=env)
        try:
            wait_for_health(process, url)
            yield url
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def fill_birth(page, person, birth):
    form = page.locator(f'.birth[data-id="{person}"]')
    form.locator("summary").click()
    for field in ("date", "time", "lat", "lon"):
        form.locator(f".b-{field}").fill(str(birth[field]))
    form.locator("summary").click()


def open_state(page, url, tab, state):
    if tab != "gate":
        page.add_init_script("localStorage.setItem('jv-18', '1')")
    if tab == "ask" and state != "empty":
        page.add_init_script(f"localStorage.setItem('jv-birth', JSON.stringify({json.dumps(BIRTH)}))")
    if state == "loading":
        # Leave requests pending until the context closes, keeping the browser responsive.
        page.route("**/api/**", lambda route: None)
    elif state == "error":
        page.route("**/api/**", lambda route: route.abort())

    page.goto(url, wait_until="domcontentloaded")
    if state == "dialog":
        if tab == "privacy":
            page.locator("#privacy-link").click()
        page.locator(f"#{tab}[open]").wait_for()
        page.locator("#p-out .kv").wait_for()
        return

    page.locator(f'.tabs button[data-tab="{tab}"]').click()
    if state == "empty":
        return

    prefix = tab[0]
    if tab == "match":
        fill_birth(page, "bride", BIRTH)
        fill_birth(page, "groom", dict(BIRTH, date="1988-04-12", time="14:20"))
    elif tab == "kundli":
        fill_birth(page, "self", BIRTH)
    elif tab == "ask":
        page.locator("#a-q").fill("क्या मैं मांगलिक हूँ?")
    if tab in ("match", "kundli", "ask"):
        page.locator(f"#{prefix}-go").click()
    marker = {"loading": ".spin", "error": ".card.warn", "result": RESULTS[tab]}[state]
    page.locator(f"#{prefix}-out {marker}").first.wait_for()


def report(name, violations, width, viewport):
    failed = False
    print(name)
    for issue in violations:
        targets = [node["target"] for node in issue["nodes"]]
        print(f"  {issue['impact']} {issue['id']} {targets}")
        if issue["impact"] in ("serious", "critical"):
            failed = True
    if width > viewport:
        print(f"  horizontal overflow: {width}px > {viewport}px")
        failed = True
    return int(failed)


def capture(page, axe, name, dialog=False):
    page.evaluate("window.scrollTo(0, 0)")
    page.screenshot(path=OUTPUT / f"{name}.png", full_page=not dialog)
    width = page.evaluate("document.documentElement.scrollWidth")
    violations = axe.run(page).response["violations"]
    return report(name, violations, width, page.viewport_size["width"])


def audit(browser, url, axe):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    failures = 0
    views = [(tab, state) for tab in PAGES for state in states(tab)]
    views.extend([("gate", "dialog"), ("privacy", "dialog")])
    for size, (width, height) in SIZES.items():
        for tab, state in views:
            name = f"{tab}-{state}-{size}"
            with browser.new_context(viewport={"width": width, "height": height}) as context:
                page = context.new_page()
                open_state(page, url, tab, state)
                failures += capture(page, axe, name, state == "dialog")
                if tab == "ask" and state == "result":
                    page.locator("#a-out .answer .cite").first.click()
                    page.locator("#source[open] h2").wait_for()
                    failures += capture(page, axe, f"source-dialog-{size}", dialog=True)
    return int(failures > 0)


def main():
    from playwright.sync_api import Error, sync_playwright

    with sync_playwright() as driver:
        try:
            browser = driver.chromium.launch()
        except Error as exc:
            if "Executable doesn't exist" not in str(exc):
                raise
            print("run: python -m playwright install chromium")
            return 2

        from axe_playwright_python.sync_playwright import Axe

        with browser, server() as url:
            return audit(browser, url, Axe())


if __name__ == "__main__":
    sys.exit(main())
