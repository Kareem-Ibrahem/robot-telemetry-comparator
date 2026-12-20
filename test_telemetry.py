import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from telemetry import load, metrics


class TelemetryTests(unittest.TestCase):
    def test_baseline_centres_the_signal(self):
        samples = [(0, 3), (0.5, 3), (1, 7), (1.3, 3.5), (1.9, 3.2)]
        result = metrics(samples, 1, 1, 0.5)
        self.assertEqual(result["peak_deviation_deg"], 4)
        self.assertEqual(result["recovery_s"], 0.3)

    def test_unstable_trace_is_not_recovered(self):
        samples = [(0, 0), (0.5, 0), (1, 3), (1.3, .5), (1.6, 2)]
        self.assertIsNone(metrics(samples, 1, 1, 0.5)["recovery_s"])

    def test_rejects_duplicate_timestamps(self):
        with tempfile.TemporaryDirectory() as folder:
            filename = Path(folder)/"bad.csv"
            filename.write_text("time_s,angle_deg\n0,0\n1,0\n1,5\n")
            with self.assertRaisesRegex(ValueError, "strictly increase"):
                load(filename)

    def test_rejects_invalid_csv_header(self):
        with tempfile.TemporaryDirectory() as folder:
            filename = Path(folder)/"bad.csv"
            filename.write_text("time,tilt\n0,0\n")
            with self.assertRaisesRegex(ValueError, "expected columns"):
                load(filename)

    def test_cli_writes_reproducible_outputs(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            subprocess.run([sys.executable, "telemetry.py", "examples/fast_recovery.csv",
                            "examples/slow_recovery.csv", "--event", "1", "--out", str(out)],
                           capture_output=True, check=True)
            data = json.loads((out/"summary.json").read_text())
            self.assertLess(data["run_a"]["recovery_s"], data["run_b"]["recovery_s"])
            self.assertIn("<svg", (out/"comparison.svg").read_text())


if __name__ == "__main__":
    unittest.main()
