"""Streets, sites and the route network, and how deep the water gets at each in every member. Writes backend/streetwater/data/."""
import json
from collections import defaultdict

import cv2
import numpy as np
from ensemble import MEMBERS, SCENARIOS
from storm import DATA
from terrain import E0, N1, WIDTH, points, shapes

OUT = DATA.parent / "backend/streetwater/data"
DX, CHUNK = 4, 25                                                                   # m
WALK = {"footway", "path", "steps", "pedestrian", "cycleway", "living_street", "residential", "service", "unclassified", "tertiary", "secondary", "primary", "trunk", "tertiary_link",
        "secondary_link", "primary_link", "corridor", "track", "busway", "bridleway"}
SITES = {"hospital": "hospital", "clinic": "health centre", "doctors": "health centre", "school": "school", "kindergarten": "nursery", "college": "college", "nursing_home": "care home",
         "fire_station": "fire station", "police": "police station", "ambulance_station": "ambulance station", "pharmacy": "pharmacy", "community_centre": "community centre"}

def roads(osm, shape):
    """Every highway way is cut where ways meet and then into stretches of about 25 m."""
    ways = [(x, p) for x, p in shapes(osm)[0] if x["tags"]["highway"] in WALK | set(WIDTH) and x["tags"].get("indoor") != "yes" and x["tags"].get("area") != "yes"]
    inside = lambda p: (p[:, 0] > 8) & (p[:, 1] > 8) & (p[:, 0] < shape[1] * DX - 8) & (p[:, 1] < shape[0] * DX - 8)  # noqa: E731
    count = defaultdict(int)
    for x, _ in ways:
        for n in x["nodes"]:
            count[n] += 1
        count[x["nodes"][0]] += 1
        count[x["nodes"][-1]] += 1
    nodes, at, edges, lines = {}, [], [], []
    for x, p in ways:
        ok, t, start = inside(p), x["tags"], 0
        for i in range(1, len(p)):
            if count[x["nodes"][i]] < 2 and i < len(p) - 1:
                continue
            q = p[start:i + 1]
            if ok[start:i + 1].all():
                ends = []
                for j in (start, i):
                    n = x["nodes"][j]
                    if n not in nodes:
                        nodes[n] = len(at)
                        at.append(p[j])
                    ends.append(nodes[n])
                step = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
                if step[-1] > 0:
                    off = "bridge" if t.get("bridge") not in (None, "no") else "tunnel" if t.get("tunnel") not in (None, "no") else ""
                    edges.append(dict(a=ends[0], b=ends[1], m=float(step[-1]), kind=t["highway"], name=t.get("name", ""), off=off, foot=t.get("foot") not in ("no", "private") and t.get("access") not in ("private", "no") and t["highway"] in WALK,
                                      car=t["highway"] in WIDTH and t["highway"] not in ("pedestrian", "busway") and t.get("access") not in ("private", "no") and t.get("motor_vehicle") not in ("no", "private", "destination"),
                                      one=t.get("oneway") == "yes" or t["highway"] in ("motorway", "motorway_link")))
                    lines.append((q, step))
            start = i
    return np.array(at), edges, lines

def stretches(edges, lines, shape):
    """Cells of each stretch. Bridges get none: the ground below them is what the terrain shows."""
    cells, owner, mid = [], [], []
    for n, (e, (q, step)) in enumerate(zip(edges, lines)):
        k = max(1, round(step[-1] / CHUNK))
        for c in range(k):
            d = np.linspace(step[-1] * c / k, step[-1] * (c + 1) / k, 9)
            x, y = np.interp(d, step, q[:, 0]), np.interp(d, step, q[:, 1])
            i, j = (y / DX).astype(int), (x / DX).astype(int)
            cells.append(np.unique(i * shape[1] + j) if e["off"] != "bridge" else np.array([], int))
            owner.append(n)
            mid.append((x[4], y[4]))
    return cells, np.array(owner), np.array(mid)

def sites(osm, built, shape):
    found = []
    for x in osm:
        t = x.get("tags", {})
        kind = SITES.get(t.get("amenity")) or ("care home" if t.get("social_facility") in ("nursing_home", "assisted_living", "group_home") else None) or \
            ("substation" if t.get("power") == "substation" else None) or ("Metro or rail station" if t.get("railway") == "station" else None) or ("supermarket" if t.get("shop") == "supermarket" else None)
        if not kind:
            continue
        g = [dict(lat=x["lat"], lon=x["lon"])] if x["type"] == "node" else x.get("geometry") or [p for m in x.get("members", []) if m.get("role") == "outer" for p in m.get("geometry", [])]
        if not g:
            continue
        p = points(g)
        if (p < 20).any() or (p[:, 0] > shape[1] * DX - 20).any() or (p[:, 1] > shape[0] * DX - 20).any():
            continue
        m = np.zeros(shape, np.uint8)
        q = np.round(p / DX).astype(np.int32)
        cv2.fillPoly(m, [q], 1) if len(p) > 2 else cv2.circle(m, tuple(int(v) for v in q[0]), 4, 1, -1)
        if len(p) > 2 and m.sum() > 900:                                            # grounds, for example a hospital: only the buildings on them
            m = (m > 0) & built if ((m > 0) & built).any() else m > 0
        ring = (cv2.dilate(np.asarray(m, np.uint8), np.ones((3, 3), np.uint8)) > 0) & ~built
        c = np.flatnonzero(ring)
        name = t.get("name") or t.get("operator") or ""
        if len(c) and (name or kind == "substation"):
            found.append(dict(kind=kind, name=name, x=round(float(p[:, 0].mean()), 1), y=round(float(p[:, 1].mean()), 1), cells=c))
    seen, out = set(), []
    for s in found:
        key = (s["name"] or f"{s['x']:.0f},{s['y']:.0f}", s["kind"])
        if key not in seen:
            seen.add(key)
            out.append(s)
    return out

def middle(flat, cells):
    """Median depth over the cells of each stretch, so that one odd cell does not flood a street. flat: times by cells."""
    out = np.zeros((flat.shape[0], len(cells)), np.uint8)
    sizes = np.array([len(c) for c in cells])
    for s in np.unique(sizes[sizes > 0]):
        w = np.flatnonzero(sizes == s)
        out[:, w] = np.median(flat[:, np.stack([cells[i] for i in w])], axis=2)
    return out

def main():
    city = np.load(DATA / "city4.npz")
    z, built = city["ground"], city["built"]
    osm = json.loads((DATA / "raw/osm.json").read_text())["elements"]
    at, edges, lines = roads(osm, z.shape)
    cells, owner, mid = stretches(edges, lines, z.shape)
    place = sites(osm, built, z.shape)
    print(len(at), "nodes", len(edges), "edges", len(cells), "stretches", len(place), "sites", dict(zip(*np.unique([p["kind"] for p in place], return_counts=True))))
    height = z[np.clip((at[:, 1] / DX).astype(int), 0, z.shape[0] - 1), np.clip((at[:, 0] / DX).astype(int), 0, z.shape[1] - 1)]
    slope = np.array([abs(height[e["a"]] - height[e["b"]]) / max(e["m"], 8) for e in edges])
    names = sorted({e["name"] for e in edges if e["name"]})
    streets = []
    for n in names:
        s = np.flatnonzero([edges[o]["name"] == n for o in range(len(edges))])
        c = np.flatnonzero(np.isin(owner, s))
        good = [i for i in c if len(cells[i])]
        if good:
            streets.append(dict(name=n, x=round(float(np.median(mid[good, 0])), 1), y=round(float(np.median(mid[good, 1])), 1), stretches=[int(i) for i in good]))
    np.savez_compressed(OUT / "network.npz", at=at.astype(np.float32), a=[e["a"] for e in edges], b=[e["b"] for e in edges], m=np.array([e["m"] for e in edges], np.float32),
                        slope=slope.astype(np.float32), foot=[e["foot"] for e in edges], car=[e["car"] for e in edges], one=[e["one"] for e in edges], steps=[e["kind"] == "steps" for e in edges],
                        off=[bool(e["off"]) for e in edges], name=[names.index(e["name"]) if e["name"] else -1 for e in edges], owner=owner, mid=mid.astype(np.float32),
                        line=np.concatenate([q for q, _ in lines]).astype(np.float32), line_at=np.cumsum([0] + [len(q) for q, _ in lines]))
    (OUT / "places.json").write_text(json.dumps(dict(names=names, streets=streets, sites=[{k: v for k, v in p.items() if k != "cells"} for p in place], width=z.shape[1] * DX, height=z.shape[0] * DX, east=E0, north=N1)))
    ring = [p["cells"] for p in place]
    for s in SCENARIOS:
        files = [DATA / f"runs/{s}-{m}.npz" for m in range(MEMBERS)]
        have = [f for f in files if f.exists()]
        if not have:
            continue
        r, w, note, high = [], [], [], np.zeros((3, *z.shape), np.uint8)
        by_time = None
        for f in have:
            d = np.load(f)
            snaps = d["snaps"].reshape(len(d["snaps"]), -1)
            r.append(middle(snaps, cells))
            w.append(np.stack([np.quantile(snaps[:, c], 0.9, axis=1) for c in ring], 1).astype(np.uint8))
            note.append([float(d["amount"]), float(d["late"]), float(d["drain"]), float(d["rain"].sum())])
            for k, cm in enumerate((5, 15, 30)):                                    # 10, 30, 60 cm in steps of 2 cm
                high[k] += d["high"] >= cm
            now = (d["snaps"] >= 5).astype(np.uint8)
            by_time = now if by_time is None else by_time + now
        np.savez_compressed(OUT / f"{s}.npz", roads=np.stack(r), sites=np.stack(w), note=np.array(note, np.float32), high=high, now=by_time)
        print(s, len(have), "members", (OUT / f"{s}.npz").stat().st_size // 1024, "KB")
    f = DATA / "runs/monsoon--1.npz"
    if f.exists():
        d = np.load(f)
        snaps = d["snaps"].reshape(len(d["snaps"]), -1)
        np.savez_compressed(OUT / "after.npz", roads=middle(snaps, cells), sites=np.stack([np.quantile(snaps[:, c], 0.9, axis=1) for c in ring], 1).astype(np.uint8), high=d["high"], snaps=d["snaps"])
    paint_ground(z, built, city["road"], city["river"], city["town"])

def paint_ground(z, built, road, river, town):
    gy, gx = np.gradient(cv2.GaussianBlur(z, (0, 0), 0.7), DX)
    shade = np.clip(1 + (gx - gy) * 1.1, 0.72, 1.12)[..., None]
    im = np.full((*z.shape, 3), (228, 236, 238), np.float32)
    im[~town] = (205, 226, 210)
    im[road] = (250, 252, 252)
    im *= shade
    im[built] = np.array((196, 201, 206)) * np.clip(shade[built], 0.95, 1.03)
    im[river] = (225, 205, 178)
    cv2.imwrite(str(OUT / "ground.png"), cv2.resize(np.clip(im, 0, 255), None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9])

if __name__ == "__main__":
    main()
