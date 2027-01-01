import threading

import uvicorn

from jyotish_vidya import cli, ephemeris


def test_setup_then_serve_uses_cached_sky_and_private_defaults(monkeypatch, capsys):
    path = ephemeris.ensure_ephemeris()
    assert path == ephemeris.data_dir() / "de440s.bsp"
    ts, sky = ephemeris._sky()
    assert ts is ephemeris.timescale()
    assert sky["earth"].target == 399
    cli.main(["setup"])
    assert str(path) in capsys.readouterr().out
    calls = []
    monkeypatch.setattr(uvicorn, "run", lambda app, **opts: calls.append((app, opts)))
    cli.main(["serve"])
    assert calls == [("jyotish_vidya.api:app", {"host": "127.0.0.1", "port": 8077, "access_log": False})]


def test_download_atomic_and_offline_reuse(tmp_path, monkeypatch):
    import io
    import urllib.request

    import pytest

    data = ephemeris.ensure_ephemeris().read_bytes()
    monkeypatch.setenv("JYOTISH_DATA_DIR", str(tmp_path))
    path = tmp_path / "de440s.bsp"
    responses = iter([data[:500000], data])
    monkeypatch.setattr(urllib.request, "urlopen", lambda url, timeout: io.BytesIO(next(responses)))
    progress = []
    with pytest.raises(OSError):
        ephemeris.ensure_ephemeris(lambda n, total: progress.append(n))
    assert not list(tmp_path.iterdir())
    progress.clear()
    assert ephemeris.ensure_ephemeris(lambda n, total: progress.append(n)) == path
    assert 0 < progress[0] < progress[-1] == len(data)
    assert ephemeris.ensure_ephemeris() == path


def test_windows_files():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    script = (root / "scripts/windows/bootstrap.ps1").read_bytes()
    assert script.startswith(b"\xef\xbb\xbf")
    for name in ("start.bat", "get-model.bat"):
        batch = (root / name).read_bytes()
        assert b"bootstrap.ps1" in batch
        assert b"\n" not in batch.replace(b"\r\n", b"")


def test_start_waits_for_health(monkeypatch):
    from unittest.mock import MagicMock

    from jyotish_vidya import launcher

    events = []
    monkeypatch.setattr(launcher.socket, "socket", MagicMock())
    monkeypatch.setattr(launcher, "ready", lambda: events.append("probe") or events.count("probe") == 2)
    server = MagicMock()

    opened = threading.Event()
    server.run.side_effect = lambda **kw: opened.wait(4)
    monkeypatch.setattr(launcher.webbrowser, "open", lambda url: events.append(url) or opened.set() or True)
    monkeypatch.setattr(launcher.uvicorn, "Server", lambda config: server)
    assert launcher.main("start") == 0
    assert events[-3:] == ["probe", "probe", launcher.URL]


def test_busy_and_second_launch(monkeypatch):
    from unittest.mock import MagicMock

    from jyotish_vidya import launcher

    sock = MagicMock()
    sock.bind.side_effect = OSError
    monkeypatch.setattr(launcher.socket, "socket", lambda: sock)
    notices = []
    monkeypatch.setattr(launcher, "notify", notices.append)
    monkeypatch.setattr(launcher, "ready", lambda: False)
    assert launcher.main("start") == 1
    assert "8077" in notices[0] and "busy" in notices[0] and "पोर्ट" in notices[0]
    monkeypatch.setattr(launcher, "ready", lambda: True)
    monkeypatch.setattr(launcher.webbrowser, "open", lambda url: notices.append(url) or True)
    assert launcher.main("start") == 0
    assert notices[-1] == launcher.URL


def test_no_network(monkeypatch):
    from unittest.mock import MagicMock

    from jyotish_vidya import launcher

    monkeypatch.setattr(launcher.socket, "socket", MagicMock())
    monkeypatch.setattr(ephemeris, "ensure_ephemeris", MagicMock(side_effect=OSError))
    notices = []
    monkeypatch.setattr(launcher, "notify", notices.append)
    assert launcher.main("start") == 1
    assert "internet" in notices[0] and "इंटरनेट" in notices[0]


def test_optional_download_only_pulls_missing_models(monkeypatch):
    from unittest.mock import Mock

    from jyotish_vidya import launcher

    pull = Mock()
    page = Mock()
    monkeypatch.setattr(launcher.subprocess, "run", pull)
    monkeypatch.setattr(launcher.webbrowser, "open", page)
    monkeypatch.setattr(launcher, "notify", Mock())
    monkeypatch.setattr(launcher.shutil, "which", lambda name: None)
    assert launcher.main("model") == 1
    page.assert_called_once_with("https://ollama.com/download/windows")
    pull.assert_not_called()
    monkeypatch.setattr(launcher.shutil, "which", lambda name: "ollama.exe")
    monkeypatch.setattr(launcher.rag, "model_status", lambda: {"reachable": True, "missing": ["bge-m3"]})
    assert launcher.main("model") == 0
    assert pull.call_count == 1
    assert pull.call_args.args[0] == ["ollama.exe", "pull", "bge-m3"]


def test_ready_rejects_other_services(monkeypatch):
    import io

    from jyotish_vidya import launcher

    replies = iter([b"other", b'{"ok":true}', b'{"ok":true,"rules":48,"corpus":[]}'])
    monkeypatch.setattr(launcher.urllib.request, "urlopen", lambda url, timeout: io.BytesIO(next(replies)))
    assert not launcher.ready()
    assert not launcher.ready()
    assert launcher.ready()
