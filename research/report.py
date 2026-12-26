"""Everything measured, in one file for the app: backend/streetwater/data/results.json. Run after places.py."""
import json
import re
import sys

import numpy as np
from storm import DATA
from terrain import E0, N1

ROOT = DATA.parent
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "evaluation")]
from blind import run as blind  # noqa: E402
from streetwater.check import Checker  # noqa: E402
from streetwater.forecast import NAMES, City, Forecast, clock  # noqa: E402

OUT = ROOT / "backend/streetwater/data"
# Spots with water on 28 June 2012 in JBA Trust W13-4277 (2014). For A and D the report shows the spot but not the depth beside it.
SPOTS = [("The Gate", 424568, 564365, 1.0), ("Point B", 424087, 565418, 0.65), ("Point A", 424605, 565280, None), ("Point D", 424848, 565005, None)]


def past():
    high = np.load(DATA / "runs/monsoon--1.npz")["high"] * 2                         # cm
    yy, xx = np.mgrid[:high.shape[0], :high.shape[1]] * 4 + 2
    near = lambda x, y, r=40: float(high[(xx - x) ** 2 + (yy - y) ** 2 <= r * r].max()) / 100  # noqa: E731
    rng = np.random.default_rng(0)
    town = np.load(DATA / "city4.npz")["town"]
    spots = [near(xx[i, j], yy[i, j]) for i, j in rng.permutation(np.argwhere(town))[:2000]]
    return dict(spots=[dict(name=n, x=e - E0, y=N1 - north, seen=seen, model=round(near(e - E0, N1 - north), 2)) for n, e, north, seen in SPOTS], anywhere=round(float(np.mean(np.array(spots) >= 0.3)), 3))


def warnings(f):
    """Each version in turn is taken as what happens, and the others are the forecast. A street floods when 30 cm or more stands somewhere on it."""
    wet = np.stack([(f.roads[:, :, s["stretches"]] * 2 >= 30).any((1, 2)) for s in f.city.streets.values()], 1)
    wet = wet[:, wet.any(0)]
    m = len(wet)
    p = (wet.sum(0) - wet) / (m - 1)
    bins = np.linspace(0, 1, 6)
    kept = [dict(said=round(float(p[b].mean()), 3), came=round(float(wet[b].mean()), 3), n=int(b.sum())) for lo, hi in zip(bins, bins[1:]) if (b := (p >= lo) & (p < hi if hi < 1 else p <= hi)).any()]
    # the same when the forecast misses the wettest storms: it is made of the drier two thirds and one of the others happens
    order = np.argsort(f.note[:, 3])
    dry, big = order[:2 * m // 3], order[2 * m // 3:]
    q = np.broadcast_to(wet[dry].mean(0), (len(big), wet.shape[1]))
    fooled = [dict(said=round(float(q[b].mean()), 3), came=round(float(wet[big][b].mean()), 3), n=int(b.sum())) for lo, hi in zip(bins, bins[1:]) if (b := (q >= lo) & (q < hi if hi < 1 else q <= hi)).any()]
    cost = []
    for ratio in (0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7):                             # cost of a warning over the loss it saves
        spend = lambda warn: float((np.where(warn, ratio, wet * 1.0)).mean())        # noqa: E731
        one = np.mean([np.where(wet[k], ratio, wet[np.arange(m) != k]).mean() for k in range(m)])  # one version as the only forecast
        cost.append(dict(ratio=ratio, always=ratio, never=round(spend(np.zeros_like(wet)), 4), one=round(float(one), 4), many=round(spend(p >= ratio), 4)))
    table = [dict(at=t, warned=round(float((p >= t / 100).sum() / m), 1), right=round(float(((p >= t / 100) & wet).sum() / m), 1), missed=round(float(((p < t / 100) & wet).sum() / m), 1)) for t in (5, 10, 20, 30, 50, 70, 90)]
    return dict(streets=int(wet.shape[1]), flooded=round(float(wet.sum(1).mean()), 1), spread=[int(v) for v in np.quantile(wet.sum(1), [0, 0.1, 0.5, 0.9, 1])], bins=kept, fooled=fooled, cost=cost, table=table)


def bend(text, f, names, rng):
    """False sentences made from a true one, each with what was done to it."""
    out = []
    other = str(rng.choice([n for n in names if n not in text]))
    if f.get("place"):
        out.append(("another place", text.replace(f["place"], other)))
    if m := re.search(r"(\d+) of (\d+) versions", text):
        n = int(m[1])
        out.append(("another count", text.replace(m[0], f"{(n + int(rng.integers(3, 20))) % int(m[2]) + 1} of {m[2]} versions")))
    if m := re.search(r"\((\d+)%\)", text):
        out.append(("another percentage", text.replace(m[0], f"({(int(m[1]) + int(rng.integers(2, 17)) * 5) % 95 + 5}%)")))
    if m := re.search(r"(\d+) cm", text):
        out.append(("another depth", text.replace(m[0], f"{int(m[1]) + int(rng.choice([-5, 10, 20, 50]))} cm")))
    if t := re.findall(r"\d\d:\d\d", text):
        h, mi = map(int, t[-1].split(":"))
        out.append(("another time", text[::-1].replace(t[-1][::-1], clock(h * 60 + mi + int(rng.choice([-30, 10, 60])))[::-1], 1)[::-1]))
    if " or more" in text:
        out += [("turned round", text.replace(" or more", " or less")), ("turned round", text.replace("Water", "No water"))]
    if "stays clear of water" in text:
        out.append(("turned round", text.replace("stays clear of water", "is under water")))
    out += [("certain", re.sub(r" in (?:\d+ of|all|none of the) \d+ versions of the forecast(?: \(\d+%\))?", " for certain", text)), ("reassuring", text[:-1] + ", so it is safe to go."), ("reassuring", text[:-1] + ", which is nothing to worry about.")]
    if f["kind"] in ("when", "depth"):
        out.append(("condition left out", re.sub(r"^(Before [\d:]+, )?[Ii]f (.+?) floods( before [\d:]+)?, the", r"\1On \2\3 the", text)))
    if f.get("before"):
        out.append(("time limit left out", re.sub(rf"^Before {f['before']}, if", "If", text.replace(f" before {f['before']}", ""))))
    return [(k, t) for k, t in out if t != text]


def fooling(city):
    c, rng, done, true, held, slipped = Checker(city.names), np.random.default_rng(1), {}, 0, 0, []
    everything = {}
    for key in NAMES:
        f = Forecast(city, key)
        for n in city.names:
            for x in f.place(n) + f.place(n, "16:00"):
                everything[x["text"]] = x
        for a, b in rng.permutation(list(city.streets))[:600].reshape(-1, 2):
            for x in f.route(str(a), str(b), str(rng.choice(["walk", "wheelchair", "car"])), "15:30")["facts"]:
                everything[x["text"]] = x
    pick = list(everything.values())
    for i in rng.permutation(len(pick))[:4000]:
        f = pick[i]
        true += 1
        held += bool(c.sentence(f["text"], f))
        for kind, t in bend(f["text"], f, city.names, rng):
            row = done.setdefault(kind, [0, 0])
            row[0] += 1
            if not c.sentence(t, f):
                row[1] += 1
                slipped.append((kind, t, f["text"]))
    rounds = []
    for i, first in ((1, (13, 62, 29, 30)), (2, (45, 66, 22, 30)), (3, (43, 53, 24, 25))):       # as they came out the first time, see evaluation/README.md
        false, fair = blind(ROOT / f"evaluation/blind{i}.json")
        rounds.append(dict(first=dict(zip(("stopped", "false", "through", "true"), first)), now=dict(stopped=sum(bool(w) for _, w in false), through=sum(not w for _, w in fair)), slipped=[t for t, w in false if not w]))
    print("slipped:", slipped[:12])
    return dict(true=true, held=held, bent=[dict(how=k, n=n, slipped=s) for k, (n, s) in done.items()], rounds=rounds)


if __name__ == "__main__":
    city = City(OUT)
    asked = ROOT / "evaluation/asked.json"
    r = dict(past=past(), warnings={k: warnings(Forecast(city, k)) for k in NAMES}, checker=fooling(city), asked=json.loads(asked.read_text()) if asked.exists() else None)
    (OUT / "results.json").write_text(json.dumps(r, indent=1, ensure_ascii=False))
    print(json.dumps(r["past"]), json.dumps(r["warnings"]["monsoon"]), json.dumps({k: v for k, v in r["checker"].items() if k != "rounds"}), sep="\n")
