"""Exercise the documented CLI with a real fixture and targeted edge cases."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def invoke(path):
    return subprocess.run([sys.executable, "-X", "utf8", "app.py", str(path), "--json"], cwd=ROOT,
                          text=True, capture_output=True, encoding="utf-8", timeout=15)


def rejects(payload):
    with TemporaryDirectory() as temporary:
        path = Path(temporary) / "bad.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        result = invoke(path)
        assert result.returncode == 2 and "error:" in result.stderr.lower(), result


sample = invoke("sample.json")
assert sample.returncode == 0, sample.stderr
report = json.loads(sample.stdout)
rejects([])

from core import analyze

assert report["closed_seconds"] == 4200
assert report["open_seconds"] == 3000
assert [r["seconds"] for r in report["closures"]] == [2700, 900, 600]
assert [r["seconds"] for r in report["open"]] == [1500, 1500]
assert report["closures"][-1]["start"] == "2026-12-06T13:50:00Z"
window = {"start": "2026-12-06T12:00Z", "end": "2026-12-06T13:00Z"}
assert analyze({"window": window, "closures": []})["open_seconds"] == 3600
assert analyze({"window": window, "closures": [window, window]})["open"] == []
rejects({"window": dict(window, start="2026-12-06T12:00"), "closures": []})
rejects({"window": window, "closures": [dict(window, end=window["start"])]})

print("Synthetic sample and edge cases passed.")

root = Path(__file__).resolve().parent
with TemporaryDirectory() as directory:
    path = Path(directory) / "case.json"
    data = json.loads((root / "sample.json").read_text(encoding="utf-8"))
    data.update({'window': {'start': '2025-01-01T00:00Z', 'end': '2025-01-01T01:00Z'}, 'closures': [{'start': '2025-01-01T00:10Z', 'end': '2025-01-01T00:20Z'}, {'start': '2025-01-01T00:20Z', 'end': '2025-01-01T00:30Z'}]})
    path.write_text(json.dumps(data), encoding="utf-8-sig")
    args = [sys.executable, "app.py"] + [str(path)]
    text = subprocess.check_output(args, cwd=root, timeout=30)
    assert b"Longest open seconds:" in text
    args.append("--json")
    actual = json.loads(subprocess.check_output(args, cwd=root, timeout=30))
    assert actual["longest_open_seconds"] == 1800, actual

    data.update({'closures': [{}]})
    path.write_text(json.dumps(data), encoding="utf-8")
    bad = subprocess.run(args, cwd=root, capture_output=True, timeout=30)
    assert bad.returncode == 2 and bad.stderr and not bad.stdout, bad
print("longest_open_seconds and input validation passed.")
