# Privacy and disclaimers

Personal data under the DPDP Act 2023 includes name, date, time and place of birth. The main duties of the DPDP Rules 2025 apply from about 13 May 2027.

What the engine does:
- **No accounts and no tracking.** Birth details arrive only in POST bodies, never in URLs. The server uses them for calculations and does not store or log them: it runs with `access_log=False`, and responses carry `Cache-Control: no-store`.
- **"Remember on this device"** keeps details only in the browser's localStorage. The Privacy dialog erases them.
- **Birth places** come from a built-in list of cities, with manual latitude and longitude for anything else. No geocoding service sees the place.
- **Under 18s**: an age gate is shown before first use. Section 9 requires verifiable parental consent for a child's data.
- **The assistant** can use a local Ollama model for chart or general questions; it also works from rules without the model. Questions do not leave the machine that runs the server.
- Match and panchang questions resend the displayed pair of births or day, coordinates and time zone in the POST body. These answers use local calculations without Ollama. Each screen keeps its question context in memory until replaced or the page is closed.

Disclaimers: the footer and the `disclaimer` rule say that Jyotish is a traditional discipline, not an established science. Health, money, legal and marriage decisions should not rest on it alone. The assistant refuses health, injury, pregnancy, childbirth, lifespan, death, investment, gambling and legal outcome questions. If no evidence meets the relevance threshold, it returns no chart facts or passages and skips Ollama. Do not advertise cures or guaranteed results (ASCI code; Consumer Protection Act 2019).

Distribution: web first. Apple guideline 4.3(b) treats fortune telling as saturated and has rejected horoscope apps. On Google Play, a date of birth must be declared in the Data safety form.
