"""Merge observed closure intervals and compute their complementary open windows."""

from datetime import UTC, datetime
import re

TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)")


def timestamp(value):
    if not isinstance(value, str) or not TIMESTAMP.fullmatch(value):
        raise ValueError("timestamps must use ISO 8601 date and time with a UTC offset")
    return datetime.fromisoformat(value).astimezone(UTC)


def window(value):
    if not isinstance(value, dict):
        raise ValueError("each interval must be an object with start and end")
    start = timestamp(value.get("start"))
    end = timestamp(value.get("end"))
    if start >= end:
        raise ValueError("intervals must have positive duration")
    return start, end


def interval(start, end):
    return {"start": start.isoformat().replace("+00:00", "Z"),
            "end": end.isoformat().replace("+00:00", "Z"),
            "seconds": int((end - start).total_seconds())}


def analyze(data):
    start, end = window(data.get("window"))
    rows = data.get("closures")
    if not isinstance(rows, list):
        raise ValueError("closures must be a list")
    clipped = []
    for row in rows:
        a, b = window(row)
        a, b = max(a, start), min(b, end)
        if a < b:
            clipped.append((a, b))
    merged = []
    for a, b in sorted(clipped):
        if merged and a <= merged[-1][1]:
            old_start, old_end = merged[-1]
            merged[-1] = old_start, max(b, old_end)
        else:
            merged.append((a, b))
    open_periods = []
    cursor = start
    for a, b in merged:
        if cursor < a:
            open_periods.append(interval(cursor, a))
        cursor = b
    if cursor < end:
        open_periods.append(interval(cursor, end))
    closed_periods = [interval(a, b) for a, b in merged]
    return {"window": interval(start, end), "closures": closed_periods, "open": open_periods,
            "longest_open_seconds": max((item["seconds"] for item in open_periods), default=0),
            "closed_seconds": sum(entry["seconds"] for entry in closed_periods),
            "open_seconds": sum(entry["seconds"] for entry in open_periods)}


def render(report):
    period = report["window"]
    lines = [f'Window: {period["start"]} to {period["end"]}', "",
             f'Closed {report["closed_seconds"] / 60:g} min | Open {report["open_seconds"] / 60:g} min', ""]
    for group, label in [("closures", "Closed"), ("open", "Open")]:
        lines.append(f"{label} (UTC)")
        for item in report[group]:
            lines.append(f'  {item["start"]} to {item["end"]}  ({item["seconds"] / 60:g} min)')
        if not report[group]:
            lines.append("  None")
    lines.append(f'Longest open seconds: {report["longest_open_seconds"]}')
    return "\n".join(lines)
