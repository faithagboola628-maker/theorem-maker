# Theorem Prover

This is a propositional-logic theorem prover that is based on resolution refutations. It accepts premises and a conclusion, then converts the problem to CNF, adds the negation of the conclusion, and searches for the empty clause, which, once found, means the conclusion is a logical consequence of the premises.


## Prerequisites
- Python 3.10+

## Installation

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

## Usage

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
