"""Texts, signed numbers and the other forms of input in the programs of ACSL Units 03 and 14 (plan
sav-008 Part 3), and the split lines, pairs and inputs of several lines of Unit 00 (plan sav-009
Part 3).

`test_variants_acsl_wdtpd.py` judges every item of the family. Here are the constructs, the faults
and the defects that came with these units, what a draw aims for (`branches`, `weights`, the
length of a word and a constant that makes a root whole), and the lists of words.
"""

import re
import subprocess
from collections import Counter
from math import isqrt

import acsl_second_method_wdtpd as second
import pytest
from acsl_wdtpd_items import (
    DRAWS,
    ENTRIES,
    NAMES,
    RANGES,
    ROOT,
    STATEMENTS,
    UNITS,
    Strings,
    acsl,
    both,
    generator,
    is_a_fault,
    made_items,
    params_of,
    python,
    refusals,
    run_of,
    squares_total,
    statement_of,
    statement_with,
    versions,
    worth,
)

from tools.export.answers import canonical_text
from tools.variants.build import short_answers
from tools.variants.draw import Draw


@pytest.fixture(scope="module")
def wdtpd():
    with generator() as module:
        yield module


def draws(wdtpd, name: str) -> list[dict[str, str]]:
    """200 draws of the item, each of which keeps its rules."""
    drawn = [wdtpd.output.sample(Draw(seed), ENTRIES[name].params) for seed in range(DRAWS)]
    assert not any(refusals(name, values) for values in drawn)
    return drawn


def answer_to(name: str, values: dict[str, str]) -> str:
    return run_of(statement_with(name, values)).answer


# --- both methods, case by case ---------------------------------------------------------------------


def choice(value: int, *tests: str) -> str:
    """A program that prints which of the tests is the first true one, or `none`."""
    lines = [f"x = {value}"]
    for number, test in enumerate(tests):
        lines += [f"{'ELSE ' if number else ''}IF {test} THEN", f"   OUTPUT {number + 1}"]
    return "\n".join([*lines, "ELSE", '   OUTPUT "none"', "END IF"])


def py_choice(value: int, test: str) -> str:
    return f'x = {value}\nif {test}:\n    out = "yes"\nelse:\n    out = "no"\nprint(out)'


TIGER = 'S = "TIGER"\n'
AN_ANT = 'S = "AN ANT"\n'
WALK = """\
S = "Banana"
out = ""
for ch in S:
    if ch == "n":
        out = ch + out
    elif not (ch == "a") and "B" in S:
        out = out + ch.lower()
    else:
        out = out + "@"
print(out, len(out))"""
LAST = """\
last = (0, 0)
for i in range(3):
    if i < 2:
        last = (i + 1, 7 - i)
print(last[0], last[1])"""
ROOTS = """\
import math

n = 17
root = math.sqrt(n)
print(math.floor(root), math.sqrt(n - 1), math.sqrt(0))"""


@pytest.mark.parametrize(("program", "answer"), [
    # A quotient below 0, exact all the way: floats give -4 for the second one.
    ("a = -17\nc = a / 4\nOUTPUT c, int(c), int(abs(a) / 4)", "-4.25 -5 4"),
    ("a = -1\nOUTPUT int(a / 10 * 3 * 10)", "-3"),
    ("a = 5\nOUTPUT a / 2, 1 / 8, a - 1 / 4", "2.5 0.125 4.75"),
    # Pieces: the end of `S[a:b]` belongs to it, and `S[n:]` is the last n characters.
    (f"{TIGER}OUTPUT S[:2], S[2:], S[1:3], S[4]", "TI ER IGE R"),
    (f"{TIGER}OUTPUT S[2:2], S[0:4], S[:5], S[5:]", "G TIGER TIGER TIGER"),
    (f'{TIGER}OUTPUT "A" + S[0:] + S[:0] + "B"', "AB"),
    (f'{TIGER}print(S[:2], S[2:], S[1:3], S[4], "A" + S[5:] + S[3:1] + "B", S[2:99])',
     "TI GER IG R AB GER"),
    # Is a number below 0 divisible?
    (choice(-6, "x % 3 != 0", "x % 3 == 0"), "2"), (choice(-7, "x % 3 == 0", "x % 3 != 0"), "2"),
    (py_choice(-6, "x % 3 == 0"), "yes"), (py_choice(-7, "x % 3 == 0"), "no"),
    # `&&` goes before `||`, as `and` before `or`; `not` before both.
    (choice(2, "x > 1 || x > 2 && x > 9"), "1"), (choice(2, "x > 9 && x > 2 || x > 1"), "1"),
    (choice(2, "x > 1 && x > 9 || x > 8"), "none"), (py_choice(2, "x > 1 or x > 2 and x > 9"), "yes"),
    (py_choice(2, "(x > 1 or x > 2) and x > 9"), "no"), (py_choice(2, "not x > 1 or x > 2"), "no"),
    (py_choice(2, "not (x > 1 and x > 2)"), "yes"),
    # An `OUTPUT` in every branch, and the first true test alone.
    *((choice(value, "x > 5", "x > 3", "x > 1"), answer)
      for value, answer in ((9, "1"), (4, "2"), (2, "3"), (0, "none"))),
    # `^` goes first.
    ("x = -3\nOUTPUT x ^ 2, 2 * x ^ 3, 10 - x ^ 2, (1 - x) ^ 2", "9 -54 1 16"),
    # Texts that are equal or not, letters in the order of the alphabet, and a small name for a text.
    ((f'{TIGER}out = ""\nIF S[1:2] == "IG" THEN\n   out = "A"\nEND IF\nIF S != "TIGERS" THEN\n'
     '   out = out + "@"\nEND IF\nIF S[0] > S[1] THEN\n   out = out + "+"\nEND IF\n'
     'IF S[0] < "T" THEN\n   out = "z"\nEND IF\nOUTPUT out'), "A@+"),
    ((f'{TIGER}c = 0\nfor j in range(len(S)):\n    if S[j] >= "I" and S[j] != "T":\n        c = c + 1\n'
     'print(c, S.lower(), S.replace("G", "m") + "a".upper())'), "2 tiger TImERA"),
    (WALK, "nnb@@@ 6"), (ROOTS, "4 4.0 0.0"),
    ("grid = [[1, 2, 3], [4, 5, 6]]\nprint(len(grid), len(grid[0]), grid[1][2])", "2 3 6"),
    # Both values are worked out before either name changes.
    ("a, b = 1, 2\na, b = b, a + b\nprint(a, b)", "2 3"),
    ("a = 1\nb = 2\nc = 3\na, b = b, a\nb, c = c, b + a\nprint(a, b, c)", "2 3 3"),
    # After its loop a counter gets a value again.
    ("s = 0\nfor i in range(3):\n    s = s + i\nx, i = s, 2\nprint(x, i)", "3 2"),
    # The last pair stays.
    (LAST, "2 6"),
])
def test_each_construct(wdtpd, program, answer):
    assert both(wdtpd, program) == answer


SPLIT = "line = input()\nparts = line.split()\na = int(parts[0])\nb = int(parts[1])\nprint(a - b)"
JOINED = "parts = input().split()\nx = parts[1] + parts[0]\nprint(x, int(parts[0]) + 1)"
EACH = "s = 0\nfor part in input().split():\n    s = s * 10 + int(part)\nprint(s)"
SENTINEL = """\
c = 0
n = int(input())
while n != 0:
    c = c * 10 + n
    n = int(input())
print(c)"""
TWO_LINES = "a = int(input())\nb = int(input())\nprint(a - b)"


@pytest.mark.parametrize(("program", "given", "array", "answer"), [
    # A split line, its items as numbers and as texts, and one number on each line.
    (SPLIT, "17 5", "", "12"), (JOINED, "40 2", "", "240 41"), (EACH, "3 1 4", "", "314"),
    (SENTINEL, "3\n1\n4\n0", "", "314"), (SENTINEL, "0", "", "0"),
    # Two names, in the order of the `INPUT` line.
    ("INPUT x, y\nOUTPUT x - y, y", "x = -4, y = -9", "", "5 -9"),
    ("INPUT S\nOUTPUT S[1:2], len(S)", 'S = "OTTER"', "", "TT 5"),
    ("INPUT n, S\nOUTPUT S[n]", 'n = 2, S = "CAT"', "", "T"),
    ("S = input()\nprint(S[1:3], S.upper())", "Panda", "", "an PANDA"),
    ("S = input()\nprint(S[1:])", "PANDA", "", "ANDA"),
    # An array above the program, of which one box changes.
    ("A(2) = A(1) + A(3)\nOUTPUT A(1), A(2), A(3)", "", "A(1) = 4, A(2) = 9, A(3) = 2", "4 6 2"),
])
def test_the_input_and_the_array_above(wdtpd, program, given, array, answer):
    assert both(wdtpd, program, given, array) == answer


def pair(program: str, clean, broken) -> tuple[tuple[str], tuple[str]]:
    """The program with a clean value of `x` on its first line, and with one that is at fault."""
    head, _, rest = program.partition("x = ?")
    return (f"{head}x = {clean}{rest}",), (f"{head}x = {broken}{rest}",)


def tiger(expression: str, clean, broken) -> tuple:
    return pair(f"x = ?\n{TIGER}OUTPUT {expression}", clean, broken)


FAULTS = {
    "a printed quotient that is whole": pair("x = ?\nOUTPUT x / 2", 5, 4),
    "a printed quotient with four decimals": pair("x = ?\nOUTPUT 1 / x", 8, 16),
    "a printed quotient without an end": pair("x = ?\nOUTPUT x / 3 + 1 / 2", 3, 4),
    "a remainder below 0 that is compared with 1": (
        (choice(4, "x % 3 == 1"),), (choice(-4, "x % 3 == 1"),)),
    "a remainder below 0 with 1 added": ((choice(4, "x % 3 + 1 == 0"),), (choice(-4, "x % 3 + 1 == 0"),)),
    "divisible by 0": ((choice(3, "6 % x == 0"),), (choice(0, "6 % x == 0"),)),
    "divisible by a number below 0": ((choice(3, "6 % x == 0"),), (choice(-3, "6 % x == 0"),)),
    "a position past the end": tiger("S[x]", 4, 5),
    "a position below 0": tiger("S[x]", 0, -1),
    "a piece that ends past the end": tiger("S[1:x]", 4, 5),
    "a piece that starts below 0": tiger("S[x:2]", 0, -1),
    "more first characters than there are": tiger("S[:x]", 5, 6),
    "more last characters than there are": tiger("S[x:]", 5, 6),
    "a piece that ends before it starts": tiger("S[x:3]", 3, 4),
    "a piece that ends long before it starts": tiger("S[x:1]", 1, 4),
    "a fraction as a position": ((f"x = 4\n{TIGER}OUTPUT S[int(x / 2)]",), (f"x = 4\n{TIGER}OUTPUT S[x / 2]",)),
    "a fraction as an end": ((f"x = 4\n{TIGER}OUTPUT S[:int(x / 2)]",), (f"x = 4\n{TIGER}OUTPUT S[:x / 2]",)),
    "a fraction as a bound": tuple(
        (f"x = 4\nc = 0\nFOR k = 1 TO {end}\n   c = c + k\nNEXT k\nOUTPUT c",) for end in ("int(x / 2)", "x / 2")),
    "a fraction under ^": (("x = 4\nOUTPUT int(x / 2) ^ 2",), ("x = 4\nOUTPUT int((x / 2) ^ 2)",)),
    "the root of a number below 0": pair("import math\nx = ?\nprint(math.sqrt(x))", 9, -9),
    "a printed root that is not whole": pair("import math\nx = ?\nprint(math.sqrt(x))", 9, 8),
    "an empty line": tiger("S[x:]", 1, 0),
    "a space at the start": pair(f"x = ?\n{AN_ANT}OUTPUT S[x:]", 3, 4),
    "a space at the end": pair(f"x = ?\n{AN_ANT}OUTPUT S[:x]", 2, 3),
    "two spaces together": pair(f'x = ?\n{AN_ANT}OUTPUT S[:x], "B"', 2, 3),
    "an empty text between two others": tiger('"A", S[x:], "B"', 1, 0),
    "a text of more than 30 letters": pair(
        'x = ?\nout = ""\nfor k in range(x):\n    out = out + "ABCDE"\nprint(len(out))', 6, 7),
    "a Python position past the end": pair(f"x = ?\n{TIGER}print(S[x])", 4, 5),
    "a Python position below 0": pair(f"x = ?\n{TIGER}print(S[x])", 0, -1),
    "input of a word that runs out": tuple(("S = input()\nprint(S)", given) for given in ("CAT", "")),
    "a second word": tuple(("S = input()\nprint(S)", given) for given in ("CAT", "CAT\nDOG")),
    "a sentinel too early": ((SENTINEL, "3\n4\n0"), (SENTINEL, "3\n0\n4\n0")),
    "a missing sentinel": ((SENTINEL, "3\n4\n0"), (SENTINEL, "3\n4")),
    "a line too many": ((TWO_LINES, "3\n4"), (TWO_LINES, "3\n4\n5")),
    "a pseudocode input that is left over": (("INPUT n\nOUTPUT n", "n = 3"),
                                             ("INPUT n\nOUTPUT n", "n = 3, m = 4")),
    "a split line that is too short": ((SPLIT, "3 4"), (SPLIT, "3")),
    "an item to join that is not there": ((JOINED, "3 4"), (JOINED, "3")),
    "a text without a value": ((f"{TIGER}OUTPUT S",), (f"{TIGER}OUTPUT T",)),
    "a box that the array above does not have": tuple(
        (f"OUTPUT A({at})", "", "A(1) = 4, A(2) = 9") for at in (2, 3)),
}


@pytest.mark.parametrize("fault", FAULTS)
def test_a_fault_makes_every_rule_false_and_raises_nothing(wdtpd, fault):
    assert is_a_fault(wdtpd, *FAULTS[fault])


@pytest.mark.parametrize(("program", "given"), [
    (TWO_LINES, "3\n4\n5"), (SENTINEL, "3\n0\n4\n0"), ("INPUT n\nOUTPUT n", "n = 3, m = 4")])
def test_the_second_method_refuses_input_that_is_left_over(program, given):
    """Python itself does not mind it."""
    with pytest.raises(subprocess.CalledProcessError) as error:
        second.solve(statement_of(program, given))
    assert "input is left over" in error.value.stderr


def cat(*lines: str) -> str:
    return acsl('S = "CAT"', *lines)


def py_cat(*lines: str) -> str:
    return python('S = "CAT"', *lines)


def items(*lines: str) -> str:
    return python("parts = input().split()", *lines)


def pairs(*lines: str) -> str:
    return python("last = (1, 2)", *lines)


def when(test: str) -> tuple[str, str, str]:
    return f"IF {test} THEN", "   x = 1", "END IF"


DEFECTS = [
    # A number and a text.
    cat("x = x + S"), cat('x = "A" + 1'), cat(*when("S == x")), cat(*when('x != "A"')),
    py_cat("x = x + S"), py_cat("if S == 3:", "    x = 1"), py_cat("if x in S:", "    x = 1"),
    # The order of texts that are not single capital letters.
    cat(*when('S > "B"')), cat(*when('"CAT" < "B"')), cat(*when('S[0] > "a"')), cat(*when("S[0:1] > S[1]")),
    cat(*when('S[0] >= "B"')), py_cat('if S > "B":', "    x = 1"), py_cat('if S[0] >= "a":', "    x = 1"),
    # The wrong kind for a name, or two kinds.
    acsl("S = 3"), acsl('x = "CAT"'), cat("x = S"), cat("S = x"), cat("S = len(S)"), cat("S(1) = 2"),
    cat("x = S(1)"), python('x = "CAT"'), py_cat("S = 3"), py_cat("x = S[0]"), py_cat("S = A"),
    py_cat("for S in A:", "    x = S + 1"), py_cat("for x in S:", "    A[0] = 1"),
    # The wrong kind for an operator.
    cat("x = S * 2"), cat("x = abs(S)"), cat("x = int(S)"), cat("x = len(x)"), cat("S = S[S]"),
    cat("S = x[0]"), cat("S = S - S"), py_cat("S = S * 2"), py_cat("x = abs(S)"), py_cat("x = int(S)"),
    py_cat("x = x.upper()"), py_cat("S = S[S]"), py_cat('S = S.replace("A", 1)'),
    # What a text may hold, and how it is written.
    *(frame(f"S = {text}") for frame in (acsl, python) for text in (
        "'CAT'", '"CAT', '"CAT" "DOG"', '"CAT "', '" CAT"', '"A  B"', '"A1"', '"A-B"', r'"A\n"', 'f"CAT"')),
    # Other pieces and methods.
    cat("S = S[:]"), cat("S = S[0:2:1]"), cat("S = S[0][0]"), cat('S = "CAT"[0]'), cat('x = len("CAT")'),
    cat('S[0] = "B"'), py_cat("S = S[:]"), py_cat("S = S[::2]"), py_cat("S = S[-1]"), py_cat("S = S[-2:]"),
    py_cat('S[0] = "B"'), py_cat("S = S[:2][0]"), py_cat("S = S.title()"), py_cat("S = S.upper"),
    py_cat('S = S.replace("A")'), py_cat('x = S.find("A")'), py_cat("S = str(x)"),
    py_cat('for ch in "CAT":', "    x = 1"),
    # Signs.
    acsl("x = -0"), acsl("x = - 3"), acsl("x = -x"), acsl("x = 3 + -2"), acsl("x = x ^ 1"), acsl("x = 2 ^ x"),
    acsl("x = x ^ -2"), acsl(*when("-3 < x")), python("x = -0"), python("x = - -3"), python("x = +3"),
    python("x = -x"), python("x = 3 + -2"),
    # Tests with brackets around a comparison, other signs, and a chain that goes on after `ELSE`.
    acsl(*when("(x > 1) && x < 9")), acsl(*when("(x > 1 || x < 9)")), acsl(*when("!(x > 1)")),
    acsl(*when("x > 1 and x < 9")), acsl(*when("x > 1 &&")), acsl(*when("x > 1&&x < 9")),
    acsl("IF x > 1 THEN", "   x = 1", "ELSE IF x > 0", "   x = 2", "END IF"),
    acsl("IF x > 1 THEN", "   x = 1", "ELSE", "   x = 2", "ELSE IF x > 0 THEN", "   x = 3", "END IF"),
    python("if x and x > 1:", "    x = 1"), python("if not x:", "    x = 1"),
    python("if x > 1 && x < 9:", "    x = 1"),
    # A way through the program without an `OUTPUT`, or with a line after it.
    "x = 5\nIF x > 1 THEN\n   OUTPUT x\nEND IF",
    "x = 5\nIF x > 9 THEN\n   OUTPUT x\nELSE\n   x = 1\nEND IF",
    "x = 5\nIF x > 1 THEN\n   OUTPUT x\nELSE\n   OUTPUT 1\nEND IF\nx = 2",
    "x = 5\nIF x > 1 THEN\n   OUTPUT x\nELSE\n   OUTPUT 1\nEND IF\nOUTPUT x",
    "x = 5\nIF x > 1 THEN\n   OUTPUT x\n   x = 2\nELSE\n   OUTPUT 1\nEND IF",
    "FOR k = 1 TO 2\n   OUTPUT k\nNEXT k",
    # `math`, other than as it is used.
    python("x = math.floor(x)"), python("import math"), "import os\nx = 1\nprint(x)",
    *(f"{head}\nx = 4\ny = {value}\nprint(x)" for head, value in (
        ("import math as m", "m.sqrt(x)"), ("from math import sqrt", "sqrt(x)"), ("import math", "math.pi"),
        ("import math", "math.ceil(x)"), ("import math", "math.floor(x // 2)"), ("import math", "math.sqrt()"))),
    # The line that is split is used for nothing else, and split in one way.
    *(python("line = input()", "parts = line.split()", more) for more in (
        "x = len(line)", "S = line[0]", "x = line", "B = line.split()", "print(line)")),
    python("line = input()", "parts = line.split(\",\")"), python("parts = input().split(\" \")"),
    python("line = input()", "line = line.split()"), python("parts = S.split()"),
    # An item of it is made a number, or two are joined.
    *map(items, ("print(parts[0])", "S = parts[0]", "S = parts[0] * 2", "S = parts[0] + parts[1] + parts[0]",
                 'S = parts[0] + "A"', "x = parts[0] + 1", "x = x + parts[0]", "print(parts[0] + parts[1])",
                 "x = int(parts[0] + parts[1])", "x = int(parts[x])", "x = int(parts[-1])",
                 "x = int(parts[0:1])", "x = len(parts[0])", "parts[0] = 3", "parts.append(3)")),
    items("if parts[0] == parts[1]:", "    x = 1"), items("for k in range(2):", "    x = int(parts[k])"),
    # `int(input())` stands alone, outside every block or in a `while`.
    python("x = int(input()) + 1"), python("print(int(input()))"), python("A[0] = int(input())"),
    python("x, y = int(input()), 2"), python("if x > 1:", "    x = int(input())"),
    python("for k in range(3):", "    x = int(input())"), python("while int(input()) != 0:", "    x = x - 1"),
    python("while x > 1:", "    if x > 2:", "        x = int(input())"),
    "def f(n):\n    x = int(input())\n    return x\n\n\nprint(f(1))",
    # One form of input, and only `int(input())` more than once.
    items("x = int(input())"), items("B = input().split()"), items("S = input()"),
    python("S = input()", "x = int(input())"), python("S = input()", "T = input()"),
    python("while x > 1:", "    B = input().split()"), python("for k in range(2):", "    S = input()"),
    # A double assignment: two different names, two numbers, outside every block.
    *map(python, ("x, x = 1, 2", "x, y, z = 1, 2, 3", "x, y = 1", "x, y = A", "x, A[0] = 1, 2", "A[0], x = 1, 2",
                  "(x, y), z = 1, 2", 'x, y = 1, "A"', "x, y = A, 1", "x, y = z = 1, 2")),
    pairs("x, y = last"), python("for i in range(3):", "    x, i = i, x"),
    python("n = 3", "for i in range(n):", "    n, x = 1, 2"), python("if x > 1:", "    x, y = 1, 2"),
    python("while x > 1:", "    x, y = 1, 2"),
    "def f(n):\n    x, y = n, 1\n    return x\n\n\nprint(f(1))",
    python("for i in range(3):", "    x = i", "x, y = i, 2"), python("for i, j in A:", "    x = i"),
    # A pair: two numbers in brackets, read as `last[0]` or `last[1]`, and nothing else.
    *map(python, ("last = 1, 2", "last = (1, 2, 3)", "last = (1,)", "last = ()", "last = (1, (2, 3))",
                  'last = (1, "A")', "last = (A, 1)", "x = (1, 2)[0]", "A.append((1, 2))", "A[0] = (1, 2)",
                  "B = [(1, 2), (3, 4)]", "x = (1, 2)", "print((1, 2))")),
    *map(pairs, ("last[0] = 5", "print(last)", "x = len(last)", "x = last[2]", "x = last[-1]", "x = last[x]",
                 "x = last[0:1]", "x = last + last", "x = last", "other = last", "last = 3", "A[0] = last",
                 "last.append(3)", "x = last[0][0]")),
    pairs("if last == (1, 2):", "    x = 1"), pairs("for k in last:", "    x = k"),
    pairs("if 1 in last:", "    x = 1"),
    "def f(n):\n    return 1\n\n\nlast = (1, 2)\nprint(f(last))",
]


@pytest.mark.parametrize("program", DEFECTS)
def test_a_defect_raises(wdtpd, program):
    """Through a rule and through the answer too; without the wrong lines the frames are clean."""
    for frame in (cat(), py_cat(), cat(*when('S[0] > "B"')), pairs("x = last[0]"), python("x, y = 1, 2"),
                  "import math\nx = 4\ny = math.sqrt(x)\nprint(x)"):
        assert wdtpd.output.answer({}, params_of(frame)) is not None
    for call in (wdtpd.RULES["runs_cleanly"], wdtpd.output.answer):
        with pytest.raises(wdtpd.ProgramError):
            call({}, params_of(program))


ONE_WORD, TWO_NAMES = "INPUT S\nOUTPUT S", "INPUT x, y\nOUTPUT x - y"


@pytest.mark.parametrize(("program", "given"), [
    *((ONE_WORD, f"S = {text}") for text in (
        "CAT", "'CAT'", '"cat"', '"TWO WORDS"', '"CAT', '""', "5", f'"{"A" * 16}"')),
    (ONE_WORD, 'T = "CAT"'), (TWO_NAMES, "y = 1, x = 2"), (TWO_NAMES, "x = 1, z = 2"),
    (TWO_NAMES, "x = 1,y = 2"), (TWO_NAMES, "x = -0, y = 2"), (TWO_NAMES, 'x = "CAT", y = 2'),
    *((SPLIT, text) for text in ("3  4", " 3 4", "3 4 ", "3 x", "3 1.5", "3 04", "3,4", "-0 4")),
    *((TWO_LINES, text) for text in ("3 4", "3\n4 5", "3\n\n4", "3\nx", "3\n4\n", "3\n 4", "3\n04")),
    *(("S = input()\nprint(S)", text) for text in ("cat", "CAt", "TWO WORDS", "7", '"CAT"', "A" * 16)),
])
def test_an_input_of_another_form_raises(wdtpd, program, given):
    with pytest.raises(wdtpd.ProgramError):
        wdtpd.output.answer({}, params_of(program, given))


@pytest.mark.parametrize("array", [
    "A(2) = 4, A(1) = 9", "A(1) = 4, A(3) = 9", "A(1) = 4, A(1) = 9", "A(1) = 4, B(2) = 9"])
def test_an_array_above_out_of_order_raises(wdtpd, array):
    with pytest.raises(wdtpd.ProgramError):
        wdtpd.output.answer({}, params_of("OUTPUT A(1)", "", array))


# --- what a draw aims for ----------------------------------------------------------------------------


def branch_of(name: str, slot: dict[str, int]) -> int:
    """The branch that runs, counted from 0 in the order of the text."""
    if name == "0c40ee09":
        x, y = slot["x"], slot["y"]
        return x % 2 if x > y else 2 if y % 3 == 0 or x < 0 else 3
    if name == "30181550":
        a, b, c = map(int, str(slot["n"]))
        return 0 if a + c == b else 1 + b % 2 if a > c else 3
    if name == "b396abfe":
        q, r = divmod(slot["a"], slot["b"])
        return 0 if r == 0 else 1 if q > r else 2
    p, q = slot["p"], slot["q"]
    return 0 if p > q else 1 if p % 2 == 0 else 2 if p + q > 20 else 3


BRANCHES = {  # the plan's odds; the params may hold a multiple
    "0c40ee09": [1, 1, 1, 1], "30181550": [1, 1, 1, 1], "b396abfe": [1, 3, 3],
    "u03t02": [1, 1, 1, 1]}


@pytest.mark.parametrize("name", BRANCHES)
def test_the_branches_are_drawn_by_their_weights(wdtpd, name):
    """Of every version the generator knows its branch, and no other; draws reach each branch about
    as often as the plan says, and so do the shipped versions."""
    params, weights = ENTRIES[name].params, BRANCHES[name]
    assert params["branches"] == [params["branches"][0] // weights[0] * weight for weight in weights]
    seen = set()
    for values in versions(name)[::3]:
        branch = branch_of(name, worth(values))
        assert [at for at in range(len(weights)) if wdtpd.hits(at, values, params)] == [branch], values
        seen.add(branch)
    assert seen == set(range(len(weights)))
    drawn = Counter(branch_of(name, worth(values)) for values in draws(wdtpd, name))
    for at, weight in enumerate(weights):
        assert abs(drawn[at] / DRAWS - weight / sum(weights)) < 0.1, drawn
    assert {branch_of(name, worth(row.values)) for row in made_items()[name].variants} == seen


WEIGHTED = {  # the lines that a draw aims for
    "cb202366": [f"4 {total}" for total in range(10, 31) if total != 14],
    "f16600e9": ["11", "110", "111", "1010", "1011", "1110", "1111", "11110", "11111"],
    "c604a077": ["1 2", "1 3", "1 4", "2 1", "2 2", "2 3", "3 1", "3 2", "4 1"],
    "b7462ec6": list("12345"),
    "c8e717c9": ["1 1", "1 2", "1 3", "1 4", "2 2", "2 3", "2 4", "2 5", "2 6", "3 3", "3 5", "3 6",
                 "4 7"],
    "e9797ad7": list("345678"),
}


@pytest.mark.parametrize("name", WEIGHTED)
def test_the_weighted_lines_are_drawn_and_none_is_common(wdtpd, name):
    params = ENTRIES[name].params
    assert set(params["weights"]) == set(WEIGHTED[name])
    drawn = draws(wdtpd, name)
    lines = Counter(answer_to(name, values) for values in drawn)
    assert set(lines) == set(WEIGHTED[name])
    even = DRAWS / len(lines)
    assert max(lines.values()) < 1.8 * even and min(lines.values()) > even / 4, lines
    if name == "f16600e9":
        assert 0.2 < sum(values["c"] == "0" for values in drawn) / DRAWS < 0.45


def test_words_of_odd_and_even_length_are_drawn_equally_often(wdtpd):
    """892676fa: a word of even length ends in `S[0:]`."""
    drawn = Counter(len(values["s"]) % 2 for values in draws(wdtpd, "892676fa"))
    assert min(drawn.values()) > 0.4 * DRAWS
    assert {len(row.values["s"]) % 2 for row in made_items()["892676fa"].variants} == {0, 1}


def test_perfect_squares_only_is_solved_and_asked_once(wdtpd):
    """d6b8b0c8: the constant makes the root whole and above 0. Two questions are the same when the
    loop meets the same numbers and the constant is the same; that leaves 457."""
    params = ENTRIES["d6b8b0c8"].params
    for values in draws(wdtpd, "d6b8b0c8"):
        slot = worth(values)
        last = squares_total(slot) + slot["c"]
        assert last > 0 and isqrt(last) ** 2 == last
    keys = {}
    for values in versions("d6b8b0c8"):
        slot = worth(values)
        question = (*range(slot["a"], slot["b"], slot["s"]), slot["c"])
        keys.setdefault(question, set()).add(wdtpd.output.key(values, params))
    assert all(len(found) == 1 for found in keys.values())
    assert len(set.union(*keys.values())) == len(keys) == 457


PROBLEMS = {  # item -> changed params -> the first problem
    ("cb202366", "input"): ("{a}\n{b}\n{c}\n{d}\n0\n0", "the program does not read all of its input"),
    ("a19d52eb", "input"): ("{a}  {b}", "the program cannot be read: "),
    ("u03t02", "branches"): ([1, 1, 1], "branches needs a list, with a number for each branch"),
    ("0c40ee09", "branches"): ([1, 1, 1, 0], "weights and branches must hold positive whole numbers"),
    ("a74edd6f", "branches"): ([1, 1], "branches needs a list, with a number for each branch"),
    ("b7462ec6", "branches"): ([1], "weights and branches do not go together"),
    ("b7462ec6", "weights"): ({"9": 1}, "no valid draw reaches '9'"),
    ("892676fa", "both_parities"): ("t", "both_parities must name a slot with words of its own"),
    ("d6b8b0c8", "solve"): ("x", "solve must name a slot with numbers of its own"),
    ("d6b8b0c8", "key"): (["x"], "key names x, which is no slot"),
    ("a54da589", "apart"): ({"b": ["x", 2, 3]}, "b is larger than x, which is no slot"),
    ("73827ea2", "strings"): ({"s": {"sizes": [6], "build": "none"}}, "the string s has no such build"),
    ("8724e18e", "choices"): ({"s": ["PANDA", "TWO WORDS"]}, "the slot s must hold what fits in its places"),
    ("8724e18e", "often"): (["tail"], "often names tail, which is no further rule"),
    ("35c9216d", "stored"): ({"stops": [2, 3]}, "stored names stops, which is no number"),
    ("0c40ee09", "input"): ("x = {x}, y = {y}, z = 3", "the program does not read all of its input"),
    ("56c02bd7", "given"): ("A(1) = {a1}, A(2) = {a2}, A(3) = {a3}, A(4) = {a4}, A(6) = {a5}, A(5) = {a6}",
                            "the array above the program is not one that it uses"),
    ("u03t01", "try_it"): (False, "the statement has "),
    ("0a2a8241", "note"): ("alphabet", "the statement has "),
}


@pytest.mark.parametrize(("name", "key"), PROBLEMS)
def test_params_that_do_not_fit_are_reported(wdtpd, name, key):
    entry, (value, problem) = ENTRIES[name], PROBLEMS[name, key]
    assert wdtpd.output.check_params(entry.example, entry.params, STATEMENTS[name]) == []
    found = wdtpd.output.check_params(entry.example, {**entry.params, key: value}, STATEMENTS[name])
    assert found and found[0].startswith(problem), found


@pytest.mark.parametrize("authored", [
    ["HANNAH", "ANNA"],  # no mapping
    {"w": "HANNAH"},  # no slot
    {"u": "ANNA"},  # not the example's word
    {"u": "HANNAH", "v": "HANNAH"},
])
def test_an_authored_word_is_the_examples_own(wdtpd, authored):
    entry = ENTRIES["b7462ec6"]
    found = wdtpd.output.check_params(entry.example, {**entry.params, "authored": authored},
                                      STATEMENTS["b7462ec6"])
    assert found == ["authored holds words of the example that its slots never draw"]


def test_an_authored_word_is_never_drawn(wdtpd):
    """Not listed for its slot too; without `authored` the example itself is out of range."""
    entry, statement = ENTRIES["b7462ec6"], STATEMENTS["b7462ec6"]
    choices = entry.params["choices"]
    listed = {**entry.params, "choices": {**choices, "u": [*choices["u"], "HANNAH"]}}
    assert wdtpd.output.check_params(entry.example, listed, statement) == [
        "authored holds words of the example that its slots never draw"]
    alone = {key: value for key, value in entry.params.items() if key != "authored"}
    in_range = wdtpd.RULES["in_range"]
    assert in_range(entry.example, entry.params) and not in_range(entry.example, alone)
    assert not in_range({"u": "ANNA", "v": "HANNAH"}, entry.params)
    assert not any(set(NAMES.values()) & set(values.values()) for values in draws(wdtpd, "b7462ec6"))


# --- the words ----------------------------------------------------------------------------------------


def test_the_lists_of_words_keep_their_needs():
    """The plan's table of lists; the content gate judges the words themselves."""
    lists = {(name, slot): pool for name in ENTRIES for slot, pool in RANGES[name].items()
             if isinstance(pool, list) and isinstance(pool[0], str)}
    sizes = {  # the lengths, and the least number of words
        ("d0ccc2d3", "w"): (7, 10, 50), ("e640753c", "u"): (4, 7, 20), ("e640753c", "v"): (4, 7, 10),
        ("4bb2c8a5", "s"): (6, 6, 25), ("a54da589", "s"): (7, 11, 50), ("024cedca", "s"): (7, 11, 50),
        ("a7c48e1b", "s"): (8, 11, 50), ("ac3b3788", "u"): (6, 11, 25), ("ac3b3788", "v"): (4, 7, 12),
        ("80d8b772", "s"): (7, 11, 50), ("494f6d6e", "s"): (6, 11, 50), ("892676fa", "s"): (7, 11, 50),
        ("b7462ec6", "u"): (4, 9, 40), ("b7462ec6", "v"): (4, 9, 40), ("8724e18e", "s"): (7, 11, 50),
        ("6200941c", "s"): (8, 10, 30)}
    assert set(lists) == set(sizes)
    for place, listed in lists.items():
        low, high, least = sizes[place]
        assert len(set(listed)) == len(listed) >= least, place
        assert all(low <= len(word) <= high for word in listed), place
        form = "[A-Z][a-z]+" if place[0] == "d0ccc2d3" else "[A-Z]+"
        assert all(re.fullmatch(form, word) for word in listed), place
        # Persons' names stand in the authored question alone, so no draw has them.
        assert not {"HANNAH", "ANNA"} & set(listed)
        assert (ENTRIES[place[0]].example[place[1]] in listed) is (place[0] != "b7462ec6")
    assert sum("a" in word[2:6] and "a" in word[:3].lower() for word in lists["d0ccc2d3", "w"]) >= 12
    assert all(len(set(word)) == 6 for word in lists["4bb2c8a5", "s"])
    assert all({"S", "I"} <= set(word) for word in lists["ac3b3788", "u"])
    assert all(len(word) % 2 == 0 for word in lists["6200941c", "s"])
    latest = [(max(word), word) for word in lists["494f6d6e", "s"]]
    assert all(word[0] != letter for letter, word in latest)
    assert sum(word.count(letter) > 1 for letter, word in latest) >= 15
    for slot in "uv":
        times = Counter(word.count("AN") for word in lists["b7462ec6", slot])
        assert set(times) == {0, 1, 2} and min(times.values()) >= 9
    assert ENTRIES["b7462ec6"].example == ENTRIES["b7462ec6"].params["authored"] == NAMES


@pytest.mark.parametrize("name", [name for name in ENTRIES if "s" in RANGES[name]
                                  and isinstance(RANGES[name]["s"], Strings)])
def test_the_strings_that_are_put_together_fit_and_differ(wdtpd, name):
    """Their authored string need not fit the letters that a draw uses, but it is in range."""
    pool = RANGES[name]["s"]
    drawn = [values["s"] for values in draws(wdtpd, name)]
    assert all(word in pool for word in [*drawn, ENTRIES[name].example["s"]])
    assert {len(word) for word in drawn} <= set(pool.sizes) and len(set(drawn)) > DRAWS / 3
    if name != "c8e717c9":
        assert not set("".join(drawn)) & set("AEIOU")


def test_the_strings_refuse_the_pieces_that_read_badly(wdtpd):
    entry = ENTRIES["a960a37a"]
    in_range = wdtpd.RULES["in_range"]
    for word, good in (("NOTACATON", True), ("NOTACABON", False), ("NOCACATON", False),
                       ("NODMNATON", False), ("NOTAQATON", False), ("NOTACA", False)):
        values = {"s": word}
        assert in_range(values, entry.params) is good is (word in RANGES["a960a37a"]["s"]), word


def test_the_second_method_reads_the_exempt_program_too():
    """"The Same Word, ACSL's Rules" of Unit 14."""
    item = short_answers(ROOT, "acsl", UNITS[-1])[0]["1f485ade"]
    assert second.solve(item.statement_md) == run_of(item.statement_md).answer
    assert canonical_text(item, "answer") == run_of(item.statement_md).answer == "BLUE 4 UEBE"


# --- Unit 00 --------------------------------------------------------------------------------------------


def test_one_fixture_of_quotient_and_remainder_ends_below_0():
    """The pattern of the answer allows the sign, and fits every version."""
    last = [int(row.answer.split()[-1]) for row in made_items()["a19d52eb"].boundaries]
    assert sum(number < 0 for number in last) == 1
    assert answer_to("a19d52eb", {"a": "11", "b": "9"}) == "1 2 -7"
    entry = ENTRIES["a19d52eb"]
    answers = [answer_to("a19d52eb", values) for values in versions("a19d52eb")]
    assert all(re.fullmatch(entry.answer_pattern, answer) for answer in answers)


@pytest.mark.parametrize("lines", [
    ("a, b = b, a",), ("b, c = c, b + a",), ("a, b = b, a", "b, c = c, b + a")])
def test_one_assignment_after_the_other_always_shows_in_tuple_trouble(lines):
    """7919fee6: `a = b` and then `b = a`, for one line or for both."""
    asked = [statement_with("7919fee6", values) for values in versions("7919fee6")]
    misread = asked
    for line in lines:
        (one, other), (first, then) = (side.split(", ") for side in line.split(" = "))
        assert line in asked[0]
        misread = [text.replace(line, f"{one} = {first}\n{other} = {then}") for text in misread]
    assert len(asked) == 1320
    assert not any(map(str.__eq__, second.solve_all(asked), second.solve_all(misread)))
