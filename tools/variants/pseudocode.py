"""The language `wdtpd` of a program fence: ACSL pseudocode, as Units 03, 06, 10 and 14 write it
(design 018 D2 v19 and v20; plans sav-007 and sav-008, Part 1.1)."""

from __future__ import annotations

import re

from .reading import (
    LETTER,
    NOT_NUMBER,
    NOT_TEXT,
    NUMBER,
    TEXT,
    WORD,
    WORDS,
    Cursor,
    Fault,
    Step,
    loop_problems,
)

INDENT = "   "
FUNCTIONS = ("int", "abs")
RESERVED = {*FUNCTIONS, "len", "sqrt"}
BOX = rf"([A-Z])\(({NUMBER.pattern})\) = (?:{NUMBER.pattern})"
FILLING = re.compile(rf"{BOX}(?:, {BOX})+")
CLOSERS = ("NEXT ", "END WHILE", "END IF", "ELSE")
CAPITAL = "[A-Z](?![A-Za-z0-9])"  # the name of an array where `(` follows it, else of a text
TEXT_NAME = rf"{CAPITAL}(?!\()"
NUMERIC, ARRAY = "a number", "an array"  # kinds, with TEXT and LETTER


class _Reader(Cursor):
    """Reads a program line by line; `text` is the line being read, without its indentation."""

    def __init__(self, text: str):
        super().__init__("")
        self.lines, self.number = text.split("\n"), 0  # of the next line
        self.line = ""  # the one being read, as written
        self.reads: set[str] = set()  # the names that the line reads
        self.kinds: dict[str, str] = {}  # of each name, one throughout
        self.positions: dict[str, int] = {}  # of each array
        self.inputs: list[str] = []  # the names that INPUT gives a value

    def program(self) -> list[Step]:
        steps = self._block(0, ())
        self._outputs(steps)
        return steps

    def _outputs(self, steps: list[Step], ends: bool = True, top: bool = True) -> None:
        """OUTPUT is the last line, or the last line of every branch of a last IF with an ELSE."""
        for step in steps:
            self.line, last = step.line, ends and step is steps[-1]
            if step.output and not last:
                raise Fault("OUTPUT stands before the last line")
            branches = last and not step.loop and len(step.bodies) == 2
            if last and not step.output and not branches:
                raise Fault("the last line is not OUTPUT" if top and not step.bodies
                            else "a way through the program ends without OUTPUT")
            for body in step.bodies:
                self._outputs(body, branches, False)

    def _block(self, depth: int, ends: tuple[str, ...]) -> list[Step]:
        """The steps up to a line that is one of `ends`, or that starts with its `ELSE IF `. That
        line is read too."""
        steps: list[Step] = []
        while self.number < len(self.lines):
            self.line = self.lines[self.number]
            self.number += 1
            start = INDENT * (depth - 1)
            if (self.line in [start + end for end in ends]
                    or "ELSE IF " in ends and self.line.startswith(start + "ELSE IF ")):
                if not steps:
                    raise Fault("the block before it is empty")
                return steps
            self.text, self.at, self.reads = self.line.lstrip(" "), 0, set()
            if self.text.startswith(CLOSERS):
                raise Fault("it closes no block there")
            if len(self.line) - len(self.text) != depth * len(INDENT):
                raise Fault(f"it does not stand {depth * len(INDENT)} spaces from the left")
            steps.append(self._step(depth))
        if ends:
            raise Fault(f"a block is not closed by {' or '.join(ends)}")
        return steps

    def _step(self, depth: int) -> Step:
        line = self.line
        if self._take("FOR "):
            counter = self._word()
            self._give(counter, NUMERIC)
            self._expect(" = ")
            self._number()
            self._expect(" TO ")
            self._number()
            if self._take(" STEP "):
                if self._peek("-?0$"):
                    raise Fault("a step is not 0")
                self._number(signed=True)
            self._end()
            reads = frozenset(self.reads)
            return Step(line, reads, counter, loop="for",
                        bodies=(self._block(depth + 1, (f"NEXT {counter}",)),))
        if self._take("WHILE "):
            self._condition()
            self._end()
            reads = frozenset(self.reads)
            return Step(line, reads, loop="while", bodies=(self._block(depth + 1, ("END WHILE",)),))
        if self._take("IF "):
            return self._if(depth)
        if self._take("INPUT "):
            if depth or self.inputs:
                raise Fault("INPUT stands once, outside every block")
            self.inputs.append(self._given())
            while self._take(", "):
                self.inputs.append(self._given())
            self._end()
            if len(set(self.inputs)) < len(self.inputs):
                raise Fault("INPUT has one name twice")
            return Step(line, gives=self.inputs[0])
        if self._take("OUTPUT "):
            if self.number < len(self.lines) and not self.lines[self.number].lstrip(" ").startswith(
                    ("ELSE", "END IF")):
                raise Fault("OUTPUT stands before the last line")
            self._expression()
            while self._take(", "):
                self._expression()
            self._end()
            return Step(line, frozenset(self.reads), output=True)
        return self._assignment()

    def _if(self, depth: int) -> Step:
        """An IF after its first word, or the rest of one from an ELSE IF on."""
        line = self.line
        self._condition()
        self._expect(" THEN")
        self._end()
        reads = frozenset(self.reads)
        bodies = [self._block(depth + 1, ("ELSE IF ", "ELSE", "END IF"))]
        if self.line.strip() == "ELSE":
            bodies.append(self._block(depth + 1, ("END IF",)))
        elif self.line.strip() != "END IF":
            self.text, self.at, self.reads = self.line.lstrip(" "), len("ELSE IF "), set()
            bodies.append([self._if(depth)])
        return Step(line, reads, bodies=tuple(bodies))

    def _assignment(self) -> Step:
        if FILLING.fullmatch(self.text):
            self._filling()
            return Step(self.line)
        name = self._take(TEXT_NAME) or ""
        if not name and self._peek(CAPITAL):
            self._box()
        elif not name and self._peek("[a-z]"):
            name = self._word()
        elif not name:
            raise Fault("it is no line of the language")
        self._expect(" = ")
        kind = self._expression(signed=True)
        self._end()
        if name:
            self._give(name, kind)
        elif kind != NUMERIC:
            raise Fault("an array holds numbers")
        return Step(self.line, frozenset(self.reads), name)

    def _filling(self) -> None:
        if self.number != 1:
            raise Fault("an array is filled only on the first line")
        boxes = re.findall(BOX, self.text)
        first = int(boxes[0][1])
        if len({array for array, _at in boxes}) > 1:
            raise Fault("the line fills more than one array")
        if first > 1 or [int(at) for _array, at in boxes] != list(range(first, first + len(boxes))):
            raise Fault("the positions do not go up one by one from 0 or 1")
        self._array(boxes[0][0], 1)

    # --- names ----------------------------------------------------------------------------------

    def _word(self) -> str:
        """A name of a number or a small name of a text."""
        word = self._take("[A-Za-z0-9]+") or ""
        if not re.fullmatch("[a-z][a-z0-9]*", word) or word in RESERVED:
            raise Fault(f"{word or self._rest()!r} is not a name that starts with a small letter")
        return word

    def _give(self, name: str, kind: str) -> None:
        """A name has one kind throughout, and a capital letter without `(` is a text."""
        kind = TEXT if kind == LETTER else kind
        had = self.kinds.setdefault(name, kind if kind == ARRAY or name.islower() else TEXT)
        if had != kind:
            raise Fault(f"{name!r} is {had} in one place and {kind} in another")

    def _given(self) -> str:
        """A name of the INPUT line."""
        name = self._take(TEXT_NAME) or self._word()
        self._give(name, NUMERIC if name.islower() else TEXT)
        return name

    def _array(self, array: str, positions: int) -> None:
        self._give(array, ARRAY)
        if self.positions.setdefault(array, positions) != positions:
            raise Fault(f"the array {array!r} has one position in one place and two in another")

    def _box(self) -> None:
        array = self._take("[A-Z]")
        self._expect("(")
        self._number()
        positions = 1
        if self._take(", "):
            self._number()
            positions = 2
        self._expect(")")
        self._array(array, positions)

    # --- conditions -----------------------------------------------------------------------------

    def _condition(self) -> None:
        """Comparisons joined by `&&` and `||`, without brackets around one or a group of them."""
        self._comparison()
        while self._take(r" (?:&&|\|\|) "):
            self._comparison()

    def _comparison(self) -> None:
        left = self._expression()
        sign = self._take(" (?:<=|>=|==|!=|<|>) ")
        if sign is None:
            raise Fault(f"a comparison is missing before {self._rest()!r}")
        right = self._expression(signed=True)
        if (left == NUMERIC) != (right == NUMERIC):
            raise Fault("a comparison is between a number and a text")
        if left != NUMERIC and sign not in (" == ", " != ") and not (
                sign in (" < ", " > ") and left == right == LETTER):
            raise Fault("texts compare by `==` and `!=`, and two single letters by `<` and `>` too")

    # --- values ---------------------------------------------------------------------------------

    def _number(self, signed: bool = False) -> None:
        if self._expression(signed) != NUMERIC:
            raise Fault("a text stands where a number belongs")

    def _expression(self, signed: bool = False) -> str:
        """The kind of an expression, or where `signed`, of one numeral with a minus sign too."""
        if signed and self._take("-(?=[0-9])"):
            if self._peek("0"):
                raise Fault("a `-` stands before a 0")
            return self._numeral()
        kind = self._operand()
        while sign := self._take(r" [+*%/-] "):
            other = self._operand()
            if (kind == NUMERIC) != (other == NUMERIC):
                raise Fault(f"`{sign.strip()}` stands between a number and a text")
            if kind != NUMERIC and sign != " + ":
                raise Fault(f"`{sign.strip()}` stands between two texts")
            kind = NUMERIC if kind == NUMERIC else TEXT
        return kind

    def _numeral(self) -> str:
        number = self._take("[0-9]+")
        if not NUMBER.fullmatch(number):
            raise Fault(f"{number!r} {NOT_NUMBER}")
        return NUMERIC

    def _operand(self) -> str:
        if self._peek(" ?-"):
            raise Fault("a `-` stands without an operand before it")
        kind = NUMERIC
        if self._peek("[0-9]"):
            self._numeral()
        elif self._peek('"'):
            written = self._take(WORDS.pattern)
            if written is None:
                raise Fault(f"{self._rest()!r} {NOT_TEXT}")
            kind = LETTER if re.fullmatch('"[A-Z]"', written) else TEXT
        elif self._peek(rf"{CAPITAL}\("):
            self._box()
        elif self._take(rf"(?:{'|'.join(FUNCTIONS)})(?=\()"):
            self._expect("(")
            self._number()
            self._expect(")")
        elif self._take(r"len\("):
            if self._read_name() != TEXT:
                raise Fault("len takes one name of a text")
            self._expect(")")
        elif self._take(r"\("):
            kind = self._expression()
            self._expect(")")
        elif self._peek("[A-Za-z]"):
            kind = self._read_name()
            if kind == TEXT and self._take(r"\["):
                kind = self._piece()
        else:
            raise Fault("a number, a text, a name or a bracket is missing before "
                        f"{self._rest()!r}")
        if self._peek(r'[A-Za-z0-9(\["]'):
            raise Fault(f"an operator is missing before {self._rest()!r}")
        if kind == NUMERIC and self._take(r" \^ ") and not self._take("[23](?![0-9])"):
            raise Fault(f"an exponent is the numeral 2 or 3, not {self._rest()!r}")
        return kind

    def _read_name(self) -> str:
        """The kind of a name that is read."""
        name = self._take(TEXT_NAME) or self._word()
        self._give(name, self.kinds.get(name, NUMERIC) if name.islower() else TEXT)
        self.reads.add(name)
        return self.kinds[name]

    def _piece(self) -> str:
        """The rest of `S[e]`, `S[:e]`, `S[e:]` or `S[e:e]`."""
        if self._take(":"):
            self._number()
        else:
            self._number()
            if self._take("]"):
                return LETTER
            self._expect(":")
            if not self._peek("]"):
                self._number()
        self._expect("]")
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
    return set(_read(text).kinds)


def wanted_input(text: str) -> re.Pattern | None:
    """The form of the program's input, or None when it reads none."""
    inputs = _read(text).inputs
    values = [f"{name} = " + (r"(?:0|-?[1-9][0-9]{0,4})" if name.islower() else f'"{WORD}"')
              for name in inputs]
    return re.compile(", ".join(values)) if inputs else None


def array_problems(text: str, array: str) -> list[str]:
    """Why the array shown above the program, `A(1) = 4, A(2) = 9, …`, does not belong to it."""
    if not FILLING.fullmatch(array) or not array.startswith("(1)", 1):
        return [f"{array!r} is not an array in whole numbers from position 1 on"]
    if array[0] not in names(text):
        return [f"the program does not use the array {array[0]!r}"]
    return problems(f"{array}\n{text}")
