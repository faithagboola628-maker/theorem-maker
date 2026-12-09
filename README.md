# Automated Theorem Prover Pro

A propositional-logic theorem prover based on **resolution refutation**.

It accepts premises and a conclusion, converts the problem to conjunctive normal form (CNF), adds the negation of the conclusion, and searches for the empty clause. Finding the empty clause means the premises entail the conclusion.

## Requirements
- Python 3.10+
- No third-party packages

## Run it

From this directory:

```bash
python -m unittest discover -s tests -v
python src/main.py
python src/main.py --premise "P -> Q" --premise "Q -> R" --premise "P" --conclusion "R"
```

Choose a search strategy:

```bash
python src/main.py --premise "P | Q" --premise "~P" --conclusion "Q" --strategy shortest
python src/main.py --premise "P -> Q" --conclusion "Q" --strategy set_of_support
```

Available strategies:
- `breadth_first`: prefer clauses with fewer resolution generations.
- `shortest`: prefer pairs that are likely to produce short clauses.
- `set_of_support`: resolve at least one clause descended from the negated goal.

## Formula syntax

| Meaning | Accepted syntax |
|---|---|
| NOT | `~P`, `!P`, `NOT P`, `¬P` |
| AND | `P & Q`, `P && Q`, `P AND Q`, `P ∧ Q` |
| OR | `P \| Q`, `P || Q`, `P OR Q`, `P ∨ Q` |
| IMPLIES | `P -> Q`, `P => Q`, `P → Q` |
| IFF | `P <-> Q`, `P <=> Q`, `P ↔ Q` |
| Constants | `TRUE`, `FALSE` |
| Grouping | `(P | Q) & R` |

Precedence, strongest first: NOT, AND, OR, IMPLIES, IFF. Implication is right-associative.

Atoms are identifiers such as `P`, `rain`, or `is_valid`. Use parentheses to make complicated expressions unambiguous.

## Example

```text
Premises:
  P -> Q
  Q -> R
  P
Conclusion:
  R
```

The prover attempts to refute:

```text
(P -> Q) AND (Q -> R) AND P AND NOT R
```

A successful proof derives `{}` (the empty clause), which represents contradiction.

## What makes this version stronger?

- Unit propagation is part of the search loop, not an unused utility.
- Three search strategies can be compared.
- Tautological resolvents and duplicate clauses are rejected.
- Subsumption removes clauses that cannot add useful search information.
- Every derived clause records its two parent clauses and pivot.
- The proof checker independently verifies the resolution chain.
- Search statistics report generated clauses, resolution attempts, propagation steps, and peak active clauses.

## Important limitation

This is a propositional-logic prover. It does not reason about quantifiers, objects, arithmetic, or natural-language meaning. Resolution is complete for propositional logic, but search can still become expensive as formulas grow.
