"""The storm of 28 June 2012 in Newcastle and the settings of the city, shared by the scripts."""
import pathlib

import numpy as np
from solver import flood

DATA = pathlib.Path(__file__).parents[1] / "data"
STEP = 900
# mm in each quarter of an hour, read off the chart in JBA Trust W13-4277 (2014). The first quarter ends at 15:00.
RAIN = np.array([2.6, 18.7, 4.0, 0.4, 6.0, 6.3, 4.9, 2.1, 0.7, 0.3])


def city(dx):
    c = np.load(DATA / f"city{dx}.npz")
    z = c["ground"].astype(np.float32).copy()
    z[c["road"] & ~c["built"]] -= 0.125
    z[c["built"]] += 0.3
    rough = np.where(c["built"], 0.3, np.where(c["road"], 0.02, np.where(c["town"], 0.05, 0.1))).astype(np.float32)
    return c, z, rough


def run(dx, rain=RAIN, drain=12.0, town=0.7, green=0.35, hours=4.0, field=1.0, **k):
    c, z, rough = city(dx)
    return c, flood(z, dx, np.asarray(rain) * 4, STEP, hours * 3600, rough=rough, runoff=np.where(c["town"], town, green), drain=drain, sink=c["river"], field=field, **k)
