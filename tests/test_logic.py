import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from logic import parse, to_cnf, LogicSyntaxError

class LogicTests(unittest.TestCase):
    def test_token_and_parse(self):
        self.assertEqual(parse("P & Q").op, "and")
    def test_implication(self):
        self.assertEqual(parse("P -> Q").op, "implies")
    def test_right_associative_implication(self):
        n = parse("P -> Q -> R")
        self.assertEqual(n.right.op, "implies")
    def test_precedence(self):
        self.assertEqual(parse("P | Q & R").right.op, "and")
    def test_negation(self):
        self.assertEqual(parse("~P").op, "not")
    def test_constants(self):
        self.assertEqual(parse("TRUE").value, True)
        self.assertEqual(parse("FALSE").value, False)
    def test_empty_formula_rejected(self):
        with self.assertRaises(LogicSyntaxError): parse("")
    def test_bad_token_rejected(self):
        with self.assertRaises(LogicSyntaxError): parse("P @ Q")
    def test_unclosed_parenthesis(self):
        with self.assertRaises(LogicSyntaxError): parse("(P & Q")
    def test_simple_cnf(self):
        clauses = to_cnf(parse("P & Q"))
        self.assertEqual(len(clauses), 2)
    def test_distribution(self):
        clauses = to_cnf(parse("P | (Q & R)"))
        self.assertEqual(len(clauses), 2)
    def test_tautology_removed(self):
        clauses = to_cnf(parse("P | ~P"))
        self.assertEqual(clauses, [])
    def test_false_is_empty_clause(self):
        self.assertEqual(to_cnf(parse("FALSE")), [frozenset()])

if __name__ == "__main__": unittest.main()
