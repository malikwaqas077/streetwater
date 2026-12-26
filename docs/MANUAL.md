# Using StreetWater

1. **Ask the forecast.** Choose who is asking, then ask about a street, a route or a kind of place, or click the map. The first sentence is the most important one.
   - *checked*: the model wrote it and the checker let it through. Click to see the fact.
   - *added by a rule*: the model left it out, and it may not be left out.
   - *rewritten*: the checker stopped the model's sentence twice, so the fact is shown.
   - The yellow box is official advice, word for word.
   - *How this answer was made* shows the tools, what was stopped and what it cost.
2. **The map** shows how likely water of 10, 30 or 60 cm is at any time of the afternoon. Move the clock to see 10 cm or more at one time. Drag to move, use the buttons, or hold Ctrl and turn the wheel.
3. **Fool the checker.** Choose a fact and write a sentence that misleads about it.
4. **When to warn.** Choose what a warning costs compared with the damage it prevents, and see which rule is cheapest.

## Running it
```
docker compose up --build        # http://localhost:8522/streetwater/
```
`ANTHROPIC_API_KEY` is optional. `STREETWATER_CALLS_A_DAY` (40) limits requests to the model, `STREETWATER_MODEL` chooses it, `STREETWATER_VAR` is the folder of the log.

## Another city
`research/fetch.py` (area) → `terrain.py` → `ensemble.py` → `places.py` → `report.py`. The rain is in `storm.py`. The ensemble needs about ten minutes of one processor core for each version.
