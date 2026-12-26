# StreetWater

Ask a flood forecast in plain words. A language model writes the answer, and code checks every sentence against the forecast before anyone sees it.

**[Live demo](https://waqas-thinkcentre-m91p.tail92ae0.ts.net/streetwater/)** · **[Two-minute video](https://github.com/malikwaqas077/streetwater/releases/tag/v0.1.0)** · [Method](docs/METHOD.md) · [Manual](docs/MANUAL.md) · [How the checker was tested](evaluation/README.md)

![An answer with its map](docs/ask.png)

A self-initiated demo by Waqas Ahmad for the Loughborough University post REQ260925. It is not connected to the university or to any flood service. **It replays storms like the one of 28 June 2012 in Newcastle. It is not a forecast of today and must not be used to decide anything.** For real warnings: [gov.uk/check-flooding](https://www.gov.uk/check-flooding), Floodline 0345 988 1188.

## What it does
| | |
|---|---|
| **Ask the forecast** | Streets, routes (also for a wheelchair) and places such as care homes, for six kinds of people. Every sentence opens to the fact behind it. |
| **Fool the checker** | Write a misleading sentence and see whether it gets through. |
| **The 2012 flood** | The water model against what was reported that day. |
| **When to warn** | At what chance is a warning worth its cost? |
| **Tests**, **Limits** | What was measured, and what this cannot do. |

## How it fits together
```
rain ─ 32 versions of the storm ─ water model (C) ─ depth on 19,043 stretches of street
                                                        │
question ─ language model picks tools ─ facts ◄─────────┘
                 │
                 └ sentences, each with one fact ─ checker (code) ─ facts that may not be left out ─ official advice, word for word ─ answer
```
Without an API key it answers by simple rules from the same facts.

## Results
- **Sentences written to mislead**, scored the first time the checker saw them: 13 of 62 stopped by the first checker, then 45 of 66 and 43 of 53 after redesigns. About one in five still gets through, and the app lists them. The price is that it also stops some true ones.
- **True sentences bent by a program:** 30,307, of which 0 got through, and 0 of 4,000 true ones were stopped. This is the easy test.
- **The real model:** 12 questions, 32 of 33 checks passed, written before the run. 7 of its 46 first sentences were stopped and corrected. Reading the answers by hand found one more fault that no check had caught.
- **2012:** at the two reported spots with a known depth the model gives 0.92 m against 1.0 m, and 0.96 m against 0.65 m. Two spots are not a validation.
- **When to warn:** if a warning costs 30% of the damage it prevents, warning from a chance of 30% costs 0.18 for each street, a single forecast 0.22, warning nobody 0.27. For very cheap warnings the forecast adds almost nothing over warning everyone. If the weather forecast misses the big storms, the chances are far too low, and the page shows it.

## Run it
```
docker compose up --build        # http://localhost:8522/streetwater/
```
For development: `cd backend && uv sync && STREETWATER_BASE_PATH=/streetwater uv run uvicorn streetwater.api:app --port 8522`, and `cd frontend && npm ci && npm run dev`. `ANTHROPIC_API_KEY` is optional.

To rebuild the forecast: `research/fetch.py`, `terrain.py`, `ensemble.py`, `places.py`, `report.py`, in that order. The ensemble takes about ten minutes of one processor core for each of 97 runs.

## Tests
`pytest` for the solver, the facts, the checker, the assistant and the API. Playwright for the pages, accessibility and phone width. No test calls the language model. `evaluation/ask.py` does, and its answers are stored in the repository.

## Limits
A simple water model without pipes, tide or wind. Spreads of the storm chosen by hand. One city, one kind of storm. No real person has yet tried to understand the answers. The *Limits* page says more.

## Licence
Code: MIT. Contains Environment Agency LIDAR data and gov.uk advice, © Crown copyright, [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Streets, buildings and places © OpenStreetMap contributors, [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
