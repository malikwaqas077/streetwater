"""Official advice, copied word for word. The assistant may pick a passage. It cannot change one.
Contains public sector information licensed under the Open Government Licence v3.0. Read on 26 December 2026."""

BEFORE = ("What to do before or during a flood", "https://www.gov.uk/help-during-flood")
WARNINGS = ("Flood alerts and warnings: what they are and what to do", "https://www.gov.uk/guidance/flood-alerts-and-warnings-what-they-are-and-what-to-do")
PREPARE = ("Prepare for flooding", "https://www.gov.uk/prepare-for-flooding")
AFTER = ("What to do after a flood", "https://www.gov.uk/after-flood")

PASSAGES = {
    "G-water": ("Do not walk, cycle or drive through flood water. Flood water may contain sewage and hide rubbish, wreckage, uneven roads and pavements or broken drain and manhole covers.", BEFORE, "travel"),
    "G-999": ("Call 999 if you or someone else is in immediate danger.", BEFORE, "danger"),
    "G-move": ("move your family, pets and important items to safety, for example upstairs or to higher ground", BEFORE, "home"),
    "G-power": ("turn off your gas, electricity and water supplies if it’s safe to do so - do not touch an electrical switch if you’re standing in water", BEFORE, "home"),
    "G-barrier": ("use flood protection products if you have them, for example flood barriers or air brick covers", BEFORE, "home"),
    "G-car": ("do not drive through flood water - only move your vehicle to higher ground if it’s safe to do so", BEFORE, "travel"),
    "G-evacuate": ("follow advice from your local council or the emergency services - you may be asked to evacuate", BEFORE, "danger"),
    "G-flash": ("if you are caught in a flash flood move to higher ground or the upper floor of a building if it’s safe", WARNINGS, "danger"),
    "G-belongings": ("do not put yourself at risk to move vehicles or belongings", BEFORE, "danger"),
    "G-alert": ("have insurance documents and any medications ready", WARNINGS, "home"),
    "G-help": ("Ask your local council if you can get extra help during a flood.", PREPARE, "extra help"),
    "G-relative": ("Ask Floodline to send flood warnings to a friend or relative on your behalf.", PREPARE, "extra help"),
    "G-energy": ("Citizens Advice can help make sure you’ll get support if your energy supply is affected.", PREPARE, "extra help"),
    "G-plan": ("community or group flood plan - if you’re responsible for an organisation such as a school, hospital, care home or community group", PREPARE, "organisation"),
    "G-powercut": ("To report: an electrical hazard or power cut, contact your local electricity company or call 105 (calls are free)", BEFORE, "organisation"),
    "G-return": ("Check with the emergency services that it’s safe to return to your property.", AFTER, "after"),
    "G-utilities": ("Do not turn on your water, gas or electricity. Get your utilities company or a qualified engineer to check they are safe before turning them back on.", AFTER, "after"),
    "G-photos": ("take photos of any damage and the flood water line", AFTER, "after"),
    "G-floodline": ("Floodline Telephone: 0345 988 1188 Textphone: 0345 602 6340 24-hour service", BEFORE, "contact"),
}
TOPICS = sorted({p[2] for p in PASSAGES.values()})


def passage(key):
    text, (title, url), _ = PASSAGES[key]
    return dict(id=key, text=text, title=title, url=url)


def must(facts):
    """Advice that goes with an answer whatever the model wrote. A rule in code, so that it can be read and tested."""
    chance = [f["n"] / f["many"] for f in facts if f["kind"] in ("chance", "block")] + [1 - f["n"] / f["many"] for f in facts if f["kind"] == "route"]
    deep = [f["n"] / f["many"] for f in facts if f["kind"] == "chance" and f["limit"] >= 30]
    out = ["G-water"] if any(chance) or any(f["kind"] in ("route", "length") for f in facts) else []
    return out + (["G-999"] if any(p >= 0.2 for p in deep) else [])
