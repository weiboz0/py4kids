"""The language `python` of a program fence: the part of Python that Units 00, 02, 03, 06, 10 and 14
use (design 018 D2 v19 to v21; plans sav-007 and sav-008, Part 1.2, and sav-009, Part 1). Python's
own parser reads the program, and everything that is not listed here is refused by the name of its
node."""

from __future__ import annotations

import ast
import re

from .reading import (
    LETTER,
    NOT_NUMBER,
    NOT_TEXT,
    NUMBER,
    TEXT,
    WORD,
    WORDS,
    Fault,
    Step,
    loop_problems,
)

NAME = re.compile("[A-Za-z_][A-Za-z0-9_]*")
RESERVED = frozenset({"abs", "append", "input", "int", "len", "math", "print", "range", "split"})
OPERATORS = (ast.Add, ast.Sub, ast.Mult, ast.FloorDiv, ast.Mod)
ORDER = (ast.Lt, ast.LtE, ast.Gt, ast.GtE)
COMPARISONS = (*ORDER, ast.Eq, ast.NotEq, ast.In)
METHODS = {"upper": 0, "lower": 0, "replace": 2}  # of a text, with how many texts each one takes
ONE, MANY, ALL = (ast.dump(ast.parse(text, mode="eval").body)
                  for text in ("int(input())", "input().split()", "input()"))
GIVEN = f"(?:{NUMBER.pattern})"
INPUTS = {MANY: re.compile(f"{GIVEN}(?: {GIVEN})*"), ALL: re.compile(f"{WORD}|[A-Z][a-z]{{1,14}}")}
INPUT_AT = ("a program reads its input in one way: with `int(input())` as the whole right side of "
            "lines outside every block or in a `while` alone, or once with `input().split()` or "
            "`input()`, outside every block")
PAIR = "a pair"  # the kind of a name, beside those of `reading.py`
PAIR_AT = "a pair is `(x, y)`, the whole right side of a line that gives one name a value"
DOUBLE = "a double assignment is `a, b = x, y`, with two names, outside every block"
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
        self.math = False  # whether the first line imports it
        self.kinds: dict[str, str | None] = {}  # TEXT or PAIR for the name of one, else None
        self.input = ""  # ONE, MANY or ALL, once a line reads the input
        self.reading = 0  # how many lines read it
        self.repeats = False  # whether one of them stands in a `while`
        self.unsplit = ""  # `line.split()`, after `line = input()`
        self.split: set[str] = set()  # names of the split input
        self.pieces: set[str] = set()  # and of its parts, in the loops over it

    def program(self) -> list[Step]:
        for line in self.lines:
            self.line = line
            if not line.isascii():
                raise Fault("it has a sign that is not ASCII")
        try:
            self.tree = ast.parse(self.text)
        except (SyntaxError, ValueError, RecursionError, MemoryError) as error:
            number = getattr(error, "lineno", None) or 1
            self.line = self.lines[min(number, len(self.lines)) - 1]
            raise Fault("it is not Python") from error
        body = self.tree.body[:]
        if self.lines[0] == "import math":
            self.math = True
            body.pop(0)
        if body and isinstance(body[0], ast.FunctionDef):
            self._function(body.pop(0))
        if not body or not self._prints(body[-1]):
            self.line = self.lines[-1]
            raise Fault("the last line is not print( … )")
        steps = self._block(body[:-1], ())
        self._at(body[-1])
        self._arguments(body[-1].value, 1, texts=True)
        steps.append(Step(self.line, frozenset(self.reads)))
        for line in self.lines:
            self.line = line
            for sign, what in SIGNS.items():
                if sign in line:
                    raise Fault(f"{what} is not part of the language")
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
                self._number(node.value)
            else:
                _refuse(node)

    # --- statements -----------------------------------------------------------------------------

    def _block(self, body: list[ast.stmt], around: tuple[type, ...]) -> list[Step]:
        """The steps of some lines, inside the blocks `around`."""
        steps = []
        for node in body:
            self._at(node)
            if (isinstance(node, ast.Assign) and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Tuple)):
                steps += self._double(node.targets[0], node.value, around)
            else:
                steps.append(self._step(node, around))
        return steps

    def _step(self, node: ast.stmt, around: tuple[type, ...]) -> Step:
        line = self.line
        if isinstance(node, ast.Assign):
            return self._assignment(node, around)
        inside = (*around, type(node))
        if isinstance(node, ast.If):
            self._condition(node.test)
            reads = frozenset(self.reads)
            return Step(line, reads, bodies=tuple(self._block(body, inside)
                                                  for body in (node.body, node.orelse) if body))
        if isinstance(node, (ast.For, ast.While)) and node.orelse:
            raise Fault("a loop has no `else`")
        if isinstance(node, ast.While):
            self._condition(node.test)
            reads = frozenset(self.reads)
            return Step(line, reads, loop="while", bodies=(self._block(node.body, inside),))
        if isinstance(node, ast.For):
            return self._for(node, around)
        if isinstance(node, ast.FunctionDef):
            raise Fault("a function stands once, before every other line")
        if not isinstance(node, ast.Expr):
            _refuse(node)
        if self._prints(node):
            raise Fault("print stands before the last line")
        return self._append(node.value)

    def _input(self, node: ast.expr, around: tuple[type, ...]) -> str:
        """The form of an expression that is the input, or its line split, or else ""."""
        form = ast.dump(node)
        if form == self.unsplit:
            if around:
                raise Fault(INPUT_AT)
            self.reads.add(node.func.value.id)
            return MANY
        if form not in (ONE, MANY, ALL):
            return ""
        if self.input not in ("", ONE) or self.input and form != ONE or (
                set(around) - ({ast.While} if form == ONE else set())):
            raise Fault(INPUT_AT)
        self.input = form
        self.reading += 1
        self.repeats |= bool(around)
        return form

    def _split_later(self, name: str) -> bool:
        """Whether the one other use of the name in `name = input()` is `name.split()`."""
        split = ast.dump(ast.parse(f"{name}.split()", mode="eval").body)
        nodes = list(ast.walk(self.tree))
        if not any(isinstance(node, ast.Call) and ast.dump(node) == split for node in nodes):
            return False
        if sum(isinstance(node, ast.Name) and node.id == name for node in nodes) != 2:
            raise Fault(f"{name!r} is split, and it is used for something else too")
        self.unsplit, self.input = split, MANY
        return True

    def _double(self, target: ast.Tuple, value: ast.expr, around: tuple[type, ...]) -> list[Step]:
        """`a, b = x, y`: a step for each name, and the first reads both values."""
        names = [part.id for part in target.elts if isinstance(part, ast.Name)]
        if (around or len(target.elts) != 2 or len(set(names)) != 2
                or not isinstance(value, ast.Tuple) or len(value.elts) != 2
                or self._bracketed(target) or self._bracketed(value)):
            raise Fault(DOUBLE)
        for part in value.elts:
            self._number(part)
        first, second = map(self._new, names)
        return [Step(self.line, frozenset(self.reads), first), Step(self.line, gives=second)]

    def _bracketed(self, node: ast.Tuple) -> bool:
        """Whether one pair of brackets holds all of a tuple, unlike `(x), (y)`."""
        written = ast.get_source_segment(self.text, node)
        try:
            return written[0] + written[-1] == "()" and bool(ast.parse(written[1:-1], mode="eval"))
        except SyntaxError:
            return False

    def _assignment(self, node: ast.Assign, around: tuple[type, ...]) -> Step:
        if len(node.targets) > 1:
            raise Fault("a line gives a value to one name or item")
        target, kind = node.targets[0], None
        if form := self._input(node.value, around):
            if not isinstance(target, ast.Name):
                raise Fault(INPUT_AT)
            if form == ALL and not self._split_later(target.id):
                kind = TEXT
        elif isinstance(node.value, ast.UnaryOp):
            self._signed(node.value)
        elif isinstance(node.value, ast.Tuple):
            if (not isinstance(target, ast.Name) or len(node.value.elts) != 2
                    or not self._bracketed(node.value)):
                raise Fault(PAIR_AT)
            for part in node.value.elts:
                self._number(part)
            kind = PAIR
        elif self._joins(node.value):
            kind = TEXT
        else:
            kind = self._value(node.value)
        if isinstance(target, ast.Subscript):
            if self._pair(target.value) or self._item(target) or kind:
                raise Fault("an item that gets a value is a number of a list")
            return Step(self.line, frozenset(self.reads))
        if not isinstance(target, ast.Name):
            _refuse(target)
        name = self._new(target.id, kind)
        if form == MANY:
            self.split.add(name)
        return Step(self.line, frozenset(self.reads), name)

    def _for(self, node: ast.For, around: tuple[type, ...]) -> Step:
        line, over, kind = self.line, node.iter, None
        if not isinstance(node.target, ast.Name):
            _refuse(node.target)
        if isinstance(over, ast.Name):
            split = over.id in self.split
            if not split:
                kind = self._name(over)
            self.reads.add(over.id)
            self.sized.add(over.id)
        elif (isinstance(over, ast.Call) and isinstance(over.func, ast.Attribute)
              and self._input(over, around)):
            split = True
        elif (isinstance(over, ast.Call) and isinstance(over.func, ast.Name)
              and over.func.id == "range"):
            split = False
            self._range(over)
        else:
            raise Fault("a `for` goes through a range( … ) or a name")
        counter = self._new(node.target.id, kind)
        reads, sized = frozenset(self.reads), frozenset(self.sized)
        before = self.pieces
        self.pieces = before | {counter} if split else before - {counter}
        body = self._block(node.body, (*around, ast.For))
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
        if self._name(node.func.value) or self._value(node.args[0]):
            raise Fault("append puts a number or a list into a list")
        return Step(self.line, frozenset(self.reads), grows=node.func.value.id)

    # --- expressions ----------------------------------------------------------------------------

    def _new(self, name: str, kind: str | None = None) -> str:
        """A name that gets a value: a text throughout, or a pair, or never one."""
        if not NAME.fullmatch(name) or name in RESERVED or name == self.function:
            raise Fault(f"{name!r} is not a name for a value")
        kind = TEXT if kind == LETTER else kind
        if (before := self.kinds.setdefault(name, kind)) != kind:
            what = PAIR if PAIR in (before, kind) else TEXT
            raise Fault(f"{name!r} is {what} in one place and none in another")
        self.split.discard(name)
        self.names.add(name)
        return name

    def _name(self, node: ast.Name) -> str | None:
        """The kind of a name that is read."""
        name = node.id
        if name in self.split | self.pieces:
            raise Fault(f"{name!r} is a part of the input, not a number: only int( … ) and a join "
                        "of two items read it")
        if self._pair(node):
            raise Fault(f"{name!r} is a pair: only `{name}[0]` and `{name}[1]` read it")
        if (not NAME.fullmatch(name) or name in RESERVED or name == self.function
                or self.inside and name not in self.parameters):
            raise Fault(f"{name!r} is not a name of a value there")
        self.reads.add(name)
        return self.kinds.setdefault(name, None)

    def _pair(self, node: ast.expr) -> bool:
        return isinstance(node, ast.Name) and self.kinds.get(node.id) == PAIR

    def _part(self, node: ast.expr | None) -> bool:
        """Whether an expression is an item `p[0]` of the split input, its position a numeral."""
        if not (isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
                and node.value.id in self.split and isinstance(node.slice, ast.Constant)):
            return False
        self._number(node.slice)
        self.reads.add(node.value.id)
        return True

    def _joins(self, node: ast.expr) -> bool:
        """Whether an expression is `p[0] + p[1]`, two items of the split input."""
        return (isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add)
                and self._part(node.left) and self._part(node.right))

    def _value(self, node: ast.expr) -> str | None:
        """The kind of an expression, or of a list of them, which holds no text."""
        if not isinstance(node, ast.List):
            return self._expression(node)
        for part in node.elts:
            if self._value(part):
                raise Fault("a list holds no text")
        return None

    def _signed(self, node: ast.UnaryOp) -> None:
        """A numeral with a minus sign, the whole right side of a line."""
        written = ast.get_source_segment(self.text, node)
        if not (isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant)
                and self.line.endswith(f" = {written}")):
            _refuse(node)
        if written == "-0":
            raise Fault("a `-` stands before a 0")
        if not NUMBER.fullmatch(written, 1):
            raise Fault(f"{written!r} {NOT_NUMBER}")

    def _condition(self, node: ast.expr) -> None:
        """Comparisons joined by `and`, `or` and `not`."""
        if isinstance(node, ast.BoolOp):
            for part in node.values:
                self._condition(part)
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            self._condition(node.operand)
        elif not isinstance(node, ast.Compare):
            raise Fault("a condition is one comparison, or some with `and`, `or` and `not`")
        elif len(node.ops) > 1:
            raise Fault("a condition is one comparison, not a chain")
        else:
            self._comparison(node.left, node.ops[0], node.comparators[0])

    def _comparison(self, left: ast.expr, sign: ast.cmpop, right: ast.expr) -> None:
        if not isinstance(sign, COMPARISONS):
            _refuse(sign)
        kinds = self._expression(left), self._expression(right)
        if isinstance(sign, ast.In) and None in kinds:
            raise Fault("`in` stands between two texts")
        if (kinds[0] is None) != (kinds[1] is None):
            raise Fault("a comparison is between a text and something else")
        if isinstance(sign, ORDER) and any(
                kind == TEXT and not isinstance(side, ast.Name)
                for kind, side in zip(kinds, (left, right), strict=True)):
            raise Fault("texts compare by order only when they are single letters")

    def _number(self, node: ast.expr) -> None:
        if self._expression(node):
            raise Fault("a text stands where none belongs")

    def _expression(self, node: ast.expr) -> str | None:
        """The kind of an expression: TEXT, LETTER, or None for a number or a list."""
        if isinstance(node, ast.Constant):
            written = ast.get_source_segment(self.text, node)
            if isinstance(node.value, str):
                if not WORDS.fullmatch(written):
                    raise Fault(f"{written!r} {NOT_TEXT}")
                return LETTER if re.fullmatch("[A-Z]", node.value) else TEXT
            if type(node.value) is not int or not NUMBER.fullmatch(written):
                raise Fault(f"{written!r} {NOT_NUMBER}")
        elif isinstance(node, ast.Name):
            return self._name(node)
        elif isinstance(node, ast.Subscript):
            return self._item(node)
        elif isinstance(node, ast.BinOp):
            if not isinstance(node.op, OPERATORS):
                _refuse(node.op)
            kinds = self._expression(node.left), self._expression(node.right)
            if any(kinds):
                if None in kinds or not isinstance(node.op, ast.Add):
                    raise Fault("a text joins only another text, by `+`")
                return TEXT
        elif isinstance(node, ast.Call):
            return self._call(node)
        else:
            _refuse(node)
        return None

    def _item(self, node: ast.Subscript) -> str | None:
        """The kind of `A[e]`, `A[e][e]`, or of a letter or a piece of a text, or of a number of a
        pair."""
        inner, part = node.value, node.slice
        if self._pair(inner) and ast.get_source_segment(self.text, part) in ("0", "1"):
            self.reads.add(inner.id)
            return None
        if isinstance(inner, ast.Subscript) and isinstance(inner.value, ast.Name):
            if self._pair(inner.value):
                self._name(inner.value)
            if self._item(inner):
                raise Fault("a piece of a text has no items")
        elif not isinstance(inner, ast.Name):
            raise Fault("an item is `A[…]` or `A[…][…]` of a name")
        elif self._name(inner):
            if not isinstance(part, ast.Slice):
                self._number(part)
                return LETTER
            if part.step or not (part.lower or part.upper):
                raise Fault("a piece of a text is `S[e:]`, `S[:e]` or `S[e:e]`")
            for end in filter(None, (part.lower, part.upper)):
                self._number(end)
            return TEXT
        self._number(part)
        return None

    def _arguments(self, call: ast.Call, least: int, most: int | None = None, *,
                   texts: bool = False) -> None:
        if call.keywords:
            raise Fault("a keyword argument is not part of the language")
        if len(call.args) < least or most is not None and len(call.args) > most:
            raise Fault(f"{ast.unparse(call.func)}( … ) does not take {len(call.args)} arguments")
        for part in call.args:
            (self._expression if texts else self._number)(part)

    def _call(self, node: ast.Call) -> str | None:
        if ast.dump(node) in (ONE, MANY, ALL):
            raise Fault(INPUT_AT)
        if isinstance(node.func, ast.Attribute):
            return self._method(node, node.func)
        if not isinstance(node.func, ast.Name):
            _refuse(node.func)
        name, part = node.func.id, node.args[0] if len(node.args) == 1 else None
        if name == self.function:
            self._arguments(node, len(self.parameters), len(self.parameters))
        elif name == "abs":
            self._arguments(node, 1, 1)
        elif name == "len":
            self._len(node, part)
        elif name == "int":
            piece = isinstance(part, ast.Name) and part.id in self.pieces
            if node.keywords or not (piece or self._part(part)):
                raise Fault("int takes input(), or an item of the split input or the name of a "
                            "loop over it")
            self.reads |= {part.id} if piece else set()
        else:
            raise Fault(f"{name!r} is not a function of the language there")
        return None

    def _len(self, node: ast.Call, part: ast.expr | None) -> None:
        """`len` of a name or of an item of a list, `len(A[0])`, which asks for the length of `A`
        too."""
        item = isinstance(part, ast.Subscript) and isinstance(part.value, ast.Name)
        name = part.value if item else part
        if node.keywords or not isinstance(name, ast.Name) or item and self._item(part):
            raise Fault("len takes one name or an item of a list")
        if name.id not in self.split:
            self._name(name)
        self.reads.add(name.id)
        self.sized.add(name.id)

    def _method(self, node: ast.Call, method: ast.Attribute) -> str | None:
        """`math.sqrt(e)`, `math.floor(name)`, or a method of a name of a text."""
        of = method.value
        if not isinstance(of, ast.Name):
            _refuse(method)
        if self.math and of.id == "math" and method.attr in ("sqrt", "floor"):
            self._arguments(node, 1, 1)
            if method.attr == "floor" and not isinstance(node.args[0], ast.Name):
                raise Fault("math.floor takes one name")
            return None
        if method.attr not in METHODS or not self._name(of):
            _refuse(method)
        self._arguments(node, METHODS[method.attr], METHODS[method.attr], texts=True)
        if not all(map(self._expression, node.args)):
            raise Fault("replace takes two texts")
        return TEXT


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
    """The form of the program's input, or None when it reads none. Each `int(input())` reads a
    line, and in a `while` any number of them: whether they fit is for the run to say."""
    reader = _read(text)
    if reader.input != ONE:
        return INPUTS.get(reader.input)
    more = "*" if reader.repeats else f"{{{reader.reading - 1}}}"
    return re.compile(f"{GIVEN}(?:\\n{GIVEN}){more}")
