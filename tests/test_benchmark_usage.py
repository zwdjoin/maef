from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "benchmark_usage.py"
SPEC = importlib.util.spec_from_file_location("benchmark_usage", SCRIPT)
benchmark_usage = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(benchmark_usage)


class BenchmarkUsageTests(unittest.TestCase):
    def test_macos_ru_maxrss_bytes_are_reported_as_kib(self):
        self.assertEqual(benchmark_usage._max_rss_kib(24 * 1024 * 1024, "darwin"), 24 * 1024)

    def test_non_macos_ru_maxrss_kib_is_preserved(self):
        self.assertEqual(benchmark_usage._max_rss_kib(24576, "linux"), 24576)


if __name__ == "__main__":
    unittest.main()
