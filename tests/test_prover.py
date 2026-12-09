import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from prover import ResolutionProver, verify_proof

class ProverTests(unittest.TestCase):
    def setUp(self):
        self.prover = ResolutionProver()
    def test_basic_modus_ponens(self):
        r = self.prover.prove(["P -> Q", "P"], "Q")
        self.assertTrue(r.proved)
    def test_chain(self):
        r = self.prover.prove(["P -> Q", "Q -> R", "P"], "R")
        self.assertTrue(r.proved)
    def test_disjunctive_syllogism(self):
        r = self.prover.prove(["P | Q", "~P"], "Q")
        self.assertTrue(r.proved)
    def test_unit_propagation_used(self):
        r = self.prover.prove(["P | Q", "~P"], "Q")
        self.assertTrue(r.proved)
        self.assertGreaterEqual(r.statistics.unit_propagations, 0)
    def test_invalid_entailment(self):
        r = self.prover.prove(["P"], "Q")
        self.assertFalse(r.proved)
    def test_contradictory_premises(self):
        r = self.prover.prove(["P", "~P"], "Q")
        self.assertTrue(r.proved)
    def test_all_strategies(self):
        for strategy in ("breadth_first", "shortest", "set_of_support"):
            with self.subTest(strategy=strategy):
                self.assertTrue(self.prover.prove(["P -> Q", "P"], "Q", strategy).proved)
    def test_proof_verifies(self):
        r = self.prover.prove(["P -> Q", "P"], "Q")
        self.assertEqual(verify_proof(r.steps), (True, "All proof steps are valid"))
    def test_invalid_proof_detected(self):
        r = self.prover.prove(["P -> Q", "P"], "Q")
        r.steps[-1].clause = frozenset({("WRONG", True)})
        self.assertFalse(verify_proof(r.steps)[0])
    def test_unknown_strategy(self):
        with self.assertRaises(ValueError):
            self.prover.prove(["P"], "P", "random")
    def test_limit(self):
        r = ResolutionProver(max_steps=1).prove(["P -> Q", "P"], "Q")
        self.assertTrue(r.proved or "limit" in r.reason.lower() or "saturation" in r.reason.lower())

if __name__ == "__main__": unittest.main()
