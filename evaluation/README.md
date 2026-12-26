# Trying to fool the checker

Each file holds sentences written *before* the checker was run on them: misleading ones it has to stop and true ones it should let through.
The first column is the score that counts. After each round the checker was changed, so the last column only shows that the holes found were closed.

| Round | The checker at the time | Misleading ones stopped, first try | True ones let through, first try | Stopped now |
|---|---|---|---|---|
| `blind1.json` | a list of forbidden words (`first_checker.py`) | 13 of 62 (21%) | 29 of 30 | 62 of 62 |
| `blind2.json` | a list of allowed words for each kind of fact | 45 of 66 (68%) | 22 of 30 | 66 of 66 |
| `blind3.json` | the same, and words that can be bent have one place | 43 of 53 (81%) | 24 of 25 | see `blind.py` |

What this says: do not read “it passed the checker” as “it cannot mislead”. A person set on misleading still finds a way about one time in five. Most of what slipped through in round 3 is
clumsy and says the right thing (“Low Road gives water a high chance”), but “a flood is likely on the street outside Low Road” was simply wrong. That is why the app always shows the fact next
to the sentence, and why the official advice is put in by code and never by the model.

Run it: `cd backend && uv run python ../evaluation/blind.py ../evaluation/blind3.json`

## Questions to the real model
`ask.py` puts 12 questions to the model once each. The checks were written before the first run, and `asked.json` holds that first run: 32 of 33 checks passed. The checker stopped 7 of the 46 sentences the model wrote first.

- **Failed:** asked about Gateshead High Street, which is not on the map, it said so and then went on about Gateshead Highway without saying that this is another street.
- **Found only by reading:** asked about a street before 15:00, it gave the depth without that limit. The fact itself was worded that way. The facts and the checker have been changed since, and `test_a_time_limit_belongs_in_every_sentence` keeps it so.
