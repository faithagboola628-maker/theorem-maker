"""Command-line interface for the theorem prover."""
import argparse
from logic import LogicSyntaxError
from prover import ResolutionProver, verify_proof

def run(premises, conclusion, strategy):
    result = ResolutionProver().prove(premises, conclusion, strategy)
    print("\nAUTOMATED THEOREM PROVER")
    print("=" * 48)
    print("Premises:")
    for premise in premises:
        print(f"  {premise}")
    print(f"Conclusion: {conclusion}")
    print(f"Strategy:   {strategy}")
    print("\nRESULT:", "PROVED" if result.proved else "NOT PROVED")
    print(result.reason)
    print("\nPROOF TRACE")
    print("-" * 48)
    print(result.format_proof() or "(no clauses)")
    valid, message = verify_proof(result.steps)
    print("\nPROOF CHECK:", message)
    s = result.statistics
    print("\nSEARCH STATISTICS")
    print(f"  Resolution attempts: {s.resolution_attempts}")
    print(f"  New clauses:         {s.generated_clauses}")
    print(f"  Unit propagations:   {s.unit_propagations}")
    print(f"  Duplicate clauses:  {s.duplicate_clauses}")
    print(f"  Tautologies skipped:{s.tautologies:>4}")
    print(f"  Peak active clauses:{s.peak_active_clauses:>4}")
    if result.proved and not valid:
        raise RuntimeError("The generated proof did not pass verification.")
    return result

def main():
    parser = argparse.ArgumentParser(description="Prove propositional entailment using resolution.")
    parser.add_argument("--premise", action="append", default=[], help="A premise; repeat this flag.")
    parser.add_argument("--conclusion", help="The conclusion to prove.")
    parser.add_argument("--strategy", choices=["breadth_first", "shortest", "set_of_support"],
                        default="shortest")
    args = parser.parse_args()
    if args.conclusion is None:
        premises = ["P -> Q", "Q -> R", "P"]
        conclusion = "R"
        print("No arguments supplied; running the built-in example.")
    else:
        premises, conclusion = args.premise, args.conclusion
    try:
        run(premises, conclusion, args.strategy)
    except (LogicSyntaxError, ValueError) as exc:
        parser.error(str(exc))

if __name__ == "__main__":
    main()
