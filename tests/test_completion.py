import argparse
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import smoke


class TestCompletion(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.args = argparse.Namespace(
            runtime=self.root / "mock.exe", logs_dir=self.root / "logs",
            device="Vulkan1", gpu_layers=99, timeout=120,
        )
        self.case = {"id": "fixture", "problem": "A problem", "decision": "A decision"}

    def run_with(self, result=None, error=None):
        with patch.object(smoke.subprocess, "run", return_value=result, side_effect=error):
            return smoke.run_case(
                "mistral", self.case, smoke.SEEDS[0], self.root / "cases.jsonl",
                self.root / "mock.gguf", self.args,
            )

    def test_requires_nonempty_answer_with_terminal_marker(self):
        for stdout, succeeds in (
            (b"", False), (b"Partial text", False), (b"[end of text]", False),
            (b"Text [end of text] followed by more output", False),
            (b"Complete answer [end of text]\r\n", True),
        ):
            with self.subTest(stdout=stdout):
                meta = self.run_with(subprocess.CompletedProcess([], 0, stdout, b"native stderr"))
                self.assertEqual(meta["failure"] is None, succeeds)
                folder = Path(meta["log_dir"])
                self.assertEqual((folder / "stdout.bin").read_bytes(), stdout)
                self.assertEqual((folder / "stderr.bin").read_bytes(), b"native stderr")
                self.assertTrue((folder / "metadata.json").is_file())

    def test_nonzero_exit_fails_even_with_terminal_marker(self):
        meta = self.run_with(subprocess.CompletedProcess([], 3, b"Text [end of text]", b"error"))
        with self.assertRaisesRegex(SystemExit, "runtime returned 3"):
            smoke.require_success(meta)

    def test_timeout_preserves_partial_output(self):
        error = subprocess.TimeoutExpired([], self.args.timeout, b"partial output", b"partial stderr")
        meta = self.run_with(error=error)
        self.assertIn("timed out", meta["failure"])
        folder = Path(meta["log_dir"])
        self.assertEqual((folder / "stdout.bin").read_bytes(), b"partial output")
        self.assertEqual((folder / "stderr.bin").read_bytes(), b"partial stderr")


if __name__ == "__main__":
    unittest.main()
