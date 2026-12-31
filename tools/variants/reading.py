"""What the languages of a program fence share (`programs.py`): a reader that moves from left to
right, and the rules of counted loops (plan sav-007, Part 1.3)."""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import NamedTuple


class Fault(ValueError):
    """Why a text is outside its language."""


class Cursor:
    """A place in a text, for a reader that raises a `Fault` at the first thing outside its
    language."""

    def __init__(self, text: str):
        self.text, self.at = text, 0

    def _peek(self, pattern: str) -> str | None:
        match = re.compile(pattern).match(self.text, self.at)
        return match[0] if match else None

    def _take(self, pattern: str) -> str | None:
        found = self._peek(pattern)
        self.at += len(found or "")
        return found

    def _rest(self) -> str:
        """What is left of the line."""
        return self.text[self.at:].partition("\n")[0]

    def _expect(self, literal: str) -> None:
        if self._take(re.escape(literal)) is None:
            raise Fault(f"{literal!r} is missing before {self._rest()!r}")

    def _end(self) -> None:
        if self._rest():
            raise Fault(f"{self._rest()!r} does not belong there")


# --- whole numbers ------------------------------------------------------------------------------------

NUMBER = re.compile("0|[1-9][0-9]{0,3}")  # in a program
GIVEN = "(?:0|[1-9][0-9]{0,4})"  # in an input
NOT_NUMBER = "is not a whole number of up to 4 digits, written plainly"


def numeral_spans(text: str) -> set[tuple[int, int]]:
    """Every whole number; the digits of a name (`d1`) are none, and a minus sign stays outside."""
    return {match.span() for match in re.finditer(r"(?<![A-Za-z0-9_])[0-9]+", text)}


# --- counted loops ------------------------------------------------------------------------------------


class Step(NamedTuple):
    """One line of a program, with the lines inside it."""

    line: str
    reads: frozenset[str] = frozenset()  # of a counted loop: the names in its bounds
    gives: str = ""  # the name that gets a value; of a counted loop, its counter
    grows: str = ""  # the list that gets one more value
    loop: str = ""  # "for" or "while"
    sized: frozenset[str] = frozenset()  # of a counted loop: the lists whose length it depends on
    bodies: tuple[list[Step], ...] = ()  # of an `if`: one, or two with its `else`


def _inside(steps: list[Step]) -> Iterator[Step]:
    for step in steps:
        yield step
        for body in step.bodies:
            yield from _inside(body)


def loop_problems(steps: list[Step]) -> list[str]:
    """The counted loops whose bounds or counter change inside them, and the counters that are read
    after their loop before they have a new value. The check goes by name: a list that grows under a
    second name is not seen here, and the generator raises when a loop goes through it."""
    found: dict[str, None] = {}
    for loop in _inside(steps):
        if loop.loop != "for":
            continue
        if loop.gives in loop.reads:
            found[f"{loop.line!r}: the counter {loop.gives!r} is in the loop's own bounds"] = None
        for step in _inside(loop.bodies[0]):
            if step.gives == loop.gives:
                found[f"{step.line!r}: the counter {step.gives!r} changes inside its loop"] = None
            if step.gives in loop.reads or step.grows in loop.sized:
                found[f"{step.line!r}: {step.gives or step.grows!r} changes the bounds of the loop "
                      f"{loop.line!r}"] = None
    _flow(steps, frozenset(), found)
    return list(found)


def _flow(steps: list[Step], over: frozenset[str], found: dict[str, None]) -> frozenset[str]:
    """Which counters are over after the steps, when those in `over` are before them."""
    def read(step: Step) -> None:
        for name in sorted(step.reads & over):
            found[f"{step.line!r}: the counter {name!r} is read after its loop"] = None

    for step in steps:
        read(step)
        if step.loop:
            while not (after := _flow(step.bodies[0], over - {step.gives}, found)) <= over:
                over |= after  # as the next pass finds them
                if step.loop == "while":
                    read(step)
            if step.loop == "for":
                over |= {step.gives}
        elif step.bodies:
            outs = [_flow(body, over, found) for body in step.bodies]
            over = frozenset().union(*outs, *([over] if len(outs) == 1 else []))
        else:
            over -= {step.gives}
    return over
