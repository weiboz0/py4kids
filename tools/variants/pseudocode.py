"""The language `wdtpd` of a program fence: ACSL pseudocode, as Units 06 and 10 write it (design 018
D2 v19; plan sav-007, Part 1.1)."""

from __future__ import annotations

import re

from .reading import GIVEN, NOT_NUMBER, NUMBER, Cursor, Fault, Step, loop_problems

INDENT = "   "
FUNCTIONS = ("int", "abs")
RESERVED = {*FUNCTIONS, "sqrt"}
BOX = rf"([A-Z])\(({NUMBER.pattern})\) = (?:{NUMBER.pattern})"
FILLING = re.compile(rf"{BOX}(?:, {BOX})+")
CLOSERS = ("NEXT ", "END WHILE", "END IF", "ELSE")


class _Reader(Cursor):
    """Reads a program line by line; `text` is the line being read, without its indentation."""

    def __init__(self, text: str):
        super().__init__("")
        self.lines, self.number = text.split("\n"), 0  # of the next line
        self.line = ""  # the one being read, as written
        self.reads: set[str] = set()  # the names that the line reads
        self.names: set[str] = set()
        self.positions: dict[str, int] = {}  # of each array
        self.input = ""  # the name that INPUT gives a value
        self.divides = False  # inside `int( … )`

    def program(self) -> list[Step]:
        steps = self._block(0, ())
        if not self.line.startswith("OUTPUT "):
            raise Fault("the last line is not OUTPUT")
        return steps

    def _block(self, depth: int, ends: tuple[str, ...]) -> list[Step]:
        """The steps up to a line that is one of `ends`, which is read too."""
        steps: list[Step] = []
        while self.number < len(self.lines):
            self.line = self.lines[self.number]
            self.number += 1
            if ends and self.line in [INDENT * (depth - 1) + end for end in ends]:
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
            counter = self._name()
            self._expect(" = ")
            self._expression()
            self._expect(" TO ")
            self._expression()
            if self._take(" STEP "):
                if self._peek("-?0$"):
                    raise Fault("a step is not 0")
                self._signed()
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
            self._condition()
            self._expect(" THEN")
            self._end()
            reads = frozenset(self.reads)
            bodies = [self._block(depth + 1, ("ELSE", "END IF"))]
            if self.line.endswith("ELSE"):
                bodies.append(self._block(depth + 1, ("END IF",)))
            return Step(line, reads, bodies=tuple(bodies))
        if self._take("INPUT "):
            if depth or self.input:
                raise Fault("INPUT stands once, outside every block")
            self.input = self._name()
            self._end()
            return Step(line, gives=self.input)
        if self._take("OUTPUT "):
            if self.number < len(self.lines):
                raise Fault("OUTPUT stands before the last line")
            self._expression()
            while self._take(", "):
                self._expression()
            self._end()
            return Step(line, frozenset(self.reads))
        return self._assignment()

    def _assignment(self) -> Step:
        if FILLING.fullmatch(self.text):
            self._filling()
            return Step(self.line)
        name = ""
        if self._peek("[A-Z](?![A-Za-z0-9])"):
            self._box()
        elif self._peek("[a-z]"):
            name = self._name()
        else:
            raise Fault("it is no line of the language")
        self._expect(" = ")
        self._expression()
        self._end()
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

    def _name(self) -> str:
        word = self._take("[A-Za-z0-9]+") or ""
        if not re.fullmatch("[a-z][A-Za-z0-9]*", word) or word in RESERVED:
            raise Fault(f"{word or self._rest()!r} is not a name that starts with a small letter")
        self.names.add(word)
        return word

    def _array(self, array: str, positions: int) -> None:
        self.names.add(array)
        if self.positions.setdefault(array, positions) != positions:
            raise Fault(f"the array {array!r} has one position in one place and two in another")

    def _box(self) -> None:
        array = self._take("[A-Z]")
        self._expect("(")
        divides, self.divides = self.divides, False
        self._expression()
        positions = 1
        if self._take(", "):
            self._expression()
            positions = 2
        self._expect(")")
        self.divides = divides
        self._array(array, positions)

    def _condition(self) -> None:
        self._expression()
        if self._take(" (?:<=|>=|==|<|>) ") is None:
            raise Fault(f"a comparison is missing before {self._rest()!r}")
        self._signed()

    def _signed(self) -> None:
        """An expression, or one numeral with a minus sign before it."""
        if self._take("-(?=[0-9])"):
            if self._peek("0"):
                raise Fault("a `-` stands before a 0")
            self._numeral()
        else:
            self._expression()

    def _expression(self) -> None:
        self._operand()
        while self._take(r" [+*%/-] " if self.divides else r" [+*%-] "):
            self._operand()
        if self._peek(" / "):
            raise Fault("`/` stands only inside `int( … )`")

    def _numeral(self) -> None:
        number = self._take("[0-9]+")
        if not NUMBER.fullmatch(number):
            raise Fault(f"{number!r} {NOT_NUMBER}")

    def _operand(self) -> None:
        if self._peek(" ?-"):
            raise Fault("a `-` stands without an operand before it")
        if self._peek("[0-9]"):
            self._numeral()
        elif self._peek("[A-Z](?![A-Za-z0-9])"):
            self._box()
        elif function := self._take(rf"(?:{'|'.join(FUNCTIONS)})(?=\()"):
            divides, self.divides = self.divides, self.divides or function == "int"
            self._brackets()
            self.divides = divides
        elif self._peek(r"\("):
            self._brackets()
        elif self._peek("[A-Za-z]"):
            self.reads.add(self._name())
        else:
            raise Fault(f"a number, a name or a bracket is missing before {self._rest()!r}")
        if self._peek("[A-Za-z0-9(]"):
            raise Fault(f"an operator is missing before {self._rest()!r}")

    def _brackets(self) -> None:
        self._expect("(")
        self._expression()
        self._expect(")")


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
    name = _read(text).input
    return re.compile(f"{name} = {GIVEN}") if name else None
