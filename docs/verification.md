# Verification

## Positions against Swiss Ephemeris (Lahiri, mean node)
Oracle: pyswisseph 2.10.03 (Moshier), SIDM_LAHIRI. Sample: 300 random dates and places, 1900–2100. Worst difference, in arcseconds:

| Body | Worst ″ | Body | Worst ″ |
|---|---|---|---|
| Sun | 0.39 | Jupiter | 0.76 |
| Moon | 5.42 | Venus | 0.53 |
| Mars | 0.67 | Saturn | 0.72 |
| Mercury | 0.46 | Rahu (mean) | 0.22 |
| Lagna | 4.34 | Ayanamsa (mean) | 0.30 |

- The Moon's worst case comes from Moshier's own lunar theory against JPL; JPL DE440 is the more accurate of the two.
- The **true** ayanamsa (mean plus nutation) differs from Swiss's `get_ayanamsa` by up to about 19″. That is expected, because Swiss reports the mean value. Sidereal longitudes of the planets agree, as the table shows.
- For scale: one sign is 108,000″, one nakshatra pada is 12,000″, and the Moon moves about 30″ a minute.

Six of these cases are pinned in `tests/fixtures/swiss_ephemeris.json`. `tests/test_ephemeris.py` fails if a planet drifts more than 3″, or the Moon or Lagna more than 10–12″.

## Panchang spot checks
| Date, place | Engine | Reference |
|---|---|---|
| 28 Dec 2026, Delhi | Sunrise 07:12, Krishna Panchami until 14:58, Magha until 16:33, Priti, Taitila, Margashirsha (amanta) / Pausha (purnimanta), Vikram 2083, Shaka 1948, Rahu Kaal 08:30–09:47 | Consistent with published Delhi Panchang |
| 8 Nov 2026, Delhi | Chaturdashi at sunrise, Amavasya from 11:28, Ashwin (amanta) = Kartik (purnimanta) | Diwali 2026 is 8 Nov (Kartik Amavasya) |

## Assistant
Run `make test-unit` for the Hindi, Hinglish and English question matrix, including the eight UI examples. The tests check the 0.5 weighted coverage threshold with and without embeddings, refusals, empty unsupported responses, invented and misused IDs, negation, dates, sign and house assignments, and the single retry. They also check both languages of the built-in rules and sample facts, screen an unsafe imported verse and scan all twelve houses for every forecast planet.

Run `make test-mutation` to mutate `guard.py` and `rag.py`. At least 60% of all generated mutants must be killed. Untested mutants count against the score.

A prior live run against qwen3:14b produced correct Sade Sati dates (2027-06-03 to 2034-07-13 for a Taurus Moon) and correct Manglik reasoning, with every sentence cited.
