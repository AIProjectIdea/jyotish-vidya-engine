from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from jyotish_vidya import kundli


@pytest.fixture(scope="session")
def chart_1990():
    """15 Aug 1990, 06:30 IST, Delhi: Leo Lagna, Taurus Moon (Rohini), Jupiter exalted."""
    return kundli.compute(
        datetime(1990, 8, 15, 6, 30, tzinfo=ZoneInfo("Asia/Kolkata")), 28.6139, 77.2090, "Delhi"
    )


def synthetic(lagna_sign: int, signs: dict[str, int]) -> kundli.Kundli:
    """A chart with planets placed at the middle (15°) of the given signs, for rule tests."""
    birth = datetime(2000, 1, 1, tzinfo=ZoneInfo("Asia/Kolkata"))
    lagna = kundli._placement("lagna", lagna_sign * 30 + 15.0, lagna_sign)
    k = kundli.Kundli(birth=birth, lat=28.6, lon=77.2, place="", ayanamsa=23.85, lagna=lagna)
    defaults = {
        "sun": 0,
        "moon": 0,
        "mars": 0,
        "mercury": 0,
        "jupiter": 0,
        "venus": 0,
        "saturn": 0,
        "rahu": 0,
    }
    defaults.update(signs)
    defaults["ketu"] = (defaults["rahu"] + 6) % 12
    for p in ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu"):
        k.planets[p] = kundli._placement(p, defaults[p] * 30 + 15.0, lagna_sign)
    return k


@pytest.fixture(scope="module")
def assistant_clock():
    from jyotish_vidya import doshas, rag
    from reference_time import ReferenceTime, scan_saturn

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(rag, "datetime", ReferenceTime)
        patch.setattr(doshas, "_scan_saturn", scan_saturn)
        yield


@pytest.fixture(autouse=True)
def isolated_vectors(tmp_path, monkeypatch):
    monkeypatch.setenv("JYOTISH_VECTOR_DIR", str(tmp_path / "vectors"))


@pytest.fixture
def manifest(tmp_path, monkeypatch):
    import hashlib
    import json

    from jyotish_vidya import rag

    monkeypatch.setenv("JYOTISH_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(rag, "_embed", lambda texts: None)
    rag.reload()

    def write(src, **changes):
        values = dict(
            work="Work",
            edition="Edition",
            licence="own-work",
            india_status="cleared",
            india_reason="I wrote this.",
            us_status="cleared",
            us_reason="I wrote this.",
            proof_url="https://example.org/source",
            numbering="start",
            sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
        )
        path = tmp_path / "source.toml"
        path.write_text(
            "\n".join(f"{k} = {json.dumps(v)}" for k, v in (values | changes).items() if v is not None),
            encoding="utf-8",
        )
        return path

    yield write
    rag.reload()
