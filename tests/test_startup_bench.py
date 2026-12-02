"""The startup bench (work package 1.9) can start the engine from the checkout and time it."""

from __future__ import annotations

import argparse
import unittest

from scripts import startup_bench


class StartupBenchTests(unittest.TestCase):
    def test_source_run_records_ordered_timings_for_every_launch(self) -> None:
        args = argparse.Namespace(
            source=True, executable=None, runs=1, cold=False, purge=False, env=None, output=None
        )
        result = startup_bench.run(args)
        self.assertEqual(result["mode"], "source")
        self.assertEqual(len(result["warm"]), 1)
        sample = result["warm"][0]
        # Handshake comes before health, health before the first screen is filled.
        self.assertLessEqual(sample["handshake"], sample["health"])
        self.assertLessEqual(sample["health"], sample["first_screen"])
        self.assertIn("first_screen", result["summary"]["warm"])


if __name__ == "__main__":
    unittest.main()
