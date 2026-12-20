"""Generate deterministic synthetic traces; these are not robot measurements."""
import csv
import math
from pathlib import Path


def generate(folder):
    folder.mkdir(exist_ok=True, parents=True)
    for name, decay in (("fast_recovery", 3.8), ("slow_recovery", 1.34)):
        with (folder/f"{name}.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(("time_s", "angle_deg"))
            for step in range(301):
                t = step/50
                u = max(0, t-1)
                angle = 0.14*math.sin(23*t)
                if t >= 1:
                    angle += 9*math.exp(-decay*u)*math.cos(5.5*u)
                writer.writerow((f"{t:.2f}", f"{angle:.5f}"))


if __name__ == "__main__":
    generate(Path("examples"))
