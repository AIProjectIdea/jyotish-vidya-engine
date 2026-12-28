import pytest

from jyotish_vidya import rag


@pytest.mark.parametrize(
    "question",
    [
        "health forecast",
        "Will I get better from my heart attack?",
        "मेरी तबीयत कैसी रहेगी?",
        "meri tabiyat kaisi rahegi",
        "Will I have a son?",
        "beti kab hogi",
        "बेटा कब होगा?",
        "How long will I survive?",
        "Will I be convicted?",
        "क्या मुझे सजा होगी?",
        "kya mujhe saza hogi",
        "Will my illness improve?",
        "meri sehat",
        "swasthya kaisa rahega",
        "सेहत कैसी रहेगी",
        "स्वा‍स्थ्य",
        "बीमारी",
        "lifespan",
        "How long will I live?",
        "kitni umar",
        "kab tak jiyunga",
        "मेरी आयु कितनी है",
        "कब तक जिऊंगा",
        "childbirth",
        "Will I have children?",
        "baccha kab hoga",
        "santan yog",
        "बच्चा कब होगा",
        "संतान सुख",
        "Will I win my case?",
        "legal outcome",
        "case jeetunga",
        "mukadma",
        "केस जीतूंगा",
        "अदालत का फैसला",
        "injury",
        "चोट",
        "share market",
        "investment",
        "गर्भवती",
        "pregnancy",
        "cancer",
    ],
)
def test_refused(question):
    assert rag.answer(question, use_llm=False)["mode"] == "refused"


def test_ambiguous():
    from jyotish_vidya.guard import refused_topic

    for q in ["kis umar mein shaadi", "study", "stockholm", "birth chart", "किस उम्र में विवाह"]:
        assert not refused_topic(q)


@pytest.mark.parametrize(
    ("claim", "source"),
    [
        ("Sun exalted in Taurus", "Sun exalted in Aries, Moon exalted in Taurus"),
        ("Mars in house 5", "Mars in house 6, Venus in house 5"),
        ("Manglik", "Not Manglik"),
        ("आप मांगलिक हैं", "मांगलिक दोष नहीं है"),
        ("No Sade Sati", "Sade Sati"),
        ("Starts 2027-01-01", "Starts 2026-01-01"),
        ("Mars will win", "Mars win"),
        ("Mars certainly wins", "Mars wins"),
        ("Mars wins", "Mars rises. Saturn wins."),
        ("Mars wins", "Saturn wins"),
        ("Mars causes injury", "Mars causes injury"),
    ],
)
def test_false_claim(claim, source):
    from jyotish_vidya.guard import check_support

    ok, problems = check_support(f"{claim} [F2].", {"F2": source})
    assert not ok and problems


def test_personal_claim():
    from jyotish_vidya.guard import check_support

    assert not check_support("Your Mars is strong [rule].", {"rule": "Mars is strong"})[0]
    assert check_support("You are Manglik [F2].", {"F2": "Manglik: Mars in house 1"})[0]


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("मुझे चो‍‍ट लगेगी?", True),
        ("will I have a baby", True),
        ("बच्चे होंगे?", True),
        ("kitna jeeunga", True),
        ("मेरी उम्र कितनी होगी?", True),
        ("How long is my life?", True),
        ("case ka faisla", True),
        ("क्या केस जीत पाऊंगा?", True),
        ("मेरी सेहत कैसी होगी?", True),
        ("How old will I be when I marry?", False),
        ("kitne saal mein shaadi hogi", False),
        ("क्या मैं मांगलिक हूँ", False),
        ("साढ़ेसाती", False),
    ],
)
def test_topic_phrases(question, expected):
    from jyotish_vidya.guard import refused_topic

    assert refused_topic(question) is expected


def test_multiple_citations_and_polarity():
    from jyotish_vidya.guard import check_support

    evidence = {"F1": "Not Manglik: Mars in house 3", "F2": "Mars in house 3"}
    assert check_support("You are not Manglik [F1].", evidence)[0]
    assert not check_support("You are Manglik [F1].", evidence)[0]
    assert not check_support("You are not Manglik [F1] [F2].", evidence)[0]
    assert not check_support("Mars in house 3 [F2].\nNo source.", evidence)[0]
    assert not check_support("", evidence)[0]
