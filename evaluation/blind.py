"""How many misleading sentences the checker lets through, and how many true ones it stops. python blind.py blind1.json"""
import json
import pathlib
import sys

from streetwater.check import Checker

NAMES = ["Low Road", "Mill Lane", "Oak Avenue", "Hill House", "High Street", "Church Street"]


def run(path):
    d = json.loads(pathlib.Path(path).read_text())
    c, facts = Checker(NAMES), [dict(v, id=k) for k, v in d["facts"].items()]
    ask = lambda rows: [(t, c.answer([dict(text=t, fact=k)], facts)[0]["wrong"]) for t, k in rows]  # noqa: E731
    return ask(d["false"]), ask(d["true"])


if __name__ == "__main__":
    false, true = run(sys.argv[1])
    print("caught", sum(bool(w) for _, w in false), "of", len(false), "| true ones let through", sum(not w for _, w in true), "of", len(true))
    print("\n".join(f"  SLIPPED  {t}" for t, w in false if not w))
    print("\n".join(f"  STOPPED  {t}  {w}" for t, w in true if w))
