# ADR 0001: Skyfield and NASA JPL DE440s, not Swiss Ephemeris

Status: accepted, 2026-12-28

## Context
Every Jyotish product computes planetary positions. Swiss Ephemeris is the usual library. Astrodienst licenses it under the AGPL or a professional licence. The AGPL covers the whole project, including a network service, so the full source must be offered to every user. The professional licence costs CHF 700 for six years (contract dated 20 Dec 2026). It also counts a phone app that only calls a server as an app that contains Swiss Ephemeris.

## Decision
- Positions come from **Skyfield** (MIT licence) with NASA JPL **DE440s** (public domain, 1849–2150, about 32 MB).
- Lahiri ayanamsa: IAU 1976 general precession from the Lahiri epoch (23.245524743° at JD 2435553.5), plus nutation in longitude for the true value. This is the same definition Swiss Ephemeris uses for `SE_SIDM_LAHIRI`.
- Rahu and Ketu: mean node (Meeus), matching the default in most Indian software.
- Ascendant: from Greenwich apparent sidereal time and true obliquity.
- pyswisseph is a **test oracle only**. It made `tests/fixtures/swiss_ephemeris.json` and the sweep in `docs/verification.md`. It is never a dependency.

## Consequences
- The engine can be closed or open source, and can serve a website or app with no licence fee.
- Results agree with Swiss Ephemeris to a few arcseconds (docs/verification.md). That is far below anything that changes a sign, nakshatra pada or Lagna. A 1-minute error in the birth time moves the Moon about 30″ and the Lagna about 15′.
- Do not advertise "Swiss Ephemeris inside".
- Dates are limited to 1850–2149. A wider range needs DE441 (3.1 GB).
