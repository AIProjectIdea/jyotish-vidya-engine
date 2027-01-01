"use strict";
// Jyotish Vidya web app. No framework, no tracking. Birth details stay in memory, or in this
// browser's localStorage only when the user ticks "remember".

const T = {
  model_on: ["उत्तर के लिए स्थानीय मॉडल चालू है।", "Jawab ke liye local model chalu hai.", "Local writing model is on."],
  model_off: ["स्थानीय मॉडल बंद है। उत्तर नियमों से मिलेंगे।", "Local model band hai. Jawab niyamon se milenge.", "Local writing model is off. Answers use rules."],
  model_unknown: ["मॉडल की स्थिति नहीं मिली।", "Model ki sthiti nahin mili.", "Model status unavailable."],
  optional: ["वैकल्पिक डाउनलोड", "Vaikalpik download", "Optional download"],
  ollama_space: ["Ollama के लिए कम से कम 4 GB अतिरिक्त जगह", "Ollama ke liye kam se kam 4 GB aur", "allow at least 4 GB extra for Ollama"],
  double_click: ["get-model.bat पर डबल-क्लिक करें।", "get-model.bat par double-click karein.", "Double-click get-model.bat."],
  brand: ["ज्योतिष विद्या", "Jyotish Vidya", "Jyotish Vidya"],
  tab_panchang: ["पंचांग", "Panchang", "Panchang"], tab_match: ["कुंडली मिलान", "Kundli Milan", "Matching"],
  tab_kundli: ["जन्म कुंडली", "Janam Kundli", "Birth chart"], tab_rashifal: ["राशिफल", "Rashifal", "Horoscope"],
  tab_ask: ["पूछें", "Poochhein", "Ask"], city: ["शहर", "Shahar", "City"], date: ["तारीख", "Tareekh", "Date"],
  time: ["समय", "Samay", "Time"], show: ["देखें", "Dekhein", "Show"], bride: ["कन्या", "Kanya", "Bride"],
  groom: ["वर", "Var", "Groom"], match_go: ["गुण मिलान करें", "Gun milan karein", "Match"],
  make_kundli: ["कुंडली बनाएँ", "Kundli banaayein", "Make chart"], daily: ["आज", "Aaj", "Today"],
  weekly: ["सप्ताह", "Saptah", "Week"], monthly: ["माह", "Maah", "Month"],
  ask_go: ["पूछें", "Poochhein", "Ask"], continue: ["आगे बढ़ें", "Aage badhein", "Continue"],
  privacy: ["गोपनीयता", "Privacy", "Privacy"], forget: ["मेरा सहेजा विवरण मिटाएँ", "Saved details mitayein", "Forget my saved details"],
  close: ["बंद करें", "Band karein", "Close"],
  remember: ["इस डिवाइस पर याद रखें (सर्वर पर कुछ नहीं रखा जाता)", "Is device par yaad rakhein (server par kuch nahin)", "Remember on this device (nothing is kept on the server)"],
  ask_intro: ["अपनी कुंडली के बारे में पूछें। हर उत्तर के साथ उसका स्रोत दिखेगा; जो स्रोत नहीं है, वह कहा नहीं जाएगा।",
    "Apni kundli ke baare mein poochhein. Har jawab ke saath uska srot dikhega.",
    "Ask about your chart. Every answer shows its source; nothing without a source is said."],
  footer: ["गणना: नासा JPL DE440s, लाहिड़ी अयनांश। ज्योतिष परंपरागत विद्या है; स्वास्थ्य, धन, कानून या विवाह के बड़े निर्णय केवल इसके आधार पर न लें।",
    "Ganana: NASA JPL DE440s, Lahiri ayanamsa. Jyotish paramparagat vidya hai; bade faisle sirf iske aadhar par na lein.",
    "Positions: NASA JPL DE440s, Lahiri ayanamsa. Jyotish is a traditional discipline; do not base health, money, legal or marriage decisions on it alone."],
  gate_title: ["आपका स्वागत है", "Swagat hai", "Welcome"],
  gate_text: ["यह सेवा केवल 18 वर्ष या उससे अधिक आयु के लोगों के लिए है। आपकी जन्म तिथि केवल गणना के लिए भेजी जाती है और कहीं संग्रहीत नहीं की जाती।",
    "Yeh seva sirf 18+ logon ke liye hai. Janm vivaran sirf ganana ke liye bheja jaata hai, kahin save nahin hota.",
    "This service is for people aged 18 or over. Birth details are sent only for the calculation and are not stored."],
  gate_ok: ["मैं 18 वर्ष या उससे अधिक का/की हूँ और ऊपर की बात समझता/समझती हूँ", "Main 18+ hoon aur upar ki baat samajhta/samajhti hoon", "I am 18 or over and understand the above"],
  privacy_text: ["कोई खाता नहीं, कोई ट्रैकिंग नहीं। जन्म विवरण केवल एक गणना के लिए भेजा जाता है और सर्वर पर न रखा जाता है, न लॉग किया जाता है। \"याद रखें\" चुनने पर वह केवल आपके फ़ोन/ब्राउज़र में रहता है; उसे यहाँ से मिटा सकते हैं।",
    "Koi account nahin, koi tracking nahin. Janm vivaran server par na rakha jaata hai, na log hota hai.",
    "No accounts, no tracking. Birth details are used for one calculation and are neither kept nor logged on the server. \"Remember\" keeps them only in this browser; erase them here."],
  sunrise: ["सूर्योदय", "Suryoday", "Sunrise"], sunset: ["सूर्यास्त", "Suryast", "Sunset"],
  tithi: ["तिथि", "Tithi", "Tithi"], nakshatra: ["नक्षत्र", "Nakshatra", "Nakshatra"], yoga: ["योग", "Yog", "Yoga"],
  karana: ["करण", "Karan", "Karana"], vara: ["वार", "Vaar", "Weekday"], month: ["मास", "Maas", "Month"],
  until: ["तक", "tak", "until"], rahu_kaal: ["राहु काल", "Rahu Kaal", "Rahu Kaal"], yamaganda: ["यमगंड", "Yamagand", "Yamaganda"],
  gulika: ["गुलिक", "Gulik", "Gulika"], abhijit: ["अभिजित मुहूर्त", "Abhijit Muhurat", "Abhijit Muhurat"],
  samvat: ["संवत", "Samvat", "Samvat"], place_hint: ["शहर का नाम लिखें", "Shahar ka naam", "Type a city"],
  manual: ["अक्षांश/देशांतर स्वयं भरें", "Lat/Lon khud bharein", "Enter latitude/longitude"],
  lat: ["अक्षांश", "Lat", "Latitude"], lon: ["देशांतर", "Lon", "Longitude"], tz: ["समय क्षेत्र", "Time zone", "Time zone"],
  total: ["कुल गुण", "Kul gun", "Total"], koota: ["कूट", "Koot", "Koota"], points: ["अंक", "Ank", "Points"],
  manglik: ["मांगलिक", "Manglik", "Manglik"], yes: ["हाँ", "Haan", "Yes"], no: ["नहीं", "Nahin", "No"],
  planets: ["ग्रह", "Grah", "Planets"], sign: ["राशि", "Rashi", "Sign"], house: ["भाव", "Bhav", "House"],
  degree: ["अंश", "Ansh", "Degree"], dasha: ["विंशोत्तरी दशा", "Vimshottari Dasha", "Vimshottari Dasha"],
  now: ["अभी", "Abhi", "Now"], yogas: ["योग", "Yog", "Yogas"], doshas: ["दोष", "Dosh", "Doshas"],
  none_found: ["कोई नहीं मिला", "Koi nahin mila", "None found"], sade_sati: ["साढ़ेसाती", "Sade Sati", "Sade Sati"],
  kaal_sarp: ["काल सर्प", "Kaal Sarp", "Kaal Sarp"], lagna: ["लग्न", "Lagna", "Ascendant"],
  rashi: ["राशि", "Rashi", "Moon sign"], janma: ["जन्म के समय", "Janm ke samay", "At birth"],
  ask_about: ["इस कुंडली के बारे में पूछें", "Is kundli ke baare mein poochhein", "Ask about this chart"],
  no_chart: ["अभी कोई कुंडली नहीं: पहले \"जन्म कुंडली\" में अपना विवरण भरें, या सामान्य प्रश्न पूछें।",
    "Abhi koi kundli nahin: pehle Janam Kundli bharein.", "No chart yet: fill in \"Birth chart\" first, or ask a general question."],
  chart_for: ["कुंडली:", "Kundli:", "Chart:"], sources: ["स्रोत", "Srot", "Sources"],
  good_days: ["शुभ दिन", "Shubh din", "Good days"], careful_days: ["सावधानी के दिन", "Saavdhani ke din", "Careful days"],
  lucky: ["शुभ अंक / रंग", "Shubh ank / rang", "Lucky number / colour"], wait: ["गणना हो रही है…", "Ganana ho rahi hai…", "Calculating…"],
  error: ["कुछ गलत हुआ", "Kuch galat hua", "Something went wrong"], mode_llm: ["स्थानीय AI से लिखा, हर वाक्य जाँचा गया", "Local AI, har vaakya jaancha gaya", "Written by a local AI, every sentence checked"],
  mode_rule: ["केवल नियमों से बना उत्तर", "Sirf niyamon se", "Built from the rules alone"],
  no_source: ["स्रोत नहीं मिला", "Srot nahin mila", "No supporting source"],
  refused: ["इस विषय पर उत्तर नहीं दिया जाता", "Is vishay par jawab nahin", "Not answered on this topic"],
};
const LANGS = ["hi", "hinglish", "en"];
let lang = localStorage.getItem("jv-lang") || "hi";
const t = (k) => (T[k] ? T[k][LANGS.indexOf(lang)] : k);
const hi = () => lang === "hi";
const pick = (o, base) => (o ? (hi() ? o[base + "_hi"] ?? o.hi : o[base + "_en"] ?? o.en) : "");
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const $ = (s, root = document) => root.querySelector(s);
const $$ = (s, root = document) => [...root.querySelectorAll(s)];
const SIGNS_HI = ["मेष", "वृषभ", "मिथुन", "कर्क", "सिंह", "कन्या", "तुला", "वृश्चिक", "धनु", "मकर", "कुंभ", "मीन"];
const SIGNS_EN = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"];
const SIGNS_HL = ["Mesh", "Vrishabh", "Mithun", "Kark", "Simha", "Kanya", "Tula", "Vrishchik", "Dhanu", "Makar", "Kumbh", "Meen"];
const signName = (i) => (lang === "hi" ? SIGNS_HI : lang === "hinglish" ? SIGNS_HL : SIGNS_EN)[i];
const PL = { sun: ["सूर्य", "Surya", "Sun"], moon: ["चंद्र", "Chandra", "Moon"], mars: ["मंगल", "Mangal", "Mars"], mercury: ["बुध", "Budh", "Mercury"], jupiter: ["गुरु", "Guru", "Jupiter"], venus: ["शुक्र", "Shukra", "Venus"], saturn: ["शनि", "Shani", "Saturn"], rahu: ["राहु", "Rahu", "Rahu"], ketu: ["केतु", "Ketu", "Ketu"] };
const pl = (k) => (PL[k] ? PL[k][LANGS.indexOf(lang)] : k);
const LVL = { verse: ["श्लोक सत्यापित", "verse checked", "verse checked"], chapter: ["अध्याय सत्यापित", "chapter checked", "chapter checked"], unchecked: ["अभी सत्यापित नहीं", "not yet checked", "not yet checked"], tradition: ["परंपरा", "parampara", "tradition"], method: ["गणना विधि", "method", "method"], text: ["मूल पाठ", "original text", "original text"] };

async function api(path, body) {
  const r = await fetch(path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {});
  if (!r.ok) { let m = r.statusText; try { m = (await r.json()).detail; } catch (e) {} throw new Error(typeof m === "string" ? m : JSON.stringify(m)); }
  return r.json();
}
function busy(el) { el.innerHTML = `<div class="spin">${esc(t("wait"))}</div>`; }
function fail(el, e) { el.innerHTML = `<div class="card warn">${esc(t("error"))}: ${esc(e.message)}</div>`; }

// ---------- citations ----------
function cite(id, label = id) {
  return `<button type="button" class="cite" data-cite="${esc(id)}" aria-haspopup="dialog">${esc(label)}</button>`;
}

function level(s) {
  return `<span class="lvl ${esc(s.checked)}">${esc(LVL[s.checked][LANGS.indexOf(lang)])}</span>`;
}

function reference(s) {
  return [s.work, s.edition, pick(s, "locus")].filter(Boolean).map(esc).join(", ");
}

const dialog = $("#source");
const answers = new WeakMap();
document.addEventListener("click", async (event) => {
  const button = event.target.closest("[data-cite]");
  if (!button) return;
  const id = button.dataset.cite;
  const answer = answers.get(button.closest("[data-answer]"));
  const fact = answer?.facts.find((f) => f.id === id);
  const rule = fact ? fact.rule : id;
  const content = document.createElement("div");
  $("#source-content").replaceChildren(content);
  busy(content);
  dialog.showModal();
  try {
    const supplied = answer?.sources.find((item) => item.id === rule);
    const s = supplied || await api("/api/source?id=" + encodeURIComponent(rule));
    const label = s.kind === "rule"
      ? (hi() ? "नियम का सार" : "Rule summary")
      : (hi() ? "मूल पाठ की भाषा में" : "In the original language");
    const note = s.note_hi ? `<div class="warn">
      <p lang="hi">${esc(s.note_hi)}</p>
      ${hi() ? "" : `<p lang="en">${esc(s.note_en)}</p>`}
    </div>` : "";
    content.innerHTML = `${fact ? `<p><b>${esc(id)}</b> · ${esc(hi() ? fact.hi : fact.en)}</p>` : ""}
      <h2>${esc(pick(s, "title"))}</h2>
      <p class="muted">${reference(s)} · ${level(s)}</p>
      <b>${label}</b><p>${esc(pick(s, "text"))}</p>${note}`;
  } catch (e) { fail(content, e); }
});

// ---------- language ----------
async function refreshModel() {
  const line = $("#model-status");
  try {
    const status = await api("/api/model");
    const parts = [t(status.in_use ? "model_on" : "model_off")];
    if (status.missing.length) {
      const size = status.size_gb == null ? "" : ` (${status.size_gb} GB)`;
      parts.push(`${t("optional")} — ${status.missing.join(" + ")}${size}.`);
      if (!status.reachable) parts.push(t("ollama_space") + ".");
      parts.push(t("double_click"));
    }
    line.textContent = parts.join(" ");
  } catch {
    line.textContent = t("model_unknown");
  }
}

function applyLang() {
  refreshModel();
  document.documentElement.lang = lang === "en" ? "en" : "hi";
  $$("[data-t]").forEach((el) => { el.textContent = t(el.dataset.t); });
  $$(".lang button").forEach((b) => b.classList.toggle("on", b.dataset.lang === lang));
  $$(".place").forEach((i) => (i.placeholder = t("place_hint")));
  renderSigns(); renderExamples(); showChartNote();
}
$$(".lang button").forEach((b) => b.addEventListener("click", () => { lang = b.dataset.lang; localStorage.setItem("jv-lang", lang); applyLang(); rerender(); }));
let rerenders = {};
function rerender() { Object.values(rerenders).forEach((f) => f && f()); }

// ---------- tabs ----------
$$(".tabs button").forEach((b) => b.addEventListener("click", () => {
  $$(".tabs button").forEach((x) => x.classList.toggle("on", x === b));
  $$(".tab").forEach((s) => s.classList.toggle("on", s.id === b.dataset.tab));
  if (b.dataset.tab === "ask") refreshModel();
  if (b.dataset.tab === "rashifal" && !$("#r-out").innerHTML) loadRashifal();
}));

// ---------- places ----------
function attachPlace(input, onPick) {
  const wrap = document.createElement("div"); wrap.className = "ac";
  input.parentNode.insertBefore(wrap, input); wrap.appendChild(input);
  const ul = document.createElement("ul"); ul.hidden = true; wrap.appendChild(ul);
  let timer;
  input.addEventListener("input", () => {
    clearTimeout(timer); input.dataset.lat = "";
    timer = setTimeout(async () => {
      const q = input.value.trim(); if (!q) { ul.hidden = true; return; }
      const hits = await api("/api/places?q=" + encodeURIComponent(q)).catch(() => []);
      ul.innerHTML = hits.map((h, i) => `<li data-i="${i}">${esc(h.name_hi)} · ${esc(h.name)}</li>`).join("");
      ul.hidden = !hits.length;
      $$("li", ul).forEach((li) => li.addEventListener("click", () => { const h = hits[+li.dataset.i]; setPlace(input, h); ul.hidden = true; onPick && onPick(h); }));
    }, 150);
  });
  input.addEventListener("blur", () => setTimeout(() => (ul.hidden = true), 200));
}
function setPlace(input, h) {
  input.value = hi() ? h.name_hi : h.name;
  Object.assign(input.dataset, { lat: h.lat, lon: h.lon, tz: h.tz, name: h.name });
}
async function resolvePlace(input) {
  if (input.dataset.lat) return { lat: +input.dataset.lat, lon: +input.dataset.lon, tz: input.dataset.tz, name: input.dataset.name };
  const hits = await api("/api/places?q=" + encodeURIComponent(input.value.trim()));
  if (!hits.length) throw new Error(t("place_hint"));
  setPlace(input, hits[0]);
  return { lat: hits[0].lat, lon: hits[0].lon, tz: hits[0].tz, name: hits[0].name };
}

// ---------- birth form ----------
function birthForm(el) {
  el.innerHTML = `<div class="grid">
    <label><span>${esc(t("date"))}</span><input type="date" class="b-date" min="1850-01-01" max="2149-12-31" required></label>
    <label><span>${esc(t("time"))}</span><input type="time" class="b-time" required></label></div>
    <label><span>${esc(t("city"))}</span><input class="b-place place" autocomplete="off" placeholder="${esc(t("place_hint"))}"></label>
    <details class="more"><summary>${esc(t("manual"))}</summary><div class="grid">
      <label><span>${esc(t("lat"))}</span><input class="b-lat" type="number" step="0.0001"></label>
      <label><span>${esc(t("lon"))}</span><input class="b-lon" type="number" step="0.0001"></label>
      <label><span>${esc(t("tz"))}</span><input class="b-tz" value="Asia/Kolkata"></label></div></details>`;
  attachPlace($(".b-place", el));
}
async function readBirth(el) {
  const date = $(".b-date", el).value, time = $(".b-time", el).value;
  if (!date || !time) throw new Error(t("date") + " / " + t("time"));
  const mLat = $(".b-lat", el).value, mLon = $(".b-lon", el).value;
  if (mLat && mLon) return { date, time, lat: +mLat, lon: +mLon, tz: $(".b-tz", el).value || "Asia/Kolkata", place: "" };
  const p = await resolvePlace($(".b-place", el));
  return { date, time, lat: p.lat, lon: p.lon, tz: p.tz, place: p.name };
}
function fillBirth(el, b) {
  $(".b-date", el).value = b.date; $(".b-time", el).value = b.time;
  const input = $(".b-place", el); input.value = b.place || "";
  if (b.place) Object.assign(input.dataset, { lat: b.lat, lon: b.lon, tz: b.tz, name: b.place });
  else { $(".b-lat", el).value = b.lat; $(".b-lon", el).value = b.lon; $(".b-tz", el).value = b.tz; }
}
$$(".birth").forEach(birthForm);

const examples = {
  match: [
    ["नाड़ी के अंक क्यों मिले?", "भकूट दोष का परिहार है?", "एक पक्ष मांगलिक है तो क्या मतलब है?"],
    ["Nadi score kyun?", "Bhakoot parihar?", "One-sided Manglik?"],
    ["Why this Nadi score?", "Does Bhakoot cancellation apply?", "What does one-sided Manglik mean?"]
  ],
  panchang: [
    ["तिथि कब समाप्त होगी?", "राहुकाल कब है?", "सूर्योदय कब है?"],
    ["Tithi kab tak?", "Rahu kal kab hai?", "Sunrise kab hai?"],
    ["When does tithi end?", "When is Rahu Kaal?", "When is sunrise?"]
  ]
};

function contextAsk(root, key) {
  let context, submitted, request = 0;
  root.innerHTML = `<form class="card"><textarea rows="2" maxlength="500" required minlength="2"></textarea>
    <div class="chips"></div><button class="go wide" data-t="ask_go"></button></form>
    <div data-answer aria-live="polite"></div>`;
  const input = $("textarea", root), out = $("[data-answer]", root);
  async function ask(q) {
    if (!context || q.length < 2) return;
    submitted = q;
    const current = ++request;
    busy(out);
    try {
      const result = await api("/api/ask", { question: q, [key]: context, lang });
      if (current === request) renderAsk(result, out);
    } catch (e) { if (current === request) fail(out, e); }
  }
  $("form", root).onsubmit = (event) => { event.preventDefault(); ask(input.value.trim()); };
  rerenders[key + "Ask"] = () => {
    input.setAttribute("aria-label", t("ask_go") + " · " + t("tab_" + key));
    $(".chips", root).replaceChildren(...examples[key][LANGS.indexOf(lang)].map((q) => {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = q;
      b.onclick = () => { input.value = q; input.focus(); };
      return b;
    }));
    if (submitted) ask(submitted);
  };
  rerenders[key + "Ask"]();
  return (value) => {
    request++;
    submitted = input.value = "";
    context = value;
    out.replaceChildren();
    answers.delete(out);
    root.hidden = !value;
  };
}

const setDay = contextAsk($("#p-ask"), "panchang");
const setMatch = contextAsk($("#m-ask"), "match");
// ---------- panchang ----------
attachPlace($("#p-place"));
$("#p-date").value = new Date().toISOString().slice(0, 10);
let lastPanchang = null;
async function loadPanchang() {
  setDay(null); lastPanchang = null;
  const out = $("#p-out"); busy(out);
  try {
    const p = await resolvePlace($("#p-place"));
    lastPanchang = await api(`/api/panchang?lat=${p.lat}&lon=${p.lon}&tz=${encodeURIComponent(p.tz)}&day=${$("#p-date").value}&place=${encodeURIComponent(p.name)}`);
    const { date, lat, lon, timezone } = lastPanchang;
    setDay({ day: date, lat, lon, tz: timezone });
    renderPanchang();
  } catch (e) { fail(out, e); }
}
function limb(label, o, extra = "") {
  return `<div><small>${esc(t(label))}</small><b>${esc(extra)}${esc(hi() ? o.hi : o.en)}</b>${o.ends_hm ? `<small>${esc(o.ends_hm)} ${esc(t("until"))}${o.note ? " · " + esc(o.note) : ""}</small>` : ""}</div>`;
}
function renderPanchang() {
  const p = lastPanchang; if (!p) return;
  const paksha = (hi() ? p.tithi.paksha_hi : p.tithi.paksha_en) + " ";
  const m = p.month;
  $("#p-out").innerHTML = `<div class="card"><h3>${esc(hi() ? p.vara.hi : p.vara.en)}, ${esc(p.date)} · ${esc(p.place)}</h3>
    <div class="kv">
      <div><small>${esc(t("sunrise"))}</small><b>${esc(p.sunrise)}</b></div><div><small>${esc(t("sunset"))}</small><b>${esc(p.sunset)}</b></div>
      ${limb("tithi", p.tithi, paksha)}${limb("nakshatra", p.nakshatra)}${limb("yoga", p.yoga)}${limb("karana", p.karana)}
      <div><small>${esc(t("month"))}</small><b>${esc(hi() ? m.purnimanta_hi : m.purnimanta_en)}${m.adhik ? " (अधिक)" : ""}</b><small>अमांत: ${esc(hi() ? m.amanta_hi : m.amanta_en)}</small></div>
      <div><small>${esc(t("samvat"))}</small><b>विक्रम ${p.samvat.vikram}</b><small>शक ${p.samvat.shaka}</small></div>
    </div></div>
    <div class="card"><div class="kv">
      <div><small>${esc(t("rahu_kaal"))}</small><b class="warn">${esc(p.rahu_kaal.start)}–${esc(p.rahu_kaal.end)}</b></div>
      <div><small>${esc(t("yamaganda"))}</small><b>${esc(p.yamaganda.start)}–${esc(p.yamaganda.end)}</b></div>
      <div><small>${esc(t("gulika"))}</small><b>${esc(p.gulika.start)}–${esc(p.gulika.end)}</b></div>
      <div><small>${esc(t("abhijit"))}</small><b class="good">${esc(p.abhijit.start)}–${esc(p.abhijit.end)}</b>${p.abhijit.note_hi ? `<small>${esc(hi() ? p.abhijit.note_hi : p.abhijit.note_en)}</small>` : ""}</div>
    </div><p class="muted">${cite("panchang-five")} ${cite("rahu-kaal")} ${cite("abhijit")} · ${esc(p.method)}</p></div>`;
}
rerenders.panchang = renderPanchang;
$("#p-go").addEventListener("click", loadPanchang);

// ---------- match ----------
let lastMatch = null;
$("#m-go").addEventListener("click", async () => {
  setMatch(null); lastMatch = null;
  const out = $("#m-out"); busy(out);
  try {
    const [bride, groom] = await Promise.all([readBirth($('.birth[data-id="bride"]')), readBirth($('.birth[data-id="groom"]'))]);
    lastMatch = await api("/api/match", { bride, groom }); setMatch({ bride, groom }); renderMatch();
  } catch (e) { fail(out, e); }
});
function renderMatch() {
  const m = lastMatch; if (!m) return;
  const rows = Object.entries(m.kootas).map(([k, v]) => {
    const who = v.bride && v.groom ? `${esc(Array.isArray(v.bride) ? (hi() ? v.bride[0] : v.bride[1]) : pl(v.bride))} / ${esc(Array.isArray(v.groom) ? (hi() ? v.groom[0] : v.groom[1]) : pl(v.groom))}` : esc(v.relation || "");
    return `<tr><td>${esc(hi() ? v.name_hi : k.replace("_", " "))}</td><td>${who}</td><td><b class="${v.points === 0 ? "warn" : ""}">${v.points}</b> / ${v.max}</td><td>${cite(v.rule)}</td></tr>`;
  }).join("");
  const mg = m.manglik;
  const mgTxt = (x) => (x.manglik ? `<span class="warn">${esc(t("yes"))}</span>` : `<span class="good">${esc(t("no"))}</span>`);
  $("#m-out").innerHTML = `<div class="card score"><div class="ring" style="--v:${(m.total / 36) * 100}"><span>${m.total}</span></div>
      <div><h3>${esc(t("total"))}: ${m.total} / 36</h3><b>${esc(hi() ? m.verdict_hi : m.verdict_en)}</b>
      <p class="muted">${esc(t("bride"))}: ${esc(pick(m.bride, "sign"))}, ${esc(pick(m.bride, "nakshatra"))} · ${esc(t("groom"))}: ${esc(pick(m.groom, "sign"))}, ${esc(pick(m.groom, "nakshatra"))}</p></div></div>
    <div class="card"><table><tr><th>${esc(t("koota"))}</th><th>${esc(t("bride"))} / ${esc(t("groom"))}</th><th>${esc(t("points"))}</th><th></th></tr>${rows}</table>
      ${m.notes.map((n) => `<p class="good">✓ ${esc(hi() ? n.hi : n.en)} ${cite(n.rule)}</p>`).join("")}</div>
    <div class="card"><h3>${esc(t("manglik"))}</h3><p>${esc(t("bride"))}: ${mgTxt(mg.bride)} · ${esc(t("groom"))}: ${mgTxt(mg.groom)}
      ${mg.balanced ? "" : `<br><span class="warn">${hi() ? "केवल एक पक्ष मांगलिक है: परंपरा में इस पर विचार किया जाता है।" : "Only one side is Manglik: tradition weighs this."}</span>`}
      ${cite(mg.bride.rule)} ${cite(mg.rule)}</p>
      <p class="muted">${hi() ? "मांगलिक दोष परवर्ती परंपरा है, BPHS में नहीं। केवल अंकों से निर्णय न लें।" : "Manglik is a later tradition, not in BPHS. Do not decide on the score alone."} ${cite(m.rule)}</p></div>`;
}
rerenders.match = renderMatch;

// ---------- kundli ----------
let lastKundli = null, lastBirth = null, chartStyle = "north", chartDiv = "";
const saved = localStorage.getItem("jv-birth");
if (saved) { try { lastBirth = JSON.parse(saved); fillBirth($('.birth[data-id="self"]'), lastBirth); $("#k-remember").checked = true; } catch (e) {} }
$("#k-go").addEventListener("click", async () => {
  const out = $("#k-out"); busy(out);
  try {
    lastBirth = await readBirth($('.birth[data-id="self"]'));
    if ($("#k-remember").checked) localStorage.setItem("jv-birth", JSON.stringify(lastBirth)); else localStorage.removeItem("jv-birth");
    lastKundli = await api("/api/kundli?lang=" + (hi() ? "hi" : "en"), lastBirth); renderKundli(); showChartNote();
  } catch (e) { fail(out, e); }
});
function renderKundli() {
  const r = lastKundli; if (!r) return;
  const k = r.kundli, c = r.charts;
  const svg = c[chartStyle + chartDiv];
  const rows = Object.entries(k.planets).map(([key, p]) => `<tr><td><b>${esc(pl(key))}</b>${p.retrograde && !["rahu", "ketu"].includes(key) ? (hi() ? " (व)" : " (R)") : ""}</td>
      <td>${esc(signName(p.sign))}</td><td>${esc(p.degree_dms)}</td><td>${esc(hi() ? p.nakshatra_hi : p.nakshatra_en)} ${p.pada}</td><td>${p.house}</td><td>${esc(hi() ? p.dignity_hi : p.dignity)}</td></tr>`).join("");
  const cur = r.dasha.current.map((p) => pl(p.lord)).join(" › ");
  const dashaRows = r.dasha.periods.map((p) => `<details ${r.dasha.current[0] && r.dasha.current[0].lord === p.lord && r.dasha.current[0].start === p.start ? "open" : ""}><summary><b>${esc(pl(p.lord))}</b> ${esc(p.start)} → ${esc(p.end)}</summary>
      <table>${(p.sub || []).map((s) => `<tr><td>${esc(pl(p.lord))}–${esc(pl(s.lord))}</td><td>${esc(s.start)}</td><td>${esc(s.end)}</td></tr>`).join("")}</table></details>`).join("");
  const yogas = r.yogas.length ? r.yogas.map((y) => `<p><b>${esc(hi() ? y.name_hi : y.name_en)}</b>: ${esc(hi() ? y.why_hi : y.why_en)} ${cite(y.rule)}</p>`).join("") : `<p class="muted">${esc(t("none_found"))}</p>`;
  const d = r.doshas, ss = d.sade_sati;
  const jp = r.janma_panchang;
  $("#k-out").innerHTML = `<div class="card"><div class="kv">
      <div><small>${esc(t("lagna"))}</small><b>${esc(signName(k.lagna.sign))}</b><small>${esc(k.lagna.degree_dms)}</small></div>
      <div><small>${esc(t("rashi"))}</small><b>${esc(signName(k.rashi.sign))}</b></div>
      <div><small>${esc(t("nakshatra"))}</small><b>${esc(hi() ? k.nakshatra.hi : k.nakshatra.en)}</b><small>पद ${k.nakshatra.pada} · ${esc(pl(k.nakshatra.lord))}</small></div>
      <div><small>${esc(t("janma"))}</small><b>${esc(hi() ? jp.tithi_hi : jp.tithi_en)}</b><small>${esc(hi() ? jp.vara_hi : jp.vara_en)} · ${esc(hi() ? jp.yoga_hi : jp.yoga_en)}</small></div>
      <div><small>${esc(t("dasha"))}</small><b>${esc(cur)}</b><small>${esc(t("now"))}</small></div></div></div>
    <div class="card"><div class="seg" id="k-style"><button data-s="north" class="${chartStyle === "north" ? "on" : ""}">उत्तर भारतीय</button><button data-s="south" class="${chartStyle === "south" ? "on" : ""}">दक्षिण भारतीय</button></div>
      <div class="seg" id="k-div"><button data-d="" class="${chartDiv === "" ? "on" : ""}">D1 लग्न</button><button data-d="_d9" class="${chartDiv === "_d9" ? "on" : ""}">D9 नवांश</button></div>
      <div class="charts" style="margin-top:10px">${svg}</div>
      <p class="muted">${esc(k.method)} · ${esc(k.ayanamsa.name)} ${esc(k.ayanamsa.dms)} ${cite("method-lahiri")}</p></div>
    <div class="card" style="overflow-x:auto"><h3>${esc(t("planets"))}</h3><table><tr><th></th><th>${esc(t("sign"))}</th><th>${esc(t("degree"))}</th><th>${esc(t("nakshatra"))}</th><th>${esc(t("house"))}</th><th></th></tr>${rows}</table></div>
    <div class="card"><h3>${esc(t("dasha"))}</h3>${dashaRows}<p class="muted">${cite("vimshottari")}</p></div>
    <div class="card"><h3>${esc(t("yogas"))}</h3>${yogas}</div>
    <div class="card"><h3>${esc(t("doshas"))}</h3>
      <p><b>${esc(t("manglik"))}</b>: ${d.manglik.manglik ? `<span class="warn">${esc(t("yes"))}</span>` : `<span class="good">${esc(t("no"))}</span>`}
        (${hi() ? "लग्न से" : "from Lagna"} ${d.manglik.from.lagna.house}, ${hi() ? "चंद्र से" : "from Moon"} ${d.manglik.from.moon.house})
        ${d.manglik.exceptions.map((e) => ` · ${esc(hi() ? e.hi : e.en)} ${cite(e.rule)}`).join("")} ${cite(d.manglik.rule)}</p>
      <p><b>${esc(t("kaal_sarp"))}</b>: ${d.kaal_sarp.present ? esc(hi() ? d.kaal_sarp.type_hi : d.kaal_sarp.type_en) : esc(t("no"))} ${cite(d.kaal_sarp.rule)}</p>
      <p><b>${esc(t("sade_sati"))}</b>: ${ss.active ? `<span class="warn">${esc(ss.phase_hi)}</span>` : esc(t("no"))}${ss.dhaiya ? (hi() ? " · ढैया चल रही है" : " · Dhaiya running") : ""}
        ${ss.current ? ` (${esc(ss.current.start)} → ${esc(ss.current.end || "")})` : ss.next ? ` · ${hi() ? "अगली" : "next"}: ${esc(ss.next.start)} → ${esc(ss.next.end || "")}` : ""} ${cite(ss.rule)}</p></div>
    <button class="go wide" id="k-ask">${esc(t("ask_about"))}</button>`;
  $$("#k-style button").forEach((b) => b.addEventListener("click", () => { chartStyle = b.dataset.s; renderKundli(); }));
  $$("#k-div button").forEach((b) => b.addEventListener("click", () => { chartDiv = b.dataset.d; renderKundli(); }));
  $("#k-ask").addEventListener("click", () => $('.tabs button[data-tab="ask"]').click());
}
rerenders.kundli = renderKundli;

// ---------- rashifal ----------
let rSign = 0, rPeriod = "daily", lastRashifal = null;
function renderSigns() {
  $("#r-signs").innerHTML = SIGNS_HI.map((_, i) => `<button data-i="${i}" class="${i === rSign ? "on" : ""}">${esc(signName(i))}</button>`).join("");
  $$("#r-signs button").forEach((b) => b.addEventListener("click", () => { rSign = +b.dataset.i; renderSigns(); loadRashifal(); }));
}
$$("#r-period button").forEach((b) => b.addEventListener("click", () => { rPeriod = b.dataset.p; $$("#r-period button").forEach((x) => x.classList.toggle("on", x === b)); loadRashifal(); }));
async function loadRashifal() {
  const out = $("#r-out"); busy(out);
  try { lastRashifal = await api(`/api/rashifal?sign=${rSign}&period=${rPeriod}`); renderRashifal(); } catch (e) { fail(out, e); }
}
function renderRashifal() {
  const r = lastRashifal; if (!r) return;
  const stars = "★".repeat(Math.round(r.stars)) + "☆".repeat(5 - Math.round(r.stars));
  const chapter = hi() ? "फलदीपिका, अध्याय 26" : "Phaladeepika, Adhyaya 26";
  const example = r.lines[0];
  const lines = r.lines.map((l) => `<p><span class="${l.favourable ? "good" : "warn"}">${l.favourable ? "▲" : "▼"}</span> <b>${esc(pl(l.planet))}</b> (${l.house}): ${esc(hi() ? l.hi : l.en)} ${cite(l.rule)}</p>`).join("");
  const days = r.good_days ? `<p><b>${esc(t("good_days"))}</b>: ${esc(r.good_days.join(", "))}</p><p><b>${esc(t("careful_days"))}</b>: ${esc(r.careful_days.join(", "))} ${cite(r.rule_days)}</p>` : "";
  const lucky = r.lucky ? `<p><b>${esc(t("lucky"))}</b>: ${r.lucky.number} · ${esc(hi() ? r.lucky.colour_hi : r.lucky.colour_en)} <small class="muted">(${hi() ? "परंपरागत संबंध" : r.lucky.note})</small></p>` : "";
  $("#r-out").innerHTML = `<div class="card"><h3>${esc(signName(rSign))} · ${esc(r.date || r.start + " → " + r.end)}</h3><div class="stars">${stars}</div>${lines}${days}${lucky}
    <p class="muted">${hi() ? "यह राशिफल आपकी चंद्र राशि से ग्रहों के वास्तविक गोचर पर आधारित है।" : "Based on the planets' real transits from your Moon sign."} ${example ? cite(example.rule, chapter + " · " + pl(example.planet)) : ""}</p></div>`;
}
rerenders.rashifal = renderRashifal;

// ---------- ask ----------
const EXAMPLES = { hi: ["मेरी साढ़ेसाती कब है?", "मेरी महादशा का फल क्या है?", "क्या मैं मांगलिक हूँ?", "मेरे कुंडली में कौन से योग हैं?"],
  en: ["Is Sade Sati running for me?", "What does my current Mahadasha mean?", "Am I Manglik?", "Which yogas are in my chart?"] };
function renderExamples() {
  const ex = hi() ? EXAMPLES.hi : EXAMPLES.en;
  $("#a-examples").innerHTML = ex.map((q) => `<button>${esc(q)}</button>`).join("");
  $$("#a-examples button").forEach((b) => b.addEventListener("click", () => ($("#a-q").value = b.textContent)));
}
function showChartNote() {
  $("#a-chart").textContent = lastBirth ? `${t("chart_for")} ${lastBirth.date} ${lastBirth.time} ${lastBirth.place || ""}` : t("no_chart");
}
$("#a-go").addEventListener("click", async () => {
  const q = $("#a-q").value.trim(); if (q.length < 2) return;
  const out = $("#a-out"); busy(out);
  answers.delete(out);
  try {
    const result = await api("/api/ask", { question: q, birth: lastBirth, lang: hi() ? "hi" : "en" });
    renderAsk(result, out);
  } catch (e) { fail(out, e); }
});

function renderAsk(r, out) {
  if (!r) return;
  answers.set(out, r);
  const supplied = new Set([...r.facts, ...r.sources].map((item) => item.id));
  const body = esc(r.answer).replace(/\[([A-Za-z0-9०-९:.\-]+)\]/g,
    (match, id) => supplied.has(id) ? cite(id) : match);
  const mode = r.mode === "no-source" ? t("no_source") : r.mode === "refused" ? t("refused") : r.mode.startsWith("llm") ? t("mode_llm") : t("mode_rule");
  const facts = out.id !== "a-out" ? "" : r.facts.map((f) => `<li>${cite(f.id)} ${esc(hi() ? f.hi : f.en)}</li>`).join("");
  const srcs = r.sources.map((s) => `<li>${cite(s.id)} ${reference(s)} ${level(s)}</li>`).join("");
  out.innerHTML = `<div class="card"><p class="answer">${body}</p><p class="muted">${esc(mode)}</p>
    ${facts ? `<h3>${hi() ? "कुंडली के तथ्य" : "Chart facts"}</h3><ul>${facts}</ul>` : ""}${srcs ? `<h3>${esc(t("sources"))}</h3><ul>${srcs}</ul>` : ""}</div>`;
}
rerenders.ask = () => renderAsk(answers.get($("#a-out")), $("#a-out"));

// ---------- gate and privacy ----------
const gate = $("#gate");
if (!localStorage.getItem("jv-18")) { gate.showModal(); }
$("#gate-ok").addEventListener("change", (e) => ($("#gate-go").disabled = !e.target.checked));
$("#gate-go").addEventListener("click", () => { localStorage.setItem("jv-18", "1"); gate.close(); });
gate.addEventListener("cancel", (e) => e.preventDefault());
$("#privacy-link").addEventListener("click", (e) => { e.preventDefault(); $("#privacy").showModal(); });
$("#privacy-close").addEventListener("click", () => $("#privacy").close());
$("#forget").addEventListener("click", () => { localStorage.removeItem("jv-birth"); lastBirth = null; $("#k-remember").checked = false; showChartNote(); $("#privacy").close(); });

applyLang();
loadPanchang();
