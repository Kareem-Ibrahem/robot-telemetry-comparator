"""Compare two timestamped tilt-angle logs from step-disturbance experiments."""
import argparse
import csv
import json
import math
from pathlib import Path


def load(path):
    samples = []
    with path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        if not {"time_s", "angle_deg"}.issubset(reader.fieldnames or []):
            raise ValueError(f"{path}: expected columns time_s and angle_deg")
        for line, row in enumerate(reader, 2):
            try:
                t, angle = float(row["time_s"]), float(row["angle_deg"])
            except (TypeError, ValueError):
                raise ValueError(f"{path}:{line}: expected numeric time and angle") from None
            if not (math.isfinite(t) and math.isfinite(angle)):
                raise ValueError(f"{path}:{line}: non-finite value")
            if samples and t <= samples[-1][0]:
                raise ValueError(f"{path}:{line}: timestamps must strictly increase")
            samples.append((t, angle))
    if len(samples) < 3:
        raise ValueError(f"{path}: expected at least three samples")
    return samples


def metrics(samples, event, band, hold):
    before = [a for t, a in samples if t < event]
    after = [(t, a) for t, a in samples if t >= event]
    if len(before) < 2 or len(after) < 2:
        raise ValueError("event must leave at least two samples before and after")
    baseline = math.fsum(before) / len(before)
    rms = math.sqrt(math.fsum((a - baseline) ** 2 for a in before) / len(before))
    peak = max(abs(a - baseline) for _, a in after)
    start = None
    recovered = None
    for t, a in after:
        if abs(a - baseline) > band:
            start = None
        else:
            if start is None:
                start = t
            if t - start + 1e-10 >= hold:
                recovered = start - event
                break
    return {
        "baseline_deg": round(baseline, 3),
        "pre_event_rms_deg": round(rms, 3),
        "peak_deviation_deg": round(peak, 3),
        "recovery_s": round(recovered, 3) if recovered is not None else None,
    }


def svg(logs, event, reports, band):
    width, height = 900, 460
    left, right, top, bottom = 78, 870, 76, 377
    lo = min(run[0][0] for run in logs)
    hi = max(run[-1][0] for run in logs)
    max_abs = max(band * 1.15, 1, *(abs(a-rep["baseline_deg"]) for run, rep in zip(logs, reports) for _, a in run))
    cap = math.ceil(max_abs * 1.08)
    x = lambda t: left + (t-lo)/(hi-lo)*(right-left)
    y = lambda a: top + (cap-a)/(2*cap)*(bottom-top)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title description">',
             '<title id="title">Robot telemetry: comparison of two runs</title>',
             '<desc id="description">Baseline-centred tilt over time. The dashed marker is the disturbance. The shaded band is the recovery tolerance.</desc>',
             f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
             '<g font-family="system-ui, sans-serif" fill="#223149">',
             '<text x="78" y="35" font-size="24" font-weight="700">Robot telemetry: step-disturbance comparison</text>',
             '<text x="78" y="58" font-size="13">Tilt relative to each run’s pre-event mean</text>',
             f'<rect x="{left}" y="{y(band):.2f}" width="{right-left}" height="{y(-band)-y(band):.2f}" fill="#eaf3ff"/>']
    for n in range(5):
        val = cap*(1-n/2)
        yy = y(val)
        parts += [f'<path d="M {left} {yy:.2f} H {right}" stroke="#d7e0eb"/>', f'<text x="{left-10}" y="{yy+4:.2f}" text-anchor="end" font-size="12">{val:g}</text>']
    for n in range(7):
        t = lo+(hi-lo)*n/6
        xx = x(t)
        parts += [f'<path d="M {xx:.2f} {top} V {bottom}" stroke="#edf0f5"/>', f'<text x="{xx:.2f}" y="{bottom+20}" text-anchor="middle" font-size="12">{t:g}</text>']
    parts += [f'<path d="M {left} {top} V {bottom} H {right}" fill="none" stroke="#64758a"/>',
              f'<path d="M {x(event):.2f} {top} V {bottom}" stroke="#6e768a" stroke-dasharray="6 4"/>']
    for n, (run, report, color) in enumerate(zip(logs, reports, ("#145da6", "#a53b1f"))):
        points = " ".join(f"{x(t):.2f},{y(a-report['baseline_deg']):.2f}" for t, a in run)
        parts.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2.4"/>')
        xx = left + 190*n
        parts += [f'<path d="M {xx} 425 h 26" stroke="{color}" stroke-width="3"/>',
                  f'<text x="{xx+34}" y="429" font-size="13">Run {"AB"[n]}</text>']
    parts += ['<text x="450" y="399" dy="14" font-size="13">Time (s)</text>',
              '<text x="20" y="235" transform="rotate(-90 20 235)" font-size="13">Tilt (°)</text>',
              '<text x="470" y="429" font-size="13">Dashed: event · Shaded: tolerance band</text>', '</g></svg>']
    return "\n".join(parts) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_a", type=Path)
    parser.add_argument("run_b", type=Path)
    parser.add_argument("--event", type=float, required=True, help="disturbance time, in seconds, for both runs")
    parser.add_argument("--band", type=float, default=1.0, help="tolerance in degrees")
    parser.add_argument("--hold", type=float, default=0.5, help="duration in tolerance, in seconds")
    parser.add_argument("--out", type=Path, default=Path("output"))
    args = parser.parse_args()
    if not all(map(math.isfinite, (args.event, args.band, args.hold))) or args.band <= 0 or args.hold <= 0:
        parser.error("event must be finite; band and hold must also be positive")
    try:
        logs = [load(p) for p in (args.run_a, args.run_b)]
        reports = [metrics(run, args.event, args.band, args.hold) for run in logs]
        args.out.mkdir(exist_ok=True, parents=True)
        result = dict(event_s=args.event, band_deg=args.band, hold_s=args.hold, run_a=reports[0], run_b=reports[1])
        (args.out/"summary.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
        (args.out/"comparison.svg").write_text(svg(logs, args.event, reports, args.band), encoding="utf-8")
    except (ValueError, OSError) as exc:
        parser.exit(2, f"error: {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
