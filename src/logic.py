"""Parsing and CNF conversion for propositional logic."""
from __future__ import annotations
from dataclasses import dataclass
import re

@dataclass(frozen=True)
class Node:
    op: str
    left: "Node | None" = None
    right: "Node | None" = None
    value: str | bool | None = None

TOKEN_RE = re.compile(
    r"\s*(<->|<=>|↔|->|=>|→|&&|&|∧|\|\||\||∨|!|~|¬|\(|\)|"
    r"[A-Za-z_][A-Za-z0-9_]*|[0-9]+)"
)

class LogicSyntaxError(ValueError):
    pass

def tokenize(text: str) -> list[str]:
    tokens, pos = [], 0
    while pos < len(text):
        if text[pos:].strip() == "":
            break
        match = TOKEN_RE.match(text, pos)
        if not match:
            raise LogicSyntaxError(f"Unexpected character at position {pos}: {text[pos]!r}")
        tokens.append(match.group(1))
        pos = match.end()
    return tokens

class Parser:
    def __init__(self, text: str):
        self.tokens = tokenize(text)
        self.i = 0

    def peek(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def take(self):
        token = self.peek()
        if token is not None:
            self.i += 1
        return token

    def accept(self, *choices):
        if self.peek() is not None and self.peek().upper() in choices:
            return self.take()
        return None

    def require(self, token):
        if self.take() != token:
            raise LogicSyntaxError(f"Expected {token!r}")

    def parse(self) -> Node:
        if not self.tokens:
            raise LogicSyntaxError("Formula cannot be empty")
        node = self.iff()
        if self.peek() is not None:
            raise LogicSyntaxError(f"Unexpected token {self.peek()!r}")
        return node

    def iff(self):
        node = self.implies()
        while self.accept("<->", "<=>", "↔", "IFF"):
            node = Node("iff", node, self.implies())
        return node

    def implies(self):
        node = self.disjunction()
        if self.accept("->", "=>", "→", "IMPLIES"):
            return Node("implies", node, self.implies())
        return node

    def disjunction(self):
        node = self.conjunction()
        while self.accept("|", "||", "∨", "OR"):
            node = Node("or", node, self.conjunction())
        return node

    def conjunction(self):
        node = self.unary()
        while self.accept("&", "&&", "∧", "AND"):
            node = Node("and", node, self.unary())
        return node

    def unary(self):
        if self.accept("~", "!", "¬", "NOT"):
            return Node("not", self.unary())
        if self.accept("("):
            node = self.iff()
            self.require(")")
            return node
        token = self.take()
        if token is None:
            raise LogicSyntaxError("Unexpected end of formula")
        upper = token.upper()
        if upper in ("TRUE", "FALSE"):
            return Node("const", value=(upper == "TRUE"))
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", token):
            return Node("atom", value=token)
        raise LogicSyntaxError(f"Expected an atom, found {token!r}")

def parse(text: str) -> Node:
    return Parser(text).parse()

def negate(node: Node) -> Node:
    return Node("not", node)

def eliminate_implications(node: Node) -> Node:
    if node.op in ("atom", "const"):
        return node
    if node.op == "not":
        return Node("not", eliminate_implications(node.left))
    a = eliminate_implications(node.left)
    b = eliminate_implications(node.right)
    if node.op == "implies":
        return Node("or", Node("not", a), b)
    if node.op == "iff":
        return Node("and", Node("or", Node("not", a), b),
                    Node("or", Node("not", b), a))
    return Node(node.op, a, b)

def to_nnf(node: Node, negated: bool = False) -> Node:
    node = eliminate_implications(node)
    if node.op == "const":
        return Node("const", value=(not node.value if negated else node.value))
    if node.op == "atom":
        return Node("not", node) if negated else node
    if node.op == "not":
        return to_nnf(node.left, not negated)
    if node.op == "and":
        op = "or" if negated else "and"
        return Node(op, to_nnf(node.left, negated), to_nnf(node.right, negated))
    if node.op == "or":
        op = "and" if negated else "or"
        return Node(op, to_nnf(node.left, negated), to_nnf(node.right, negated))
    raise ValueError(f"Unexpected operator {node.op}")

Literal = tuple[str, bool]  # (atom, is_positive)
Clause = frozenset[Literal]

def _cnf(node: Node, limit: int) -> list[Clause]:
    """Return CNF as a list of clauses, enforcing an expansion limit."""
    if node.op == "const":
        return [] if node.value else [frozenset()]
    if node.op == "atom":
        return [frozenset({(node.value, True)})]
    if node.op == "not" and node.left.op == "atom":
        return [frozenset({(node.left.value, False)})]
    if node.op == "and":
        result = _cnf(node.left, limit) + _cnf(node.right, limit)
        if len(result) > limit:
            raise ValueError(f"CNF expansion exceeded the safety limit of {limit} clauses")
        return result
    if node.op == "or":
        left, right = _cnf(node.left, limit), _cnf(node.right, limit)
        if not left or not right:
            return []
        if len(left) * len(right) > limit:
            raise ValueError(f"CNF expansion exceeded the safety limit of {limit} clauses")
        result = []
        for a in left:
            for b in right:
                merged = a | b
                if not any((atom, not positive) in merged for atom, positive in merged):
                    result.append(merged)
        return result
    raise ValueError(f"Expression is not in negation normal form: {node.op}")

def to_cnf(node: Node, limit: int = 10000) -> list[Clause]:
    nnf = to_nnf(node)
    raw = _cnf(nnf, limit)
    # Remove duplicates and clauses subsumed by smaller clauses.
    unique = sorted(set(raw), key=lambda c: (len(c), sorted(c)))
    kept = []
    for clause in unique:
        if not any(existing <= clause for existing in kept):
            kept.append(clause)
    return kept

def literal_text(lit: Literal) -> str:
    atom, positive = lit
    return atom if positive else f"~{atom}"

def clause_text(clause: Clause) -> str:
    if not clause:
        return "{}"
    return "{" + " | ".join(sorted((literal_text(x) for x in clause), key=lambda s: s.lstrip("~"))) + "}"
