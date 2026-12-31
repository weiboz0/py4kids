"""Reading programs in ACSL pseudocode and in Python, for `wdtpd.py`.

Both readers give the same trees. The statements are

- ("set", target, tree), ("append", name, tree), ("output", trees) and, in a function,
  ("return", tree);
- ("double", two names, two trees), for `a, b = x, y`;
- ("if", test, body, other body), where an `ELSE IF` is an "if" alone in the other body;
- ("while", number, test, body);
- ("count", number, name, (start, end, step), end included, body);
- ("each", number, name, list or text, body).

The loops are numbered from 0 as they stand in the text. A test is (comparison, left, right),
("and", test, ...), ("or", test, ...) or ("not", test). A piece of a text is
("piece", language, text, start, end), with None for an end that is not written. The other trees are
read in `Runner.value` of `wdtpd_running.py`.
"""

import ast
import re
from functools import lru_cache

INDENT = "   "
NUMERAL = re.compile(r"0|[1-9][0-9]*")
NUMBER = re.compile(r"0|-?[1-9][0-9]*")
NEGATIVE = re.compile(r"-[1-9][0-9]*")
NAME = re.compile(r"(?!(?:int|abs|len|sqrt)$)[a-z][a-z0-9]*")
TEXT = r"(?:[A-Za-z@+]+(?: [A-Za-z@+]+)*)?"
TOKEN = re.compile(r"(?:(0|[1-9][0-9]*)|([a-z][a-z0-9]*|[A-Z]))(?![A-Za-z0-9])"
                   rf'|("{TEXT}")| ([-+*/%^]) |(, |[()\[\]:])')
TEST = re.compile(r"(.+?) (<=|>=|==|!=|<|>) (.+)")
FOR = re.compile(r"FOR (\S+) = (.+?) TO (.+?)(?: STEP (.+))?")
ELSE_IF = r"ELSE IF .+ THEN"
FILLED = re.compile(r"([A-Z])\(([0-9]+)\) = ([0-9]+)")
LETTER = re.compile(r"[A-Z]")
PYTHON_SIGNS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Mod: "%", ast.FloorDiv: "//",
                ast.LtE: "<=", ast.GtE: ">=", ast.Eq: "==", ast.Lt: "<", ast.Gt: ">",
                ast.NotEq: "!=", ast.In: "in", ast.And: "and", ast.Or: "or"}
LINES = {"numbers": NUMBER, "split": re.compile(rf"(?:{NUMBER.pattern})(?: (?:{NUMBER.pattern}))*"),
         "word": re.compile(r"[A-Z]{1,15}|[A-Z][a-z]{1,14}")}  # the forms of a Python input
PYTHON_WORDS = ("abs", "input", "int", "len", "math", "print", "range")


class ProgramError(ValueError):
    """A defect: the text is not a program of these languages, or it mixes up kinds of values."""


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
    return tree[0] == "/" or (tree[0] in ("+", "-", "*", "abs", "^")
                              and any(map(has_quotient, tree[1:])))


def read_list(text, sizes):
    """The trees of the expressions in a list, or of a single one.

    `sizes` has the number of positions of each array so far, and 0 for a capital letter that names
    a text; it grows here.
    """
    tokens, at = tokens_of(text), 0

    def take(*wanted):
        """The next token if it is one of these, or an empty string."""
        nonlocal at
        kind, token = tokens[at]
        if kind < 4 or token not in wanted:
            return ""
        at += 1
        return token

    def close(bracket=")"):
        if not take(bracket):
            raise ProgramError(f"a bracket is not closed in {text!r}")

    def level(signs, part):
        tree = part()
        while sign := take(*signs):
            tree = (sign, tree, part())
            if sign == "%" and any(map(has_quotient, tree[1:])):
                raise ProgramError(f"% of a fraction in {text!r}")
        return tree

    def whole():
        return level("+-", product)

    def several():
        trees = [whole()]
        while take(", "):
            trees.append(whole())
        return tuple(trees)

    def product():
        return level("*/%", power)

    def power():
        nonlocal at
        tree = single()
        if not take("^"):
            return tree
        at += 1
        if tokens[at - 1] not in ((1, "2"), (1, "3")):
            raise ProgramError(f"the exponent is not 2 or 3 in {text!r}")
        return "^", tree, ("number", int(tokens[at - 1][1]))

    def sized(name, size):
        """Note how a capital letter is used, which is the same throughout."""
        if size > 2 or sizes.setdefault(name, size) != size:
            raise ProgramError(f"{name} has another kind or number of positions in {text!r}")

    def piece(name):
        """What stands in the square brackets after the name of a text."""
        start = end = None
        if not take(":"):
            start = whole()
            if take("]"):
                return "item", name, start
            if not take(":"):
                raise ProgramError(f"a colon is missing in {text!r}")
        if start is None or tokens[at][1] != "]":
            end = whole()
        close("]")
        return "piece", "wdtpd", name, start, end

    def single():
        nonlocal at
        if take("("):
            tree = whole()
            close()
            return tree
        kind, token = tokens[at]
        at += 1
        if kind == 1:
            return "number", int(token)
        if kind == 3:
            return "text", token[1:-1]
        if kind != 2:
            raise ProgramError(f"something is missing in {text!r}")
        if token in ("int", "abs", "len") and take("("):
            tree = (token, whole())
            if token == "len" and tree[1][0] != "name":
                raise ProgramError(f"len needs the name of a text in {text!r}")
            close()
            return tree
        if LETTER.fullmatch(token) and take("("):
            positions = several()
            sized(token, len(positions))
            close()
            return "box", token, positions
        if LETTER.fullmatch(token):
            sized(token, 0)
        elif not NAME.fullmatch(token):
            raise ProgramError(f"{token} is not a name in {text!r}")
        return piece(("name", token)) if take("[") else ("name", token)

    trees = several()
    if at != len(tokens) - 1:
        raise ProgramError(f"{tokens[at][1]!r} is not expected in {text!r}")
    return trees


def check_output(statements):
    """Raise ProgramError unless every way through the program ends with its only OUTPUT."""
    *before, last = statements or [("nothing",)]
    if last[0] == "if" and not parts_of(tuple(before), "output"):
        check_output(last[2])
        check_output(last[3])
    elif last[0] != "output" or parts_of(tuple(before), "output"):
        raise ProgramError("OUTPUT is not the last line of every way through the program")


class PseudocodeReader:
    """Reads a program line by line."""

    def __init__(self, text):
        self.lines = text.split("\n")
        self.at = self.loops = 0
        self.sizes, self.form = {}, None

    def program(self):
        """The statements, and no functions."""
        statements = self.filled_array()
        while self.at < len(self.lines):
            statements += self.statement(0)
        check_output(statements)
        return tuple(statements), {}

    def filled_array(self):
        """The statements of a first line such as `A(1) = 5, A(2) = 8`."""
        found = [FILLED.fullmatch(part) for part in self.lines[0].split(", ")]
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

    def given(self, name):
        """The statement that stores what the question gives for a name."""
        tree = self.expression(name)
        if tree[0] != "name":
            raise ProgramError(f"{name!r} is not a name")
        return "set", tree, ("given", name)

    def test(self, text):
        """Comparisons joined by `&&`, which goes first, and `||`."""
        for joint, sign in ((" || ", "or"), (" && ", "and")):
            if joint in text:
                return sign, *map(self.test, text.split(joint))
        found = TEST.fullmatch(text)
        if not found:
            raise ProgramError(f"not one comparison: {text!r}")
        left, sign, right = found.groups()
        return sign, self.expression(left), self.signed(right)

    def body(self, depth, ends):
        """The statements up to a line that closes the block, and that line; `ends` is a pattern."""
        statements = []
        while self.at < len(self.lines):
            line = self.lines[self.at]
            if re.fullmatch(INDENT * (depth - 1) + f"(?:{ends})", line):
                self.at += 1
                if not statements:
                    raise ProgramError(f"nothing stands above {line!r}")
                return tuple(statements), line.strip()
            statements += self.statement(depth)
        raise ProgramError(f"{ends} is missing")

    def choice(self, line, depth):
        """The statement that starts with this line, `IF … THEN`."""
        test = self.test(line[3:-5])
        body, end = self.body(depth + 1, f"ELSE|END IF|{ELSE_IF}")
        other = ()
        if end == "ELSE":
            other, _ = self.body(depth + 1, "END IF")
        elif end != "END IF":
            other = (self.choice(end.removeprefix("ELSE "), depth),)
        return "if", test, body, other

    def statement(self, depth):
        """The next statement, in a list, with all the lines of its block."""
        line = self.lines[self.at].removeprefix(INDENT * depth)
        if self.lines[self.at] != INDENT * depth + line or line.startswith(" "):
            raise ProgramError(f"wrong indentation: {self.lines[self.at]!r}")
        self.at += 1
        if line.startswith("INPUT "):
            return list(map(self.given, line[6:].split(", ")))
        if line.startswith("OUTPUT "):
            return [("output", read_list(line[7:], self.sizes))]
        if line.startswith("IF ") and line.endswith(" THEN"):
            return [self.choice(line, depth)]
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
        return [("set", target, self.signed(value))]


# ---- reading Python

class PythonReader:
    """Reads the tree of `ast.parse`; every kind of node that is not named here is refused."""

    def __init__(self, text):
        if found := re.search(r"[#;\\]", text):
            raise ProgramError(f"{found.group()} is not allowed")
        try:
            self.nodes = ast.parse(text).body
        except (SyntaxError, ValueError) as error:
            raise ProgramError(f"not Python: {error}") from error
        self.text, self.loops, self.math = text, 0, False
        self.functions, self.own, self.each = {}, None, []
        self.form, self.blocks, self.split_names = None, [], []

    def refuse(self, node):
        line = getattr(node, "lineno", "?")
        raise ProgramError(f"{type(node).__name__} is not allowed here, in line {line}")

    def program(self):
        """The statements, and function name -> (parameters, body)."""
        nodes = self.nodes
        match nodes[:1]:
            case [ast.Import([ast.alias("math", None)])]:
                self.math, nodes = True, nodes[1:]
        if nodes and isinstance(nodes[0], ast.FunctionDef):
            self.define(nodes[0])
            nodes = nodes[1:]
        match nodes[-1:]:
            case [ast.Expr(ast.Call(ast.Name("print"), [_, *_] as printed, []))]:
                statements = self.body(nodes[:-1])
                return (*statements, ("output", self.expressions(printed))), self.functions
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

    def block(self, kind, nodes):
        """The statements in the body of an "if", a "for" or a "while"."""
        self.blocks.append(kind)
        statements = self.body(nodes)
        self.blocks.pop()
        return statements

    def take(self, form, node):
        """Note that the program reads its input here, in a form of LINES. It has one form, and
        only `int(input())` may stand in it more than once, or in a `while`."""
        again = ("while",) if form == "numbers" else ()
        if (self.own is not None or any(kind not in again for kind in self.blocks)
                or self.form not in ((None, form) if again else (None,))):
            self.refuse(node)
        self.form = form

    def uses(self, name):
        """How often a name stands in the program, and how often as `name.split()`."""
        nodes = [node for top in self.nodes for node in ast.walk(top)]
        splits = [node for node in nodes if isinstance(node, ast.Attribute)
                  and node.attr == "split" and isinstance(node.value, ast.Name)]
        return (sum(isinstance(node, ast.Name) and node.id == name for node in nodes),
                sum(node.value.id == name for node in splits))

    def function_line(self, node):
        """A line of the function: `return` or `if`."""
        match node:
            case ast.Return(ast.expr() as value):
                return "return", self.expression(value)
            case ast.If():
                return self.choice(node)
        self.refuse(node)

    def choice(self, node):
        """An `if`; Python's tree has an `elif` as an `if` alone in the other body."""
        return ("if", self.test(node.test), self.block("if", node.body),
                self.block("if", node.orelse))

    def assigned(self, name, node):
        """The right side of an assignment to one name: also a pair, or what `input()` gives."""
        match node:
            case ast.Tuple([_, _] as sides):
                if not re.fullmatch(r"\((?s:.*)\)", ast.get_source_segment(self.text, node)):
                    self.refuse(node)
                return "pair", *self.expressions(sides)
            case ast.Call(ast.Name("int"), [ast.Call(ast.Name("input"), [], [])], []):
                self.take("numbers", node)
                return "read", ("line",)
            case ast.Call(ast.Name("input"), [], []) if self.uses(name)[1]:
                self.take("split", node)
                self.split_names.append(name)
                return ("line",)
        return self.signed(node)

    def statement(self, node):
        match node:
            case ast.Assign([ast.Name(name) as target], value):
                return "set", self.expression(target), self.assigned(name, value)
            case ast.Assign([ast.Tuple([ast.Name(one), ast.Name(other)] as names)],
                            ast.Tuple([_, _] as sides)) if one != other and not self.blocks:
                return "double", self.expressions(names), self.expressions(sides)
            case ast.Assign([ast.Subscript() as target], value):
                target = self.expression(target)
                if target[0] == "piece":
                    self.refuse(node)
                return "set", target, self.signed(value)
            case ast.Expr(ast.Call(ast.Attribute(ast.Name() as name, "append"), [value], [])):
                return "append", self.expression(name), self.expression(value)
            case ast.If():
                return self.choice(node)
            case ast.While(test, body, []):
                number = self.next_loop()
                self.blocks.append("while")  # the test is worked out again and again too
                loop = ("while", number, self.test(test), self.body(body))
                self.blocks.pop()
                return loop
            case ast.For(ast.Name() as name, ast.Name() | ast.Call(ast.Attribute(_, "split"))
                         as items, body, []):
                number, name = self.next_loop(), self.expression(name)[1]
                self.each.append(name)
                loop = ("each", number, name, self.expression(items), self.block("for", body))
                self.each.pop()
                return loop
            case ast.For(ast.Name() as name, ast.Call(ast.Name("range"), [_, *_] as bounds, []),
                         body, []) if len(bounds) <= 3:
                number, name = self.next_loop(), self.expression(name)[1]
                return "count", number, name, self.bounds(bounds), False, self.block("for", body)
        self.refuse(node)

    def next_loop(self):
        self.loops += 1
        return self.loops - 1

    def signed(self, node):
        """An expression, or a numeral with a minus sign."""
        match node:
            case ast.UnaryOp(ast.USub(), ast.Constant() as size):
                kind, number = self.expression(size)
                if kind != "number" or number == 0:
                    self.refuse(node)
                return "number", -number
        return self.expression(node)

    def bounds(self, nodes):
        """Start, end and step of a `range`."""
        limits = self.expressions(nodes[:2])
        step = self.signed(nodes[2]) if len(nodes) == 3 else ("number", 1)
        return (*limits, step) if len(limits) == 2 else (("number", 0), *limits, step)

    def test(self, node):
        match node:
            case ast.Compare(left, [sign], [right]) if type(sign) in PYTHON_SIGNS:
                return PYTHON_SIGNS[type(sign)], self.expression(left), self.expression(right)
            case ast.BoolOp(sign, tests):
                return PYTHON_SIGNS[type(sign)], *map(self.test, tests)
            case ast.UnaryOp(ast.Not(), test):
                return "not", self.test(test)
        self.refuse(node)

    def expressions(self, nodes):
        return tuple(map(self.expression, nodes))

    def expression(self, node):
        match node:
            case ast.Constant(value) if type(value) is int:
                if not NUMERAL.fullmatch(ast.get_source_segment(self.text, node)):
                    raise ProgramError(f"{value} is not written as a plain whole number")
                return "number", value
            case ast.Constant(value) if type(value) is str:
                if (not re.fullmatch(TEXT, value)
                        or ast.get_source_segment(self.text, node) != f'"{value}"'):
                    raise ProgramError(f"{value!r} is not a plain text")
                return "text", value
            case ast.Name(name):
                if (name in PYTHON_WORDS or name in self.functions
                        or self.own is not None and name not in self.own):
                    raise ProgramError(f"{name} is not a variable here")
                return "name", name
            case ast.Subscript(ast.Name() as text, ast.Slice(start, end, None)) if start or end:
                ends = [side and self.expression(side) for side in (start, end)]
                return "piece", "python", self.expression(text), *ends
            case ast.Subscript(ast.Subscript(_, ast.Slice())):
                pass
            case ast.Subscript(ast.Name() | ast.Subscript(ast.Name()) as items, position):
                return "item", self.expression(items), self.expression(position)
            case ast.List(items):
                return "list", self.expressions(items)
            case ast.BinOp(left, sign, right) if type(sign) in PYTHON_SIGNS:
                sign, sides = PYTHON_SIGNS[type(sign)], self.expressions([left, right])
                return ("int", ("/", *sides)) if sign == "//" else (sign, *sides)
            case ast.Call(ast.Attribute(ast.Call(ast.Name("input"), [], []), "split"), [], []):
                self.take("split", node)
                return "split", ("line",)
            case ast.Call(ast.Attribute(ast.Name(name) as line, "split"), [], []):
                if name in self.split_names and self.uses(name) == (2, 1):
                    return "split", self.expression(line)
            case ast.Call(ast.Attribute(ast.Name("math"), name), [value], []) if self.math:
                if name == "sqrt" or name == "floor" and isinstance(value, ast.Name):
                    return name, self.expression(value)
            case ast.Call(ast.Attribute(text, "upper" | "lower" as name), [], []):
                return name, self.expression(text)
            case ast.Call(ast.Attribute(text, "replace"), [old, new], []):
                return "replace", *self.expressions([text, old, new])
            case ast.Call(ast.Name(name), arguments, []):
                return self.call(node, name, arguments)
        self.refuse(node)

    def call(self, node, name, arguments):
        match name, arguments:
            case "len", [ast.Name() | ast.Subscript() as items]:
                return "len", self.expression(items)
            case "abs", [value]:
                return "abs", self.expression(value)
            case "input", []:
                self.take("word", node)
                return ("word",)
            case "int", [ast.Subscript(ast.Name(), ast.Constant()) as item] if self.own is None:
                return "read", self.expression(item)
            case "int", [ast.Name(piece) as text] if piece in self.each:
                return "read", self.expression(text)
        if name not in self.functions or len(self.functions[name][0]) != len(arguments):
            raise ProgramError(f"no function fits this call of {name}, in line {node.lineno}")
        return "call", name, self.expressions(arguments)


# ---- the kinds of values

class KindChecker:
    """Finds numbers and texts that are mixed up, in every branch, before the program runs.

    The kinds are "number", "text", "list", "pair", "words" (the split input) and "word" (one of
    these, or the line before it is split), or None where only the run can tell: an item of a list,
    or a parameter of a function.
    """

    def __init__(self, language):
        self.language, self.names = language, {}

    def check(self, statements, functions):
        """Raise ProgramError when something has the wrong kind."""
        for _ in range(2):  # a loop may read a name that is set further down
            self.body(statements)
        for own, body in functions.values():
            self.names = dict.fromkeys(own)
            self.body(body)

    def body(self, statements):
        for statement in statements:
            getattr(self, f"see_{statement[0]}")(*statement[1:])

    def known(self, name):
        """The kind of a name so far; in the pseudocode a capital letter always names a text."""
        if self.language == "wdtpd" and LETTER.fullmatch(name):
            return "text"
        return self.names.get(name)

    def give(self, name, kind):
        """Note the kind of a name, which stays the same."""
        known = self.known(name)
        if known and kind and known != kind:
            raise ProgramError(f"{name} is a {known} and a {kind}")
        self.names[name] = known or kind

    def need(self, tree, *wanted):
        """The kind of a tree, which has to be one of these."""
        kind = self.kind(tree)
        if kind is not None and kind not in wanted:
            raise ProgramError(f"a {kind} stands for a {' or a '.join(wanted)}: {tree!r}")
        return kind

    def see_set(self, target, tree):
        if target[0] == "name":
            if tree == ("line",) or tree[0] == "pair" or self.joins_items(tree):
                kind = {"line": "word", "+": "text"}.get(tree[0]) or self.kind(tree)
            else:
                kind = self.need(tree, "number", "text", "list", "words")
            self.give(target[1], kind)
            return
        if target[0] == "item":
            self.need(target[1], "list")
        self.kind(target)
        self.need(tree, "number", *(["list"] if target[0] == "item" else []))

    def joins_items(self, tree):
        """True for `parts[k] + parts[m]`, two items of the split line."""
        return tree[0] == "+" and all(side[0] == "item" and self.kind(side) == "word"
                                      for side in tree[1:])

    def see_double(self, names, trees):
        for tree in trees:
            self.need(tree, "number")
        for name in names:
            self.give(name[1], "number")

    def see_append(self, name, tree):
        self.need(name, "list")
        self.need(tree, "number", "list")

    def see_output(self, trees):
        for tree in trees:
            self.need(tree, "number", "text")

    def see_return(self, tree):
        self.kind(tree)

    def see_if(self, test, body, other):
        self.test(test)
        self.body(body)
        self.body(other)

    def see_while(self, number, test, body):
        self.test(test)
        self.body(body)

    def see_count(self, number, name, bounds, included, body):
        for tree in bounds:
            self.need(tree, "number")
        self.give(name, "number")
        self.body(body)

    def see_each(self, number, name, items, body):
        kind = self.need(items, "list", "text", "words")
        self.give(name, {"text": "text", "words": "word"}.get(kind))
        self.body(body)

    def test(self, tree):
        sign, *sides = tree
        if sign in ("and", "or", "not"):
            for part in sides:
                self.test(part)
            return
        kinds = [self.need(side, *(["text"] if sign == "in" else ["number", "text"]))
                 for side in sides]
        if None not in kinds and kinds[0] != kinds[1]:
            raise ProgramError(f"a number and a text are compared: {tree!r}")
        if "text" in kinds and sign not in ("in", "==", "!="):
            literals = [side[1] for side in sides if side[0] == "text"]
            if (not all(map(LETTER.fullmatch, literals))
                    or self.language == "wdtpd" and sign in ("<=", ">=")):
                raise ProgramError(f"these texts have no order: {tree!r}")

    def kind(self, tree):
        """The kind of a tree, after a look at its parts."""
        kind, *parts = tree
        if kind in ("number", "text"):
            return kind
        if kind == "name":
            return self.known(parts[0])
        if kind == "given":
            return "text" if LETTER.fullmatch(parts[0]) else "number"
        if kind in ("line", "word"):
            return {"line": "word", "word": "text"}[kind]
        if kind == "split":
            self.need(parts[0], "word")
            return "words"
        if kind == "pair":
            for part in parts:
                self.need(part, "number")
            return "pair"
        if kind == "read":
            if parts[0][0] == "item":
                self.need(parts[0][1], "words")
            self.need(parts[0], "word")
        elif kind == "len":
            self.need(parts[0], "text", "list", "words")
        elif kind == "list":
            for part in parts[0]:
                self.need(part, "number", "list")
            return "list"
        elif kind == "box":
            for part in parts[1]:
                self.need(part, "number")
        elif kind == "item":
            self.need(parts[1], "number")
            items = self.need(parts[0], "text", "list", "words", "pair")
            if (items == "words" and parts[1][0] != "number"
                    or items == "pair" and parts[1] not in (("number", 0), ("number", 1))):
                raise ProgramError(f"this position has to be a fitting numeral: {tree!r}")
            return {"text": "text", "words": "word", "pair": "number"}.get(items)
        elif kind == "piece":
            self.need(parts[1], "text")
            for end in filter(None, parts[2:]):
                self.need(end, "number")
            return "text"
        elif kind in ("upper", "lower", "replace"):
            for part in parts:
                self.need(part, "text")
            return "text"
        elif kind == "call":
            for part in parts[1]:
                self.need(part, "number", "text", "list")
            return None
        elif kind == "+":
            kinds = [self.need(part, "number", "text") for part in parts]
            if None not in kinds and kinds[0] != kinds[1]:
                raise ProgramError(f"a number and a text are added: {tree!r}")
            return kinds[0] or kinds[1]
        else:
            for part in parts:
                self.need(part, "number")
        return "number"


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
        elif kind == "double":
            read(parts[1])
            for _, name in parts[0]:
                ended = give(name)
        elif kind == "output":
            read(*parts)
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
            names = parts_of(bounds, "name")
            lists = parts_of(tuple(parts_of(bounds, "len")), "name")
            if name in names:
                raise ProgramError(f"the counter {name} stands in its own bounds")
            if kind == "count" and bounds[2] == ("number", 0):
                raise ProgramError("a step of 0")
            ended = (*repeated(parts[-1], (*kept, name, *names), (*sized, *lists)), name)
    return ended


@lru_cache(maxsize=256)
def parse_program(text, language):
    """The program as (statements, functions, number of loops), and the form of its input: a key of
    LINES, or None for pseudocode and for a program that reads nothing."""
    reader = {"wdtpd": PseudocodeReader, "python": PythonReader}[language](text)
    statements, functions = reader.program()
    KindChecker(language).check(statements, functions)
    check_loops(statements)
    return (statements, functions, reader.loops), reader.form
