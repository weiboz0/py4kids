"""The command fence of a stack or queue item (design 018 D3.1, v14; plan sav-002 Part 1.1).

An entry with `command_fence: true` may vary values inside its statement's one `text` fence. Every
line of that fence is a command, `PUSH(5)`, `PUSH(X - 2)` or `X = POP()`, so no other program text
can be bound this way. What a command does never varies: only a numeral, or the letter that a
`PUSH(X)` pushes when no line assigns it. The parser (`markdown.py`) places any `text` fence; the
builder asks here whether an item may use it.
"""

from __future__ import annotations

import re

VALUE = r"(?:[A-Z]|\d{1,2})"
PUSH = re.compile(rf"PUSH\(({VALUE})(?: ([-+*]) ({VALUE}))?\)", re.ASCII)
POP = re.compile(r"([A-Z]) = POP\(\)", re.ASCII)
NAMES = "a name that the commands assign"  # what `assigned_names` holds, for a finding


def grammar_problems(text: str) -> list[str]:
    """The lines of a fence that are no command. An empty fence has one empty line."""
    return [f"command_fence: {line!r} is not a PUSH or POP command" for line in text.split("\n")
            if not PUSH.fullmatch(line) and not POP.fullmatch(line)]


def assigned_names(text: str) -> set[str]:
    """The letters that some `X = POP()` gives a value."""
    return {match[1] for match in map(POP.fullmatch, text.split("\n")) if match}


def value_spans(text: str) -> set[tuple[int, int]]:
    """What a slot may be: a whole numeral, or the one letter of a `PUSH(X)` that no line assigns."""
    names, spans, at = assigned_names(text), set(), 0
    for line in text.split("\n"):
        push = PUSH.fullmatch(line)
        for group in (1, 3) if push else ():
            value = push[group]
            if value and (value.isdigit() or (push[2] is None and value not in names)):
                spans.add((at + push.start(group), at + push.end(group)))
        at += len(line) + 1
    return spans


def skeleton(text: str) -> str:
    """The commands with each value that may vary replaced by its kind (`0` or `letter`): the
    operators, the assigned names and the references to them are what is left."""
    out, at = "", 0
    for start, end in sorted(value_spans(text)):
        out += text[at:start] + ("0" if text[start].isdigit() else "letter")
        at = end
    return out + text[at:]


def slot_problems(text: str, slots: list[tuple[str, int, int]]) -> list[str]:
    """The `(name, start, end)` slots of a fence's text that cover anything but a whole value."""
    allowed = value_spans(text)
    return [f"command_fence: slot {name!r} ({text[start:end]!r}) is not a whole number, or the "
            "letter of a PUSH that no command assigns"
            for name, start, end in slots if (start, end) not in allowed]


def changed_problems(authored: str, text: str) -> list[str]:
    """The second check, on a fence with values in its slots: still commands, and the same ones."""
    problems = grammar_problems(text)
    if not problems and skeleton(text) != skeleton(authored):
        problems.append("command_fence: the values change an operator, a name or a reference")
    return problems
