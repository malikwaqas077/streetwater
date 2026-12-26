"""A made-up town of 6 by 5 streets with a low road through the middle, so that the tests need neither the real map nor the flood model."""
import json
import zlib

import numpy as np
import pytest
from streetwater.check import Checker
from streetwater.forecast import City, Forecast

EAST, NORTH = ["Low Road", "Mill Lane", "Church Street", "Bridge Street", "High Street"], ["Oak Avenue", "Elm Terrace", "Station Road", "Quay Street", "Park View", "Cross Villa Place No 3"]


def build(folder, members=32, times=30):
    at = np.array([[100 + 120 * i, 100 + 120 * j] for j in range(5) for i in range(6)], np.float32)
    names, edges = sorted(EAST + NORTH), []
    for j in range(5):
        edges += [(6 * j + i, 6 * j + i + 1, EAST[j]) for i in range(5)]
    for i in range(6):
        edges += [(6 * j + i, 6 * j + 6 + i, NORTH[i]) for j in range(4)]
    a, b = np.array([e[0] for e in edges]), np.array([e[1] for e in edges])
    name = np.array([names.index(e[2]) for e in edges])
    steps = np.array([e[2] == "Elm Terrace" for e in edges])
    np.savez(folder / "network.npz", at=at, a=a, b=b, m=np.full(len(edges), 120, np.float32), slope=np.zeros(len(edges), np.float32), foot=np.ones(len(edges), bool), car=~steps, one=np.zeros(len(edges), bool),
             steps=steps, off=np.zeros(len(edges), bool), name=name, owner=np.arange(len(edges)), mid=(at[a] + at[b]) / 2, line=np.stack([at[a], at[b]], 1).reshape(-1, 2), line_at=np.arange(len(edges) + 1) * 2)
    streets = [dict(name=n, x=float(((at[a] + at[b]) / 2)[name == k, 0].mean()), y=float(((at[a] + at[b]) / 2)[name == k, 1].mean()), stretches=np.flatnonzero(name == k).tolist()) for k, n in enumerate(names)]
    sites = [dict(kind="school", name="St Mary's School", x=220, y=110), dict(kind="care home", name="Hill House", x=600, y=560), dict(kind="substation", name="", x=330, y=335),
             dict(kind="substation", name="", x=350, y=335), dict(kind="Metro or rail station", name="Newtown", x=460, y=230)]
    (folder / "places.json").write_text(json.dumps(dict(names=names, streets=streets, sites=sites, width=800, height=700, east=0, north=700)))
    for s, size in (("monsoon", 90), ("shower", 40), ("wet", 9)):
        rng = np.random.default_rng(zlib.crc32(s.encode()))
        big, late = size * rng.lognormal(-0.2, 0.6, members), rng.integers(4, 10, members)
        rise = np.clip((np.arange(times)[None] - late[:, None]) / 4, 0, 1) * np.clip(1.6 - np.arange(times)[None] / 25, 0, 1)
        low = np.array([{"Low Road": 1.0, "Mill Lane": 0.55, "Church Street": 0.2}.get(e[2], 0.03) for e in edges])
        roads = np.clip(np.round(big[:, None, None] * rise[..., None] * low / 2), 0, 255).astype(np.uint8)
        at_site = np.clip(np.round(big[:, None, None] * rise[..., None] * np.array([1, 0, 0.5, 0.4, 0.2]) / 2), 0, 255).astype(np.uint8)
        shape = (700 // 4, 800 // 4)
        np.savez(folder / f"{s}.npz", roads=roads, sites=at_site, note=np.zeros((members, 4), np.float32), high=np.zeros((3, *shape), np.uint8), now=np.zeros((times, *shape), np.uint8))
    np.savez(folder / "after.npz", roads=roads[0], sites=at_site[0], high=np.zeros(shape, np.uint8), snaps=np.zeros((times, *shape), np.uint8))
    return folder


@pytest.fixture(scope="session")
def folder(tmp_path_factory):
    return build(tmp_path_factory.mktemp("town"))


@pytest.fixture(scope="session")
def city(folder):
    return City(folder)


@pytest.fixture(scope="session")
def storm(city, folder):
    return Forecast(city, "monsoon", folder)


@pytest.fixture(scope="session")
def checker(city):
    return Checker(city.names)


@pytest.fixture(scope="session")
def everything(city, folder):
    """Every fact the three forecasts can give in the town."""
    out = []
    for s in ("monsoon", "shower", "wet"):
        f = Forecast(city, s, folder)
        for p in city.names:
            out += f.place(p) + f.place(p, "16:00")
        for m in ("walk", "wheelchair", "car"):
            out += f.route("Oak Avenue", "Hill House", m)["facts"] + f.route("St Mary's School", "High Street", m, "15:30")["facts"]
        out += f.at_risk() + f.at_risk("substation", 30, "17:00") + f.worst()
    return [dict(x, id=f"F{i}") for i, x in enumerate(out)]
