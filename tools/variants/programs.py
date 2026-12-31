"""The program fence of an item (design 018 D2, v16 to v21; plans sav-004 to sav-009).

An entry with `program_fence: <language>` may vary the literals inside its statement's program
fence. Each language has a grammar here, or in a module of its own, and the info string of its fence
(`lisp` for LISP, `python` for Python, `text` for the others); a language without them cannot be
declared. `assembly` is Unit 15's notation, in columns:

    N     DC    20
    LOOP  PRINT N
          LOAD  N
          SUB   =6
          STORE N
          BG    LOOP
          END

There a slot is one whole literal, its sign included: the number of a `DC` line, or the number after
`=`. Labels, opcodes, names and the `=` never vary. `recursion` is Unit 02's cases notation:

    f(x) = { f(x - 2) + 3      if x > 4
           { x * x - 1         if x <= 4

There a slot is one whole number of a row, and a `-` is always an operator. `lisp` is Unit 07's:

    (SETQ A '(SUB 20 (MULT 3 4)))
    (DEF F (L) (CONS 'X (CDR L)))
    (ADD (EVAL A) 5)

There a slot is one whole number, its sign included, or one word of quoted data to which no line
gives a meaning, such as the `X`. `wdtpd` is ACSL pseudocode (`pseudocode.py`), and `python` the part
of Python that the units use (`pythoncode.py`). There a slot is one whole number of up to four
digits, or one word of capital letters in a text that a line outside every block gives to a name
(`reading.literal_spans`). A `-` belongs to the slot only where the number is a line's whole right
side. The statement shows after the program the input that it reads, in a Try-it with `**Input:**`:

    INPUT n, S                         n = int(input())
    FOR k = n TO 1 STEP -2             for k in range(n, 0, -2):
    a = -17                            S = "HANNAH AND ANNA"

    **Input.** `n = 7`, `S = "CAT"`    **Input**, and a `text` fence with the line `7`

A Python program reads its numbers one from a line, or all from one line, and the fence has them so.

A paragraph before a `wdtpd` program may end with an array that it uses, `A(1) = 4`, `A(2) = 9`,
each box in a code span, and a full stop. The numbers and words of the input and the numbers of that
array are slots too, and nothing else of such a statement is. In every language the order of the
lines and the spacing never vary. The parser (`markdown.py`) places the fence; the builder asks here
whether an item may use it.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from typing import NamedTuple

from . import pseudocode, pythoncode
from .reading import WORD as CAPITALS
from .reading import Cursor, Fault, literal_spans

NAMES = "a name that the program defines"  # what `assigned_names` holds, for a finding


# --- assembly -----------------------------------------------------------------------------------------

READERS = frozenset({"LOAD", "ADD", "SUB", "MULT", "DIV"})  # of a location or immediate data
WRITERS = frozenset({"STORE", "READ"})
BRANCHES = frozenset({"BE", "BG", "BL", "BU"})
OPCODES = READERS | WRITERS | BRANCHES | {"DC", "PRINT", "END"}
NAME = re.compile(r"[A-Z]{1,5}")
NUMBER = re.compile(r"0|-?[1-9][0-9]{0,2}")
OPCODE_AT, OPERAND_AT = 6, 12  # offsets in a line: columns 7 and 13


class _Line(NamedTuple):
    label: str
    opcode: str
    operand: str


def _fields(line: str) -> _Line:
    """The three columns of a line; `_line_problem` says whether they are well formed."""
    return _Line(line[:OPCODE_AT].rstrip(" "), line[OPCODE_AT:OPERAND_AT].rstrip(" "),
                 line[OPERAND_AT:])


def _name_problem(text: str, what: str) -> str | None:
    if not NAME.fullmatch(text):
        return f"{text!r} is not a {what} of 1 to 5 capital letters"
    return f"the opcode {text!r} is not a {what}" if text in OPCODES else None


def _operand_problem(opcode: str, operand: str) -> str | None:
    if opcode == "DC":
        return None if NUMBER.fullmatch(operand) else f"DC takes a number, not {operand!r}"
    if operand.startswith("=") and opcode in READERS:
        number = operand[1:]
        return None if NUMBER.fullmatch(number) else f"`=` takes a number, not {number!r}"
    return _name_problem(operand, "name")


def _line_problem(line: str) -> str | None:
    """Why a line has another form, or None."""
    label, opcode, operand = _fields(line)
    if opcode not in OPCODES:
        return f"{opcode!r} at column {OPCODE_AT + 1} is not an opcode"
    problem = _name_problem(label, "label") if label else None
    if problem:
        return problem
    if opcode == "END":
        return None if line[OPCODE_AT:] == "END" else "END ends its line"
    if opcode == "DC" and not label:
        return "DC needs a label"
    return _operand_problem(opcode, operand)


def _program_problems(lines: list[_Line]) -> list[str]:
    """The faults between well-formed lines: the end, the labels, the branches and the names."""
    problems = [] if lines[-1].opcode == "END" else ["the last line is not END"]
    problems += ["an END stands before the last line"
                 for line in lines[:-1] if line.opcode == "END"]
    labels = [line.label for line in lines if line.label]
    problems += [f"the label {label!r} is defined twice"
                 for label in dict.fromkeys(labels) if labels.count(label) > 1]
    instructions = {line.label for line in lines if line.label and line.opcode != "DC"}
    locations = _names(lines) - instructions
    for _label, opcode, operand in lines:
        if opcode in BRANCHES and operand not in instructions:
            problems.append(f"'{opcode} {operand}' does not go to the label of an instruction")
        elif opcode in WRITERS and operand in instructions:
            problems.append(f"'{opcode} {operand}' writes to the label of an instruction")
        elif (opcode in READERS | {"PRINT"} and not operand.startswith("=")
              and operand not in locations):
            problems.append(f"'{opcode} {operand}' reads a name without a DC, STORE or READ")
    return list(dict.fromkeys(problems))


def _names(lines: list[_Line]) -> set[str]:
    """The labels, and the locations that a STORE or a READ makes."""
    return ({line.label for line in lines if line.label}
            | {line.operand for line in lines if line.opcode in WRITERS})


def _assembly_problems(text: str) -> list[str]:
    lines = text.split("\n")
    problems = [f"{line!r}: {problem}" for line in lines if (problem := _line_problem(line))]
    return problems or _program_problems(list(map(_fields, lines)))


def _assembly_names(text: str) -> set[str]:
    return _names(list(map(_fields, text.split("\n"))))


def _assembly_literals(text: str) -> set[tuple[int, int]]:
    spans, at = set(), 0
    for line in text.split("\n"):
        _label, opcode, operand = _fields(line)
        if opcode == "DC" or operand.startswith("="):
            spans.add((at + OPERAND_AT + operand.startswith("="), at + len(line)))
        at += len(line) + 1
    return spans


# --- recursion ----------------------------------------------------------------------------------------

HEADER = re.compile(r"([a-z])\(([a-z])(?:, ([a-z]))?\) = (?={ )")  # of a definition's first row
ROW = re.compile(r"(\S.*?) {2,}if (\S.*)")  # after the brace: the value and the condition
WHOLE = re.compile(r"0|[1-9][0-9]{0,2}")
COMPARISON = r" (?:<=|>=|!=|<|>|=) "
MOD_ALONE = "`mod` stands alone inside brackets or on one side of a comparison"


class _Definition(NamedTuple):
    name: str
    variables: tuple[str, ...]
    rows: list[tuple[str, str, str]]  # the line, its value and its condition


class _Reader(Cursor):
    """Reads one value or one condition. An operator has one space on each side, so a `-` without
    them is a sign."""

    def __init__(self, text: str, variables: tuple[str, ...], arity: dict[str, int]):
        super().__init__(text)
        self.variables, self.arity = variables, arity
        self.no_call = ""  # inside a condition or an argument: the fault that a call is there

    def _expect(self, literal: str) -> None:
        if self._peek(" mod "):  # no text expected here starts so
            raise Fault(MOD_ALONE)
        super()._expect(literal)

    def value(self) -> None:
        self._expression(mod=False)
        self._end()

    def condition(self) -> None:
        self.no_call = "a condition holds a call"
        self._comparison()
        if self._take(" (?:and|or) "):
            self._comparison()
        if self._peek(" (?:and|or) "):
            raise Fault("a condition has more than two comparisons")
        self._end()

    def _comparison(self) -> None:
        self._expression(mod=True)
        if self._take(COMPARISON) is None:
            raise Fault(f"a comparison is missing before {self.text[self.at:]!r}")
        self._expression(mod=True)

    def _expression(self, *, mod: bool) -> None:
        """Operands joined by `+`, `-` and `*`, or where `mod` may stand, one `mod` alone."""
        self._operand()
        alone = mod and self._take(" mod ") is not None
        if alone:
            self._operand()
        else:
            while self._take(r" [+*-] "):
                self._operand()
        if self._peek(" mod ") or alone and self._peek(r" [+*/-] "):
            raise Fault(MOD_ALONE)
        if self._peek(" / "):
            raise Fault("`/` stands only in `floor(… / …)`, between two operands")

    def _operand(self) -> None:
        if self._peek(" ?-"):
            raise Fault("a `-` stands without an operand before it")
        if number := self._take("[0-9]+"):
            if not WHOLE.fullmatch(number):
                raise Fault(f"{number!r} is not a whole number from 0 to 999, written plainly")
        elif word := self._take("[a-z]+"):
            self._word(word)
        elif self._take(r"\("):
            self._expression(mod=True)
            self._expect(")")
        else:
            raise Fault(f"a number, a variable, a call or a bracket is missing before "
                        f"{self.text[self.at:]!r}")
        if self._peek("[A-Za-z0-9(]"):
            raise Fault(f"an operator is missing before {self.text[self.at:]!r}")

    def _word(self, word: str) -> None:
        if word == "floor":
            self._expect("(")
            self._operand()
            self._expect(" / ")
            self._operand()
            self._expect(")")
        elif word == "abs":
            self._expect("(")
            self._expression(mod=True)
            self._expect(")")
        elif self._peek(r"\("):
            self._call(word)
        elif word not in self.variables:
            raise Fault(f"{word!r} is not a variable of the function")

    def _call(self, name: str) -> None:
        if name not in self.arity:
            raise Fault(f"the function {name!r} is not defined")
        if self.no_call:
            raise Fault(self.no_call)
        self.no_call = "a call's argument holds a call"
        self._expect("(")
        self._expression(mod=True)
        given = 1
        while self._take(", "):
            self._expression(mod=True)
            given += 1
        self._expect(")")
        self.no_call = ""
        if given != self.arity[name]:
            raise Fault(f"the number of arguments of {name!r} is {self.arity[name]}, not {given}")


def _row_problem(row: str) -> str:
    """Why the text after a row's brace has another form."""
    if re.search(r"\botherwise\b", row):
        return "`otherwise` is not supported"
    if not re.search(r"\bif\b", row):
        return "the row has no condition"
    return "a row is a value, two or more spaces, and `if` with its condition"


def _definitions(text: str) -> tuple[list[_Definition], list[str]]:
    """The definitions, one empty line between two, and the lines of another form."""
    found, problems = [], []
    for block in text.split("\n\n"):
        lines = block.split("\n")
        header = HEADER.match(lines[0])
        if header is None:
            problems.append(f"{lines[0]!r}: a definition starts with `f(x) = {{ ` or "
                            "`f(x, y) = { `, in small letters")
            continue
        name, *variables = filter(None, header.groups())
        found.append(_Definition(name, tuple(variables), []))
        start = " " * header.end() + "{ "
        for number, line in enumerate(lines):
            row = ROW.fullmatch(line, len(start))
            if number and not line.startswith(start):
                problems.append(f"{line!r}: the brace does not stand under the first one")
            elif row is None:
                problems.append(f"{line!r}: {_row_problem(line[len(start):])}")
            else:
                found[-1].rows.append((line, row[1], row[2]))
    return found, problems


def _recursion_names(text: str) -> set[str]:
    return {name for made in _definitions(text)[0] for name in (made.name, *made.variables)}


def _recursion_problems(text: str) -> list[str]:
    definitions, problems = _definitions(text)
    if problems:
        return problems
    names = [made.name for made in definitions]
    problems = [f"the function {name!r} is defined twice"
                for name in dict.fromkeys(names) if names.count(name) > 1]
    arity = {made.name: len(made.variables) for made in definitions}
    for made in definitions:
        if len(set(made.variables)) < len(made.variables):
            problems.append(f"the function {made.name!r} has one variable twice")
        problems += [f"{name!r} is a function and a variable"
                     for name in dict.fromkeys(made.variables) if name in arity]
        for line, value, condition in made.rows:
            try:
                _Reader(value, made.variables, arity).value()
                _Reader(condition, made.variables, arity).condition()
            except Fault as fault:
                problems.append(f"{line!r}: {fault}")
    return list(dict.fromkeys(problems))


def _recursion_literals(text: str) -> set[tuple[int, int]]:
    """Every number: a name is a letter, so no digit stands anywhere else."""
    return {match.span() for match in re.finditer("[0-9]+", text)}


# --- lisp ---------------------------------------------------------------------------------------------

MANY = 1000  # more arguments than any line holds
ARGUMENTS = {  # the functions of the lessons, with the least and the most arguments each one takes
    **dict.fromkeys(("ADD", "MULT", "+", "*"), (2, MANY)),
    **dict.fromkeys(("SUB", "DIV", "-", "/", "EXP", "EQ", "CONS"), (2, 2)),
    **dict.fromkeys(("SQUARE", "POS", "NEG", "ATOM", "CAR", "CDR", "REVERSE", "EVAL", "CADR", "CDDR",
                     "CADDR", "CAAR", "CDAR", "CDDAR"), (1, 1)),
}
WHOLE_LINE = frozenset({"SETQ", "SET", "DEF", "DEFUN"})
RESERVED = frozenset(ARGUMENTS) | WHOLE_LINE | {"NIL"}  # words with a meaning, in data too
WORD = re.compile("[A-Z]+")


class _Lisp(Cursor):
    """Reads a program line by line, and keeps what each line brings into scope for the next ones.
    Single spaces stand between items alone, so any other space is a missing item or bracket."""

    def __init__(self, text: str):
        super().__init__(text)
        self.line = ""  # the one being read
        self.arguments = dict(ARGUMENTS)  # of each function in scope
        self.variables: set[str] = set()  # in scope: the program's, or in a body its parameters
        self.globals: set[str] = set()  # the variables and functions of the lines read
        self.parameters: set[str] = set()  # those of every definition read
        self.numbers: set[tuple[int, int]] = set()
        self.words: list[tuple[int, int]] = []  # of quoted data

    def program(self) -> None:
        for line in self.text.split("\n"):
            self.line = line
            self._line()
            self._end()
            self._take("\n")

    def _line(self) -> None:
        form = self._take(r"\((?:SETQ|SET|DEFUN|DEF) ")
        if form is None:
            self._statement()
        elif form.startswith("(DEF"):
            self._definition()
        else:
            if form == "(SET ":
                self._expect("'")
            name = self._global()
            self._expect(" ")
            self._statement()
            self._expect(")")
            self.variables.add(name)

    def _definition(self) -> None:
        name = self._global()
        self._expect(" (")
        parameters = [self._name()]
        while self._take(" "):
            parameters.append(self._name())
        self._expect(") ")
        for word in parameters:
            if word in self.globals or parameters.count(word) > 1:
                raise Fault(f"the name {word!r} is used twice")
        self.parameters.update(parameters)
        outside, self.variables = self.variables, set(parameters)
        self._statement()
        self._expect(")")
        self.variables = outside
        self.arguments[name] = (len(parameters), len(parameters))

    def _name(self) -> str:
        word = self._atom()
        if not WORD.fullmatch(word) or word in RESERVED | {"T"}:
            raise Fault(f"{word!r} is not a name of a variable or a function")
        return word

    def _global(self) -> str:
        """The name that a line brings into scope from the next line on."""
        word = self._name()
        if word in self.globals | self.parameters:
            raise Fault(f"the name {word!r} is used twice")
        self.globals.add(word)
        return word

    def _atom(self) -> str:
        """The characters up to a space, a bracket, a quote or the line's end."""
        atom = self._take(r"[^ ()'\n]+")
        if atom is None:
            raise Fault(f"an item is missing before {self._rest()!r}")
        return atom

    def _number(self, atom: str) -> bool:
        if NUMBER.fullmatch(atom):
            self.numbers.add((self.at - len(atom), self.at))
            return True
        return False

    def _statement(self) -> None:
        if self._take("'"):
            self._data()
        elif self._take(r"\("):
            self._call()
        else:
            atom = self._atom()
            if not self._number(atom) and atom != "NIL" and atom not in self.variables:
                raise Fault(f"{atom!r} is not a number of up to 3 digits, NIL or a name with "
                            "a value here")

    def _call(self) -> None:
        name = self._atom()
        if name in WHOLE_LINE:
            raise Fault(f"{name} stands only as a whole line, `({name} …)`")
        if name not in self.arguments:
            raise Fault(f"{name!r} is not a function of the lessons or of an earlier line")
        given = 0
        while self._take(" "):
            self._statement()
            given += 1
        self._expect(")")
        least, most = self.arguments[name]
        if not least <= given <= most:
            wanted = f"{least} or more" if most == MANY else least
            raise Fault(f"the number of arguments of {name} is {wanted}, not {given}")

    def _data(self) -> None:
        if self._peek("'"):
            raise Fault("quoted data holds a quote")
        if self._take(r"\("):
            self._data()
            while self._take(" "):
                self._data()
            self._expect(")")
            return
        atom = self._atom()
        if self._number(atom):
            return
        if not WORD.fullmatch(atom):
            raise Fault(f"{atom!r} is not a number of up to 3 digits or a word of capital "
                        "letters")
        self.words.append((self.at - len(atom), self.at))


def _lisp_problems(text: str) -> list[str]:
    """The first fault alone: a later line depends on what the earlier ones bring into scope."""
    reader = _Lisp(text)
    try:
        reader.program()
    except Fault as fault:
        return [f"{reader.line!r}: {fault}"]
    return []


def _read_lisp(text: str) -> _Lisp:
    reader = _Lisp(text)
    reader.program()
    return reader


def _lisp_names(text: str) -> set[str]:
    reader = _read_lisp(text)
    return reader.globals | reader.parameters


def _lisp_literals(text: str) -> set[tuple[int, int]]:
    """The numbers, and the words of quoted data that have no meaning anywhere in the program."""
    reader = _read_lisp(text)
    meant = RESERVED | reader.globals | reader.parameters
    return reader.numbers | {(start, end) for start, end in reader.words
                             if text[start:end] not in meant}


# --- every language -----------------------------------------------------------------------------------


class _Grammar(NamedTuple):
    problems: Callable[[str], list[str]]  # why a text is no program
    names: Callable[[str], set[str]]  # of a program: the names it defines
    literals: Callable[[str], set[tuple[int, int]]]  # of a program: the spans of its literals
    info: str  # its fence's info string
    # Of a program: the form of the input that it reads, or None. A language without it takes none.
    wanted_input: Callable[[str], re.Pattern | None] | None = None


GRAMMARS = {
    "assembly": _Grammar(_assembly_problems, _assembly_names, _assembly_literals, "text"),
    "recursion": _Grammar(_recursion_problems, _recursion_names, _recursion_literals, "text"),
    "lisp": _Grammar(_lisp_problems, _lisp_names, _lisp_literals, "lisp"),
    "wdtpd": _Grammar(pseudocode.problems, pseudocode.names, literal_spans, "text",
                      pseudocode.wanted_input),
    "python": _Grammar(pythoncode.problems, pythoncode.names, literal_spans, "python",
                       pythoncode.wanted_input),
}
LANGUAGES = tuple(GRAMMARS)  # what `program_fence` may name
INPUT_FORMS = {  # how a statement shows a program's input
    "wdtpd": ("the paragraph `**Input.**`, in a Try-it `**Input:**`, with one code span `name = "
              "value` for each name, `, ` between two"),
    "python": ("the paragraph `**Input**` and at once a `text` fence with whole numbers, each on a "
               "line of its own or all on one with one space between two, or with one word"),
}
INPUT_DIGITS = 5
NO_INPUT = "**Input.** None: the program reads no input."
ARRAY_ABOVE = "**Input.** None: the array is given above."


def info_string(language: str) -> str:
    """The info string that a fence with a program in this language has."""
    return GRAMMARS[language].info


def takes_input(language: str | None) -> bool:
    """Whether a program in this language may have an input, and slots only in the two."""
    return language in INPUT_FORMS


def input_problems(text: str, shown: list[tuple[str | None, str]], language: str,
                   arrays: Sequence[str] = ()) -> list[str]:
    """Whether the statement shows the input that the program reads. `shown` has each of its input
    paragraphs: the language whose form it has, or None, and the input, or else the paragraph.
    `arrays` has each array above the program."""
    wanted = GRAMMARS[language].wanted_input(text)
    if arrays:
        problems = (["the statement shows more than one array above the program"]
                    if len(arrays) > 1 else pseudocode.array_problems(text, arrays[0]))
        if not problems and [given for _form, given in shown] != [ARRAY_ABOVE]:
            problems = [("the array stands above the program, and the statement does not say once "
                         f"after it `{ARRAY_ABOVE}`")]
        if not problems and wanted is not None:
            problems = ["the program reads input, and an array stands above it"]
        return [f"program_fence: {problem}" for problem in problems]
    if wanted is None:
        return [f"program_fence: the program reads no input, and the statement shows {given!r}"
                for _form, given in shown if given != NO_INPUT]
    if [form for form, _given in shown] != [language]:
        return [("program_fence: the program reads input, and the statement does not show it once, "
                 f"as {INPUT_FORMS[language]}")]
    given = shown[0][1]
    return [] if wanted.fullmatch(given) else [
        (f"program_fence: the input {given!r} is not what the program reads, in whole numbers of up "
         "to 5 digits and words of up to 15 letters")]


def input_slot_problems(text: str, slots: list[tuple[str, int, int]]) -> list[str]:
    """The slots of one input, a line or a code span, that cover anything but one whole number or
    word."""
    allowed = ({(0, len(text))} if re.fullmatch("[A-Za-z]+", text)
               else literal_spans(text, INPUT_DIGITS))
    return [f"program_fence: slot {name!r} ({text[start:end]!r}) is not one whole number or word "
            "of the input" for name, start, end in slots if (start, end) not in allowed]


def array_slot_problems(text: str, slots: list[tuple[str, int, int]]) -> list[str]:
    """The slots of one code span `A(1) = 4` that cover anything but its value."""
    allowed = {span for span in literal_spans(text) if span[1] == len(text)}
    return [f"program_fence: slot {name!r} ({text[start:end]!r}) is not one whole number of the "
            "array" for name, start, end in slots if (start, end) not in allowed]


def changed_input_problems(authored: list[str], shown: list[str]) -> list[str]:
    """The second check of the input: a word of capitals alone stays one, and so does another."""
    return [f"program_fence: the input {new!r} has not the form of {old!r}"
            for old, new in zip(authored, shown, strict=True)
            if bool(re.fullmatch(CAPITALS, old)) != bool(re.fullmatch(CAPITALS, new))]


def grammar_problems(text: str, language: str) -> list[str]:
    """Why a fence is no program: its lines of another form, else each fault between the lines."""
    return [f"program_fence: {problem}" for problem in GRAMMARS[language].problems(text)]


def assigned_names(text: str, language: str) -> set[str]:
    """The names that never vary, in the prose either."""
    return GRAMMARS[language].names(text)


def slot_problems(text: str, slots: list[tuple[str, int, int]], language: str) -> list[str]:
    """The `(name, start, end)` slots of a fence's text that cover anything but one literal."""
    allowed = GRAMMARS[language].literals(text)
    return [f"program_fence: slot {name!r} ({text[start:end]!r}) is not one whole literal of the "
            "program" for name, start, end in slots if (start, end) not in allowed]


def skeleton(text: str, language: str) -> str:
    """The program with every literal taken out."""
    out, at = "", 0
    for start, end in sorted(GRAMMARS[language].literals(text)):
        out, at = out + text[at:start], end
    return out + text[at:]


def changed_problems(authored: str, text: str, language: str) -> list[str]:
    """The second check, on a fence with values in its slots: still a program, and the same one but
    for its literals."""
    problems = grammar_problems(text, language)
    if not problems and skeleton(text, language) != skeleton(authored, language):
        problems.append("program_fence: the values change more than the program's literals")
    return problems
