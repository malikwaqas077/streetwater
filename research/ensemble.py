"""Many versions of one afternoon: how much it rains, when, where, and how well the sewers cope. python ensemble.py [processes]
Each member goes to data/runs/<scenario>-<member>.npz, so the script can be stopped and started again."""
import multiprocessing as mp
import os
import sys

import cv2
import numpy as np
from storm import DATA, RAIN, STEP, run

START, HOURS, MEMBERS = 14, 5, 32                                                   # the clock at the start, hours, members of each forecast
SCENARIOS = {
    "monsoon": dict(name="A storm like 28 June 2012", amount=1.0, spread=0.30, miss=0.0, seed=1),
    "shower": dict(name="A heavy shower that may miss the city", amount=0.75, spread=0.45, miss=0.45, seed=2),
    "wet": dict(name="An ordinary wet afternoon", amount=0.35, spread=0.30, miss=0.0, seed=3),
}


def smooth(rng, shape, size):
    """A random field with mean 0 and spread 1 that changes over `size` cells."""
    f = cv2.GaussianBlur(rng.normal(0, 1, (shape[0] + 6 * size, shape[1] + 6 * size)).astype(np.float32), (0, 0), size)[3 * size:-3 * size, 3 * size:-3 * size]
    return f / f.std() if f.std() > 0 else f


def member(scenario, m):
    """What is not known when the forecast is made. m = -1: the storm as recorded in 2012, with the settings of the national method."""
    if m < 0:
        return dict(rain=np.r_[0, 0, 0, RAIN], drain=12.0, town=0.7, green=0.35, field=1.0, note=dict(amount=1.0, late=0))
    s, rng = SCENARIOS[scenario], np.random.default_rng([SCENARIOS[scenario]["seed"], m])
    amount = s["amount"] * float(np.exp(rng.normal(-s["spread"] ** 2 / 2, s["spread"])))
    if rng.random() < s["miss"]:
        amount *= 0.12
    late = int(np.clip(round(rng.normal(0, 1.4)), -3, 4))                           # quarters of an hour
    mix = rng.uniform(0, 0.5)                                                       # 0: one sharp burst as in 2012, 1: spread evenly
    shape = (1 - mix) * RAIN + mix * RAIN.mean()
    rain = np.r_[np.zeros(3 + late), shape * amount]
    return dict(rain=rain, drain=float(rng.uniform(5, 15)), town=float(rng.uniform(0.6, 0.8)), green=float(rng.uniform(0.2, 0.5)), field=None, rng=rng, note=dict(amount=round(amount, 3), late=late))


def one(job):
    scenario, m = job
    to = DATA / f"runs/{scenario}-{m}.npz"
    if to.exists():
        return
    k = member(scenario, m)
    rng, note = k.pop("rng", None), k.pop("note")
    if rng is not None:
        k["field"] = np.exp(0.2 * smooth(rng, (825, 1050), 375) - 0.02)             # changes over about 1.5 km
    _, r = run(4, hours=HOURS, **k)
    small = lambda a: np.clip(np.round(a * 50), 0, 255).astype(np.uint8)            # noqa: E731  steps of 2 cm, up to 5.1 m
    part = to.with_suffix(f".{os.getpid()}.npz")
    np.savez_compressed(part, high=small(r["high"]), snaps=small(r["snaps"]), rain=k["rain"], **note, drain=k["drain"])
    part.rename(to)
    print(scenario, m, note, "drain", round(k["drain"], 1), "steps", r["steps"], "cells over 30 cm", int((r["high"] > 0.3).sum()), flush=True)


if __name__ == "__main__":
    (DATA / "runs").mkdir(exist_ok=True)
    jobs = [("monsoon", -1)] + [(s, m) for m in range(MEMBERS) for s in SCENARIOS]
    with mp.get_context("spawn").Pool(int(sys.argv[1]) if sys.argv[1:] else 4) as p:
        list(p.imap_unordered(one, jobs))
    print("STEP", STEP, "done")
