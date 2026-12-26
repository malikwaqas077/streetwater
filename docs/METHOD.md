# How StreetWater works, and why

## 1. Water
`research/flood.c` moves water over a 4 m grid of central Newcastle (4.2 by 3.3 km, Environment Agency LIDAR). It uses the local inertial equations, the simplified shallow water equations
of Bates, Horritt and Fewtrell (2010). Flow between two cells depends on the slope of the water surface, the depth, the roughness and the flow a moment ago. The time step follows the deepest water.

Settings follow the published method of the national surface water flood map where possible: buildings raised 0.3 m, roads lowered 0.125 m, 70% of the rain runs off in built-up areas, drains take
12 mm an hour. The Tyne is a sink. There are no pipes, no tide and no wind.

`research/test_solver.py` checks four things that can be worked out by hand: no water is lost, a filled hollow becomes a level lake, rain on a slope reaches the known steady depth, and water spills over the lowest edge.

## 2. A forecast is many versions
Nobody knows at 14:00 how much rain will fall where. `research/ensemble.py` runs the storm of 28 June 2012 32 times for each of three forecasts, each with a different amount, start, shape and pattern of rain,
and different drains and runoff. The spreads were chosen for this demo. A weather service would supply real ones.

`research/places.py` turns this into the depth on 19,043 stretches of street of about 25 m and at 179 sites, every 10 minutes. The depth of a stretch is the median of its cells, so one odd cell does not flood a street.
A chance is the number of versions in which it happens. It is shown as “6 of 32” and to the nearest 5%, never as 0 or 100%.

## 3. Facts
Every tool returns facts. A fact is one place, one depth, one number of versions, sometimes a time, with a plain sentence. `backend/streetwater/forecast.py` makes them and nothing else does.

Routes are found twice: the shortest, and one where a street that may flood during the walk counts as longer. The fact then says in how many versions each stays clear, with half an hour to spare.
A wheelchair route has no steps and avoids slopes steeper than 1 in 12.

## 4. The model writes, code decides
```
question → model picks tools → facts → model writes sentences, each with the id of one fact
        → checker → (stopped? once more) → (stopped again? the fact’s own sentence)
        → add the facts that may not be left out → add the official advice → log
```
- **The checker** (`check.py`, no model inside) compares each sentence with its fact: place, number, depth, time, chance words, order, and every other word against a short list for that kind of fact.
- **Left out is also wrong.** Facts about deep water and about the route asked for are marked. If the model does not mention one, code adds it.
- **Advice is never written by the model.** It may pick passages of gov.uk advice by id. Code prints them. “Do not walk, cycle or drive through flood water” comes with every answer about a flooded street or a route, by rule.
- **Without the model** (no key, limit reached, error, refusal) simple rules read the question and answer in the plain sentences of the facts.
- **Chance words** have fixed meanings: likely from 66%, very likely from 90%, unlikely up to 34%, very unlikely up to 10%, could up to 80%. They are close to the scale used by the IPCC.

## 5. Why a list of allowed words
The first checker had a list of forbidden words. It stopped 13 of 62 sentences written to mislead. The next had a list of allowed words for each kind of fact. See [evaluation/README.md](../evaluation/README.md) for all three rounds and what still gets through.
The price is stiff language. For a flood warning that seemed the right side to err on, but only a study with real people can tell.

## 6. What is tested
- `backend/tests`: facts against the raw numbers, routes, checker, assistant with a scripted model, API, log.
- `evaluation/blind*.json`: sentences written to mislead. `research/report.py`: true sentences bent by a program.
- `evaluation/ask.py`: questions to the real model, with the checks written before the first run.
- *When to warn*: each version of the afternoon in turn is what happens, and the rest are the forecast. This tests the arithmetic of chances and the choice of a threshold. It assumes the versions are realistic, which nobody has shown.
- `frontend/e2e`: the main paths, accessibility faults (axe, WCAG 2.1 AA) and phone width.

## 7. Privacy
The log holds which tools ran, how many sentences were stopped and which advice was shown. It does not hold the question or the places. With the model on, the question goes to Anthropic's API. The page can be used without it.

## Sources
- Bates, Horritt, Fewtrell (2010), *A simple inertial formulation of the shallow water equations for efficient two-dimensional flood inundation modelling*, Journal of Hydrology 387.
- JBA Trust, W13-4277 (2014), on the Newcastle flood of 28 June 2012. Used for the rain and the four spots.
- Environment Agency LIDAR composite 1 m, Open Government Licence v3.0. OpenStreetMap contributors, ODbL 1.0.
- gov.uk flood advice, Open Government Licence v3.0, read on 26 December 2026.
