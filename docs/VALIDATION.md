# Validation (28 Dec 2026)

The AI-Dev-Orchestrator researched this idea (grok-4.7, with sources). Its full answer is in `C:\Jarvis\orchestrator\answers\20261228-1500-jyotish-vidya-validate.md`. This page summarises it and says what was decided.

## Verdict
**No-Go as a full free platform meant to out-grow the leaders. Go as a narrow, trustworthy Hindi tool.**

Demand is real. Indian astrology apps had about 190 million downloads from January to November 2026, overtaking dating apps (Sensor Tower). But the money sits in per-minute paid consultations bought with heavy advertising: Astrotalk spent ₹823 crore on marketing in FY26.

## The GOAT to beat
| Job | Leader | Their weakness |
|---|---|---|
| Free kundli, matching, panchang, dasha, Hindi | **AstroSage Kundli** (50M+ installs) | Ads, clutter, per-minute AI that can cost more than a human, no verse behind a claim |
| Paid consultations | Astrotalk (100M+ installs, ₹1,823 crore revenue) | No refund for a wrong prediction; Nov 2026 row over scanning installed apps |
| AI with verse citations | AstroPal, Vedika (API), VSRadar | English-first, websites or APIs. Vedika hides its citations by default |

## Where this engine is better
1. **Every sentence is cited, and invented citations are impossible.** They are rejected in code, and tests prove it (ADR 0002).
2. **A verification level beside every source**, so a tradition is never passed off as a verse.
3. **Hindi first**, with Hinglish and English. One clean screen, no signup, no ads, no per-minute meter.
4. **Published accuracy table** against Swiss Ephemeris (docs/verification.md).
5. **Private by design**: birth data is never stored, and the assistant runs on a local model (docs/privacy.md).
6. **No licence cost**: Skyfield and JPL instead of AGPL Swiss Ephemeris (ADR 0001).

## Conditions the Orchestrator set, and their status
| Condition | Status |
|---|---|
| Corpus legally ours | Corpus tool refuses non-free licences. Rules are our own text, each naming its source |
| Every citation is real | Enforced in code and tests |
| Published Lahiri accuracy table | docs/verification.md |
| Birth data stays private; under-18s gated | No storage, local-only remember, age gate |
| No health, money or pregnancy answers | Refused by the assistant |
| Web first, not the app stores | Mobile-first website served by `jyotish serve` |
| Measure return visits for 30 days before investing more | **Open**: needs hosting and real users, which is the owner's decision |

## Classical source checks

The Wellcome fixture tests cover margin exclusion, position order, garbled headers and verse continuation. No completed scan review or import of the 1885 edition is recorded in the repository; its hashes and India and US clearance remain unverified. For that edition, compare scans 18, 45 and 70, chapter boundaries, verse numbers and warnings with the PDF before import. Record counts for verses, notes, warnings and excluded chunks, plus embedding status. Restart and confirm that a citation shows its full page reference and remains unchecked. The translator's death date remains unverified.

Yoni and Nadi cancellation remain unchecked pending page evidence.

## Still open (owner's decision)
- Adding public-domain classical texts (for example Brihat Jataka, Chidambaram Iyer 1885) with `jyotish corpus add`. Review the edition, source proof, page markers and numbering before import. Only a recorded human comparison with the printed page earns a checked verse badge.
- A scholar to review the `unchecked` rules.
- Hosting (any small server or the PC) and a domain.
