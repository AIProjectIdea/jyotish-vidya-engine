import itertools

import pytest

from jyotish_vidya import matching
from jyotish_vidya.constants import GANA_POINTS, MAHAVAIRA, NAK_SPAN, VASHYA_POINTS, YONI_ANIMALS, YONI_POINTS


def moon(nak: int, into: float = 0.5) -> float:
    return (nak + into) * NAK_SPAN


def test_yoni_table_is_symmetric_and_zero_only_for_mahavaira():
    enemies = {frozenset(p) for p in MAHAVAIRA}
    for a, b in itertools.product(YONI_ANIMALS, repeat=2):
        assert YONI_POINTS[a][b] == YONI_POINTS[b][a]
        assert (YONI_POINTS[a][b] == 0) == (frozenset((a, b)) in enemies), (a, b)
        assert (YONI_POINTS[a][b] == 4) == (a == b), (a, b)


def test_gana_and_vashya_tables():
    assert GANA_POINTS["deva"]["deva"] == 6 and GANA_POINTS["deva"]["rakshasa"] == 0
    assert all(VASHYA_POINTS[g][g] == 2 for g in VASHYA_POINTS)


def test_every_pair_scores_within_limits():
    for b, g in itertools.product(range(27), repeat=2):
        r = matching.ashtakoota(moon(b), moon(g))
        assert 0 <= r["total"] <= 36
        for name, v in r["kootas"].items():
            assert 0 <= v["points"] <= v["max"] == matching.MAX[name]
            assert v["rule"].startswith("koota-")


def test_same_nakshatra():
    r = matching.ashtakoota(moon(3), moon(3))  # Rohini and Rohini
    k = r["kootas"]
    assert k["nadi"]["points"] == 0 and k["bhakoot"]["points"] == 7 and k["yoni"]["points"] == 4
    assert k["gana"]["points"] == 6 and k["graha_maitri"]["points"] == 5


def test_known_pair():
    # Ashwini bride, Bharani groom: Aries both, horse/elephant yoni, Deva/Manushya gana.
    r = matching.ashtakoota(moon(0), moon(1))
    k = r["kootas"]
    assert k["bhakoot"]["points"] == 7
    assert k["yoni"]["points"] == YONI_POINTS["horse"]["elephant"]
    assert k["nadi"]["points"] == 8  # Adi and Madhya
    assert k["gana"]["points"] == GANA_POINTS["deva"]["manushya"]


@pytest.mark.parametrize("dist", [2, 5, 6, 8, 9, 12])
def test_bhakoot_bad_relations(dist):
    r = matching.ashtakoota(15.0, (dist - 1) * 30 + 15.0)
    assert r["kootas"]["bhakoot"]["points"] == 0


def test_verdict_bands():
    totals = {matching.ashtakoota(moon(b), moon(g))["verdict_en"] for b in range(27) for g in range(27)}
    assert {"Not recommended", "Acceptable", "Very good"} <= totals


def test_match_adds_manglik(chart_1990):
    r = matching.match(chart_1990, chart_1990)
    assert r["manglik"]["balanced"] and r["kootas"]["nadi"]["points"] == 0


def test_different_padas_do_not_cancel_same_sign_same_nakshatra():
    pair = matching.ashtakoota(1, 5)
    assert (pair["bride"]["pada"], pair["groom"]["pada"]) == (1, 2)
    assert pair["kootas"]["nadi"]["points"] == 0
    assert not pair["notes"]
