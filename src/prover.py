"""Resolution refutation engine with integrated unit propagation."""
from __future__ import annotations
from dataclasses import dataclass, field
from itertools import combinations
from logic import Clause, Literal, parse, negate, to_cnf, clause_text

@dataclass
class ProofStep:
    number: int
    clause: Clause
    rule: str
    parents: tuple[int, int] | None = None
    pivot: str | None = None
    origin: str = ""

@dataclass
class Statistics:
    resolution_attempts: int = 0
    generated_clauses: int = 0
    unit_propagations: int = 0
    duplicate_clauses: int = 0
    tautologies: int = 0
    subsumed_clauses: int = 0
    peak_active_clauses: int = 0

@dataclass
class ProofResult:
    proved: bool
    steps: list[ProofStep]
    statistics: Statistics
    strategy: str
    reason: str = ""

    @property
    def empty_step(self):
        return next((s for s in self.steps if not s.clause), None)

    def format_proof(self) -> str:
        lines = []
        for step in self.steps:
            if step.rule == "input":
                lines.append(f"{step.number:>3}. {clause_text(step.clause):<30} input: {step.origin}")
            else:
                lines.append(
                    f"{step.number:>3}. {clause_text(step.clause):<30} "
                    f"{step.rule} from {step.parents} on {step.pivot}"
                )
        return "\n".join(lines)

def resolve(a: Clause, b: Clause, pivot: str) -> Clause | None:
    positive, negative = (pivot, True), (pivot, False)
    if positive not in a or negative not in b:
        if negative not in a or positive not in b:
            return None
    merged = (a - {positive, negative}) | (b - {positive, negative})
    if any((atom, not sign) in merged for atom, sign in merged):
        return None
    return frozenset(merged)

def verify_proof(steps: list[ProofStep]) -> tuple[bool, str]:
    known: dict[int, Clause] = {}
    for step in steps:
        if step.number in known:
            return False, f"Repeated step number {step.number}"
        if step.rule == "input":
            if step.parents is not None:
                return False, f"Input step {step.number} unexpectedly has parents"
        else:
            if step.parents is None or step.pivot is None:
                return False, f"Derived step {step.number} is missing proof metadata"
            p1, p2 = step.parents
            if p1 not in known or p2 not in known:
                return False, f"Step {step.number} refers to a parent that has not appeared"
            derived = resolve(known[p1], known[p2], step.pivot)
            if derived is None or derived != step.clause:
                return False, f"Invalid resolution step {step.number}"
        known[step.number] = step.clause
    return True, "All proof steps are valid"

class ResolutionProver:
    def __init__(self, max_steps: int = 20000):
        self.max_steps = max_steps

    def prove(self, premises: list[str], conclusion: str,
              strategy: str = "shortest") -> ProofResult:
        if strategy not in {"breadth_first", "shortest", "set_of_support"}:
            raise ValueError("Unknown strategy. Choose breadth_first, shortest, or set_of_support.")
        steps: list[ProofStep] = []
        stats = Statistics()
        seen: set[Clause] = set()
        support: set[int] = set()

        def add_input(clause: Clause, origin: str, is_support=False):
            if clause in seen:
                return None
            number = len(steps) + 1
            steps.append(ProofStep(number, clause, "input", origin=origin))
            seen.add(clause)
            if is_support:
                support.add(number)
            return number

        # Convert premises and the negated goal to clauses.
        for index, formula in enumerate(premises, 1):
            for clause in to_cnf(parse(formula)):
                add_input(clause, f"premise {index}: {formula}")
        for clause in to_cnf(negate(parse(conclusion))):
            add_input(clause, f"negated conclusion: ~({conclusion})", True)

        if any(not step.clause for step in steps):
            return ProofResult(True, steps, stats, strategy, "The input clauses already contain contradiction.")

        # Active entries retain proof IDs and derivation depth.
        active = [(s.number, s.clause, 0) for s in steps]
        if not active:
            return ProofResult(False, steps, stats, strategy, "No clauses were generated.")

        def add_derived(clause, left_id, right_id, pivot, rule, depth):
            if clause in seen:
                stats.duplicate_clauses += 1
                return None
            number = len(steps) + 1
            # Subsumption: a stronger (smaller) clause makes a superset
            # unnecessary for the remaining search. Keep proof steps intact
            # so certificates can still refer to every historical parent.
            if any(existing_clause <= clause for _, existing_clause, _ in active):
                stats.subsumed_clauses += 1
                seen.add(clause)
                return None
            supersets = [entry for entry in active if clause <= entry[1]]
            if supersets:
                stats.subsumed_clauses += len(supersets)
                active[:] = [entry for entry in active if not clause <= entry[1]]
            steps.append(ProofStep(number, clause, rule, (left_id, right_id), pivot))
            seen.add(clause)
            active.append((number, clause, depth))
            if strategy == "set_of_support" and (left_id in support or right_id in support):
                support.add(number)
            stats.generated_clauses += 1
            return number

        # Integrated unit propagation: resolve unit clauses against every
        # clause containing the opposite literal. Each inference is recorded.
        def propagate_units():
            changed = True
            while changed:
                changed = False
                units = [(i, c) for i, c, _ in active if len(c) == 1]
                for unit_id, unit_clause in units:
                    lit = next(iter(unit_clause))
                    atom, positive = lit
                    opposite = (atom, not positive)
                    snapshot = list(active)
                    for other_id, other_clause, depth in snapshot:
                        if other_id == unit_id or opposite not in other_clause:
                            continue
                        stats.resolution_attempts += 1
                        result = resolve(unit_clause, other_clause, atom)
                        if result is None:
                            stats.tautologies += 1
                            continue
                        if not result:
                            add_derived(result, unit_id, other_id, atom, "unit-resolution", depth + 1)
                            return True
                        new_id = add_derived(result, unit_id, other_id, atom, "unit-resolution", depth + 1)
                        if new_id is not None:
                            stats.unit_propagations += 1
                            changed = True
                        if len(steps) >= self.max_steps:
                            return False
                stats.peak_active_clauses = max(stats.peak_active_clauses, len(active))
            return False

        contradiction = propagate_units()
        if contradiction:
            return ProofResult(True, steps, stats, strategy, "Contradiction found by unit propagation.")

        while len(steps) < self.max_steps:
            candidates = []
            for (id_a, a, depth_a), (id_b, b, depth_b) in combinations(active, 2):
                if strategy == "set_of_support" and id_a not in support and id_b not in support:
                    continue
                pivots = sorted({x[0] for x in a} & {x[0] for x in b})
                for pivot in pivots:
                    if ((pivot, True) in a and (pivot, False) in b) or ((pivot, False) in a and (pivot, True) in b):
                        stats.resolution_attempts += 1
                        result = resolve(a, b, pivot)
                        if result is None:
                            stats.tautologies += 1
                            continue
                        if result in seen:
                            stats.duplicate_clauses += 1
                            continue
                        score = (depth_a + depth_b, len(result), len(a) + len(b))
                        if strategy == "shortest":
                            score = (len(result), len(a) + len(b), depth_a + depth_b)
                        candidates.append((score, id_a, id_b, pivot, result, max(depth_a, depth_b) + 1))
            if not candidates:
                return ProofResult(False, steps, stats, strategy,
                                   "Saturation reached: no new resolvents remain.")
            candidates.sort(key=lambda item: item[0])
            # Breadth-first adds all candidates at the current best depth;
            # other strategies add one best candidate and re-rank.
            batch = candidates if strategy == "breadth_first" else candidates[:1]
            found_empty = False
            for _, a_id, b_id, pivot, clause, depth in batch:
                new_id = add_derived(clause, a_id, b_id, pivot, "resolution", depth)
                if new_id is None:
                    continue
                if strategy == "set_of_support" and (a_id in support or b_id in support):
                    support.add(new_id)
                if not clause:
                    found_empty = True
                    break
                if len(steps) >= self.max_steps:
                    break
            if found_empty:
                return ProofResult(True, steps, stats, strategy, "Empty clause derived.")
            stats.peak_active_clauses = max(stats.peak_active_clauses, len(active))
            contradiction = propagate_units()
            if contradiction:
                return ProofResult(True, steps, stats, strategy, "Contradiction found by unit propagation.")

        return ProofResult(False, steps, stats, strategy,
                           f"Step limit ({self.max_steps}) reached.")
