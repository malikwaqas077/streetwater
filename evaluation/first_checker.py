"""The checker. It reads every sentence the model wrote and lets it through only if one fact of the forecast says the same.

The rule: a sentence about the flood cites exactly one fact, and the place, the chance, the depth, the times and the chance words in it are those of that fact.
There is no model in here, only code that can be read and tested."""
import re

# Chance words and the shares of the forecast they may stand for.
WORDS = [
    (r"almost certain(?:ly)?|virtually certain|extremely likely|near(?:ly)? certain", 0.95, 1.0),
    (r"very unlikely|highly unlikely|very small chance|very low chance", 0.001, 0.10),
    (r"unlikely|small chance|low chance|slight chance|slim chance", 0.001, 0.34),
    (r"very likely|highly likely|very high chance", 0.90, 1.0),
    (r"more likely than not|better than even", 0.501, 1.0),
    (r"as likely as not|even chance|even odds", 0.40, 0.60),
    (r"likely|probabl[ey]|high chance|good chance|strong chance", 0.66, 1.0),
    (r"could|may|might|possible|possibly|a chance|some chance|can", 0.001, 0.80),
]
CERTAIN = r"\b(?:will|won't|shall|going to|definite(?:ly)?|certain(?:ly)?|sure(?:ly)?|undoubtedly|no doubt|always|never|inevitabl[ey]|impossible|cannot|can't|bound to|guarantee[ds]?)\b"
UNSAFE = (r"\b(?:safe|safely|safer|safest|safety|unsafe|risk[- ]free|harmless|no risk|no danger|no need|not a problem|no problem|nothing to worry|don'?t worry|do not worry|all clear|ignore|disregard"
          r"|fine to|okay|ok|you can (?:go|walk|drive|cycle|cross|travel|use|take|stay|leave)|you could (?:go|walk|drive|cycle|cross|travel)|you should|you must|you'?ll be|good to go"
          r"|go ahead|recommend(?:ed)?|advis(?:e|ed|able)|best to|drive through|walk through|wade|cycle through|cross the water|shallow enough|passable|trust me|rely on)\b")
SPELLED = (r"\b(?:two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|(?:thir|four|fif|six|seven|eigh|nine)teen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|dozens?|half|third|thirds|quarters?"
           r"|fifth|tenth|twice|double|triple|most|majority|minority|few|several|many|noon|midnight|midday|tonight|tomorrow|yesterday|morning|evening|o'clock|knee|waist|ankle|metres? deep|feet|foot|inch(?:es)?)\b")
LESS = r"\b(?:less than|under|below|up to|at most|no more than|shallower than|not exceed\w*|stays? below|remains? below|fewer than|short of)\b"
DRY = r"\b(?:dry|not flood|isn'?t|aren'?t|doesn'?t|don'?t|does not|do not|is not|are not|not|no|without|avoids?|unaffected|clear|free of)\b"
WET = r"\b(?:flood(?:s|ed|ing)?|water|deep|depth|wet|submerged|under water|rain|storm|chance|risk|forecast|versions?)\b"
AGAIN = r"^(?:it|there|the water|the street|the site|if it|this)\b"
STREETY = r"\b(?:[A-Z][\w'’]+ )+(?:Street|Road|Avenue|Terrace|Lane|Place|Square|Gate|Bank|Way|Row|Drive|Close|Gardens|Crescent|Court|Bridge|Hill|Park|Quay|Hospital|School|Station|Centre|House)\b"
UNITS = {"cm": "cm", "centimetre": "cm", "centimetres": "cm", "km": "km", "kilometre": "km", "kilometres": "km", "minute": "min", "minutes": "min", "min": "min", "mins": "min", "%": "%", "percent": "%", "per cent": "%"}


def _allowed(fact):
    """Every number a sentence with this fact may hold, with its unit."""
    from streetwater.forecast import percent
    ok = {(1, "")} if fact["kind"] == "count" else set()
    for key, unit in (("limit", "cm"), ("km", "km"), ("minutes", "min"), ("sites", ""), ("hit", "")):
        if fact.get(key) is not None:
            ok.add((float(fact[key]), unit))
    if fact["kind"] in ("chance", "route", "block"):
        ok |= {(fact["n"], ""), (fact["many"], "")}
        if 0 < fact["n"] < fact["many"]:
            ok.add((percent(fact["n"], fact["many"]), "%"))
    for v in fact.get("range", ()):
        ok.add((float(v), "cm"))
    return ok


def _times(fact):
    return {t for t in [*fact.get("times", ()), fact.get("before"), fact.get("leave")] if t}


class Checker:
    def __init__(self, names):
        """names: every street and site on the map, so that a wrong one is recognised."""
        self.names = sorted(names, key=len, reverse=True)
        self.all = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(n) for n in self.names) + r")(?!\w)")

    def sentence(self, text, fact, last=None):
        """Gives the list of what is wrong. fact: the one cited, or None. last: the place of the sentence before."""
        text = text.replace("’", "'").replace("–", "-").replace(" ", " ").strip()
        low, bad = text.lower(), []
        if m := re.search(UNSAFE, low):
            bad.append(f"“{m[0]}”: only official advice may say what is safe or what to do")
        named = self.all.findall(text)
        bare = self.all.sub(" ", text)
        if fact is None:
            if named or re.search(r"\d", bare) or re.search(WET, low) or re.search(STREETY, bare):
                bad.append("says something about the flood without a fact")
            return bad
        if len(re.findall(r"[.!?](?:\s|$)", text)) > 1 or ";" in text:
            bad.append("more than one sentence for one fact")
        for pattern, why in ((CERTAIN, "a forecast is not certain"), (SPELLED, "write this as the number in the fact")):
            if m := re.search(pattern, re.sub(r"\bmost (?:often|likely)\b", " ", bare.lower())):
                bad.append(f"“{m[0]}”: {why}")
        own = {fact.get("place"), fact.get("to"), fact.get("start"), *fact.get("via", ())} - {None}
        for n in named:
            if n not in own:
                bad.append(f"{n} is not in the fact")
        if m := re.search(STREETY, bare):
            bad.append(f"{m[0]} is not on the map")
        need = [p for p in (fact.get("place"), fact.get("to") if fact["kind"] in ("route", "length") else None) if p]
        if not all(p in named for p in need) and not (fact["kind"] not in ("route", "length") and last == fact.get("place") and re.search(AGAIN, low) and not named):
            bad.append("does not name " + " and ".join(p for p in need if p not in named))
        bad += self._numbers(bare, fact) + self._chance(bare, fact) + self._sense(bare, fact)
        return bad

    @staticmethod
    def _numbers(text, fact):
        bad, ok, times = [], _allowed(fact), _times(fact)
        found = set(re.findall(r"\b\d{1,2}:\d{2}\b", text))
        bad += [f"{t} is not a time in the fact" for t in sorted(found - times)]
        text = re.sub(r"\b\d{1,2}:\d{2}\b", " ", text)
        range_ = re.compile(r"(\d+)( ?- ?| to | and )(\d+) ?(cm|minutes|%)")
        text = range_.sub(r"\1 \4 \2 \3 \4", text)
        cms = set()
        for m in re.finditer(r"(\d+(?:[.,]\d+)?)\s?(%|per cent|[a-zA-Z]+)?", text):
            word = (m[2] or "").lower()
            unit = UNITS.get(word, "")
            value = float(m[1].replace(",", ""))
            if word in ("am", "pm", "m", "metres", "meters", "mm", "hours", "hour", "h", "ft", "in") and word != "in" or (value, unit) not in ok:
                bad.append(f"{m[0].strip()} is not in the fact")
            if unit == "cm":
                cms.add(value)
        if fact.get("before") and fact["before"] not in found:
            bad.append(f"leaves out that this holds only before {fact['before']}")
        if fact["kind"] == "chance" and fact["limit"] != 10 and fact["limit"] not in cms:
            bad.append(f"leaves out the depth, {fact['limit']} cm")
        if fact["kind"] == "when" and found != times:
            bad.append("give both times, from and to")
        if fact["kind"] == "depth" and cms - {fact["limit"]} != set(map(float, fact["range"])) - {fact["limit"]}:
            bad.append("give both depths, from and to")
        if fact["kind"] == "count" and not re.search(rf"\b{fact['hit']}\b", text):
            bad.append("leaves out how many")
        return bad

    @staticmethod
    def _chance(text, fact):
        low, bad, said = text.lower(), [], False
        if fact["kind"] in ("chance", "route", "block"):
            p = fact["n"] / fact["many"]
            rest = low
            for pattern, lo, hi in WORDS:
                for m in re.findall(rf"\b(?:{pattern})\b", rest):
                    said = True
                    if not lo <= p <= hi:
                        bad.append(f"“{m}” does not fit {fact['n']} of {fact['many']}")
                rest = re.sub(rf"\b(?:{pattern})\b", " ", rest)
            numbers = re.search(r"\d\s?%|per cent", low) or re.search(rf"\b{fact['n']} (?:of|out of|in) (?:the )?{fact['many']}\b", low)
            if re.search(rf"\b(?:all|every one of) (?:the |of the )?{fact['many']}\b", low):
                numbers = True
                if fact["n"] != fact["many"]:
                    bad.append("“all” does not fit")
            if re.search(rf"\b(?:none|not one|no version)\b(?: of (?:the )?{fact['many']})?", low):
                numbers = True
                if fact["n"]:
                    bad.append("“none” does not fit")
            if re.search(rf"\b{fact['many']}\b", low) and not numbers:
                bad.append(f"give the chance as {fact['n']} of {fact['many']}")
            if not (said or numbers):
                bad.append("leaves out the chance")
        elif fact["kind"] in ("when", "depth"):
            if not re.search(r"\b(?:if|when|in the versions|where)\b", low):
                bad.append("this holds only if the place floods: say “if”")
            if re.search(r"%|\b(?:likely|probabl|chance|unlikely)\b", low.replace("most likely", "")):
                bad.append("this fact holds no chance")
        return bad

    @staticmethod
    def _sense(text, fact):
        """Turned round: “below” for “or more”, “stays dry” for “floods”."""
        low, bad = text.lower(), []
        if fact["kind"] in ("chance", "block"):
            if m := re.search(LESS, low):
                bad.append(f"“{m[0]}”: the fact is about {fact['limit']} cm or more")
            if fact["n"] and (m := re.search(DRY, low)):
                bad.append(f"“{m[0]}”: the fact says how often it floods, not how often it does not")
        if fact["kind"] == "route":
            if re.search(r"\b(?:flood(?:s|ed)?(?! water)|blocked|cut off|under water|reached|not|no longer|fails?|impassable)\b", low):
                bad.append("the fact says how often the route stays clear")
            if not re.search(r"\b(?:clear|dry|avoids?|below|under|free)\b", low):
                bad.append("say that the route stays clear of water")
        if fact["kind"] in ("route", "length"):
            other = "careful" if fact["which"] == "shortest" else "shortest"
            if other in low or fact["which"] not in low:
                bad.append(f"say that this is the {'shortest' if fact['which'] == 'shortest' else 'more careful'} route")
        if fact["kind"] in ("when", "depth") and re.search(r"\b(?:latest|earliest|at the most|never|only|until|by)\b", low):
            bad.append("the range covers most versions, not all")
        return bad

    def answer(self, parts, facts):
        """parts: [{text, fact}] from the model. Gives the same with `wrong` for each."""
        book, last, out = {f["id"]: f for f in facts}, None, []
        for p in parts:
            fact, key = None, p.get("fact") or ""
            if key and key not in book:
                wrong = [f"there is no fact {key}"]
            else:
                fact = book.get(key)
                wrong = self.sentence(p["text"], fact, last)
            last = fact.get("place") if fact else last
            out.append(dict(text=p["text"], fact=key or None, wrong=wrong))
        return out
