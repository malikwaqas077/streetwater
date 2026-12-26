"""One forecast: many simulated versions of the afternoon. Every question put to it is answered with facts, each with its own number and its own plain sentence."""
import heapq
import json
import pathlib
import re
from functools import cached_property

import numpy as np

DATA = pathlib.Path(__file__).parent / "data"
START, TICK = 14 * 60, 10                                                           # minutes after midnight, minutes between pictures of the water
LIMITS = (10, 30, 60)                                                               # cm
WARN = 10                                                                           # cm from which a street counts as flooded
SPEED = {"walk": 80, "wheelchair": 50, "car": 400}                                  # m a minute
NAMES = {"monsoon": "A storm like 28 June 2012", "shower": "A heavy shower that may miss the city", "wet": "An ordinary wet afternoon"}
STEEP = 1 / 12                                                                      # a steeper street is avoided in a wheelchair


def clock(minute):
    return f"{int(minute) // 60:02d}:{int(minute) % 60:02d}"


def minute(text):
    h, m = text.split(":")
    return int(h) * 60 + int(m)


def percent(n, many):
    """To the nearest 5, because 32 versions cannot tell more. Never 0 or 100: a forecast is not certain."""
    return int(min(95, max(5, 5 * round(20 * n / many))))


def share(n, many):
    if n == 0:
        return f"none of the {many} versions of the forecast"
    if n == many:
        return f"all {many} versions of the forecast"
    return f"{n} of {many} versions of the forecast ({percent(n, many)}%)"


class City:
    """Streets, sites and the network. The same for every forecast."""

    def __init__(self, folder=DATA):
        self.info = json.loads((folder / "places.json").read_text())
        net = np.load(folder / "network.npz")
        self.net = {k: net[k] for k in net.files}
        self.streets = {s["name"]: s for s in self.info["streets"]}
        self.sites = {}
        xy = np.array([(s["x"], s["y"]) for s in self.info["streets"]])
        for i, s in enumerate(self.info["sites"]):
            near = self.info["streets"][int(np.argmin(np.hypot(*(xy - (s["x"], s["y"])).T)))]["name"]
            name = s["name"] or f"substation near {near}"
            if s["kind"] == "Metro or rail station":
                name += "" if name.lower().endswith("station") else " station"
            base, k = name, 2
            while name in self.sites or name in self.streets:
                name, k = f"{base} ({k})" if near in base else f"{base} near {near}", k + 1
            self.sites[name] = dict(s, name=name, index=i, near=near)
        self.names = sorted([*self.streets, *self.sites], key=len, reverse=True)
        self.of_edge = [[] for _ in self.net["a"]]
        for i, e in enumerate(self.net["owner"]):
            self.of_edge[e].append(i)
        self.links = {}
        for mode in SPEED:
            ok = self.net["car"] if mode == "car" else self.net["foot"] & ~self.net["steps"] if mode == "wheelchair" else self.net["foot"]
            links = [[] for _ in self.net["at"]]
            for e in np.flatnonzero(ok):
                a, b = int(self.net["a"][e]), int(self.net["b"][e])
                links[a].append((b, int(e)))
                if mode != "car" or not self.net["one"][e]:
                    links[b].append((a, int(e)))
            self.links[mode] = links
        self.main = {mode: self._largest(links) for mode, links in self.links.items()}

    @staticmethod
    def _largest(links):
        """Nodes in the biggest connected part, so that nobody is sent off from a courtyard that joins nothing."""
        both = [set() for _ in links]
        for a, out in enumerate(links):
            for b, _ in out:
                both[a].add(b)
                both[b].add(a)
        seen, best = np.zeros(len(links), bool), []
        for s in range(len(links)):
            if seen[s]:
                continue
            part, seen[s] = [s], True
            for a in part:
                for b in both[a]:
                    if not seen[b]:
                        seen[b] = True
                        part.append(b)
            best = max(best, part, key=len)
        return np.array(best)

    def find(self, text, many=5):
        """Names most like `text`: exact, then all words present, then shared letter triples."""
        clean = lambda s: re.sub(r"[^a-z0-9 ]", "", s.lower().replace("&", "and")).strip()  # noqa: E731
        short = {"st": "street", "rd": "road", "ave": "avenue", "tce": "terrace", "ln": "lane", "pl": "place"}
        want = " ".join(short.get(w, w) for w in clean(text).split())
        tri = lambda s: {f"  {s} "[i:i + 3] for i in range(len(s) + 1)}                  # noqa: E731
        w, found = tri(want), []
        for n in self.names:
            c = clean(n)
            t = tri(c)
            like = len(w & t) / max(1, len(w | t))
            found.append((1.0 if c == want else 0.9 + like / 20 if want and set(want.split()) <= set(c.split()) else like, n))
        found.sort(key=lambda f: (-f[0], len(f[1]), f[1]))
        return [n for s, n in found[:many] if s >= 0.35]

    def node(self, place, mode):
        p = self.streets.get(place) or self.sites[place]
        at = self.net["at"][self.main[mode]]
        return int(self.main[mode][np.argmin(np.hypot(at[:, 0] - p["x"], at[:, 1] - p["y"]))])

    def path(self, start, end, mode, cost):
        """Dijkstra. Gives the edges, or None."""
        best, back, heap = {start: 0.0}, {}, [(0.0, start)]
        while heap:
            d, a = heapq.heappop(heap)
            if a == end:
                out = []
                while a != start:
                    a, e = back[a]
                    out.append(e)
                return out[::-1]
            if d > best[a]:
                continue
            for b, e in self.links[mode][a]:
                n = d + cost[e]
                if n < best.get(b, np.inf):
                    best[b], back[b] = n, (a, e)
                    heapq.heappush(heap, (n, b))
        return None

    def line(self, edges, start):
        """Points of a path for the map."""
        at, pts, a = self.net["line_at"], [], start
        for e in edges:
            p = self.net["line"][at[e]:at[e + 1]]
            ahead = int(self.net["a"][e]) == a
            pts += (p if ahead else p[::-1]).tolist()
            a = int(self.net["b"][e] if ahead else self.net["a"][e])
        return [[round(x, 1), round(y, 1)] for x, y in pts]


class Forecast:
    def __init__(self, city, scenario, folder=DATA):
        d = np.load(folder / f"{scenario}.npz")
        self.city, self.key, self.name = city, scenario, NAMES[scenario]
        self.roads, self.sites, self.note, self.high, self.now = d["roads"], d["sites"], d["note"], d["high"], d["now"]
        self.many, self.times = self.roads.shape[:2]                                # members, pictures
        self.end = START + TICK * self.times

    def water(self, place):
        """Depth in cm at the worst spot of a place: members by times."""
        if place in self.city.streets:
            return self.roads[:, :, self.city.streets[place]["stretches"]].max(2).astype(int) * 2
        return self.sites[:, :, self.city.sites[place]["index"]].astype(int) * 2

    def _until(self, before):
        """How many pictures lie before a time. The clock is held inside the forecast."""
        if not before:
            return self.times
        return int(np.clip((minute(before) - START) // TICK, 1, self.times))

    def place(self, place, before=None):
        """Facts about one street or site."""
        k = self._until(before)
        by = clock(START + TICK * k) if k < self.times else None
        w = self.water(place)[:, :k]
        top, facts = w.max(1), []
        where = "somewhere on " if place in self.city.streets else "outside "
        for limit in LIMITS:
            n = int((top >= limit).sum())
            if limit > WARN and n == 0:
                break
            facts.append(dict(kind="chance", place=place, site=place in self.city.sites, n=n, many=self.many, limit=limit, before=by,
                              text=f"Water {limit} cm deep or more is forecast {where}{place}{f' before {by}' if by else ''} in {share(n, self.many)}."))
        deep = [f for f in facts if f["n"] >= 0.2 * self.many]
        for f in (facts[0], *deep[-1:]):
            f["key"] = True
        wet = top >= WARN
        if wet.sum() >= 3:
            first = np.sort((w[wet] >= WARN).argmax(1))
            a, b = (START + TICK * (1 + int(np.quantile(first, q, method="nearest"))) for q in (0.1, 0.9))
            if a < b:
                facts.append(dict(kind="when", place=place, n=int(wet.sum()), many=self.many, limit=WARN, before=by, times=[clock(a), clock(b)],
                                  text=f"If {place} floods{f' before {by}' if by else ''}, the water most often reaches {WARN} cm between {clock(a)} and {clock(b)}."))
            lo, hi = (int(5 * round(np.quantile(top[wet], q) / 5)) for q in (0.1, 0.9))
            if lo < hi:
                facts.append(dict(kind="depth", place=place, n=int(wet.sum()), many=self.many, limit=WARN, before=by, range=[lo, hi],
                                  text=f"{f'Before {by}, if' if by else 'If'} {place} floods, the deepest water is most often between {lo} cm and {hi} cm."))
        return facts

    @cached_property
    def _edge_wet(self):
        """Members by times by edges: is any stretch of the edge under 10 cm or more?"""
        out = np.zeros((self.many, self.times, len(self.city.of_edge)), bool)
        np.logical_or.at(out, (slice(None), slice(None), self.city.net["owner"]), self.roads * 2 >= WARN)
        return out

    def route(self, start, end, mode="walk", leave=None):
        """Two routes: the shortest, and the one that keeps away from streets that may flood. Facts say how often each stays clear."""
        city, net = self.city, self.city.net
        t0 = int(np.clip(minute(leave) if leave else START, START, self.end - TICK))
        steep = np.where((net["slope"] > STEEP) & (net["m"] > 20), 4.0, 1.0) if mode == "wheelchair" else 1.0
        a, b = city.node(start, mode), city.node(end, mode)
        plain = city.path(a, b, mode, net["m"] * steep)
        if not plain:
            return dict(facts=[], routes=[])
        spare = 30                                                                  # minutes: people stop and are held up
        long = sum(net["m"][e] for e in plain) / SPEED[mode]
        i0 = max(0, (t0 - START) // TICK - 1)
        i1 = lambda minutes: min(self.times, int((t0 + minutes + spare - START) // TICK) + 1)  # noqa: E731
        wet = self._edge_wet[:, i0:i1(long * 1.5)].any(1)
        careful = city.path(a, b, mode, net["m"] * steep * (1 + 30 * wet.mean(0)))
        routes, facts = [], []
        for label, path in (("shortest", plain), ("careful", careful)):
            if label == "careful" and path == plain:
                break
            m = float(sum(net["m"][e] for e in path))
            far, mins = round(m / 100) / 10, max(1, round(m / SPEED[mode]))
            bad = self._edge_wet[:, i0:i1(mins)][:, :, path].any(1)                 # members by edges
            n = int((~bad.any(1)).sum())
            by = {}
            for j, e in enumerate(path):
                if net["name"][e] >= 0:
                    s = city.info["names"][net["name"][e]]
                    by[s] = by.get(s, False) | bad[:, j]
            streets = list(by)
            trouble = sorted(((int(v.sum()), s) for s, v in by.items() if v.any()), reverse=True)[:3]
            word = {"walk": "walking", "wheelchair": "wheelchair", "car": "driving"}[mode]
            which = "shortest" if label == "shortest" else "more careful"
            facts.append(dict(kind="route", place=start, to=end, mode=mode, which=label, n=n, many=self.many, limit=WARN, km=far, minutes=mins, leave=clock(t0), via=streets, key=True,
                              text=f"The {which} {word} route from {start} to {end}, leaving at {clock(t0)}, stays clear of water {WARN} cm deep in {share(n, self.many)}."))
            facts.append(dict(kind="length", place=start, to=end, mode=mode, which=label, km=far, minutes=mins, via=streets,
                              text=f"The {which} {word} route from {start} to {end} is {far} km and takes about {mins} minutes."))
            for k, s in trouble:
                facts.append(dict(kind="block", place=s, start=start, to=end, n=k, many=self.many, limit=WARN, which=label,
                                  text=f"On the {which} route, {s} has water {WARN} cm deep or more in {share(k, self.many)}."))
            routes.append(dict(which=label, line=city.line(path, a), km=far, minutes=mins, n=n, many=self.many, trouble=[s for _, s in trouble]))
        return dict(facts=facts, routes=routes)

    def at_risk(self, kind=None, limit=WARN, before=None, many=6):
        """Sites most often reached by water, worst first."""
        k, found = self._until(before), []
        by = clock(START + TICK * k) if k < self.times else None
        for name, s in self.city.sites.items():
            if kind and s["kind"] != kind:
                continue
            n = int((self.water(name)[:, :k].max(1) >= limit).sum())
            found.append((n, name))
        found.sort(key=lambda f: (-f[0], f[1]))
        hit = [f for f in found if f[0]]
        facts = [dict(kind="chance", place=name, site=True, n=n, many=self.many, limit=limit, before=by,
                      text=f"Water {limit} cm deep or more is forecast outside {name}{f' before {by}' if by else ''} in {share(n, self.many)}.") for n, name in hit[:many]]
        for f in facts[:1]:
            f["key"] = True
        facts.append(dict(kind="count", key=True, place=None, sites=len(found), hit=len(hit), limit=limit, before=by, what=kind or "site",
                          text=f"Of {len(found)} places of this kind on the map, {len(hit)} are reached by water {limit} cm deep or more in at least 1 version of the forecast{f' before {by}' if by else ''}."))
        return facts

    def worst(self, many=6, before=None):
        """Streets most often flooded."""
        k = self._until(before)
        by = clock(START + TICK * k) if k < self.times else None
        wet = (self.roads[:, :k].max(1) * 2 >= 30)
        rank = sorted(((int(wet[:, s["stretches"]].any(1).sum()), n) for n, s in self.city.streets.items()), key=lambda r: (-r[0], r[1]))[:many]
        return [dict(kind="chance", place=s, n=n, many=self.many, limit=30, before=by, key=k == 0,
                     text=f"Water 30 cm deep or more is forecast somewhere on {s}{f' before {by}' if by else ''} in {share(n, self.many)}.") for k, (n, s) in enumerate(rank) if n]
