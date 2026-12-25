"""Experimental LANG integer notation. A shared plan, two execution paths."""

import ast
import re
from dataclasses import dataclass

NAMES = "abcd"
PRELUDE = "ptah 1\n" + "".join(
    f"observe {x} i64 arg{x} read case {x}\n" for x in NAMES
)
OPS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/"}
REL = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=",
       ast.Eq: "==", ast.NotEq: "!="}


def checked(x):
    if type(x) is not int or not -(2**63) <= x < 2**63:
        raise OverflowError("expected i64")
    return x


def snapshot(args, revision=2):
    """The benchmark supplies synthetic direct observations on one host."""
    return "".join(
        f"head arg{x} read case 2\n"
        f"obs arg{x} read case {x} {checked(revision)} direct settled i64 {checked(v)}\n"
        for x, v in zip(NAMES, args, strict=True)
    )


def arithmetic(a, op, b):
    if op == "+":
        return checked(a + b)
    if op == "-":
        return checked(a - b)
    if op == "*":
        return checked(a * b)
    if op == "/":
        return checked((-1 if (a < 0) != (b < 0) else 1) * (abs(a) // abs(b)))
    raise ValueError(op)


@dataclass(frozen=True)
class Plan:
    steps: tuple
    guards: tuple
    answer: str

    def run(self, args):
        """Host implementation for the paired bridge. Never evaluate source code."""
        env = dict(zip(NAMES, map(checked, args), strict=True))

        def value(key):
            return env[key] if key in env else int(key)

        try:
            for dest, x, op, y in self.steps:
                env[dest] = arithmetic(value(x), op, value(y))
        except (OverflowError, ZeroDivisionError):
            return None
        for x, op, y in self.guards:
            a, b = value(x), value(y)
            if not {"==": a == b, "!=": a != b, ">": a > b, "<": a < b,
                    ">=": a >= b, "<=": a <= b}[op]:
                return None
        return value(self.answer)

    def required(self):
        # Ptah follows the dependency graph of a yield. LANG evaluates every
        # statement, even unused bindings. Guard the leaves of unused chains
        # so a fault anywhere in their ancestry still withholds the answer.
        read = {self.answer}
        for _, x, _, y in self.steps:
            read.update((x, y))
        for x, _, y in self.guards:
            read.update((x, y))
        unused = tuple((k, "==", k) for k, *_ in self.steps if k not in read)
        return self.guards + unused or (("1", "==", "1"),)

    def ptah(self):
        """Lower to native Ptah v1. Do not extend the verifier or trust source text."""
        lines = [f"let {k} = {x} {op} {y}" for k, x, op, y in self.steps]
        guards = self.required()
        for i, (x, op, y) in enumerate(guards):
            lines.append(f"verify g{i} = {x} {op} {y}")
        names = " ".join(f"g{i}" for i in range(len(guards)))
        lines.append(f"yield {self.answer} after {names}")
        return PRELUDE + "\n".join(lines) + "\n"


def parse(text):
    """Parse a bounded, straight-line program. Only generated temporaries are emitted."""
    if len(text) > 4096 or not text.isascii():
        raise ValueError("source size or encoding")
    steps, guards = [], []
    names = {x: x for x in NAMES}
    result = None

    def step(x, op, y):
        dest = f"t{len(steps)}"
        steps.append((dest, x, op, y))
        return dest

    def expr(node):
        if isinstance(node, ast.Name) and node.id in names:
            return names[node.id]
        if isinstance(node, ast.Constant) and type(node.value) is int:
            return str(checked(node.value))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            if isinstance(node.operand, ast.Constant) and type(node.operand.value) is int:
                return str(checked(-node.operand.value))
            return step("0", "-", expr(node.operand))
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            return step(expr(node.left), OPS[type(node.op)], expr(node.right))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
            args = [expr(arg) for arg in node.args]
            if node.func.id == "rem" and len(args) == 2:
                x, y = args
                return step(x, "-", step(step(x, "/", y), "*", y))
            if node.func.id in ("muldiv", "net") and len(args) == 3:
                x, y, z = args
                if node.func.id == "muldiv":
                    return step(step(x, "*", y), "/", z)
                return step(step(x, "-", y), "-", z)
        raise ValueError("unknown name or expression")

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if result is not None or "#" in line:
            raise ValueError("extra statement or comment")
        binding = re.fullmatch(r"let\s+([A-Za-z][A-Za-z0-9_]*)\s*=\s*(.+)", line)
        if binding:
            k, value = binding.groups()
            if k in names:
                raise ValueError("rebinding")
            names[k] = expr(ast.parse(value, mode="eval").body)
        elif line.startswith("require "):
            comp = ast.parse(line[8:].strip(), mode="eval").body
            if (not isinstance(comp, ast.Compare) or len(comp.ops) != 1
                    or type(comp.ops[0]) not in REL):
                raise ValueError("expected single comparison")
            guards.append((expr(comp.left), REL[type(comp.ops[0])], expr(comp.comparators[0])))
        elif line.startswith("return "):
            result = expr(ast.parse(line[7:].strip(), mode="eval").body)
            if not result.isidentifier():
                result = step(result, "+", "0")
        else:
            raise ValueError("invalid statement")
    if result is None:
        raise ValueError("missing result")
    plan = Plan(tuple(steps), tuple(guards), result)
    if len(steps) + len(plan.required()) + 5 > 256:
        raise ValueError("instruction limit")
    return plan
