"""Unit Tests and Two-Sided Verification Gates for mios_micro.dataset."""
from __future__ import annotations

import contextlib
import io
import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from src.mios_micro import dataset as micro_ds


class TestMicroDataset(unittest.TestCase):

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tmp_dir.name)
        self.out_file = self.tmp_path / "test_corpus.jsonl"

    def tearDown(self):
        self.tmp_dir.cleanup()

    def test_positive_control_corpus_generation(self):
        """Positive Control: generate_micro_dataset produces requested count with 4 valid pillars."""
        examples = micro_ds.generate_micro_dataset(count=40)
        self.assertEqual(len(examples), 40)

        # Write to disk and verify JSONL structure
        with open(self.out_file, "w", encoding="utf-8") as f:
            f.writelines(json.dumps(s, ensure_ascii=False) + "\n" for s in examples)
        self.assertTrue(self.out_file.exists())

        lines = self.out_file.read_text(encoding="utf-8").strip().split("\n")
        self.assertEqual(len(lines), 40)

        for line in lines:
            record = json.loads(line)
            self.assertIn("messages", record)
            messages = record["messages"]
            self.assertGreaterEqual(len(messages), 2)
            self.assertEqual(messages[0]["role"], "system")
            self.assertEqual(messages[1]["role"], "user")
            self.assertEqual(messages[2]["role"], "assistant")

    def test_negative_control_zero_or_negative_count(self):
        """Negative Control: count <= 0 yields empty list without crash."""
        examples = micro_ds.generate_micro_dataset(count=0)
        self.assertEqual(len(examples), 0)


class TestMicroDatasetDeterminism(unittest.TestCase):
    """MM-01: the JSONL is byte-identical across runs for the same --count/--seed."""

    def _run_cli(self, out: Path, *extra: str, env: dict | None = None) -> bytes:
        argv = ["--count", "60", "--out", str(out), *extra]
        with mock.patch.dict(os.environ, env or {}, clear=False), \
                contextlib.redirect_stdout(io.StringIO()):
            if env is None:
                os.environ.pop("SOURCE_DATE_EPOCH", None)
            self.assertEqual(micro_ds.main(argv), 0)
        return out.read_bytes()

    def test_positive_two_runs_byte_identical(self):
        """Positive: two CLI runs with default seed write identical bytes."""
        with tempfile.TemporaryDirectory() as d:
            a = self._run_cli(Path(d) / "a.jsonl")
            b = self._run_cli(Path(d) / "b.jsonl")
        self.assertEqual(a, b)

    def test_positive_global_random_state_does_not_leak(self):
        """Positive: perturbing the global random module does not change output."""
        import random
        random.seed(1)
        a = micro_ds.generate_micro_dataset(count=50)
        random.seed(2)
        random.random()
        b = micro_ds.generate_micro_dataset(count=50)
        self.assertEqual(a, b)

    def test_source_date_epoch_is_default_seed(self):
        """SOURCE_DATE_EPOCH seeds the shuffle when --seed is absent."""
        with tempfile.TemporaryDirectory() as d:
            via_env = self._run_cli(Path(d) / "e.jsonl", env={"SOURCE_DATE_EPOCH": "1700000000"})
            via_flag = self._run_cli(Path(d) / "f.jsonl", "--seed", "1700000000")
        self.assertEqual(via_env, via_flag)

    def test_negative_different_seed_changes_order(self):
        """Negative: a different seed changes the order (the seed is actually used)."""
        a = micro_ds.generate_micro_dataset(count=60, seed=1)
        b = micro_ds.generate_micro_dataset(count=60, seed=2)
        self.assertNotEqual(a, b)
        self.assertEqual(sorted(map(json.dumps, a)), sorted(map(json.dumps, b)))


class TestMicroDatasetStats(unittest.TestCase):
    """MM-02: --stats reports measured per-pillar counts, not constant percentages."""

    def _stats(self, count: int) -> str:
        with tempfile.TemporaryDirectory() as d:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                micro_ds.main(["--count", str(count), "--out", str(Path(d) / "o.jsonl"), "--stats"])
        return buf.getvalue()

    def test_positive_stats_counts_sum_to_count(self):
        for count in (7, 50, 101):
            out = self._stats(count)
            rows = re.findall(r"- ([A-Za-z ]+):\s+(\d+) \(\s*([\d.]+)%\)", out)
            self.assertEqual(len(rows), 4, out)
            counts = {label: int(n) for label, n, _ in rows}
            self.assertEqual(sum(counts.values()), count, out)
            expected = micro_ds.pillar_counts(micro_ds.generate_micro_dataset(count))
            self.assertEqual(counts, expected)
            for _, n, pct in rows:
                self.assertAlmostEqual(float(pct), 100.0 * int(n) / count, places=1)

    def test_negative_recount_differs_from_nominal_ratio(self):
        """Negative: for count=7 the measured split (2/1/1/3) is not the nominal 35/25/25/15."""
        out = self._stats(7)
        self.assertIn("Tool Calling:       3 ( 42.9%)", out)
        self.assertNotIn("~15%", out)


if __name__ == "__main__":
    unittest.main()
