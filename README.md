# Drawbridge Log Interval Merge

Merge overlapping synthetic bridge closures and report open intervals inside a requested time window.

![Terminal capture of the synthetic sample](docs/demo.webp)

## Run

Run the bundled sample and checks from this folder with Python 3.11 or later.

```sh
python app.py sample.json
python check.py
```

Add `--json` to print the full report as JSON.

## Input and interpretation

Supply an observation `window` and a `closures` list. Each interval has `start` and `end` ISO 8601 timestamps with either an explicit UTC offset or `Z`. Seconds are optional. The end must follow the start.

Closures are clipped to the window, then overlapping and touching intervals are joined. Open intervals are the complement of the known closures inside the requested window. The result is expressed in UTC and assumes the provided closure log is complete for that window. It is a retrospective analysis of the supplied sample.

## Report field `longest_open_seconds`

Measure the longest uninterrupted opening in seconds after merging closures. Fully closed windows return zero. JSON input supports UTF-8 with or without a byte order mark.
