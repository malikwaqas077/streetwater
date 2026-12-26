"""Raw downloads to one grid: ground, buildings, roads, surfaces. Writes data/city.npz and data/places.json. Follows the national surface water method
where I could: 2 m cells or larger, buildings raised 0.3 m, roads lowered 0.125 m, 70% runoff and 12 mm/h into the sewers in built-up areas."""
import json
import pathlib
import sys

import cv2
import numpy as np
import tifffile
from pyproj import Transformer, network

DATA = pathlib.Path(__file__).parents[1] / "data"
E0, N0, E1, N1 = 421400, 563300, 425600, 566600                                     # National Grid, metres
network.set_network_enabled(True)                                                   # the Ordnance Survey's grid correction, about 0.1 m
TO = Transformer.from_crs(4326, 27700, always_xy=True)
WIDTH = dict(motorway=11, trunk=10, primary=9, secondary=8, tertiary=7, unclassified=6, residential=6, living_street=5, service=4, pedestrian=6, motorway_link=6, trunk_link=6, primary_link=6,
             secondary_link=6, tertiary_link=6, busway=6)


def mosaic():
    a = np.full((4000, 5000), np.nan, np.float32)
    for e in range(421, 426):
        for n in range(563, 567):
            t = tifffile.imread(DATA / f"raw/dtm_{e}_{n}.tif")
            a[(566 - n) * 1000:(567 - n) * 1000, (e - 421) * 1000:(e - 420) * 1000] = np.where(t < -50, np.nan, t)
    return a[567000 - N1:567000 - N0, E0 - 421000:E1 - 421000]                      # north at the top


def points(g):
    e, n = TO.transform([p["lon"] for p in g], [p["lat"] for p in g])
    return np.c_[np.array(e) - E0, N1 - np.array(n)]                                # metres right and down from the corner


def shapes(osm):
    roads, buildings = [], []
    for x in osm:
        t = x.get("tags", {})
        if "building" in t:
            rings = [x["geometry"]] if x["type"] == "way" and "geometry" in x else [m["geometry"] for m in x.get("members", []) if m.get("role") == "outer" and "geometry" in m]
            buildings += [(x, points(r)) for r in rings if len(r) > 2]
        elif x["type"] == "way" and "highway" in t and "geometry" in x:
            roads.append((x, points(x["geometry"])))
    return roads, buildings


def paint(shape, dx, items, kind):
    m = np.zeros(shape, np.uint8)
    for x, p in items:
        q = np.round(p / dx * 16 - 8).astype(np.int32)
        if kind == "area":
            cv2.fillPoly(m, [q], 1, shift=4)
        else:
            cv2.polylines(m, [q], False, 1, max(1, round(WIDTH.get(x["tags"]["highway"], 0) / dx)), shift=4)
    return m > 0


def main(dx):
    ground = mosaic()
    print("holes", np.isnan(ground).mean())
    if np.isnan(ground).any():
        ground = cv2.inpaint(np.nan_to_num(ground, nan=0), np.isnan(ground).astype(np.uint8), 3, cv2.INPAINT_NS)
    osm = json.loads((DATA / "raw/osm.json").read_text())["elements"]
    roads, buildings = shapes(osm)
    cars = [(x, p) for x, p in roads if x["tags"]["highway"] in WIDTH and x["tags"].get("tunnel") not in ("yes", "building_passage") and not x["tags"].get("bridge")]
    shape = (ground.shape[0] // dx, ground.shape[1] // dx)
    z = ground[:shape[0] * dx, :shape[1] * dx].reshape(shape[0], dx, shape[1], dx).mean((1, 3))
    built, road = paint(shape, dx, buildings, "area"), paint(shape, dx, cars, "line")
    town = cv2.GaussianBlur((built | road).astype(np.float32), (0, 0), 60 / dx) > 0.18  # built-up blocks, as against the Town Moor and Leazes Park
    river = z < 2.6
    n, lab, stats, _ = cv2.connectedComponentsWithStats(river.astype(np.uint8))
    river = lab == 1 + stats[1:, 4].argmax()
    print("grid", shape, "built", built.mean(), "road", road.mean(), "town", town.mean(), "river", river.mean(), "heights", z.min(), z.max())
    np.savez_compressed(DATA / f"city{dx}.npz", ground=z, built=built, road=road, town=town, river=river)
    return z, built, road, town, river


if __name__ == "__main__":
    for d in map(int, sys.argv[1:] or ["4", "2"]):
        main(d)
