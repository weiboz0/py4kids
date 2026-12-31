"""The netlist fence of a circuit item (design 018 D2, v15; plan sav-003 Part 1.2).

An entry with `netlist_fence: true` may vary the wiring inside its statement's one `text` fence: a
slot is one whole input of a gate. The fence is a netlist in Unit 13's notation,

    INPUTS A B C
    p = NAND(A, B)
    out = OR(p, C)

so no other program text can be bound this way. The `INPUTS` line, the signal names, the gates, how
many inputs each has and which circuit inputs are in use never vary. The parser (`markdown.py`)
places any `text` fence; the builder asks here whether an item may use it.
"""

from __future__ import annotations

import re

INPUTS = re.compile(r"INPUTS (A B(?: C(?: D)?)?)")
SIGNAL = r"(?:out|[a-z])"
SOURCE = rf"(?:[A-D]|{SIGNAL})"
GATE = re.compile(rf"({SIGNAL}) = (NOT|AND|NAND|OR|NOR|XOR|XNOR)\(({SOURCE})(?:, ({SOURCE}))?\)")
OUTPUT = "out"
NAMES = "a name that the netlist defines"  # what `assigned_names` holds, for a finding


def _circuit_inputs(text: str) -> list[str]:
    match = INPUTS.fullmatch(text.split("\n")[0])
    return match[1].split() if match else []


def _gates(text: str) -> list[tuple[str, str, list[str]]]:
    """(signal, gate, inputs) of each gate line, in order."""
    return [(match[1], match[2], [name for name in match.group(3, 4) if name])
            for match in map(GATE.fullmatch, text.split("\n")[1:]) if match]


def grammar_problems(text: str) -> list[str]:
    """Why a fence is no netlist: a line of another form, else each fault in the wiring."""
    first, *rest = text.split("\n")
    problems = [] if INPUTS.fullmatch(first) else [f"{first!r} is not an INPUTS line"]
    problems += [f"{line!r} is not a gate line" for line in rest if not GATE.fullmatch(line)]
    if not problems:
        problems = _wiring_problems(_circuit_inputs(text), _gates(text))
    return [f"netlist_fence: {problem}" for problem in problems]


def _wiring_problems(circuit: list[str], gates: list[tuple[str, str, list[str]]]) -> list[str]:
    problems, known, unused = [], set(circuit), []
    for signal, gate, sources in gates:
        wanted = 1 if gate == "NOT" else 2
        if len(sources) != wanted:
            problems.append(f"{signal!r}: {gate} takes {wanted} input{'s' * (wanted > 1)}, "
                            f"not {len(sources)}")
        problems += [f"{signal!r} uses {name!r}, which is no circuit input or earlier signal"
                     for name in dict.fromkeys(sources) if name not in known]
        if signal in known:
            problems.append(f"{signal!r} is defined twice")
        known.add(signal)
        unused = [name for name in unused if name not in sources] + [signal]
    if not gates or gates[-1][0] != OUTPUT:
        problems.append(f"the last line does not define {OUTPUT!r}")
    return problems + [f"{signal!r} is used by no later line" for signal in dict.fromkeys(unused)
                       if signal != OUTPUT]


def assigned_names(text: str) -> set[str]:
    """The circuit inputs and the signals: the names that never vary, in the prose either."""
    return {*_circuit_inputs(text), *(signal for signal, _gate, _sources in _gates(text))}


def value_spans(text: str) -> set[tuple[int, int]]:
    """What a slot may be: one whole input of a gate."""
    spans, at = set(), 0
    for line in text.split("\n"):
        gate = GATE.fullmatch(line)
        for group in (3, 4) if gate else ():
            if gate[group]:
                spans.add((at + gate.start(group), at + gate.end(group)))
        at += len(line) + 1
    return spans


def slot_problems(text: str, slots: list[tuple[str, int, int]]) -> list[str]:
    """The `(name, start, end)` slots of a fence's text that cover anything but one gate input."""
    allowed = value_spans(text)
    return [f"netlist_fence: slot {name!r} ({text[start:end]!r}) is not one whole input of a gate"
            for name, start, end in slots if (start, end) not in allowed]


def _fixed(text: str) -> tuple[list[str], list[tuple[str, str, int]]]:
    return _circuit_inputs(text), [(signal, gate, len(sources))
                                   for signal, gate, sources in _gates(text)]


def _inputs_in_use(text: str) -> set[str]:
    used = {name for _signal, _gate, sources in _gates(text) for name in sources}
    return used & set(_circuit_inputs(text))


def changed_problems(authored: str, text: str) -> list[str]:
    """The second check, on a fence with values in its slots: still a netlist, with the same gates
    and the same circuit inputs in use."""
    problems = grammar_problems(text)
    if problems:
        return problems
    if _fixed(text) != _fixed(authored):
        problems.append("netlist_fence: the values change the INPUTS line, a signal name, a gate or "
                        "its number of inputs")
    before, after = sorted(_inputs_in_use(authored)), sorted(_inputs_in_use(text))
    if after != before:
        problems.append(f"netlist_fence: the values use the circuit inputs {', '.join(after)}, the "
                        f"authored netlist uses {', '.join(before)}")
    return problems
