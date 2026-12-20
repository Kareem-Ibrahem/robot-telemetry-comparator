# Robot Telemetry Comparator

A Python command-line tool that compares tilt-angle logs from two runs of a self-balancing robot after a disturbance. It produces an overlay plot and a JSON summary. The repository examples are deterministic synthetic traces, not university files or measurements from hardware.

![Synthetic comparison of two tilt-angle traces](demo/comparison.svg)

## Run the demo

Python 3.9 or later; no third-party packages.

```sh
python telemetry.py examples/fast_recovery.csv examples/slow_recovery.csv --event 1 --out output
python -m unittest -v
```

Open `output/comparison.svg` and `output/summary.json`. On Windows, use `py` if `python` is not on your PATH. Recreate the input fixtures with `python generate_examples.py`.

| Synthetic run | Peak deviation | Recovery |
| --- | ---: | ---: |
| A (fast decay) | 8.871° | 0.62 s |
| B (slow decay) | 8.871° | 1.72 s |

The two runs start with the same disturbance amplitude; the slower decay takes longer to return to the tolerance band. These numbers verify the analysis workflow, not real robot performance.

## CSV format and metrics

Supply `time_s,angle_deg` columns with strictly increasing timestamps and finite angles. Align the runs to the same event time. The tool subtracts each run’s mean pre-event tilt and reports pre-event RMS variation and peak post-event deviation.

Recovery is the first sampled time after the event that starts a continuous sequence of samples within the tolerance band for at least the hold duration. Defaults: ±1° for 0.5 s. Pass `--band` and `--hold` to change those values. If the capture ends before recovery is confirmed, the JSON field is `null`. Recovery is sample-based: sparse logs cannot prove what happened between samples.

This is an offline analysis tool. It does not configure or control a robot.
