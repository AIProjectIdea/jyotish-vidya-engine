"""Birth places without a geocoding service (no third party sees the user's birth place).

Major Indian cities, pilgrimage towns and a few cities abroad, to about 0.01° (well under what
changes a Lagna). Anything else: enter latitude, longitude and time zone by hand.
"""

from __future__ import annotations

import unicodedata

# (english, hindi, lat, lon, tz)
_IN = "Asia/Kolkata"
PLACES = [
    ("Delhi", "दिल्ली", 28.6139, 77.2090, _IN),
    ("Mumbai", "मुंबई", 19.0760, 72.8777, _IN),
    ("Kolkata", "कोलकाता", 22.5726, 88.3639, _IN),
    ("Chennai", "चेन्नई", 13.0827, 80.2707, _IN),
    ("Bengaluru", "बेंगलुरु", 12.9716, 77.5946, _IN),
    ("Hyderabad", "हैदराबाद", 17.3850, 78.4867, _IN),
    ("Ahmedabad", "अहमदाबाद", 23.0225, 72.5714, _IN),
    ("Pune", "पुणे", 18.5204, 73.8567, _IN),
    ("Jaipur", "जयपुर", 26.9124, 75.7873, _IN),
    ("Lucknow", "लखनऊ", 26.8467, 80.9462, _IN),
    ("Kanpur", "कानपुर", 26.4499, 80.3319, _IN),
    ("Nagpur", "नागपुर", 21.1458, 79.0882, _IN),
    ("Indore", "इंदौर", 22.7196, 75.8577, _IN),
    ("Bhopal", "भोपाल", 23.2599, 77.4126, _IN),
    ("Patna", "पटना", 25.5941, 85.1376, _IN),
    ("Varanasi", "वाराणसी", 25.3176, 82.9739, _IN),
    ("Prayagraj", "प्रयागराज", 25.4358, 81.8463, _IN),
    ("Agra", "आगरा", 27.1767, 78.0081, _IN),
    ("Mathura", "मथुरा", 27.4924, 77.6737, _IN),
    ("Ayodhya", "अयोध्या", 26.7922, 82.1998, _IN),
    ("Haridwar", "हरिद्वार", 29.9457, 78.1642, _IN),
    ("Rishikesh", "ऋषिकेश", 30.0869, 78.2676, _IN),
    ("Dehradun", "देहरादून", 30.3165, 78.0322, _IN),
    ("Chandigarh", "चंडीगढ़", 30.7333, 76.7794, _IN),
    ("Amritsar", "अमृतसर", 31.6340, 74.8723, _IN),
    ("Ludhiana", "लुधियाना", 30.9010, 75.8573, _IN),
    ("Jammu", "जम्मू", 32.7266, 74.8570, _IN),
    ("Srinagar", "श्रीनगर", 34.0837, 74.7973, _IN),
    ("Shimla", "शिमला", 31.1048, 77.1734, _IN),
    ("Ujjain", "उज्जैन", 23.1765, 75.7885, _IN),
    ("Gwalior", "ग्वालियर", 26.2183, 78.1828, _IN),
    ("Jabalpur", "जबलपुर", 23.1815, 79.9864, _IN),
    ("Raipur", "रायपुर", 21.2514, 81.6296, _IN),
    ("Ranchi", "रांची", 23.3441, 85.3096, _IN),
    ("Bhubaneswar", "भुवनेश्वर", 20.2961, 85.8245, _IN),
    ("Puri", "पुरी", 19.8135, 85.8312, _IN),
    ("Guwahati", "गुवाहाटी", 26.1445, 91.7362, _IN),
    ("Surat", "सूरत", 21.1702, 72.8311, _IN),
    ("Vadodara", "वडोदरा", 22.3072, 73.1812, _IN),
    ("Rajkot", "राजकोट", 22.3039, 70.8022, _IN),
    ("Dwarka", "द्वारका", 22.2394, 68.9678, _IN),
    ("Udaipur", "उदयपुर", 24.5854, 73.7125, _IN),
    ("Jodhpur", "जोधपुर", 26.2389, 73.0243, _IN),
    ("Ajmer", "अजमेर", 26.4499, 74.6399, _IN),
    ("Nashik", "नासिक", 19.9975, 73.7898, _IN),
    ("Aurangabad", "औरंगाबाद", 19.8762, 75.3433, _IN),
    ("Panaji", "पणजी", 15.4909, 73.8278, _IN),
    ("Mangaluru", "मंगलुरु", 12.9141, 74.8560, _IN),
    ("Mysuru", "मैसूर", 12.2958, 76.6394, _IN),
    ("Kochi", "कोच्चि", 9.9312, 76.2673, _IN),
    ("Thiruvananthapuram", "तिरुवनंतपुरम", 8.5241, 76.9366, _IN),
    ("Madurai", "मदुरै", 9.9252, 78.1198, _IN),
    ("Coimbatore", "कोयंबटूर", 11.0168, 76.9558, _IN),
    ("Visakhapatnam", "विशाखापत्तनम", 17.6868, 83.2185, _IN),
    ("Vijayawada", "विजयवाड़ा", 16.5062, 80.6480, _IN),
    ("Tirupati", "तिरुपति", 13.6288, 79.4192, _IN),
    ("Gorakhpur", "गोरखपुर", 26.7606, 83.3732, _IN),
    ("Meerut", "मेरठ", 28.9845, 77.7064, _IN),
    ("Noida", "नोएडा", 28.5355, 77.3910, _IN),
    ("Gurugram", "गुरुग्राम", 28.4595, 77.0266, _IN),
    ("Ghaziabad", "गाज़ियाबाद", 28.6692, 77.4538, _IN),
    ("Bareilly", "बरेली", 28.3670, 79.4304, _IN),
    ("Kathmandu", "काठमांडू", 27.7172, 85.3240, "Asia/Kathmandu"),
    ("Dubai", "दुबई", 25.2048, 55.2708, "Asia/Dubai"),
    ("Singapore", "सिंगापुर", 1.3521, 103.8198, "Asia/Singapore"),
    ("London", "लंदन", 51.5074, -0.1278, "Europe/London"),
    ("New York", "न्यूयॉर्क", 40.7128, -74.0060, "America/New_York"),
    ("Toronto", "टोरंटो", 43.6532, -79.3832, "America/Toronto"),
    ("Sydney", "सिडनी", -33.8688, 151.2093, "Australia/Sydney"),
]


def _norm(s: str) -> str:
    return unicodedata.normalize("NFC", s).casefold().strip()


def search(q: str, limit: int = 8) -> list[dict]:
    q = _norm(q)
    if not q:
        return []
    hits = [p for p in PLACES if _norm(p[0]).startswith(q) or _norm(p[1]).startswith(q)]
    hits += [p for p in PLACES if p not in hits and (q in _norm(p[0]) or q in _norm(p[1]))]
    return [{"name": p[0], "name_hi": p[1], "lat": p[2], "lon": p[3], "tz": p[4]} for p in hits[:limit]]


def at_coordinates(lat: float, lon: float) -> tuple[str, str]:
    for en, hi, y, x, _ in PLACES:
        if (lat, lon) == (y, x):
            return en, hi
    coords = f"{lat}, {lon}"
    return coords, coords
