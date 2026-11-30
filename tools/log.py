"""Append one entry to docs/log.jsonl. Usage: log.py <decision|incident|action> "what" ["why"] """
import datetime
import json
import pathlib
import sys

kind, what = sys.argv[1], sys.argv[2]
why = sys.argv[3] if len(sys.argv) > 3 else ""
entry = {
    "time": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
    "type": kind,
    "what": what,
    "why": why,
}
path = pathlib.Path(__file__).resolve().parent.parent / "docs" / "log.jsonl"
with path.open("a", encoding="utf-8") as f:
    f.write(json.dumps(entry, ensure_ascii=False) + "\n")
