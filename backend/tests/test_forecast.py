import numpy as np
import pytest
from streetwater.forecast import percent, share


def test_never_certain():
    assert percent(1, 32) == 5 and percent(32, 32) == 95 and percent(16, 32) == 50
    assert share(0, 32).startswith("none") and share(32, 32).startswith("all") and share(8, 32) == "8 of 32 versions of the forecast (25%)"


def test_chance_is_the_share_of_versions(storm):
    f = storm.place("Low Road")[0]
    top = storm.roads[:, :, storm.city.streets["Low Road"]["stretches"]].max((1, 2)) * 2
    assert f["n"] == (top >= 10).sum() and f["many"] == 32


def test_deeper_and_earlier_is_never_more_likely(storm):
    for p in storm.city.names:
        n = [f["n"] for f in storm.place(p) if f["kind"] == "chance"]
        assert n == sorted(n, reverse=True) and storm.place(p, "15:20")[0]["n"] <= n[0]


def test_the_careful_route_keeps_off_the_low_road(storm):
    early = storm.route("St Mary's School", "Low Road", leave="14:00")["routes"]
    assert [x["which"] for x in early] == ["shortest"] and early[0]["n"] == 32      # there before the water
    r = storm.route("St Mary's School", "Low Road", leave="16:00")
    by = {x["which"]: x for x in r["routes"]}
    assert set(by) == {"shortest", "careful"} and by["careful"]["n"] >= by["shortest"]["n"] and by["careful"]["km"] >= by["shortest"]["km"]


def test_no_steps_in_a_wheelchair(city):
    walk, chair = (city.links[m] for m in ("walk", "wheelchair"))
    steps = set(np.flatnonzero(city.net["steps"]))
    assert steps & {e for out in walk for _, e in out} and not steps & {e for out in chair for _, e in out}


@pytest.mark.parametrize("typed,name", [("low road", "Low Road"), ("Low Rd", "Low Road"), ("elm tce", "Elm Terrace"), ("Newtown", "Newtown station"), ("st marys school", "St Mary's School"), ("Oak Avenu", "Oak Avenue")])
def test_find(city, typed, name):
    assert city.find(typed)[0] == name


def test_find_nothing(city):
    assert city.find("Gallows") == [] and city.find("") == []


def test_unnamed_sites_get_names(city):
    assert "substation near Station Road" in city.sites and "substation near Station Road (2)" in city.sites and "Newtown station" in city.sites
