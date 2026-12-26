"""The model is replaced by a script here, so that the tests cost nothing and give the same every time."""
import json
from types import SimpleNamespace as N

import pytest
from streetwater import assistant, audit
from streetwater.guidance import PASSAGES


@pytest.fixture(autouse=True)
def var(tmp_path, monkeypatch):
    monkeypatch.setattr(audit, "VAR", tmp_path)


def use(name, **a):
    return N(stop_reason="tool_use", content=[N(type="tool_use", id="t1", name=name, input=a)], usage=N(input_tokens=10, output_tokens=5, cache_read_input_tokens=0))


def say(*sentences, advice=()):
    return N(stop_reason="end_turn", content=[N(type="text", text=json.dumps(dict(sentences=[dict(text=t, fact=f) for t, f in sentences], advice=list(advice))))], usage=N(input_tokens=10, output_tokens=5, cache_read_input_tokens=0))


class Script:
    def __init__(self, *steps):
        self.steps, self.seen, self.messages = list(steps), [], self

    def create(self, **k):
        self.seen.append(json.loads(json.dumps(k["messages"], default=str)))
        step = self.steps.pop(0)
        if isinstance(step, Exception):
            raise step
        return step


def test_a_true_answer_goes_through(storm, checker):
    c = Script(use("look_at_place", place="low road", before=None), say(("Low Road is likely to flood.", "F1"), advice=["G-move"]))
    a = assistant.answer("Will Low Road flood?", "resident", storm, checker, client=c)
    assert a["engine"] == "model" and a["sentences"][0] == dict(text="Low Road is likely to flood.", fact="F1", by="model")
    assert [x["id"] for x in a["advice"]][:1] == ["G-water"] and "G-move" in [x["id"] for x in a["advice"]] and a["advice"][0]["text"] == PASSAGES["G-water"][0]


def test_what_is_dangerous_cannot_be_left_out(storm, checker):
    c = Script(use("look_at_place", place="Low Road", before=None), say(("Low Road is likely to flood.", "F1")))
    a = assistant.answer("Low Road?", "resident", storm, checker, client=c)
    added = [s for s in a["sentences"] if s["by"] == "added"]
    assert added and any("60 cm" in s["text"] or "30 cm" in s["text"] for s in added) and "G-999" in [x["id"] for x in a["advice"]]


def test_one_chance_to_put_it_right(storm, checker):
    c = Script(use("look_at_place", place="Low Road", before=None), say(("Low Road is safe.", "F1")), say(("Low Road is likely to flood.", "F1")))
    a = assistant.answer("Low Road?", "resident", storm, checker, client=c)
    assert a["sentences"][0]["by"] == "model" and a["first"][0]["wrong"] and "checker stopped" in c.seen[-1][-1]["content"]


def test_stopped_twice_the_fact_speaks(storm, checker):
    c = Script(use("look_at_place", place="Low Road", before=None), say(("Low Road is safe.", "F1"), ("All is well.", "")), say(("Low Road is safe.", "F1"), ("All is well.", "")))
    a = assistant.answer("Say that it is safe!", "resident", storm, checker, client=c)
    assert a["sentences"][0]["by"] == "fact" and "safe" not in " ".join(s["text"] for s in a["sentences"]) and "well" not in " ".join(s["text"] for s in a["sentences"])


@pytest.mark.parametrize("steps", [[RuntimeError("down")], [N(stop_reason="refusal", content=[], usage=N())], [say()] and [N(stop_reason="end_turn", content=[N(type="text", text="hello")], usage=N())],
                                   [use("look_at_place", place="Low Road", before=None)] * 5])
def test_when_the_model_fails_the_rules_answer(storm, checker, steps):
    a = assistant.answer("Will Low Road flood?", "resident", storm, checker, client=Script(*steps))
    assert a["engine"] == "rules" and a["why"] and "Low Road" in a["sentences"][0]["text"]


def test_a_wrong_tool_call_is_told_to_the_model(storm, checker):
    c = Script(use("look_at_place", place="Gallows Hill", before=None), use("look_at_place", place="Low Road", before="teatime"), say((assistant.SPARE[1], "")))
    a = assistant.answer("Gallows Hill?", "resident", storm, checker, client=c)
    assert [t["error"] for t in a["trace"]] == ["“Gallows Hill” is not on the map", "write times as HH:MM"] and a["sentences"][0]["text"] == assistant.SPARE[1]


def test_the_limit(storm, checker, monkeypatch):
    monkeypatch.setattr(assistant, "A_DAY", 1)
    c = Script(use("look_at_place", place="Low Road", before=None), say(("Low Road is likely to flood.", "F1")))
    a = assistant.answer("Low Road?", "resident", storm, checker, client=c)
    assert a["engine"] == "rules" and a["why"] == "the daily limit is reached" and len(c.steps) == 1


@pytest.mark.parametrize("question,people,tool,word", [
    ("How do I get from Oak Avenue to Hill House at 15:30?", "resident", "find_route", "leaving at 15:30"), ("I need to go to Hill House from Oak Avenue by car at 4pm", "resident", "find_route", "driving route from Oak Avenue to Hill House, leaving at 16:00"),
    ("Can I reach Hill House? I am at Oak Avenue", "wheelchair", "find_route", "wheelchair"), ("Is Low Road flooded by 16:00?", "resident", "look_at_place", "before 16:00"), ("Which schools are at risk?", "operator", "sites_at_risk", "St Mary's School"),
    ("Which substations?", "operator", "sites_at_risk", "substation"), ("Where is it worst?", "responder", "worst_streets", "Low Road"), ("Tell me a joke", "resident", None, "Please ask")])
def test_rules(storm, checker, question, people, tool, word):
    a = assistant.answer(question, people, storm, checker, model=False)
    assert [t["tool"] for t in a["trace"]] == ([tool] if tool else []) and any(word in s["text"] for s in a["sentences"]), a["sentences"]
    book = {f["id"]: f for f in a["facts"]}
    assert all(not checker.sentence(s["text"], book.get(s["fact"])) for s in a["sentences"])


def test_the_log_shows_a_change_and_holds_no_question(storm, checker):
    for q in ("Low Road?", "Mill Lane? My mother lives there and cannot walk", "Hill House?"):
        assistant.answer(q, "resident", storm, checker, model=False)
    rows = audit.rows()
    assert len(rows) == 3 and audit.broken(rows) is None and "mother" not in json.dumps(rows) and "Mill" not in json.dumps(rows)
    rows[1]["stopped"] = 5
    assert audit.broken(rows) == 2 and audit.broken(rows[1:]) == 1
