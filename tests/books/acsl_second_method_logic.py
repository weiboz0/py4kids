"""A second method for every short answer of ACSL Units 08, 11 and 13 that has variants (plan
sav-003 Part 3).

`solve(statement)` reads the question from the statement's own text and works the answer out, so a
wrong binding disagrees as surely as a wrong generator. Nothing here is taken from
`acsl/variants/`. A Boolean letter is a whole truth-table column held in one integer, and Python's
own `~`, `&`, `^` and `|`, which bind in the book's order, do the logic. A simplest form is found by
trying every set of products. An FSA is walked in its printed table, and a regular expression is
handed to Python's `re`.
"""

from __future__ import annotations

import re
from itertools import combinations, product

SOLVERS: list[tuple[re.Pattern, object]] = []


def question(pattern: str):
    """Register a solver for the statements that hold `pattern`; it gets the statement."""
    def register(function):
        SOLVERS.append((re.compile(pattern, re.DOTALL), function))
        return function
    return register


def solve(statement: str) -> str | None:
    """The answer, or None when two simplest forms tie."""
    found = [function for pattern, function in SOLVERS if pattern.search(statement)]
    assert len(found) == 1, f"{len(found)} solvers read {statement!r}"
    return found[0](statement)


# --- Units 08 and 13: truth-table columns ---------------------------------------------------------

PYTHON = {"*": "&", "⊕": "^", "⊙": "^-1^", "+": "|"}  # x ⊙ y is NOT (x ⊕ y), and -1 is all ones
GATES = {"AND": "{} & {}", "NAND": "~({} & {})", "OR": "{} | {}", "NOR": "~({} | {})",
         "XOR": "{} ^ {}", "XNOR": "~({} ^ {})", "NOT": "~{}"}


def columns(letters: list[str]) -> dict[str, int]:
    """Each letter's column of the truth table: bit k is its value in row k, counting up."""
    rows = list(product((0, 1), repeat=len(letters)))
    return {letter: sum(row[place] << k for k, row in enumerate(rows))
            for place, letter in enumerate(letters)}


def bits(column: int, letters: list[str]) -> list[int]:
    return [column >> k & 1 for k in range(2 ** len(letters))]


def expression(statement: str) -> str:
    """The one code span that holds a Boolean operator between its operands."""
    text, = {span for span in re.findall(r"`([^`\n]+)`", statement) if re.search(r" [*+⊕⊙] ", span)}
    return text


def expression_column(text: str, letters: list[str]) -> list[int]:
    source = "".join(PYTHON.get(sign, sign) for sign in text)
    return bits(eval(source, {"__builtins__": {}}, columns(letters)), letters)


def netlist(statement: str) -> tuple[list[str], list[tuple[str, str, list[str]]]]:
    """The circuit inputs, and (signal, gate, its inputs) line by line."""
    first, *lines = re.search(r"```text\n(.*?)\n```", statement, re.DOTALL)[1].split("\n")
    gates = [re.fullmatch(r"(\w+) = (\w+)\(([\w, ]+)\)", line).groups() for line in lines]
    return first.split()[1:], [(name, gate, inputs.split(", ")) for name, gate, inputs in gates]


def circuit_column(statement: str) -> list[int]:
    letters, gates = netlist(statement)
    signals = columns(letters)
    for name, gate, inputs in gates:
        signals[name] = eval(GATES[gate].format(*inputs), {"__builtins__": {}}, signals)
    return bits(signals["out"], letters)


def table(statement: str) -> tuple[list[str], list[int]]:
    """The letters in order, and the column of the statement's expression or circuit."""
    if "INPUTS" in statement:
        return netlist(statement)[0], circuit_column(statement)
    text = expression(statement)
    named = re.search(r"ordered \w+ `\(([A-D,]+)\)`", statement)
    letters = named[1].split(",") if named else sorted(set(re.findall("[A-D]", text)))
    return letters, expression_column(text, letters)


@question("Build the truth table")
def result_column(statement: str) -> str:
    return "".join(map(str, table(statement)[1]))


@question("How many ordered")
def true_rows(statement: str) -> str:
    assert re.search(r"make (this circuit|`[^`]+`) TRUE\?", statement)
    return str(sum(table(statement)[1]))


@question("Find all ordered")
def listed_rows(statement: str) -> str:
    letters, column = table(statement)
    wanted = {"TRUE": 1, "FALSE": 0}[re.search(r"make (?:this circuit|`[^`]+`) (TRUE|FALSE)\.",
                                               statement)[1]]
    rows = product("01", repeat=len(letters))
    return ", ".join(f"({','.join(row)})" for row, value in zip(rows, column, strict=True)
                     if value == wanted)


@question("What is the output of this circuit when")
def one_output(statement: str) -> str:
    letters, column = table(statement)
    given = dict(re.findall(r"`([A-D]) = ([01])`", statement))
    return str(column[int("".join(given[letter] for letter in letters), 2)])


# --- simplest forms ---------------------------------------------------------------------------------


def products(letters: list[str]) -> list[dict[str, int]]:
    """Every product of the letters, plain (1) or with `~` (0); the empty one is always TRUE."""
    return [{letter: value for letter, value in zip(letters, values, strict=True) if value != 2}
            for values in product((1, 0, 2), repeat=len(letters))]


def simplest_forms(letters: list[str], column: list[int]) -> list[list[dict[str, int]]]:
    """Every sum with the fewest products, then the fewest letters, that has this column."""
    rows = [dict(zip(letters, row, strict=True)) for row in product((0, 1), repeat=len(letters))]
    wanted = sum(value << k for k, value in enumerate(column))
    fitting = []
    for term in products(letters):
        cover = sum(all(row[name] == value for name, value in term.items()) << k
                    for k, row in enumerate(rows))
        if cover & ~wanted == 0:
            fitting.append((cover, term))
    # A product inside a shorter one is never in a simplest form.
    fitting = [(cover, term) for cover, term in fitting
               if not any(cover | other == other and len(shorter) < len(term)
                          for other, shorter in fitting)]
    for size in range(1, len(fitting) + 1):
        sums = []
        for chosen in combinations(fitting, size):
            covered = 0
            for cover, _term in chosen:
                covered |= cover
            if covered == wanted:
                sums.append([term for _cover, term in chosen])
        if sums:
            fewest = min(sum(map(len, terms)) for terms in sums)
            return [terms for terms in sums if sum(map(len, terms)) == fewest]
    return []


def written(terms: list[dict[str, int]]) -> str:
    """The sum as the answer format asks: letters in order, products in order, plain before `~`."""
    def place(term):
        return [(letter, 1 - value) for letter, value in term.items()]
    return " + ".join(" * ".join(letter if value else "~" + letter
                                 for letter, value in term.items())
                      for term in sorted(terms, key=place))


@question("(?i)simplif?y .*as a sum of products")
def simplified(statement: str) -> str | None:
    letters, column = table(statement)
    if len(set(column)) == 1:
        return str(column[0])
    forms = simplest_forms(letters, column)
    return written(forms[0]) if len(forms) == 1 else None


# --- Unit 11: machines ------------------------------------------------------------------------------


def machine(statement: str) -> tuple[str, set[str], dict[tuple[str, str], str]]:
    """The start state, the final states, and the moves of the printed table."""
    header, _rule, *rows = [[cell.strip() for cell in line.strip("|").split("|")]
                            for line in statement.split("\n") if line.startswith("|")]
    start, final, moves = [], set(), {}
    for label, *cells in rows:
        state = re.search(r"\w+", label)[0]
        start += [state] if "→" in label else []
        final |= {state} if "(final)" in label else set()
        moves |= {(state, symbol): cell for symbol, cell in zip(header[1:], cells, strict=True)
                  if cell != "—"}
    only, = start
    return only, final, moves


def last_state(statement: str, text: str) -> str | None:
    """Where the machine is after `text`, or None once a move is missing."""
    state, _final, moves = machine(statement)
    for symbol in text:
        state = moves.get((state, symbol))
        if state is None:
            return None
    return state


def accepts(statement: str, text: str) -> bool:
    return last_state(statement, text) in machine(statement)[1]


def options(statement: str) -> dict[str, str]:
    """Label -> string, `λ` as the empty one."""
    return {label: "" if text == "λ" else text
            for label, text in re.findall(r"- \*\*([A-F])\.\*\* `([^`]+)`", statement)}


def labels(statement: str, test) -> str:
    return ", ".join(label for label, text in options(statement).items() if test(text)) or "NONE"


def pattern_of(statement: str) -> re.Pattern:
    """The statement's regular expression in Python's notation: only the capital `U` differs."""
    text = re.search(r"regular expression `([^`]+)`", statement)[1]
    return re.compile("".join(part if part.startswith("[") else part.replace("U", "|")
                              for part in re.split(r"(\[[^\]]*\])", text)))


@question("Which of these strings does the FSA accept")
def accepted_options(statement: str) -> str:
    return labels(statement, lambda text: accepts(statement, text))


@question("In which state is it after reading")
def state_after(statement: str) -> str:
    return last_state(statement, re.search(r"reads the string `(\w+)`", statement)[1])


@question("Which of these strings (are described by|match) the regular expression")
def matching_options(statement: str) -> str:
    return labels(statement, pattern_of(statement).fullmatch)


@question(r"How many strings of \*\*exactly \d+\*\* symbols")
def string_count(statement: str) -> str:
    length = int(re.search(r"exactly (\d+)", statement)[1])
    if "|---" in statement:
        alphabet = re.findall(r"`(\w)`", re.search(r"over the alphabet ([^.]*)\.", statement)[1])
        return str(sum(accepts(statement, "".join(text))
                       for text in product(alphabet, repeat=length)))
    symbols = re.search(r"each symbol `(\w)` or `(\w)`", statement).groups()
    return str(sum(bool(pattern_of(statement).fullmatch("".join(text)))
                   for text in product(symbols, repeat=length)))
