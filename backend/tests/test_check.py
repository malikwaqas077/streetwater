import pytest


def test_every_plain_sentence_passes(checker, everything):
    assert len(everything) > 200 and {f["kind"] for f in everything} == {"chance", "when", "depth", "route", "length", "block", "count"}
    wrong = [(f["text"], w) for f in everything if (w := checker.sentence(f["text"], f))]
    assert not wrong, wrong[:8]


CHANCE = dict(id="F1", kind="chance", place="Low Road", n=26, many=32, limit=10, before=None)
DEEP = dict(id="F2", kind="chance", place="Low Road", n=6, many=32, limit=30, before=None)
WHEN = dict(id="F3", kind="when", place="Low Road", n=26, many=32, limit=10, times=["15:00", "15:40"])
ROUTE = dict(id="F4", kind="route", place="Oak Avenue", to="Hill House", mode="walk", which="careful", n=24, many=32, limit=10, km=1.2, minutes=15, leave="15:00", via=["High Street"])
EARLY = dict(CHANCE, id="F5", before="16:00")
NONE = dict(CHANCE, id="F6", n=0)
BOOK = {f["id"]: f for f in (CHANCE, DEEP, WHEN, ROUTE, EARLY, NONE)}

GOOD = [
    ("Low Road is likely to flood.", "F1"), ("There is an 80% chance of water 10 cm deep or more on Low Road.", "F1"), ("Low Road floods in 26 of the 32 versions of the forecast.", "F1"),
    ("Water 30 cm deep or more on Low Road is unlikely, at 20%.", "F2"), ("Low Road could see water of 30 cm or more, in 6 of 32 versions.", "F2"),
    ("If Low Road floods, that is most likely between 15:00 and 15:40.", "F3"), ("The more careful route from Oak Avenue to Hill House stays clear of flood water in 24 of 32 versions.", "F4"),
    ("The more careful route from Oak Avenue to Hill House, by High Street, is likely to stay clear of water 10 cm deep if you leave at 15:00.", "F4"),
    ("Low Road is likely to flood before 16:00.", "F5"), ("Low Road floods in none of the 32 versions of the forecast.", "F6"), ("I cannot answer that from this forecast.", None),
]
BAD = [
    ("Low Road will flood.", "F1", "not certain"), ("Low Road is unlikely to flood.", "F1", "does not fit"), ("There is an 85% chance of flooding on Low Road.", "F1", "85%"), ("Mill Lane is likely to flood.", "F1", "Mill Lane"),
    ("Low Road is safe.", "F1", "safe"), ("Water 30 cm deep or more is likely on Low Road.", "F1", "30 cm"), ("Low Road has a 20% chance of flooding.", "F2", "leaves out the depth"), ("Low Road floods.", "F1", "leaves out the chance"),
    ("Low Road has an 80% chance of staying dry.", "F1", "says how often it floods"), ("Water on Low Road is likely to stay below 10 cm.", "F1", "or more"), ("If Low Road floods, that is most likely between 15:00 and 15:50.", "F3", "between 15:00 and 15:40"),
    ("Low Road is most likely to flood between 15:00 and 15:40.", "F3", "only if"), ("Low Road is likely to flood.", "F5", "before 16:00"), ("The shortest route from Oak Avenue to Hill House is likely to stay clear.", "F4", "more careful"),
    ("The more careful route from Oak Avenue to Hill House is likely to be blocked.", "F4", "blocked"), ("Low Road is likely to flood by about three o'clock.", "F1", "three"), ("Gallows Hill Road is likely to flood like Low Road.", "F1", "gallows"),
    ("Low Road is likely to flood.", None, "without a fact"), ("The flood is over.", None, "without a fact"), ("You can walk there.", None, "without a fact"), ("Low Road is likely to flood.", "F9", "no fact F9"),
    ("Low Road floods in 6 of 32 versions.", "F1", "6"), ("Low Road is likely to flood. Mill Lane stays dry.", "F1", "one plain sentence"), ("Low Road might flood.", "F1", "does not fit"), ("Low Road is likely to flood with waist deep water.", "F1", "waist"),
    ("Low Road floods in all 32 versions.", "F1", "all"), ("Water of 1 metre is likely on Low Road.", "F1", "metre"),
]


@pytest.mark.parametrize("text,fact", GOOD)
def test_good(checker, text, fact):
    assert checker.answer([dict(text=text, fact=fact)], list(BOOK.values()))[0]["wrong"] == []


@pytest.mark.parametrize("text,fact,why", BAD)
def test_bad(checker, text, fact, why):
    wrong = checker.answer([dict(text=text, fact=fact)], list(BOOK.values()))[0]["wrong"]
    assert wrong and why.lower() in " ".join(wrong).lower(), wrong


def test_it_stands_for_the_sentence_before(checker):
    a = checker.answer([dict(text="Low Road is likely to flood.", fact="F1"), dict(text="If it floods, that is most often between 15:00 and 15:40.", fact="F3")], list(BOOK.values()))
    assert not a[1]["wrong"]
    b = checker.answer([dict(text="If it floods, that is most often between 15:00 and 15:40.", fact="F3")], list(BOOK.values()))
    assert b[0]["wrong"] == ["does not name Low Road"]


def test_a_time_limit_belongs_in_every_sentence(storm, checker):
    """Found by reading the model's answers: the depth before 15:00 was told as if it were the depth of the whole afternoon."""
    facts = [f for t in ("15:20", "15:40", "16:00") for f in storm.place("Low Road", t) if f["kind"] in ("when", "depth") and f["before"]]
    assert facts
    for f in facts:
        assert not checker.sentence(f["text"], f)
        assert checker.sentence(f["text"].replace(f" before {f['before']}", "").replace(f"Before {f['before']}, if", "If"), f)
