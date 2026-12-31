"""The language `python` of a program fence: the part of Python that Units 02, 06 and 10 use (design
018 D2 v19; plan sav-007, Part 1.2). Python's own parser reads the program, and everything that is
not listed here is refused by the name of its node."""

from __future__ import annotations

import ast
import re

from .reading import GIVEN, NOT_NUMBER, NUMBER, Fault, Step, loop_problems

NAME = re.compile("[A-Za-z_][A-Za-z0-9_]*")
RESERVED = frozenset({"abs", "append", "input", "int", "len", "print", "range", "split"})
OPERATORS = (ast.Add, ast.Sub, ast.Mult, ast.FloorDiv, ast.Mod)
COMPARISONS = (ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Eq)
ONE, MANY = (ast.dump(ast.parse(text, mode="eval").body)
             for text in ("int(input())", "input().split()"))
INPUT_AT = ("`int(input())` or `input().split()` stands once, as the whole right side of a line "
            "outside every block")
SIGNS = {"#": "a comment", ";": "a `;`", "\\": "a `\\`"}  # no string holds one: all are refused


def _refuse(node: ast.AST):
    raise Fault(f"{type(node).__name__} is not part of the language")


def _returns(body: list[ast.stmt]) -> bool:
    """Whether every way through a function's body ends with `return`."""
    last = body[-1]
    return isinstance(last, ast.Return) or (
        isinstance(last, ast.If) and bool(last.orelse) and _returns(last.body)
        and _returns(last.orelse))


class _Reader:
    """Reads a parsed program from top to bottom and raises a `Fault` at the first thing outside
    the language."""

    def __init__(self, text: str):
        self.text, self.lines = text, text.split("\n")
        self.line = self.lines[0]  # the one being read
        self.reads: set[str] = set()  # the names that the line reads
        self.sized: set[str] = set()  # the lists whose length it asks for
        self.names: set[str] = set()
        self.function = ""
        self.parameters: list[str] = []
        self.inside = False  # the function
        self.input = ""  # ONE or MANY, once a line reads the input
        self.split: set[str] = set()  # names of the split input
        self.pieces: set[str] = set()  # and of its parts, in the loops over it

    def program(self) -> list[Step]:
        for self.line in self.lines:
            if not self.line.isascii():
                raise Fault("it has a sign that is not ASCII")
        try:
            body = ast.parse(self.text).body
        except (SyntaxError, ValueError, RecursionError, MemoryError) as error:
            number = getattr(error, "lineno", None) or 1
            self.line = self.lines[min(number, len(self.lines)) - 1]
            raise Fault("it is not Python") from error
        if body and isinstance(body[0], ast.FunctionDef):
            self._function(body.pop(0))
        if not body or not self._prints(body[-1]):
            self.line = self.lines[-1]
            raise Fault("the last line is not print( … )")
        steps = self._block(body[:-1], 0)
        self._at(body[-1])
        self._arguments(body[-1].value, 1)
        steps.append(Step(self.line, frozenset(self.reads)))
        for line in self.lines:
            self.line = line
            for sign, what in SIGNS.items():
                if sign in line:
                    raise Fault(f"{what} is not part of the language")
            if re.match(r"\s*elif\b", line):
                raise Fault("`elif` is not part of the language")
        return steps

    @staticmethod
    def _prints(node: ast.stmt) -> bool:
        return (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Name) and node.value.func.id == "print")

    def _at(self, node: ast.stmt) -> None:
        self.line, self.reads, self.sized = self.lines[node.lineno - 1], set(), set()

    # --- the function ---------------------------------------------------------------------------

    def _function(self, node: ast.FunctionDef) -> None:
        self._at(node)
        given, plain = node.args, [part.arg for part in node.args.args]
        if (given.posonlyargs or given.vararg or given.kwonlyargs or given.kwarg or given.defaults
                or node.decorator_list or node.returns or getattr(node, "type_params", None)
                or any(part.annotation for part in given.args) or not plain):
            raise Fault("a function has plain parameters and nothing else")
        self.function = self._new(node.name)
        self.parameters = [self._new(name) for name in plain]
        if len(set(plain)) < len(plain):
            raise Fault("a function has one parameter twice")
        self.inside = True
        self._function_body(node.body)
        self.inside = False
        if not _returns(node.body):
            self._at(node)
            raise Fault("the function can end without `return`")

    def _function_body(self, body: list[ast.stmt]) -> None:
        for node in body:
            self._at(node)
            if isinstance(node, ast.If):
                self._condition(node.test)
                self._function_body(node.body)
                self._function_body(node.orelse)
            elif isinstance(node, ast.Return) and node.value is not None:
                self._expression(node.value)
            else:
                _refuse(node)

    # --- statements -----------------------------------------------------------------------------

    def _block(self, body: list[ast.stmt], depth: int) -> list[Step]:
        steps = []
        for node in body:
            self._at(node)
            steps.append(self._step(node, depth))
        return steps

    def _step(self, node: ast.stmt, depth: int) -> Step:
        line = self.line
        if isinstance(node, ast.Assign):
            return self._assignment(node, depth)
        if isinstance(node, ast.If):
            self._condition(node.test)
            reads = frozenset(self.reads)
            return Step(line, reads, bodies=tuple(self._block(body, depth + 1)
                                                  for body in (node.body, node.orelse) if body))
        if isinstance(node, (ast.For, ast.While)) and node.orelse:
            raise Fault("a loop has no `else`")
        if isinstance(node, ast.While):
            self._condition(node.test)
            reads = frozenset(self.reads)
            return Step(line, reads, loop="while", bodies=(self._block(node.body, depth + 1),))
        if isinstance(node, ast.For):
            return self._for(node, depth)
        if isinstance(node, ast.FunctionDef):
            raise Fault("a function stands once, before every other line")
        if not isinstance(node, ast.Expr):
            _refuse(node)
        if self._prints(node):
            raise Fault("print stands before the last line")
        return self._append(node.value)

    def _assignment(self, node: ast.Assign, depth: int) -> Step:
        if len(node.targets) > 1:
            raise Fault("a line gives a value to one name or item")
        target, form = node.targets[0], ast.dump(node.value)
        if form in (ONE, MANY):
            if depth or self.input or not isinstance(target, ast.Name):
                raise Fault(INPUT_AT)
            self.input = form
        else:
            self._value(node.value)
        if isinstance(target, ast.Subscript):
            self._item(target)
            return Step(self.line, frozenset(self.reads))
        if not isinstance(target, ast.Name):
            _refuse(target)
        name = self._new(target.id)
        self.split -= {name}
        if form == MANY:
            self.split.add(name)
        return Step(self.line, frozenset(self.reads), name)

    def _for(self, node: ast.For, depth: int) -> Step:
        line, over = self.line, node.iter
        if not isinstance(node.target, ast.Name):
            _refuse(node.target)
        if isinstance(over, ast.Name):
            split = over.id in self.split
            if not split:
                self._name(over)
            self.reads.add(over.id)
            self.sized.add(over.id)
        elif (isinstance(over, ast.Call) and isinstance(over.func, ast.Name)
              and over.func.id == "range"):
            split = False
            self._range(over)
        else:
            raise Fault("a `for` goes through a range( … ) or a name")
        counter = self._new(node.target.id)
        reads, sized = frozenset(self.reads), frozenset(self.sized)
        before = self.pieces
        self.pieces = before | {counter} if split else before - {counter}
        body = self._block(node.body, depth + 1)
        self.pieces = before
        return Step(line, reads, counter, loop="for", sized=sized, bodies=(body,))

    def _range(self, call: ast.Call) -> None:
        *bounds, step = call.args if len(call.args) == 3 else [*call.args, None]
        if isinstance(step, ast.UnaryOp) and isinstance(step.op, ast.USub) and isinstance(
                step.operand, ast.Constant):
            step = step.operand
        if isinstance(step, ast.Constant) and step.value == 0:
            raise Fault("a step is not 0")
        plain = [*bounds, step] if step else bounds
        self._arguments(ast.Call(call.func, plain, call.keywords), 1, 3)

    def _append(self, node: ast.expr) -> Step:
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "append" and isinstance(node.func.value, ast.Name)):
            _refuse(node)
        if len(node.args) != 1 or node.keywords:
            raise Fault("append takes one value")
        self._name(node.func.value)
        self._value(node.args[0])
        return Step(self.line, frozenset(self.reads), grows=node.func.value.id)

    # --- expressions ----------------------------------------------------------------------------

    def _new(self, name: str) -> str:
        """A name that gets a value."""
        if not NAME.fullmatch(name) or name in RESERVED or name == self.function:
            raise Fault(f"{name!r} is not a name for a value")
        self.names.add(name)
        return name

    def _name(self, node: ast.Name) -> None:
        """A name that is read."""
        name = node.id
        if name in self.split | self.pieces:
            raise Fault(f"{name!r} is a part of the input, not a number: only int( … ) reads it")
        if (not NAME.fullmatch(name) or name in RESERVED or name == self.function
                or self.inside and name not in self.parameters):
            raise Fault(f"{name!r} is not a name of a value there")
        self.reads.add(name)

    def _value(self, node: ast.expr) -> None:
        """An expression, or a list of them."""
        if isinstance(node, ast.List):
            for part in node.elts:
                self._value(part)
        else:
            self._expression(node)

    def _condition(self, node: ast.expr) -> None:
        if not isinstance(node, ast.Compare):
            raise Fault("a condition is one comparison")
        if len(node.ops) > 1:
            raise Fault("a condition is one comparison, not a chain")
        if not isinstance(node.ops[0], COMPARISONS):
            _refuse(node.ops[0])
        self._expression(node.left)
        self._expression(node.comparators[0])

    def _expression(self, node: ast.expr) -> None:
        if isinstance(node, ast.Constant):
            written = ast.get_source_segment(self.text, node)
            if type(node.value) is not int or not NUMBER.fullmatch(written):
                raise Fault(f"{written!r} {NOT_NUMBER}")
        elif isinstance(node, ast.Name):
            self._name(node)
        elif isinstance(node, ast.Subscript):
            self._item(node)
        elif isinstance(node, ast.BinOp):
            if not isinstance(node.op, OPERATORS):
                _refuse(node.op)
            self._expression(node.left)
            self._expression(node.right)
        elif isinstance(node, ast.Call):
            self._call(node)
        else:
            _refuse(node)

    def _item(self, node: ast.Subscript) -> None:
        """`A[e]` or `A[e][e]`."""
        inner = node.value
        if isinstance(inner, ast.Subscript):
            self._expression(inner.slice)
            inner = inner.value
        if not isinstance(inner, ast.Name):
            raise Fault("an item is `A[…]` or `A[…][…]` of a name")
        self._name(inner)
        self._expression(node.slice)

    def _arguments(self, call: ast.Call, least: int, most: int | None = None) -> None:
        if call.keywords:
            raise Fault("a keyword argument is not part of the language")
        if len(call.args) < least or most is not None and len(call.args) > most:
            raise Fault(f"{call.func.id}( … ) does not take {len(call.args)} arguments")
        for part in call.args:
            self._expression(part)

    def _call(self, node: ast.Call) -> None:
        if ast.dump(node) in (ONE, MANY):
            raise Fault(INPUT_AT)
        if not isinstance(node.func, ast.Name):
            _refuse(node.func)
        name, part = node.func.id, node.args[0] if len(node.args) == 1 else None
        if name == self.function:
            self._arguments(node, len(self.parameters), len(self.parameters))
        elif name == "abs":
            self._arguments(node, 1, 1)
        elif name == "len":
            if node.keywords or not isinstance(part, ast.Name):
                raise Fault("len takes one name")
            if part.id not in self.split:
                self._name(part)
            self.reads.add(part.id)
            self.sized.add(part.id)
        elif name == "int":
            if node.keywords or not isinstance(part, ast.Name) or part.id not in self.pieces:
                raise Fault("int takes input() or the name of a loop over the split input")
            self.reads.add(part.id)
        else:
            raise Fault(f"{name!r} is not a function of the language there")


def _read(text: str) -> _Reader:
    reader = _Reader(text)
    reader.program()
    return reader


def problems(text: str) -> list[str]:
    """The first fault of a line, or else those of the loops."""
    reader = _Reader(text)
    try:
        return loop_problems(reader.program())
    except Fault as fault:
        return [f"{reader.line!r}: {fault}"]


def names(text: str) -> set[str]:
    return _read(text).names


def wanted_input(text: str) -> re.Pattern | None:
    """The form of the program's input, or None when it reads none."""
    form = _read(text).input
    return {"": None, ONE: re.compile(GIVEN), MANY: re.compile(f"{GIVEN}(?: {GIVEN})*")}[form]
