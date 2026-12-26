"""A log that shows when it has been changed. Each line holds the hash of the line before it.
It holds what the assistant did, never the question: a question can say where somebody lives and who cannot walk."""
import hashlib
import json
import os
import pathlib
import threading
import time

VAR = pathlib.Path(os.environ.get("STREETWATER_VAR", pathlib.Path(__file__).parents[1] / "var"))
LOCK = threading.Lock()


def _hash(row):
    return hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()


def rows():
    f = VAR / "log.jsonl"
    return [json.loads(line) for line in f.read_text().splitlines()] if f.exists() else []


def write(**what):
    with LOCK:
        VAR.mkdir(parents=True, exist_ok=True)
        old = rows()
        row = dict(n=len(old) + 1, at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **what, before=old[-1]["hash"] if old else "")
        row["hash"] = _hash(row)
        with (VAR / "log.jsonl").open("a") as f:
            f.write(json.dumps(row) + "\n")
        return row


def broken(log):
    """The number of the first line that does not fit, or None."""
    before = ""
    for i, row in enumerate(log, 1):
        rest = {k: v for k, v in row.items() if k != "hash"}
        if row.get("n") != i or row.get("before") != before or row.get("hash") != _hash(rest):
            return i
        before = row["hash"]
    return None
