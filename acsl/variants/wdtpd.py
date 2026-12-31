"""Programs in ACSL pseudocode and in Python: one interpreter, and the family `output`.

The program is a template in `params["program"]`, in the language `params["language"]` ("wdtpd" for
the pseudocode, or "python"), with a slot such as "{a}" for a whole number without a sign. What the
question gives as input is a template in `params["input"]`. What a slot may hold is in one of:

- `params["ranges"]`: the lowest and the highest number;
- `params["choices"]`: the numbers themselves;
- `params["one_more"]`: another slot; this one holds that number and 1.

`output` asks for the printed line. With `params["key"]`, a list of slots, only these make two
draws different questions. With `params["tie_fixture"]` one fixture has a tie for the most frequent
number.

Both readers give the same trees, and one runner works them out. The statements are

- ("set", target, tree), ("append", name, tree) and, in a function, ("return", tree);
- ("if", test, body, other body);
- ("while", number, test, body);
- ("count", number, name, (start, end, step), end included, body);
- ("each", number, name, list, body).

The loops are numbered from 0 as they stand in the text. A test is (comparison, left, right). The
other trees are read in `Runner.value`.
"""

import ast
import itertools
import math
import re
from fractions import Fraction
from functools import lru_cache

from expressions import (check_shape, draw_distinct, fill, first_valid, holds, retry, slots_of,
                         unique)

BIGGEST = 99_999
MOST_PASSES = 400
MOST_CALLS = 50
DEEPEST = 20
INDENT = "   "
COMPARISONS = ("<=", ">=", "==", "<", ">")
NUMERAL = re.compile(r"0|[1-9][0-9]*")
NUMBER = re.compile(r"0|-?[1-9][0-9]*")
NEGATIVE = re.compile(r"-[1-9][0-9]*")
NAME = re.compile(r"(?!(?:int|abs)$)[a-z][a-z0-9]*")
TOKEN = re.compile(r"(?:(0|[1-9][0-9]*)|([a-z][a-z0-9]*|[A-Z]))(?![A-Za-z0-9])"
                   r"| ([-+*/%]) |(, |[()])")
TEST = re.compile(r"(.+?) (<=|>=|==|<|>) (.+)")
FOR = re.compile(r"FOR (\S+) = (.+?) TO (.+?)(?: STEP (.+))?")
FILLED = re.compile(r"([A-Z])\(([0-9]+)\) = ([0-9]+)")
READ_AS = {"strict": {">=": ">", "<=": "<"}, "loose": {">": ">=", "<": "<="}}  # misreadings
PYTHON_SIGNS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Mod: "%", ast.FloorDiv: "//",
                ast.LtE: "<=", ast.GtE: ">=", ast.Eq: "==", ast.Lt: "<", ast.Gt: ">"}
PYTHON_WORDS = ("abs", "input", "int", "len", "print", "range")


class ProgramError(ValueError):
    """A defect: the text is not a program of these languages, or it mixes up kinds of values."""


class Fault(Exception):
    """The numbers of the draw make the program stop, leave the rules, or work too long."""


# ---- reading pseudocode

def tokens_of(text):
    """The tokens of an expression as (kind, text), where the kind is a group of TOKEN."""
    tokens, at = [], 0
    while at < len(text):
        found = TOKEN.match(text, at)
        if not found:
            raise ProgramError(f"this cannot be read: {text[at:]!r} in {text!r}")
        tokens.append((found.lastindex, found.group(found.lastindex)))
        at = found.end()
    return [*tokens, (0, "")]


def has_quotient(tree):
    """True when the value may be a fraction: a `/` stands in it outside every `int( )` and box."""
    return tree[0] == "/" or tree[0] in ("+", "-", "*", "abs") and any(map(has_quotient, tree[1:]))


def read_list(text, sizes):
    """The trees of the expressions in a list, or of a single one.

    `sizes` has the number of positions of each array so far; it grows here.
    """
    tokens, at = tokens_of(text), 0

    def take(*wanted):
        """The next token if it is one of these, or an empty string."""
        nonlocal at
        kind, token = tokens[at]
        if kind < 3 or token not in wanted:
            return ""
        at += 1
        return token

    def close():
        if not take(")"):
            raise ProgramError(f"a bracket is not closed in {text!r}")

    def level(signs, part, fractions):
        tree = part(fractions)
        while sign := take(*signs):
            tree = (sign, tree, part(fractions))
            if sign == "/" and not fractions:
                raise ProgramError(f"/ stands outside int( ) in {text!r}")
            if sign == "%" and any(map(has_quotient, tree[1:])):
                raise ProgramError(f"% of a fraction in {text!r}")
        return tree

    def whole(fractions):
        return level("+-", product, fractions)

    def several():
        trees = [whole(False)]
        while take(", "):
            trees.append(whole(False))
        return tuple(trees)

    def product(fractions):
        return level("*/%", single, fractions)

    def single(fractions):
        nonlocal at
        if take("("):
            tree = whole(fractions)
            close()
            return tree
        kind, token = tokens[at]
        at += 1
        if kind == 1:
            return "number", int(token)
        if kind != 2:
            raise ProgramError(f"something is missing in {text!r}")
        if NAME.fullmatch(token):
            return "name", token
        if not take("("):
            raise ProgramError(f"{token} needs a bracket in {text!r}")
        if token in ("int", "abs"):
            tree = (token, whole(fractions or token == "int"))
        else:
            positions = several()
            if len(positions) > 2 or sizes.setdefault(token, len(positions)) != len(positions):
                raise ProgramError(f"{token} has another number of positions in {text!r}")
            tree = ("box", token, positions)
        close()
        return tree

    trees = several()
    if at != len(tokens) - 1:
        raise ProgramError(f"{tokens[at][1]!r} is not expected in {text!r}")
    return trees


class PseudocodeReader:
    """Reads a program line by line."""

    def __init__(self, text):
        *self.lines, self.last = text.split("\n")
        self.at = self.loops = 0
        self.sizes = {}

    def program(self):
        """The statements, the printed trees, and no functions."""
        statements = self.filled_array()
        while self.at < len(self.lines):
            statements += self.statement(0)
        if not self.last.startswith("OUTPUT "):
            raise ProgramError("the last line is not OUTPUT")
        return tuple(statements), read_list(self.last[7:], self.sizes), {}

    def filled_array(self):
        """The statements of a first line such as `A(1) = 5, A(2) = 8`."""
        found = [FILLED.fullmatch(part) for part in self.lines[0].split(", ")] if self.lines else []
        if len(found) < 2 or not all(found):
            return []
        names, positions, numbers = zip(*(one.groups() for one in found))
        first = 0 if positions[0] == "0" else 1
        if (len(dict.fromkeys(names)) > 1 or not all(map(NUMERAL.fullmatch, numbers))
                or list(positions) != [str(first + step) for step in range(len(found))]):
            raise ProgramError(f"not one array filled in order: {self.lines[0]!r}")
        self.at = 1
        return [("set", *map(self.expression, part.split(" = "))) for part in
                self.lines[0].split(", ")]

    def expression(self, text):
        trees = read_list(text, self.sizes)
        if len(trees) > 1:
            raise ProgramError(f"not one expression: {text!r}")
        return trees[0]

    def signed(self, text):
        """An expression, or a numeral with a minus sign."""
        return ("number", int(text)) if NEGATIVE.fullmatch(text) else self.expression(text)

    def name(self, text):
        if not NAME.fullmatch(text):
            raise ProgramError(f"{text!r} is not a name")
        return text

    def test(self, text):
        found = TEST.fullmatch(text)
        if not found:
            raise ProgramError(f"not one comparison: {text!r}")
        left, sign, right = found.groups()
        return sign, self.expression(left), self.signed(right)

    def body(self, depth, *ends):
        """The statements up to a line that closes the block, and that line."""
        statements = []
        while self.at < len(self.lines):
            line = self.lines[self.at]
            if line in [INDENT * (depth - 1) + end for end in ends]:
                self.at += 1
                if not statements:
                    raise ProgramError(f"nothing stands above {line!r}")
                return tuple(statements), line.strip()
            statements += self.statement(depth)
        raise ProgramError(f"{' or '.join(ends)} is missing")

    def statement(self, depth):
        """The next statement, in a list, with all the lines of its block."""
        line = self.lines[self.at].removeprefix(INDENT * depth)
        if self.lines[self.at] != INDENT * depth + line or line.startswith(" "):
            raise ProgramError(f"wrong indentation: {self.lines[self.at]!r}")
        self.at += 1
        if line.startswith("INPUT "):
            name = self.name(line[6:])
            return [("set", ("name", name), ("given", name))]
        if line.startswith("IF ") and line.endswith(" THEN"):
            test = self.test(line[3:-5])
            body, end = self.body(depth + 1, "ELSE", "END IF")
            other = self.body(depth + 1, "END IF")[0] if end == "ELSE" else ()
            return [("if", test, body, other)]
        number = self.loops
        if line.startswith("WHILE "):
            self.loops += 1
            return [("while", number, self.test(line[6:]), self.body(depth + 1, "END WHILE")[0])]
        if found := FOR.fullmatch(line):
            self.loops += 1
            name, start, end, step = found.groups()
            bounds = (self.expression(start), self.expression(end), self.signed(step or "1"))
            body, _ = self.body(depth + 1, f"NEXT {self.name(name)}")
            return [("count", number, name, bounds, True, body)]
        target, _, value = line.partition(" = ")
        target = self.expression(target)
        if target[0] not in ("name", "box"):
            raise ProgramError(f"not a statement: {line!r}")
        return [("set", target, self.expression(value))]


# ---- reading Python

class PythonReader:
    """Reads the tree of `ast.parse`; every kind of node that is not named here is refused."""

    def __init__(self, text):
        if found := re.search(r"[#;\\]", text):
            raise ProgramError(f"{found.group()} is not allowed")
        try:
            self.nodes = ast.parse(text).body
        except SyntaxError as error:
            raise ProgramError(f"not Python: {error}") from error
        self.text, self.loops = text, 0
        self.functions, self.own, self.each = {}, None, []

    def refuse(self, node):
        line = getattr(node, "lineno", "?")
        raise ProgramError(f"{type(node).__name__} is not allowed here, in line {line}")

    def program(self):
        """The statements, the printed trees, and function name -> (parameters, body)."""
        nodes = self.nodes
        if nodes and isinstance(nodes[0], ast.FunctionDef):
            self.define(nodes[0])
            nodes = nodes[1:]
        match nodes[-1:]:
            case [ast.Expr(ast.Call(ast.Name("print"), [_, *_] as printed, []))]:
                return self.body(nodes[:-1]), self.expressions(printed), self.functions
        raise ProgramError("the last line is not print( )")

    def define(self, node):
        given = node.args
        self.own = [one.arg for one in given.args]
        plain = ast.arguments(posonlyargs=[], args=given.args, kwonlyargs=[], kw_defaults=[],
                              defaults=[])
        if (ast.dump(given) != ast.dump(plain) or any(one.annotation for one in given.args)
                or node.decorator_list or node.returns or getattr(node, "type_params", [])
                or len(dict.fromkeys(self.own)) < len(self.own)
                or any(name in (*PYTHON_WORDS, node.name) for name in self.own)
                or node.name in PYTHON_WORDS):
            self.refuse(node)
        self.functions[node.name] = (self.own, ())
        self.functions[node.name] = (self.own, self.body(node.body))
        self.own = None

    def body(self, nodes):
        return tuple(map(self.statement if self.own is None else self.function_line, nodes))

    def function_line(self, node):
        """A line of the function: `return` or `if`."""
        match node:
            case ast.Return(ast.expr() as value):
                return "return", self.expression(value)
            case ast.If():
                return self.choice(node)
        self.refuse(node)

    def choice(self, node):
        if node.orelse and node.orelse[0].col_offset == node.col_offset:
            raise ProgramError("elif is not allowed")
        return "if", self.test(node.test), self.body(node.body), self.body(node.orelse)

    def statement(self, node):
        match node:
            case ast.Assign([ast.Name() | ast.Subscript() as target], value):
                return "set", self.expression(target), self.expression(value)
            case ast.Expr(ast.Call(ast.Attribute(ast.Name() as name, "append"), [value], [])):
                return "append", self.expression(name), self.expression(value)
            case ast.If():
                return self.choice(node)
            case ast.While(test, body, []):
                number = self.next_loop()
                return "while", number, self.test(test), self.body(body)
            case ast.For(ast.Name() as name, ast.Name() as items, body, []):
                number, name = self.next_loop(), self.expression(name)[1]
                self.each.append(name)
                loop = ("each", number, name, self.expression(items), self.body(body))
                self.each.pop()
                return loop
            case ast.For(ast.Name() as name, ast.Call(ast.Name("range"), [_, *_] as bounds, []),
                         body, []) if len(bounds) <= 3:
                number, name = self.next_loop(), self.expression(name)[1]
                return "count", number, name, self.bounds(bounds), False, self.body(body)
        self.refuse(node)

    def next_loop(self):
        self.loops += 1
        return self.loops - 1

    def bounds(self, nodes):
        """Start, end and step of a `range`."""
        match nodes:
            case [_, _, ast.UnaryOp(ast.USub(), ast.Constant() as size)]:
                step = ("number", -self.expression(size)[1])
            case [_, _, step]:
                step = self.expression(step)
            case _:
                step = ("number", 1)
        limits = self.expressions(nodes[:2])
        return (*limits, step) if len(limits) == 2 else (("number", 0), *limits, step)

    def test(self, node):
        match node:
            case ast.Compare(left, [sign], [right]) if type(sign) in PYTHON_SIGNS:
                return PYTHON_SIGNS[type(sign)], self.expression(left), self.expression(right)
        self.refuse(node)

    def expressions(self, nodes):
        return tuple(map(self.expression, nodes))

    def expression(self, node):
        match node:
            case ast.Constant(value) if type(value) is int:
                if not NUMERAL.fullmatch(ast.get_source_segment(self.text, node)):
                    raise ProgramError(f"{value} is not written as a plain whole number")
                return "number", value
            case ast.Name(name):
                if (name in PYTHON_WORDS or name in self.functions
                        or self.own is not None and name not in self.own):
                    raise ProgramError(f"{name} is not a variable here")
                return "name", name
            case ast.Subscript(ast.Name() | ast.Subscript(ast.Name()) as items, position):
                return "item", self.expression(items), self.expression(position)
            case ast.List(items):
                return "list", self.expressions(items)
            case ast.BinOp(left, sign, right) if type(sign) in PYTHON_SIGNS:
                sign, sides = PYTHON_SIGNS[type(sign)], self.expressions([left, right])
                return ("int", ("/", *sides)) if sign == "//" else (sign, *sides)
            case ast.Call(ast.Attribute(ast.Call(ast.Name("input"), [], []), "split"), [], []):
                return ("split",)
            case ast.Call(ast.Name(name), arguments, []):
                return self.call(node, name, arguments)
        self.refuse(node)

    def call(self, node, name, arguments):
        match name, arguments:
            case "len", [ast.Name() as items]:
                return "len", self.expression(items)
            case "abs", [value]:
                return "abs", self.expression(value)
            case "int", [ast.Call(ast.Name("input"), [], [])]:
                return "read", ("line",)
            case "int", [ast.Name(piece) as text] if piece in self.each:
                return "read", self.expression(text)
        if name not in self.functions or len(self.functions[name][0]) != len(arguments):
            raise ProgramError(f"no function fits this call of {name}, in line {node.lineno}")
        return "call", name, self.expressions(arguments)


# ---- the rules for counted loops

def parts_of(tree, kind):
    """What stands in every part of a tree with this kind, such as the names in it."""
    if not isinstance(tree, tuple) or not tree:
        return []
    own = [tree[1]] if tree[0] == kind else []
    return own + [name for part in tree for name in parts_of(part, kind)]


def check_loops(statements, ended=(), kept=(), sized=()):
    """Raise ProgramError when a counter or a bound of a counted loop is misused.

    `ended` has the counters of finished loops, which have no value to read; `kept` the names that
    the loops around do not let change; `sized` the lists that may not grow. The result is `ended`
    after the statements.
    """
    def read(*trees):
        for name in parts_of(trees, "name"):
            if name in ended:
                raise ProgramError(f"the counter {name} is read after its loop")

    def give(name):
        if name in kept:
            raise ProgramError(f"{name} changes inside a counted loop that needs it")
        return tuple(one for one in ended if one != name)

    def repeated(body, *names_and_lists):
        """`ended` after a body that runs again and again, or not at all."""
        after = check_loops(body, ended, *names_and_lists)
        after = check_loops(body, ended + after, *names_and_lists)
        return tuple(dict.fromkeys(ended + after))

    for kind, *parts in statements:
        if kind == "set":
            target, value = parts
            read(value)
            if target[0] == "name":
                ended = give(target[1])
            else:
                read(target)
        elif kind == "append":
            read(*parts)
            if parts[0][1] in sized:
                raise ProgramError(f"{parts[0][1]} grows inside a loop that counts its items")
        elif kind == "if":
            read(parts[0])
            after = [check_loops(body, ended, kept, sized) for body in parts[1:]]
            ended = tuple(dict.fromkeys(after[0] + after[1]))
        elif kind == "while":
            read(parts[1])
            ended = repeated(parts[2], kept, sized)
            read(parts[1])
        else:
            _, name, bounds = parts[:3]
            bounds = ("len", bounds) if kind == "each" else bounds
            read(bounds)
            ended = give(name)
            names, lists = parts_of(bounds, "name"), [one[1] for one in parts_of(bounds, "len")]
            if name in names:
                raise ProgramError(f"the counter {name} stands in its own bounds")
            if kind == "count" and bounds[2] == ("number", 0):
                raise ProgramError("a step of 0")
            ended = (*repeated(parts[-1], (*kept, name, *names), (*sized, *lists)), name)
    return ended


@lru_cache(maxsize=256)
def parse_program(text, language):
    """The program as (statements, printed trees, functions, number of loops)."""
    reader = {"wdtpd": PseudocodeReader, "python": PythonReader}[language](text)
    statements, printed, functions = reader.program()
    check_loops([*statements, ("set", ("name", ""), printed)])
    return statements, printed, functions, reader.loops


# ---- running a program

def checked(number):
    """The number, unless it is too big."""
    if abs(number) > BIGGEST:
        raise Fault("a value is too big")
    return number


def compare(sign, left, right):
    """The truth value of a comparison."""
    return {"<=": left <= right, ">=": left >= right, "==": left == right,
            "<": left < right, ">": left > right}[sign]


def of_kind(kind, value):
    """The value, when it is of this kind; anything else is a defect of the program."""
    if not isinstance(value, kind):
        raise ProgramError(f"{value!r} is of the wrong kind")
    return value


class Runner:
    """Works out a parsed program. A `reading` other than "" is a misreading, for the rules:

    - "other end": `TO` stops before its end, and `range` includes it;
    - "toward zero": `int( )` and `//` chop;
    - "strict": `>=` is read as `>`, and `<=` as `<`;
    - "loose": `>` is read as `>=`, and `<` as `<=`;
    - "downward": a loop whose start is past its end counts down;
    - "old boxes": inside a loop, every box is read as it was before the loop;
    - "full sort": the lists are sorted before the last line prints.
    """

    def __init__(self, program, inputs, reading=""):
        self.statements, self.printed, self.functions, loops = program
        self.inputs, self.reading = list(inputs), reading
        self.names, self.boxes, self.old_boxes = {}, {}, None
        self.passes, self.ends_hit, self.sizes = [0] * loops, {}, []
        self.calls = self.depth = 0

    def run(self):
        """The result: a dict with

        `printed` (the numbers of the line), `names` (name -> last value), `passes` (of each loop),
        `ends_hit` (loop -> whether it reached its end exactly), `sizes` (what `abs` was given) and
        `unread` (the input that is left).
        """
        self.execute(self.statements)
        if self.reading == "full sort":
            for items in self.names.values():
                if isinstance(items, list):
                    items.sort()
        printed = [self.number(tree, self.names) for tree in self.printed]
        return {"printed": printed, "names": self.names, "passes": self.passes,
                "ends_hit": self.ends_hit, "sizes": self.sizes, "unread": self.inputs}

    def next_input(self):
        if not self.inputs:
            raise Fault("there is no more input")
        return self.inputs.pop(0)

    def one_pass(self, number):
        self.passes[number] += 1
        if sum(self.passes) > MOST_PASSES:
            raise Fault("too many passes")

    def execute(self, statements):
        for kind, *parts in statements:
            getattr(self, f"do_{kind}")(*parts)

    def do_set(self, target, tree):
        value, kind = self.value(tree, self.names), target[0]
        if kind == "name":
            self.names[target[1]] = value
        elif kind == "box":
            self.boxes[self.position(target, self.names)] = value
        else:
            items, at = self.place(target, self.names)
            items[at] = value

    def do_append(self, name, tree):
        of_kind(list, self.value(name, self.names)).append(self.value(tree, self.names))

    def do_if(self, test, body, other):
        self.execute(body if self.test(test, self.names) else other)

    def do_while(self, number, test, body):
        while self.test(test, self.names):
            self.one_pass(number)
            self.execute(body)

    def do_each(self, number, name, tree, body):
        items = of_kind(list, self.value(tree, self.names))
        size = len(items)
        for at in range(size):
            self.one_pass(number)
            self.names[name] = items[at]
            self.execute(body)
            if len(items) != size:
                raise ProgramError("a list grows inside the loop that goes through it")

    def do_count(self, number, name, bounds, included, body):
        start, end, step = (self.number(tree, self.names) for tree in bounds)
        if step == 0:
            raise Fault("a step of 0")
        if self.reading == "downward" and start > end:
            step = -abs(step)
        if self.reading == "other end":
            included = not included
        self.ends_hit[number] = (end - start) % step == 0 and (end - start) // step >= 0
        outermost = self.reading == "old boxes" and self.old_boxes is None
        if outermost:
            self.old_boxes = dict(self.boxes)
        for count in range(start, end + (included if step > 0 else -included), step):
            self.one_pass(number)
            self.names[name] = count
            self.execute(body)
        if outermost:
            self.old_boxes = None

    def test(self, tree, names):
        sign, left, right = tree
        sign = READ_AS.get(self.reading, {}).get(sign, sign)
        return compare(sign, self.number(left, names), self.number(right, names))

    def number(self, tree, names):
        """The value of a tree that has to be a number."""
        return of_kind((int, Fraction), self.value(tree, names))

    def position(self, tree, names):
        """Which box a tree names: the array and the positions."""
        return tree[1], *(self.number(part, names) for part in tree[2])

    def place(self, tree, names):
        """The list and the position in it that a tree names."""
        items = of_kind(list, self.value(tree[1], names))
        at = self.number(tree[2], names)
        if not 0 <= at < len(items):
            raise Fault("a position outside the list")
        return items, at

    def value(self, tree, names):
        """The value of a tree: a number, a list, or a word of the input."""
        kind = tree[0]
        if kind == "number":
            return checked(tree[1])
        if kind == "name":
            if tree[1] not in names:
                raise Fault(f"{tree[1]} has no value yet")
            return names[tree[1]]
        if kind == "box":
            position = self.position(tree, names)
            boxes = self.boxes if self.old_boxes is None else self.old_boxes
            if position not in boxes:
                raise Fault(f"the box {position} has no value yet")
            return boxes[position]
        if kind == "item":
            items, at = self.place(tree, names)
            return items[at]
        if kind == "list":
            return [self.value(part, names) for part in tree[1]]
        if kind == "len":
            return len(of_kind(list, self.value(tree[1], names)))
        if kind == "call":
            return self.call(tree[1], [self.value(part, names) for part in tree[2]])
        if kind in ("line", "split", "given", "read"):
            return self.read(tree, names)
        return checked(self.arithmetic(kind, [self.number(part, names) for part in tree[1:]]))

    def read(self, tree, names):
        """What the program takes from the input."""
        kind = tree[0]
        if kind == "line":
            return self.next_input()
        if kind == "split":
            return self.next_input().split()
        if kind == "given":
            name, _, text = self.next_input().partition(" = ")
            if name != tree[1]:
                raise ProgramError(f"the question gives {name}, the program takes {tree[1]}")
        else:
            text = of_kind(str, self.value(tree[1], names))
        if not NUMBER.fullmatch(text):
            raise ProgramError(f"the input {text!r} is not a whole number")
        return checked(int(text))

    def arithmetic(self, kind, numbers):
        """The number that `abs`, `int` or an operator makes."""
        if kind == "abs":
            self.sizes.append(numbers[0])
            return abs(numbers[0])
        if kind == "int":
            return (math.trunc if self.reading == "toward zero" else math.floor)(numbers[0])
        left, right = numbers
        if kind in ("/", "%") and right == 0:
            raise Fault("division by 0")
        if kind == "/":
            return Fraction(left) / right
        if kind == "%":
            if left < 0 or right < 0:
                raise Fault("% with a number below 0")
            return left % right
        return {"+": left + right, "-": left - right, "*": left * right}[kind]

    def call(self, name, arguments):
        """The value of a call of the defined function; it has its own names."""
        self.calls += 1
        self.depth += 1
        if self.calls > MOST_CALLS or self.depth > DEEPEST:
            raise Fault("too many calls")
        own, body = self.functions[name]
        value = self.returned(body, dict(zip(own, arguments)))
        self.depth -= 1
        if value is None:
            raise ProgramError(f"{name} ends without a value")
        return value

    def returned(self, body, names):
        """The value that a part of a function returns, or None when it does not return."""
        for kind, *parts in body:
            if kind == "return":
                return self.value(parts[0], names)
            value = self.returned(parts[1] if self.test(parts[0], names) else parts[2], names)
            if value is not None:
                return value
        return None


# ---- reading an item

@lru_cache(maxsize=256)
def run_text(text, language, given, reading=""):
    """The run of a program, or None when it is not clean. It is kept, for each rule to read."""
    program = parse_program(text, language)
    inputs = given.split("\n" if language == "python" else ", ") if given else []
    try:
        return Runner(program, inputs, reading).run()
    except Fault:
        return None


def run_of(values, params, reading=""):
    """The run of the filled program, or None when it is not clean."""
    if not all(isinstance(value, str) and NUMERAL.fullmatch(value) for value in values.values()):
        return None
    return run_text(fill(params["program"], values).rstrip("\n"), params["language"],
                    fill(params.get("input", ""), values), reading)


def pools(params):
    """Slot name -> the numbers it may hold, in order; a slot of `one_more` has none of its own."""
    found = {name: range(low, high + 1) for name, (low, high) in params.get("ranges", {}).items()}
    return {**found, **params.get("choices", {})}


def with_one_more(values, params):
    """The values as strings, with the slots of `one_more` added."""
    found = {name: str(values[other] + 1) for name, other in params.get("one_more", {}).items()}
    return {**{name: str(value) for name, value in values.items()}, **found}


# ---- the rules

def rule(test_run):
    """A rule from `test_run(run, values, params)`; it is False on a run that is not clean."""
    def passes(values, params):
        run = run_of(values, params)
        return run is not None and test_run(run, values, params)
    return passes


def matters(reading):
    """A rule: this misreading, one of `Runner`, prints something else, or never gets to the end."""
    def differs(run, values, params):
        other = run_of(values, params, reading)
        return other is None or other["printed"] != run["printed"]
    return rule(differs)


def passes_within(run, values, params):
    """The passes of the first loops lie between their limits."""
    return all(low <= passes <= high
               for passes, (low, high) in zip(run["passes"], params["passes"]))


def in_range(run, values, params):
    """Each number is one that its slot may hold."""
    return all(int(values[name]) in pool for name, pool in pools(params).items())


def one_inner_zero(run, values, params):
    """The number has exactly one 0, not as its first or last digit."""
    number = "".join(values.values())
    return number.count("0") == 1 and "0" in number[1:-1]


def odd_and_even(run, values, params):
    """The number has an odd digit, and an even digit that is not 0."""
    number = "".join(values.values())
    return any(digit in "13579" for digit in number) and any(digit in "2468" for digit in number)


def different(run, values, params):
    """The listed slots hold different numbers."""
    held = [values[name] for name in params["all_different"]]
    return len(dict.fromkeys(held)) == len(held)


def one_heaviest_row(run, values, params):
    """One row of the grid has the largest sum alone, and it is not row 0."""
    sums = [sum(row) for row in run["names"]["grid"]]
    return sums.count(max(sums)) == 1 and sums[0] < max(sums)


RULES = {
    "runs_cleanly": rule(lambda run, values, params: True),
    "in_range": rule(in_range),
    "one_more": rule(lambda run, values, params:
                     all(int(values[name]) == int(values[other]) + 1
                         for name, other in params["one_more"].items())),
    "end_is_hit": rule(lambda run, values, params: run["ends_hit"][0]),
    "end_matters": matters("other end"),
    "floor_matters": matters("toward zero"),
    "ties_matter": matters("strict"),
    "equals_matter": matters("loose"),
    "direction_matters": matters("downward"),
    "old_values_matter": matters("old boxes"),
    "sorting_matters": matters("full sort"),
    "passes_within": rule(passes_within),
    "counts_some_passes": rule(lambda run, values, params:
                               0 < run["names"]["count"] < run["passes"][0]),
    "one_inner_zero": rule(one_inner_zero),
    "odd_and_even": rule(odd_and_even),
    "digits_differ": rule(lambda run, values, params:
                          all(len(dict.fromkeys(number)) == len(number)
                              for number in values.values())),
    "best_not_last": rule(lambda run, values, params: run["names"]["where"] != run["passes"][0]),
    "negative_before_abs": rule(lambda run, values, params: any(size < 0 for size in run["sizes"])),
    "equals_position": rule(lambda run, values, params:
                            any(value == at for at, value in enumerate(run["names"]["A"]))),
    "different": rule(different),
    "swaps_within": rule(lambda run, values, params:
                         params["swaps"][0] <= run["names"]["swaps"] <= params["swaps"][1]),
    "enough_values": rule(lambda run, values, params:
                          len(dict.fromkeys(values.values())) >= params["least_values"]),
    "one_heaviest_row": rule(one_heaviest_row),
    "last_two_differ": rule(lambda run, values, params:
                            run["printed"][-1] != run["printed"][-2]),
}

# The parameter that a rule reads, for the rules that have one.
RULE_PARAMS = {"one_more": "one_more", "passes_within": "passes", "different": "all_different",
               "swaps_within": "swaps", "enough_values": "least_values"}

# The variable of the program that a rule reads.
RULE_NAMES = {"counts_some_passes": "count", "best_not_last": "where", "equals_position": "A",
              "swaps_within": "swaps", "one_heaviest_row": "grid"}


# ---- drawing

def draw_values(draw, params):
    """One number for every slot; the slots of `all_different` get different ones."""
    found, names = pools(params), params.get("all_different", [])
    apart = draw_distinct(draw, found[names[0]], len(names)) if names else []
    others = {name: draw.pick(pool) for name, pool in found.items() if name not in names}
    return with_one_more({**dict(zip(names, apart)), **others}, params)


def scan(params, step=1):
    """Every choice of numbers, from the low end (step 1) or from the high end (step -1)."""
    found, names = pools(params), params.get("all_different", [])
    others = [name for name in found if name not in names]
    for apart in itertools.permutations(found[names[0]][::step] if names else [], len(names)):
        for numbers in itertools.product(*(found[name][::step] for name in others)):
            yield with_one_more(dict(zip([*names, *others], [*apart, *numbers])), params)


def has_tie(values):
    """True when two numbers stand in the slots most often."""
    counts = [list(values.values()).count(number) for number in dict.fromkeys(values.values())]
    return counts.count(max(counts)) > 1


# ---- checking the params

INTROS = {"floor": "Remember: ACSL's `int(x)` is the greatest integer less than or equal to `x`.",
          "from_zero": "This array starts at position `0`."}
QUESTIONS = {
    "wdtpd": "What **exactly** is output? Trace it by hand, using ACSL's rules; "
             "write the output exactly as it appears.",
    "python": "What **exactly** does the program print? Work it out by hand first; "
              "write the output exactly as it appears."}
SHORT_QUESTION = "What **exactly** does the program print? Work it out by hand first."


def statement_template(params):
    """The whole statement, with its slots still open."""
    given, language = params.get("input"), params["language"]
    program = params["program"].rstrip("\n")
    parts = [INTROS[params["intro"]]] if "intro" in params else []
    parts.append(f"```{'python' if language == 'python' else 'text'}\n{program}\n```")
    if params.get("short_question"):
        return "\n\n".join([*parts, SHORT_QUESTION])
    if given is None:
        parts.append("**Input.** None: the program reads no input.")
    elif language == "python":
        parts.append(f"**Input**\n\n```text\n{given}\n```")
    else:
        parts.append(f"**Input.** `{given}`")
    return "\n\n".join([*parts, QUESTIONS[language]])


def check_domains(params, slots):
    """Problems with the kinds of the slots and with what they may hold."""
    kinds = [name for kind in ("ranges", "choices", "one_more") for name in params.get(kind, {})]
    if sorted(kinds) != sorted(slots):
        return ["each slot must be in exactly one of ranges, choices and one_more"]
    found, apart = pools(params), params.get("all_different", [])
    problems = [f"the slot {name} must hold whole numbers from 0 on, each once"
                for name, pool in found.items()
                if not pool or min(pool) < 0 or len(dict.fromkeys(pool)) < len(pool)]
    problems += [f"{name} is one more than {other}, which is no slot with numbers of its own"
                 for name, other in params.get("one_more", {}).items() if other not in found]
    if any(name not in found or found[name] != found[apart[0]] for name in apart):
        problems.append("the slots of all_different must hold the same numbers")
    problems += [f"key names {name}, which is no slot" for name in params.get("key", [])
                 if name not in slots]
    return problems


def check_words(params):
    """Problems with the language, the wording and the places of the slots."""
    problems = []
    if params["language"] not in QUESTIONS or params.get("intro", "floor") not in INTROS:
        problems.append("unknown language or intro")
    if params.get("short_question") and (params["language"] != "python" or "input" in params):
        problems.append("the short question is for Python without input")
    for template in (params["program"], params.get("input", "")):
        for found in re.finditer(r"[\w.}]\{\w+\}|\{\w+\}[\w.{]", template):
            problems.append(f"a slot must be a whole number: {found.group()}")
    return problems


def check_rules(params, run):
    """Problems between the rules, their parameters and the program of the example."""
    problems = [f"the rule {name} is missing" for name in ("runs_cleanly", "in_range")
                if name not in params["rules"]]
    for name, key in RULE_PARAMS.items():
        if (name in params["rules"]) != (key in params):
            problems.append(f"the rule {name} and the parameter {key} go together")
    problems += [f"the rule {name} needs the variable {variable}"
                 for name, variable in RULE_NAMES.items()
                 if name in params["rules"] and variable not in run["names"]]
    problems += [f"often names {name}, which is no further rule" for name in params.get("often", [])
                 if name not in RULES or name in params["rules"] or name in RULE_PARAMS]
    if len(params.get("passes", [])) > len(run["passes"]):
        problems.append("passes has more limits than the program has loops")
    if run["unread"]:
        problems.append("the program does not read all of its input")
    return problems


class output:
    """The line that the program prints."""

    INVARIANTS = RULES

    def sample(draw, params):
        """Numbers for every slot that pass the item's rules, and two times out of three those of
        `often` too, which the authored question need not pass."""
        def valid(values):
            return holds(output, values, params)

        def telling(values):
            return valid(values) and all(RULES[name](values, params) for name in params["often"])

        def make():
            return draw_values(draw, params)

        found = retry(make, telling, 500) if "often" in params and draw.below(3) else make()
        return found if valid(found) else retry(make, valid, 500)

    def answer(values, params):
        """The printed numbers, with one space between them."""
        run = run_of(values, params)
        return None if run is None else " ".join(map(str, run["printed"]))

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        slots = slots_of([params.get("program", ""), params.get("input", "")])
        problems = check_shape(output, example, params, slots, ("program", "language"),
                               ("input", "ranges", "choices", "intro", "short_question", "key",
                                "tie_fixture", "often", *RULE_PARAMS.values()))
        problems = problems or check_domains(params, slots) + check_words(params)
        if problems:
            return problems
        try:
            run = run_of(example, params)
        except ProgramError as error:
            return [f"the program cannot be read: {error}"]
        if run is None:
            return ["the example has no answer"]
        problems = check_rules(params, run)
        expected = fill(statement_template(params), example)
        shown = statement_md.removesuffix("\n")
        if shown != expected:
            at = next((at for at, (one, other) in enumerate(zip(shown, expected)) if one != other),
                      min(len(shown), len(expected)))
            problems.append(f"the statement has {shown[at:at + 40]!r} for {expected[at:at + 40]!r}")
        return problems

    def boundaries(params):
        """The first valid numbers from the low end and from the high end, and a tie if asked."""
        def valid(values):
            return holds(output, values, params)

        found = first_valid(scan(params), valid) + first_valid(scan(params, -1), valid)
        if params.get("tie_fixture"):
            found += first_valid(scan(params), lambda values: has_tie(values) and valid(values))
        return unique(found)

    def key(values, params):
        """The numbers that make the question, as the params say."""
        return " ".join(f"{name}={values[name]}" for name in params.get("key", sorted(values)))
