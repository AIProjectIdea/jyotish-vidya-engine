import json
import socket
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock
from urllib.request import urlopen

import pytest


def test_covers_every_page_at_desktop_and_phone(monkeypatch):
    monkeypatch.setitem(sys.modules, "playwright", None)
    monkeypatch.setitem(sys.modules, "axe_playwright_python", None)
    import screenshots

    assert screenshots.PAGES == ("panchang", "match", "kundli", "rashifal", "ask")
    assert screenshots.SIZES == {"desktop": (1280, 800), "phone": (390, 844)}


def test_states_skip_what_a_page_cannot_reach():
    import screenshots

    for page in screenshots.PAGES:
        expected = ["loading", "error", "result"]
        if page in ("match", "kundli", "ask"):
            expected.insert(0, "empty")
        assert list(screenshots.states(page)) == expected


def test_server_runs_without_ollama():
    import screenshots

    try:
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
    except PermissionError:
        pytest.skip("Local TCP sockets are disabled in this environment")

    with screenshots.server() as url, urlopen(url + "/api/model", timeout=5) as response:
        assert json.load(response)["reachable"] is False


def test_server_stops_even_if_startup_times_out(monkeypatch):
    import screenshots

    closed, free = MagicMock(), MagicMock()
    closed.__enter__.return_value = closed
    free.__enter__.return_value = free
    closed.getsockname.return_value = ("127.0.0.1", 12345)
    free.getsockname.return_value = ("127.0.0.1", 12346)
    monkeypatch.setattr(socket, "socket", MagicMock(side_effect=[closed, free]))
    launch = MagicMock()
    monkeypatch.setattr(subprocess, "Popen", launch)
    monkeypatch.setattr(screenshots, "wait_for_health", MagicMock(side_effect=TimeoutError))
    with pytest.raises(TimeoutError), screenshots.server():
        pytest.fail("Server yielded before it was healthy")
    assert launch.call_args.kwargs["env"]["JYOTISH_OLLAMA_URL"] == "http://127.0.0.1:12345"
    assert launch.call_args.args[0][-3:] == ["serve", "--port", "12346"]
    launch.return_value.terminate.assert_called_once()
    launch.return_value.wait.assert_called_once()


@pytest.mark.parametrize(
    "impact, width, expected",
    [("minor", 390, 0), ("serious", 390, 1), ("critical", 390, 1), ("moderate", 391, 1)],
)
def test_serious_violation_or_overflow_fails(impact, width, expected, capsys):
    import screenshots

    violations = [{"id": "label", "impact": impact, "nodes": [{"target": ["#a-q"]}]}]
    assert screenshots.report("ask-empty-phone", violations, width, 390) == expected
    output = capsys.readouterr().out
    assert "ask-empty-phone" in output and "label" in output and impact in output
    assert ("overflow" in output) == (width > 390)


def test_audit_finishes_all_captures_after_failure(monkeypatch, tmp_path):
    import screenshots

    browser = MagicMock()
    page = browser.new_context.return_value.__enter__.return_value.new_page.return_value
    page.viewport_size = {"width": 390}
    page.evaluate.return_value = 390
    axe = MagicMock()
    axe.run.return_value.response = {"violations": []}
    monkeypatch.setattr(screenshots, "OUTPUT", tmp_path)
    monkeypatch.setattr(screenshots, "open_state", MagicMock())
    assert screenshots.audit(browser, "http://localhost", axe) == 0
    clean = axe.run.return_value
    failure = SimpleNamespace(response={"violations": [{"id": "label", "impact": "critical", "nodes": []}]})
    axe.run.side_effect = [failure] + [clean] * (axe.run.call_count - 1)
    page.screenshot.reset_mock()
    axe.run.reset_mock()
    assert screenshots.audit(browser, "http://localhost", axe) == 1
    paths = [call.kwargs["path"] for call in page.screenshot.call_args_list]
    expected = {
        tmp_path / f"{tab}-{state}-{size}.png"
        for size in screenshots.SIZES
        for tab in screenshots.PAGES
        for state in screenshots.states(tab)
    }
    expected.update(
        tmp_path / f"{dialog}-dialog-{size}.png"
        for size in screenshots.SIZES
        for dialog in ("source", "privacy", "gate")
    )
    assert set(paths) == expected
    assert axe.run.call_count == len(expected)


def test_missing_chromium_says_how_to_install(monkeypatch, capsys):
    import screenshots

    driver = MagicMock()
    launch = driver.return_value.__enter__.return_value.chromium.launch
    launch.side_effect = RuntimeError("BrowserType.launch: Executable doesn't exist at /missing")
    monkeypatch.setitem(sys.modules, "playwright", MagicMock())
    monkeypatch.setitem(
        sys.modules, "playwright.sync_api", SimpleNamespace(sync_playwright=driver, Error=RuntimeError)
    )
    assert screenshots.main() == 2
    assert "run: python -m playwright install chromium" in capsys.readouterr().out

    launch.side_effect = RuntimeError("unexpected launch failure")
    with pytest.raises(RuntimeError, match="unexpected launch failure"):
        screenshots.main()


def test_make_target_installs_the_tools_and_runs_the_script():
    root = Path(__file__).resolve().parents[1]
    recipe = subprocess.check_output(["make", "-n", "screenshots"], cwd=root, text=True)
    assert "playwright axe-playwright-python" in recipe
    assert recipe.index("jyotish_vidya.cli setup") < recipe.index("scripts/screenshots.py")
    assert "playwright install" not in recipe
