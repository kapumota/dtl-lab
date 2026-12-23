import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[5]
CFG = ROOT / "specs/tla/postfreeze/large_symmetry.cfg"
MODULE = ROOT / "specs/tla/CrossShardCommitLargeSymmetry.tla"
RUNNER = ROOT / "specs/tla/postfreeze/run_large_symmetry.sh"


class LargeSymmetryProfileTests(unittest.TestCase):
    def test_large_profile_constants_and_seven_properties(self):
        text = CFG.read_text()
        for expected in (
            'Shards = {s1, s2, s3, s4}',
            'Transfers = {t1, t2, t3}',
            'Validators = {v1, v2, v3, v4}',
            'Quorum = 3', 'ReceiptCopies = 2', 'DelayedCopies = {2}',
            'EnableTimeout = TRUE',
        ):
            self.assertIn(expected, text)
        self.assertEqual(7, sum(line.startswith("INVARIANT ") for line in text.splitlines()))
        # TLC admite una sola declaracion SYMMETRY por archivo de configuracion.
        symmetry = [line for line in text.splitlines() if line.startswith("SYMMETRY ")]
        self.assertEqual(["SYMMETRY AllSymmetry"], symmetry)

    def test_each_symmetry_preserves_its_model_value_sort(self):
        text = MODULE.read_text()
        for expected in (
            'ShardSymmetry == Permutations(Shards)',
            'TransferSymmetry == Permutations(Transfers)',
            'ValidatorSymmetry == Permutations(Validators)',
            'AllSymmetry == ShardSymmetry \\cup TransferSymmetry \\cup ValidatorSymmetry',
        ):
            self.assertIn(expected, text)
        self.assertIn("936a2620", RUNNER.read_text())


if __name__ == "__main__":
    unittest.main()
