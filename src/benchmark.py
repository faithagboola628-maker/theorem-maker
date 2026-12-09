"""Small reproducible strategy comparison."""
from time import perf_counter
from prover import ResolutionProver

CASES = [
    (["P -> Q", "Q -> R", "P"], "R"),
    (["P | Q", "~P"], "Q"),
    (["P -> Q", "Q -> P"], "P -> Q"),
    (["A | B", "~A | C", "~B | C"], "C"),
    (["P | Q", "~P | R", "~Q | R"], "R"),
]

def main():
    print(f"{'CASE':<7}{'STRATEGY':<18}{'PROVED':<9}{'STEPS':<9}{'ATTEMPTS':<12}{'TIME (ms)'}")
    print("-" * 75)
    for i, (premises, conclusion) in enumerate(CASES, 1):
        for strategy in ("breadth_first", "shortest", "set_of_support"):
            start = perf_counter()
            result = ResolutionProver().prove(premises, conclusion, strategy)
            elapsed = (perf_counter() - start) * 1000
            print(f"{i:<7}{strategy:<18}{str(result.proved):<9}{len(result.steps):<9}"
                  f"{result.statistics.resolution_attempts:<12}{elapsed:.3f}")
if __name__ == "__main__":
    main()
