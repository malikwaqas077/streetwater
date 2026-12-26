"""The web service. STREETWATER_BASE_PATH is the path it is served under."""
import json
import os
import pathlib
import struct
import zlib
from functools import lru_cache
from typing import Literal

import numpy as np
from fastapi import FastAPI, HTTPException, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from streetwater import assistant, audit
from streetwater.check import SPARE, Checker
from streetwater.forecast import DATA, LIMITS, NAMES, START, TICK, City, Forecast, clock
from streetwater.guidance import PASSAGES, passage

BASE = os.environ.get("STREETWATER_BASE_PATH", "").rstrip("/")
FOLDER = pathlib.Path(os.environ.get("STREETWATER_DATA", DATA))
PAGES = pathlib.Path(os.environ.get("STREETWATER_PAGES", pathlib.Path(__file__).parents[2] / "frontend/dist"))
KEEP = {"Cache-Control": "public, max-age=3600"}

app = FastAPI(title="StreetWater", docs_url=f"{BASE}/api/docs", openapi_url=f"{BASE}/api/openapi.json", redoc_url=None)
CITY = City(FOLDER)
CHECKER = Checker(CITY.names)


@lru_cache(None)
def forecast(key):
    if key not in NAMES:
        raise HTTPException(404, "there is no such forecast")
    return Forecast(CITY, key, FOLDER)


@lru_cache(None)
def results():
    f = FOLDER / "results.json"
    return json.loads(f.read_text()) if f.exists() else {}


def png(gray):
    """A grey picture as PNG, one byte a cell."""
    h, w = gray.shape
    part = lambda name, data: struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))  # noqa: E731
    raw = np.c_[np.zeros((h, 1), np.uint8), gray.astype(np.uint8)].tobytes()
    return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0)) + part(b"IDAT", zlib.compress(raw, 6)) + part(b"IEND", b"")


class Turn(BaseModel):
    question: str = Field(max_length=400)
    answer: str = Field(max_length=2000)


class Question(BaseModel):
    question: str = Field(min_length=2, max_length=400)
    people: Literal["resident", "wheelchair", "operator", "responder"] = "resident"
    forecast: Literal["monsoon", "shower", "wet"] = "monsoon"
    history: list[Turn] = Field(default=[], max_length=3)
    model: bool = True


class Sentence(BaseModel):
    text: str = Field(min_length=1, max_length=300)
    fact: str = Field(max_length=8)
    forecast: Literal["monsoon", "shower", "wet"] = "monsoon"


@app.get(f"{BASE}/api/start")
def start():
    return dict(forecasts=[dict(key=k, name=n, many=forecast(k).many) for k, n in NAMES.items()], width=CITY.info["width"], height=CITY.info["height"],
                times=[clock(START + TICK * (i + 1)) for i in range(forecast("monsoon").times)], limits=LIMITS, people=assistant.PEOPLE,
                streets=[dict(name=s["name"], x=s["x"], y=s["y"]) for s in CITY.info["streets"]], sites=[dict(name=n, kind=s["kind"], x=s["x"], y=s["y"]) for n, s in CITY.sites.items()],
                model=dict(ready=bool(os.environ.get("ANTHROPIC_API_KEY")), left=assistant.Meter.left(), a_day=assistant.A_DAY))


@app.get(f"{BASE}/api/map/{{key}}/{{limit}}.png")
def high(key: str, limit: int):
    """In how many versions each spot is under this much water at any time."""
    if limit not in LIMITS:
        raise HTTPException(404, "there is no such depth")
    return Response(png(forecast(key).high[LIMITS.index(limit)]), media_type="image/png", headers=KEEP)


@app.get(f"{BASE}/api/time/{{key}}/{{i}}.png")
def now(key: str, i: int):
    """In how many versions each spot is under 10 cm or more at one time."""
    f = forecast(key)
    if not 0 <= i < f.times:
        raise HTTPException(404, "there is no such time")
    return Response(png(f.now[i]), media_type="image/png", headers=KEEP)


@app.get(f"{BASE}/api/past.png")
def past():
    """The deepest water of the storm of 2012 as recorded, in steps of 2 cm."""
    return Response(png(np.load(FOLDER / "after.npz")["high"]), media_type="image/png", headers=KEEP)


@app.get(f"{BASE}/api/place")
def place(name: str, forecast_key: str = "monsoon"):
    f = forecast(forecast_key)
    if name not in CITY.streets and name not in CITY.sites:
        raise HTTPException(404, "there is no such place on the map")
    w = f.water(name)
    return dict(name=name, facts=f.place(name), wet=[int(n) for n in (w >= 10).sum(0)], deep=[int(n) for n in (w >= 30).sum(0)], many=f.many)


@app.get(f"{BASE}/api/near")
def near(x: float, y: float):
    """The named street nearest to a spot on the map."""
    net = CITY.net
    named = net["name"][net["owner"]] >= 0
    i = int(np.argmin(np.where(named, np.hypot(net["mid"][:, 0] - x, net["mid"][:, 1] - y), np.inf)))
    return dict(name=CITY.info["names"][net["name"][net["owner"][i]]])


@app.post(f"{BASE}/api/ask")
def ask(q: Question):
    a = assistant.answer(q.question, q.people, forecast(q.forecast), CHECKER, [h.model_dump() for h in q.history], q.model)
    return a | dict(left=assistant.Meter.left())


@lru_cache(None)
def bench(key):
    """A few facts of every kind to write sentences about."""
    f, facts = forecast(key), []
    worst = f.worst(3)
    for w in worst[:2]:
        facts += f.place(w["place"])
    r = f.route("Newcastle station", "Haymarket station") if "Haymarket station" in CITY.sites else f.route(*list(CITY.streets)[:2])
    facts += r["facts"][-3:] + f.at_risk("substation")[-1:]
    if worst:
        facts += f.place(worst[0]["place"], "15:30")[:1]
    out, seen = [], set()
    for x in facts:
        if x["text"] not in seen:
            seen.add(x["text"])
            out.append(dict(x, id=f"F{len(out) + 1}"))
    return out


@app.get(f"{BASE}/api/bench")
def facts(forecast_key: str = "monsoon"):
    forecast(forecast_key)
    return dict(facts=bench(forecast_key), spare=SPARE)


@app.post(f"{BASE}/api/check")
def check(s: Sentence):
    return CHECKER.answer([dict(text=s.text, fact=s.fact)], bench(s.forecast))[0]


@app.get(f"{BASE}/api/guidance")
def guidance():
    return [passage(k) | dict(topic=p[2]) for k, p in PASSAGES.items()]


@app.get(f"{BASE}/api/log")
def log():
    rows = audit.rows()
    return dict(rows=rows[-30:][::-1], count=len(rows), broken=audit.broken(rows))


@app.get(f"{BASE}/api/results")
def report():
    return results()


@app.get(f"{BASE}/api/health")
def health():
    return dict(ok=True, forecasts=len(NAMES), streets=len(CITY.streets))


@app.get(f"{BASE}/ground.png")
def ground():
    if not (FOLDER / "ground.png").exists():
        raise HTTPException(404)
    return Response((FOLDER / "ground.png").read_bytes(), media_type="image/png", headers=KEEP)


if PAGES.exists():
    app.mount(BASE or "/", StaticFiles(directory=PAGES, html=True), name="pages")
