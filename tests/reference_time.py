"""Deterministic clock and reusable ephemeris data for assistant tests."""

from datetime import UTC, datetime
from functools import lru_cache

from jyotish_vidya import doshas


class ReferenceTime(datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 12, 28, tzinfo=UTC).astimezone(tz)


# A real 40-year scan takes several seconds. Reuse only identical inputs,
# including across mutmut's forked workers. Each test still builds its own facts.
scan_saturn = lru_cache(maxsize=4)(doshas._scan_saturn)
