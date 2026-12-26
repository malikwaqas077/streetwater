"""The checker. It reads every sentence the model wrote and lets it through only if one fact of the forecast says the same.

1. A sentence cites one fact. The place, numbers, depth and times in it are those of that fact, in the right order.
2. Its chance words (“likely”, “could”) fit the share of the forecast behind the fact.
3. Every other word is on a short list for that kind of fact. A word that is not on the list stops the sentence.

4. Words that could be bent have one place: “out” only in “26 out of 32”, “deep” only after a depth, “least” only in “at least 30 cm”.

The first version had it the other way round, with a list of forbidden words. It let through 49 of 62 misleading sentences (evaluation/README.md).
There is no model in here, only code that can be read and tested."""
import re

from streetwater.forecast import percent

# Chance words and the shares of the forecast they may stand for. The longest phrases come first.
CHANCE = [
    (r"almost certain|almost certainly|extremely likely", 0.95, 1.0),
    (r"very unlikely|highly unlikely|very (?:small|low) chance", 0.001, 0.10),
    (r"unlikely but possible|unlikely|(?:small|low|slight) chance", 0.001, 0.34),
    (r"very likely|highly likely|very high chance", 0.90, 1.0),
    (r"more likely than not", 0.501, 1.0),
    (r"about as likely as not|as likely as not|even chance", 0.40, 0.60),
    (r"likely|probably|probable|high chance", 0.66, 1.0),
    (r"could|may|might|possible|possibly", 0.001, 0.80),
]
SMALL = "a an the of in on at to is are be it there that this and or about around by for with has have"
WORDS = {k: set((SMALL + " " + v).split()) for k, v in {
    "chance": "flood floods flooding flooded water deep depth chance reach reaches reached see sees get gets forecast versions version simulated all none somewhere gives shows",
    "block": "flood floods flooding flooded water deep depth chance reach reaches reached forecast versions version simulated all none route shortest careful somewhere",
    "when": "if when where versions floods flooding water reach reaches arrives arrive starts start begins does so forecast",
    "depth": "if when where versions floods flooding water forecast deepest somewhere",
    "route": "route shortest more careful from you if when stays stay staying clear water flood chance forecast versions version simulated all none along",
    "length": "route shortest more careful from takes take long minutes",
    "count": "places kind map water reach reaches reached version versions forecast site sites",
}.items()}
SPARE = ["I cannot answer that from this forecast.", "That place is not on this map.", "Please ask about a street or a place in Newcastle by name."]   # all that may be said without a fact
MODES = {"walk": {"walking", "walk", "foot"}, "wheelchair": {"wheelchair"}, "car": {"driving", "car", "drive"}}
WHY = {"will": "a forecast is not certain", "safe": "only official advice may say what is safe", "safely": "only official advice may say what is safe", "should": "only official advice may say what to do",
       "dry": "the fact says how often it floods, not how often it stays dry", "below": "the fact is about this depth or more", "under": "the fact is about this depth or more", "less": "the fact is about this depth or more"}
UNITS = {"centimetre": "cm", "centimetres": "cm", "kilometre": "km", "kilometres": "km", "minute": "min", "minutes": "min", "percent": "%"}
TIME = r"\d{1,2}:\d{2}"


def plural(word):
    """substation, substations; care home, care homes; nursery, nurseries."""
    return {*word.lower().split(), *(word[:-1] + "ies" if word.endswith("y") and word[-2] not in "aeiou" else word + "s").lower().split()}


def _numbers(fact):
    """Every number a sentence with this fact may hold, with its unit."""
    ok = {(1.0, "")} if fact["kind"] == "count" else set()
    for key, unit in (("limit", "cm"), ("km", "km"), ("minutes", "min"), ("sites", ""), ("hit", "")):
        if fact.get(key) is not None and not (fact["kind"] == "route" and key in ("km", "minutes")):
            ok.add((float(fact[key]), unit))
    if fact["kind"] in ("chance", "route", "block"):
        ok |= {(float(fact["n"]), ""), (float(fact["many"]), "")}
        if 0 < fact["n"] < fact["many"]:
            ok.add((float(percent(fact["n"], fact["many"])), "%"))
    return ok | {(float(v), "cm") for v in fact.get("range", ())}


class Checker:
    def __init__(self, names):
        """names: every street and site on the map, so that a wrong one is recognised."""
        self.all = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True)) + r")(?!\w)")

    def sentence(self, text, fact, last=None):
        """Gives the list of what is wrong. fact: the one cited, or None. last: the place of the sentence before."""
        text = " ".join(text.replace("’", "'").replace("–", "-").replace("per cent", "%").replace("percent", "%").split())
        if not fact:
            return [] if text in SPARE else ["without a fact, only the set sentences may be used"]
        kind, named, bad = fact["kind"], self.all.findall(text), []
        bare = self.all.sub("@", text)                                              # names out, so that the 3 of “Place No 3” is not read as a number
        if len(re.findall(r"[.!?](?:\s|$)", bare)) > 1 or re.search(r"[;:?!()\[\]\"“”]", re.sub(TIME + r"|\([^()]{1,60}\)", "", bare)):
            bad.append("write one plain sentence for one fact")
        bad += self._places(bare, named, fact, last) + self._figures(bare, fact)
        words = bare.lower()
        if kind in ("chance", "route", "block"):
            words, more = self._chance(words, fact)
            bad += more
        ok = WORDS[kind] | (MODES[fact["mode"]] if kind in ("route", "length") else set()) | (plural(fact["what"]) if kind == "count" else set()) | ({"outside"} if fact.get("site") else set())
        odd = [w for w in dict.fromkeys(re.findall(r"[^\W\d_][\w'-]*", self._fixed(words))) if w not in ok]
        bad += [f"“{w}”: {WHY[w]}" for w in odd if w in WHY]
        if rest := [f"“{w}”" for w in odd if w not in WHY]:
            bad.append(f"{', '.join(rest)}: not {'a word' if len(rest) == 1 else 'words'} that may stand here")
        return bad

    @staticmethod
    def _fixed(words):
        """Takes out the words that stand where they belong. # is a depth, ~ a time."""
        words = re.sub(r"\b(?:centimetres?)\b", "cm", re.sub(TIME, "~", words))
        words = re.sub(r"\bat least 1 version\b", " ", words)
        words = re.sub(r"(\d+)(?: cm)? ?(?:-|to|and) ?\d+ cm\b", "#", words)
        words = re.sub(r"\d+ cm(?: deep)?(?: or (?:more|deeper))?", "#", words)
        for p in (r"\bat least(?= #)", r"\bbetween(?= [#~])", r"\bbefore(?= ~)", r"\bmore(?= careful)", r"\b(?:leave|leaving)(?= at ~)", r"\b(?:along |on )?the street\b", r"\bmost (?:often|likely)\b", r"(?<=\d) out of(?= )", r"# (?:km|kilometres?|minutes?)", r"(?<=\d) (?:km|kilometres?|minutes?)\b"):
            words = re.sub(p, " ", words)
        return words

    @staticmethod
    def _places(bare, named, fact, last):
        own = {fact.get("place"), fact.get("to"), fact.get("start"), *fact.get("via", ())} - {None}
        bad = [f"{n} is not in the fact" for n in named if n not in own]
        trip = fact["kind"] in ("route", "length")
        if trip:
            if not (re.search(r"\bfrom @ to @", bare, re.I) and any(named[i:i + 2] == [fact["place"], fact["to"]] for i in range(len(named)))):
                bad.append(f"say: from {fact['place']} to {fact['to']}")
        elif fact.get("place") and fact["place"] not in named and not (not named and last == fact["place"] and re.match(r"(?:there|if it|when it|water|it)\b", bare.lower())):
            bad.append(f"does not name {fact['place']}")
        if trip or fact["kind"] == "block":
            if ("shortest" in bare.lower()) != (fact["which"] == "shortest") or ("careful" in bare.lower()) != (fact["which"] == "careful"):
                bad.append(f"say that this is the {'shortest' if fact['which'] == 'shortest' else 'more careful'} route")
        return bad

    @staticmethod
    def _figures(bare, fact):
        bad, kind, times = [], fact["kind"], re.findall(TIME, bare)
        if kind == "when":
            if by := fact.get("before"):
                if times.count(by) - fact["times"].count(by) != 1 or not re.search(rf"\bbefore {by}\b", bare, re.I):
                    bad.append(f"say that this holds before {by}")
                times = re.findall(TIME, re.sub(rf"\bbefore {by}\b", "", bare, count=1, flags=re.I))
            if times != fact["times"] or not re.search(rf"\bbetween {TIME} and {TIME}\b", bare):
                bad.append(f"say: between {fact['times'][0]} and {fact['times'][1]}")
        elif fact.get("before"):
            if times != [fact["before"]] or not re.search(rf"\bbefore {TIME}\b", bare, re.I):
                bad.append(f"say that this holds before {fact['before']}")
        elif times and not (kind == "route" and times == [fact["leave"]] and re.search(rf"\b(?:leave|leaving) at {TIME}\b", bare, re.I)):
            bad += [f"{t} is not in the fact" for t in times]
        text = re.sub(r"(\d+) ?(-|to|and) ?(\d+) ?cm\b", r"\1 cm \2 \3 cm", re.sub(TIME, " ", bare))
        ok, seen = _numbers(fact), []
        for m in re.finditer(r"(\d+(?:[.,]\d+)*)(?:\s?(%|cm\b|km\b|centimetres?\b|kilometres?\b|minutes?\b|percent\b))?(\w*)", text):
            value, unit = float(m[1].replace(",", "")), UNITS.get(m[2] or "", m[2] or "")
            seen.append((value, unit))
            if (value, unit) not in ok or m[3]:
                bad.append(f"{m[0].strip()} is not in the fact")
        if kind in ("chance", "block") and fact["limit"] != 10 and (float(fact["limit"]), "cm") not in seen:
            bad.append(f"leaves out the depth, {fact['limit']} cm")
        if kind in ("chance", "block") and any(u == "cm" for _, u in seen) and not re.search(r"\bat least \d+ cm|\d+ cm(?: deep)?,? or (?:more|deeper)", text):
            bad.append(f"say: {fact['limit']} cm or more")
        if kind == "depth" and [v for v, _ in seen if v != fact["limit"] or v in fact["range"]] != [float(v) for v in fact["range"]]:
            bad.append(f"say: between {fact['range'][0]} cm and {fact['range'][1]} cm")
        if kind == "count" and not re.search(rf"^(?!.*at least {fact['hit']} ).*\b{fact['hit']} (?:out )?of (?:the )?{fact['sites']}\b|^of {fact['sites']}\b.*\b{fact['hit']} are\b", text, re.I):
            bad.append(f"say: {fact['hit']} of {fact['sites']}")
        if kind == "count" and not re.search(r"at least 1 version", text):
            bad.append("say: in at least 1 version")
        if kind == "length" and not seen:
            bad.append("leaves out the length")
        if kind in ("when", "depth") and not re.search(r"\b(?:if|when|where)\b.*(?:@|it) flood|(?:if|when) (?:it floods|water reaches (?:@|it))|\bflood.*\bif\b", bare, re.I):
            bad.append("this holds only if the place floods: say so")
        if kind in ("when", "depth") and not re.search(r"\bmost (?:often|likely)\b", bare):
            bad.append("the range covers most versions, not all: say “most often”")
        if kind == "depth" and "deepest" not in bare:
            bad.append("say that this is the deepest water")
        return bad

    @staticmethod
    def _chance(words, fact):
        """Takes the chance words out of the sentence and tests each against the share behind the fact."""
        n, many, bad, said = fact["n"], fact["many"], [], False
        for pattern, lo, hi in CHANCE:
            for m in re.finditer(rf"\b(?:{pattern})\b", words):
                said = True
                if not lo <= n / many <= hi:
                    bad.append(f"“{m[0]}” does not fit {n} of {many}")
            words = re.sub(rf"\b(?:{pattern})\b", " ", words)
        for m in re.finditer(r"(\d+) (?:out of|of|in) (?:the )?(\d+)\b", re.sub(TIME, "~", words)):
            said = True
            if (int(m[1]), int(m[2])) != (n, many):
                bad.append(f"{m[1]} of {m[2]} is not in the fact")
        if re.search(r"\ball\b", words):
            said = True
            bad += ["“all” does not fit"] if n != many or not re.search(rf"\ball (?:of )?(?:the )?{many}\b", words) else []
        if re.search(r"\bnone\b", words):
            said = True
            bad += ["“none” does not fit"] if n or not re.search(rf"\bnone of (?:the )?{many}\b", words) else []
        if re.search(r"\d ?%", words):
            said = True
            if re.search(r"% of (?!the (?:versions|forecast)|versions)", words):
                bad.append("the percentage is a chance, not a part of something")
        if fact["kind"] == "route" and not re.search(r"\bclear of (?:flood )?water\b", words):
            bad.append("say: clear of water")
        return words, bad if said else [*bad, "leaves out the chance"]

    def answer(self, parts, facts):
        """parts: [{text, fact}] from the model. Gives the same with `wrong` for each."""
        book, last, out = {f["id"]: f for f in facts}, None, []
        for p in parts:
            key = p.get("fact") or None
            fact = book.get(key)
            wrong = [f"there is no fact {key}"] if key and not fact else self.sentence(p["text"], fact, last)
            last = fact.get("place") if fact else last
            out.append(dict(text=p["text"], fact=key, wrong=wrong))
        return out
