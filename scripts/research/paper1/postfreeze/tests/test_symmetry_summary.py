import importlib.util
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "summary", Path(__file__).resolve().parents[1] / "summarize_symmetry.py")
summary = importlib.util.module_from_spec(spec)
spec.loader.exec_module(summary)


class SummaryTests(unittest.TestCase):
    def test_rejects_incomplete_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "result.txt").write_text("exit_code=1\n")
            (d / "stdout.log").write_text("Incomplete")
            with self.assertRaises(ValueError):
                summary.parse_run(d)

    def test_parses_complete_run(self):
        # Datos artificiales exclusivos de esta prueba del analizador.
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "result.txt").write_text("exit_code=0\nstart_utc=2026-01-01T00:00:00Z\nend_utc=2026-01-01T00:00:10Z\n")
            (d / "profile.cfg").write_text("SPECIFICATION Spec")
            (d / "stdout.log").write_text("Model checking completed. No error has been found.\n"
                "1,200 states generated, 300 distinct states found, 0 states left on queue.\n"
                "The depth of the complete state graph search is 4.")
            row = summary.parse_run(d)
            self.assertEqual((row["seconds"], row["generated"], row["distinct"], row["depth"]), (10, 1200, 300, 4))


class CollectionTests(unittest.TestCase):
    def test_rejects_missing_runs_and_modified_files(self):
        import hashlib
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "run-metadata.txt").write_text(
                "sha256=936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88\nrepetitions=2\n")
            with self.assertRaises(ValueError):
                summary.collect(root, 2)
            (root / "run-metadata.txt").write_text(
                "sha256=936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88\nrepetitions=1\n")
            run = root / "rep01"
            run.mkdir()
            names = ("profile.cfg", "stdout.log", "stderr.log", "result.txt",
                     "CrossShardCommitLargeSymmetry.tla", "CrossShardCommit.tla")
            for name in names:
                (run / name).write_text("fixture")
            digest = hashlib.sha256(b"fixture").hexdigest()
            (run / "SHA256SUMS.txt").write_text("".join(f"{digest}  {n}\n" for n in names))
            (run / "stdout.log").write_text("changed")
            with self.assertRaisesRegex(ValueError, "Huella"):
                summary.collect(root, 1)
