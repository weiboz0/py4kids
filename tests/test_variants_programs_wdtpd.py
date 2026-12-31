"""Program fences of ACSL pseudocode and Python, and the input of a program (design 018 D2 v19 to
v21; plans sav-007 to sav-009, Part 3)."""

import re
from pathlib import Path

import pytest
from variants_helpers import build, family, only

from tools.variants import programs
from tools.variants.build import short_answers
from tools.variants.markdown import Statement
from tools.variants.spec import Lexicon, load_lexicon

ROOT = Path(__file__).resolve().parents[1]
UNITS = ("unit-02-recursive-functions", "unit-06-wdtpd-looping", "unit-10-wdtpd-arrays",
         "unit-03-wdtpd-branching", "unit-14-wdtpd-strings")
FOUNDATIONS = "unit-00-acsl-foundations"
LEXICON = load_lexicon(ROOT / "acsl/variants", [
    path.name for path in (ROOT / "acsl/units").iterdir()])[0]
NO_LEXICON = Lexicon(frozenset(), ())


def wdtpd(text: str) -> list[str]:
    return programs.grammar_problems(text, "wdtpd")


def python(text: str) -> list[str]:
    return programs.grammar_problems(text, "python")


def numbers(text: str, language: str) -> list[str]:
    return [text[start:end] for start, end in sorted(programs.GRAMMARS[language].literals(text))]


def test_all_67_programs_parse_with_their_inputs():
    """The exempt 1f485ade too. In the units of sav-007 the literals are the whole numbers, as
    before."""
    seen, inputs, arrays, varied = {"wdtpd": 0, "python": 0}, {}, {}, {}
    for unit in UNITS:
        items, _ids = short_answers(ROOT, "acsl", ROOT / "acsl/units" / unit)
        for name, item in items.items():
            if unit == UNITS[0] and name != "e07cc1a2":
                continue
            language = "python" if "```python" in item.statement_md else "wdtpd"
            statement = Statement(item.statement_md, language, try_it=item.kind == "try-it")
            assert statement.place(()).render({}).source == item.statement_md
            fence, = statement.fences
            assert programs.grammar_problems(fence.content, language) == [], name
            shown = [(found.form, found.text) for found in statement.inputs]
            above = [found.text for found in statement.arrays]
            assert programs.input_problems(fence.content, shown, language, above) == [], name
            arrays.update({name: above} if above else {})
            if unit in UNITS[:3]:
                assert numbers(fence.content, language) == re.findall(
                    r"(?<![A-Za-z0-9_])[0-9]+", fence.content)
            else:
                varied[name] = [text for text in numbers(fence.content, language)
                                if not text.isdigit()]
            if shown and shown[0][0]:
                inputs[name] = shown[0][1]
            seen[language] += 1
    assert seen == {"wdtpd": 22 + 22, "python": 11 + 12}
    assert arrays == {
        "56c02bd7": ["A(1) = 4, A(2) = 9, A(3) = 2, A(4) = 7, A(5) = 5, A(6) = 8"]}
    assert {name: texts for name, texts in varied.items() if texts} == {
        "f16600e9": ["-3"], "0a2a8241": ["-17"], "e640753c": ["ACSL", "CONTEST"],
        "4bb2c8a5": ["PYTHON"], "a54da589": ["MOUNTAINEER"], "024cedca": ["BLUEBERRIES"],
        "1f485ade": ["BLUEBERRIES"], "ac3b3788": ["MISSISSIPPI", "RIVER"],
        "80d8b772": ["STRAWBERRY"], "c604a077": ["ABRACADABRA"], "494f6d6e": ["STRUCTURES"],
        "892676fa": ["CHOCOLATE"], "b7462ec6": ["HANNAH", "AND", "ANNA"], "c8e717c9": ["ABCABCAB"],
        "a960a37a": ["STRESSEDDESERTS"], "6200941c": ["WORDGAME"], "e9797ad7": ["LEVELED"],
        "73827ea2": ["ABCDEFGHIJ"]}
    assert inputs == {"5435da91": "n = 7", "b65b7a35": "n = 100", "5290304a": "n = 11",
                      "d58a828d": "n = 6", "9b7f57ab": "40721", "7d665dc6": "6",
                      "8825c521": "3 1 4 1 5 2 6 5 3 5",
                      "52d47c0a": "85", "0c40ee09": "x = -4, y = -9", "30181550": "734",
                      "b396abfe": "a = 47, b = 9", "35c9216d": "98765", "d0ccc2d3": "Panorama",
                      "u03t01": "m = 30, n = 8", "u03t02": "p = 14, q = 17",
                      "a7c48e1b": 'S = "PROGRAMMING"', "8724e18e": "PEPPERMINT"}


def test_the_five_programs_of_unit_00_parse_with_their_inputs():
    items, _ids = short_answers(ROOT, "acsl", ROOT / "acsl/units" / FOUNDATIONS)
    inputs = {}
    for name, item in items.items():
        statement = Statement(item.statement_md, "python")
        assert statement.place(()).render({}).source == item.statement_md
        fence, = statement.fences
        shown = [(found.form, found.text) for found in statement.inputs]
        assert programs.input_problems(fence.content, shown, "python") == [], name
        inputs[name] = shown[0][1]
    assert inputs == {"a19d52eb": "17 5", "19293a7c": "40 2", "cb202366": "5\n1\n2\n9\n0",
                      "7919fee6": "3 8 5", "97e2a653": "3 7 5 5 2 8"}


# --- pseudocode ---------------------------------------------------------------------------------------

ACSL = """\
A(0) = 4, A(1) = 9, A(2) = 12
INPUT n
d1 = 0
FOR i = n TO 1 STEP -2
   IF A(i % 3) >= d1 THEN
      d1 = d1 + abs(A(1) - i)
   ELSE
      B(i, 2) = int((i + 1) / 2) * 3
   END IF
NEXT i
WHILE d1 > -20
   d1 = d1 - 12
END WHILE
OUTPUT d1, A(0) + 7"""
NUMBER = "is not a whole number of up to 5 digits, written plainly"
WORDS = "is not a text in double quotes: letters, `@`, `+` and single spaces between words"
ORDER = "texts compare by `==` and `!=`, and two single letters by `<` and `>` too"


def test_the_names_and_the_numbers_of_pseudocode():
    assert wdtpd(ACSL) == []
    assert programs.assigned_names(ACSL, "wdtpd") == {"A", "B", "n", "d1", "i"}
    assert numbers(ACSL, "wdtpd") == [
        "0", "4", "1", "9", "2", "12",
        "0", "1", "2", "3", "1", "2", "1", "2", "3", "20", "12", "0", "7"]
    assert "STEP -\n" in programs.skeleton(ACSL, "wdtpd")


@pytest.mark.parametrize("line", [
    "x = 99999", "x = -3", "A(1) = -3", "x = 1 / 2", "x = int(A(1 / 2))", "x = 2 ^ 3 - (x + 1) ^ 2",
    "x = int(3)", "x = int((x + 1) / 2 + 3 / 4)", "x = int(abs(x / 2))", "big2 = 0",
    "A(x + 1) = A(A(x)) * (3 - x)", "C(1, x) = C(x, 1)", "x = 2 - (3 - 4) % 5",
    "IF x + 1 == -3 THEN\n   x = 1\nEND IF",
    "IF x > 3 && (x + 1) * 2 < 9 || x != -2 THEN\n   x = 1\nEND IF",
    "IF x > 3 THEN\n   x = 3\nELSE IF x > 2 THEN\n   x = 2\nELSE IF x > 1 THEN\n   x = 1\nEND IF",
    'S = ""', 'S = "HANNAH AND ANNA"\nT = S', 'S = "a@+"', 'word = "A"\nword = word[0:] + "+"',
    'S = "CAT"\nT = S[1] + S[:x - 1] + S[x:] + S[0:x + 1] + ("A" + S)\nx = len(T) + len(S)',
    'S = "CAT"\nIF S[1] < S[0] && S[0] > "B" || S == "CAT" && S[:1] != S THEN\n   x = 1\nEND IF',
    "FOR k = 1 TO x STEP x\n   y = k\nNEXT k",
])
def test_other_lines_of_pseudocode_parse(line):
    assert wdtpd(f"x = 5\n{line}\nOUTPUT x") == []


@pytest.mark.parametrize(("line", "problem"), [
    ("x -20", "' = ' is missing before ' -20'"),
    ("x = x -20", "' -20' does not belong there"),
    ("x = x - -20", "a `-` stands without an operand before it"),
    ("x = -20 + 1", "' + 1' does not belong there"),
    ("x = -0", "a `-` stands before a 0"),
    ("x = -123456", f"'123456' {NUMBER}"),
    ("x = 1 + -20", "a `-` stands without an operand before it"),
    ("x = - 20", "a `-` stands without an operand before it"),
    ("x = (-20)", "a `-` stands without an operand before it"),
    ("x=3", "' = ' is missing before '=3'"),
    ("x = 1+2", "'+2' does not belong there"),
    ("x = 1  + 2", "'  + 2' does not belong there"),
    ("x = 07", f"'07' {NUMBER}"),
    ("x = 123456", f"'123456' {NUMBER}"),
    ("x = 1.5", "'.5' does not belong there"),
    ("x = ٣", "a number, a text, a name or a bracket is missing before '٣'"),
    ("x = 2y", "an operator is missing before 'y'"),
    ("x = 2(y)", "an operator is missing before '(y)'"),
    ("x = y(2)", "an operator is missing before '(2)'"),
    ("x = (1 + 2", "')' is missing before ''"),
    ("x = 1/2", "'/2' does not belong there"),
    ("x = 1 − 2", "' − 2' does not belong there"),
    ("x = 2 ^ 4", "an exponent is the numeral 2 or 3, not '4'"),
    ("x = 2 ^ 23", "an exponent is the numeral 2 or 3, not '23'"),
    ("x = 2 ^ x", "an exponent is the numeral 2 or 3, not 'x'"),
    ("x = 2 ^ 3 ^ 2", "' ^ 2' does not belong there"),
    ("x = 2^3", "'^3' does not belong there"),
    ("x = 1 ! 2", "' ! 2' does not belong there"),
    ('x = "a"', "'x' is a number in one place and a text in another"),
    ("y = 'a'", "a number, a text, a name or a bracket is missing before \"'a'\""),
    ('S = "a', f"'\"a' {WORDS}"),
    ('S = "A  B"', f"'\"A  B\"' {WORDS}"),
    ('S = " A"', f"'\" A\"' {WORDS}"),
    ('S = "A "', f"'\"A \"' {WORDS}"),
    ('S = " "', f"'\" \"' {WORDS}"),
    ('S = "A1"', f"'\"A1\"' {WORDS}"),
    ('S = "A-B"', f"'\"A-B\"' {WORDS}"),
    ('S = "A\\n"', f"{chr(39)}\"A\\\\n\"{chr(39)} {WORDS}"),
    ('S = "A" "B"', "' \"B\"' does not belong there"),
    ('S = "A""B"', "an operator is missing before '\"B\"'"),
    ('S = "A" + 1', "`+` stands between a number and a text"),
    ('S = x + "A"', "`+` stands between a number and a text"),
    ('S = "A" * 2', "`*` stands between a number and a text"),
    ('S = "A" - "B"', "`-` stands between two texts"),
    ('S = "A" ^ 2', "' ^ 2' does not belong there"),
    ("S = 3", "'S' is a text in one place and a number in another"),
    ('A(1) = "A"', "an array holds numbers"),
    ("y = S + S(1)", "'S' is a text in one place and an array in another"),
    ("y = S(1) + len(S)", "'S' is an array in one place and a text in another"),
    ("y = x[0]", "an operator is missing before '[0]'"),
    ("y = S[]", "a number, a text, a name or a bracket is missing before ']'"),
    ("y = S[:]", "a number, a text, a name or a bracket is missing before ']'"),
    ("y = S[-1]", "a `-` stands without an operand before it"),
    ("y = S[1:2:3]", "']' is missing before ':3]'"),
    ("y = S[1 : 2]", "':' is missing before ' : 2]'"),
    ("y = S[S]", "a text stands where a number belongs"),
    ("y = S[1][0]", "an operator is missing before '[0]'"),
    ("y = len(x)", "len takes one name of a text"),
    ('y = len("A")', "'\"A\")' is not a name that starts with a small letter"),
    ("y = len(S[:2])", "')' is missing before '[:2])'"),
    ("y = int(S)", "a text stands where a number belongs"),
    ("len = 3", "'len' is not a name that starts with a small letter"),
    ("x = sqrt(4)", "'sqrt' is not a name that starts with a small letter"),
    ("x = int", "'int' is not a name that starts with a small letter"),
    ("x = A", "'x' is a number in one place and a text in another"),
    ("x = AB", "'AB' is not a name that starts with a small letter"),
    ("nA = 1", "'nA' is not a name that starts with a small letter"),
    ("x = A(1, 2, 3)", "')' is missing before ', 3)'"),
    ("A = 3", "'A' is a text in one place and a number in another"),
    ("A x", "' = ' is missing before ' x'"),
    ("abs = 3", "'abs' is not a name that starts with a small letter"),
    ("3 = x", "it is no line of the language"),
    ("PRINT x", "it is no line of the language"),
    ("", "it is no line of the language"),
    ("x = 1 ", "' ' does not belong there"),
    ("   x = 1", "it does not stand 0 spaces from the left"),
    (" x = 1", "it does not stand 0 spaces from the left"),
    ("OUTPUT x", "OUTPUT stands before the last line"),
    ("END IF", "it closes no block there"),
    ("ELSE", "it closes no block there"),
    ("NEXT k", "it closes no block there"),
    ("A(1) = 1, A(2) = 2", "an array is filled only on the first line"),
    ("FOR k = 1 TO 5 STEP 0", "a step is not 0"),
    ("FOR k = 1 TO 5 STEP -0", "a step is not 0"),
    ("FOR k = 1 TO 5 STEP - 2", "a `-` stands without an operand before it"),
    ("FOR k = 1 TO -5", "a `-` stands without an operand before it"),
    ("FOR k = 1 to 5", "' TO ' is missing before ' to 5'"),
    ("FOR K = 1 TO 5", "'K' is not a name that starts with a small letter"),
    ("IF x > 3", "' THEN' is missing before ''"),
    ("IF x THEN", "a comparison is missing before ' THEN'"),
    ("IF x = 3 THEN", "a comparison is missing before ' = 3 THEN'"),
    ("IF !(x > 3) THEN", "a number, a text, a name or a bracket is missing before '!(x > 3) THEN'"),
    ("IF x <> 3 THEN", "a comparison is missing before ' <> 3 THEN'"),
    ("IF x > 3 && x THEN", "a comparison is missing before ' THEN'"),
    ("IF x > 3 & x < 9 THEN", "' THEN' is missing before ' & x < 9 THEN'"),
    ("IF x > 3 AND x < 9 THEN", "' THEN' is missing before ' AND x < 9 THEN'"),
    ("IF (x > 3) || x < 9 THEN", "')' is missing before ' > 3) || x < 9 THEN'"),
    ("IF (x > 3 || x < 9) THEN", "')' is missing before ' > 3 || x < 9) THEN'"),
    ("IF S == 3 THEN", "a comparison is between a number and a text"),
    ("IF S < T THEN", ORDER),
    ("IF S[0] <= S[1] THEN", ORDER),
    ("IF S[0] < S[1:2] THEN", ORDER),
    ('IF S[0] < "AB" THEN', ORDER),
    ("ELSE IF x > 3 THEN", "it closes no block there"),
    ("FOR k = 1 TO S", "a text stands where a number belongs"),
    ("INPUT x, x", "INPUT has one name twice"),
    ("INPUT y,z", "',z' does not belong there"),
    ("INPUT y z", "' z' does not belong there"),
    ("INPUT x, S(1)", "'S' is not a name that starts with a small letter"),
    ("IF 1 < x < 9 THEN", "' THEN' is missing before ' < 9 THEN'"),
    ("WHILE x > - 2", "a `-` stands without an operand before it"),
    ("WHILE x > -0", "a `-` stands before a 0"),
    ("WHILE x > -2 + 1", "' + 1' does not belong there"),
    ("WHILE -2 < x", "a `-` stands without an operand before it"),
])
def test_each_fault_of_a_line_of_pseudocode_is_named(line, problem):
    assert wdtpd(f"x = 5\n{line}\nOUTPUT x") == [f"program_fence: {line!r}: {problem}"]


JOINS = "a text joins only another text, by `+`"
BELONGS = "a text stands where none belongs"
PIECE = "a piece of a text is `S[e:]`, `S[:e]` or `S[e:e]`"
LETTERS = "texts compare by order only when they are single letters"
CONDITION = "a condition is one comparison, or some with `and`, `or` and `not`"
ONCE = ("a program reads its input in one way: with `int(input())` as the whole right side of "
        "lines outside every block or in a `while` alone, or once with `input().split()` or `input()`, "
        "outside every block")
INT = "int takes input(), or an item of the split input or the name of a loop over it"
PAIR_AT = "a pair is `(x, y)`, the whole right side of a line that gives one name a value"
DOUBLE = "a double assignment is `a, b = x, y`, with two names, outside every block"


def part(name: str) -> str:
    return (f"{name!r} is a part of the input, not a number: only int( … ) and a join of two items "
            "read it")


def pair(name: str) -> str:
    return f"{name!r} is a pair: only `{name}[0]` and `{name}[1]` read it"
NO_OUTPUT = "a way through the program ends without OUTPUT"


@pytest.mark.parametrize(("text", "line", "problem"), [
    ("x = 1", "x = 1", "the last line is not OUTPUT"),
    ("x = 1\nOUTPUT x\n", "OUTPUT x", "OUTPUT stands before the last line"),
    ("WHILE x < 3\n   x = 3\nOUTPUT x", "OUTPUT x", "it does not stand 3 spaces from the left"),
    ("WHILE x < 3\n   OUTPUT x", "   OUTPUT x", "a block is not closed by END WHILE"),
    ("WHILE x < 3\n   x = 3\n   END WHILE\nOUTPUT x", "   END WHILE", "it closes no block there"),
    ("WHILE x < 3\n   x = 3\nEND IF\nOUTPUT x", "END IF", "it closes no block there"),
    ("WHILE x < 3\nEND WHILE\nOUTPUT x", "END WHILE", "the block before it is empty"),
    ("WHILE x < 3\n  x = 3\nEND WHILE\nOUTPUT x", "  x = 3",
     "it does not stand 3 spaces from the left"),
    ("FOR k = 1 TO 3\n   x = 3\nNEXT j\nOUTPUT x", "NEXT j", "it closes no block there"),
    ("IF x > 3 THEN\n   x = 3\nELSE\n   x = 2\nELSE IF x > 2 THEN\n   x = 1\nEND IF\nOUTPUT x",
     "ELSE IF x > 2 THEN", "it closes no block there"),
    ("IF x > 3 THEN\nELSE IF x > 2 THEN\n   x = 1\nEND IF\nOUTPUT x", "ELSE IF x > 2 THEN",
     "the block before it is empty"),
    ("IF x > 3 THEN\n   x = 3\nELSE IF x > 2\n   x = 1\nEND IF\nOUTPUT x", "ELSE IF x > 2",
     "' THEN' is missing before ''"),
    ("IF x > 3 THEN\n   x = 3\nELSE IF x > ELSE\n   x = 1\nEND IF\nOUTPUT x", "ELSE IF x > ELSE",
     "'ELSE' is not a name that starts with a small letter"),
    ("IF x > 3 THEN\n   OUTPUT x\nEND IF", "IF x > 3 THEN", NO_OUTPUT),
    ("IF x > 3 THEN\n   OUTPUT x\nELSE\n   x = 3\nEND IF", "   x = 3", NO_OUTPUT),
    ("IF x > 3 THEN\n   OUTPUT x\nELSE IF x > 2 THEN\n   OUTPUT 3\nEND IF", "ELSE IF x > 2 THEN",
     NO_OUTPUT),
    ("IF x > 3 THEN\n   OUTPUT x\nELSE\n   OUTPUT 3\nEND IF\nOUTPUT x", "   OUTPUT x",
     "OUTPUT stands before the last line"),
    ("IF x > 3 THEN\n   OUTPUT x\n   x = 3\nEND IF\nOUTPUT x", "   OUTPUT x",
     "OUTPUT stands before the last line"),
    ("WHILE x > 3\n   OUTPUT x\nEND WHILE", "   OUTPUT x", "OUTPUT stands before the last line"),
    ("S = \"A\"\nOUTPUT S(1)", "OUTPUT S(1)", "'S' is a text in one place and an array in another"),
    ("INPUT S\nOUTPUT S + 1", "OUTPUT S + 1", "`+` stands between a number and a text"),
    ("IF x > 3 THEN\n   x = 3\nELSE\n   x = 2\nELSE\n   x = 1\nEND IF\nOUTPUT x", "ELSE",
     "it closes no block there"),
    ("INPUT n\nINPUT m\nOUTPUT n", "INPUT m", "INPUT stands once, outside every block"),
    ("WHILE x < 3\n   INPUT x\nEND WHILE\nOUTPUT x", "   INPUT x",
     "INPUT stands once, outside every block"),
    ("INPUT A(1)\nOUTPUT 1", "INPUT A(1)", "'A' is not a name that starts with a small letter"),
    ("A(1) = 4, B(2) = 5\nOUTPUT 1", "A(1) = 4, B(2) = 5", "the line fills more than one array"),
    ("A(2) = 4, A(3) = 5\nOUTPUT 1", "A(2) = 4, A(3) = 5",
     "the positions do not go up one by one from 0 or 1"),
    ("A(1) = 4, A(3) = 5\nOUTPUT 1", "A(1) = 4, A(3) = 5",
     "the positions do not go up one by one from 0 or 1"),
    ("A(1) = 4, A(2) = -5\nOUTPUT 1", "A(1) = 4, A(2) = -5",
     "', A(2) = -5' does not belong there"),
    ("A(1) = 4\nOUTPUT A(1, 2)", "OUTPUT A(1, 2)",
     "the array 'A' has one position in one place and two in another"),
])
def test_each_fault_between_lines_of_pseudocode_is_named(text, line, problem):
    assert wdtpd(text) == [f"program_fence: {line!r}: {problem}"]


def test_every_branch_of_a_last_if_may_end_with_output():
    text = """\
INPUT S, n
IF n > 3 THEN
   OUTPUT S
ELSE IF n > 2 THEN
   n = n / 2
   IF n < 1 THEN
      OUTPUT n
   ELSE
      OUTPUT 3
   END IF
ELSE
   OUTPUT S[0], 4
END IF"""
    assert wdtpd(text) == []
    assert programs.assigned_names(text, "wdtpd") == {"S", "n"}


# --- Python -------------------------------------------------------------------------------------------

PYTHON = """\
def f1(n, m):
    if n < 10:
        return m
    else:
        return f1(n // 10, m + 1) % 7


parts = input().split()
A = []
for piece in parts:
    A.append(int(piece))
B = [[1, 0], [A[0], len(parts)]]
for i in range(len(A) - 1, 0, -1):
    B[0][1] = B[0][1] + abs(A[i] * 3)
    A[i] = f1(i, 20)
while B[0][1] >= 5:
    B[0][1] = B[0][1] // 2
print(B[0][1], A[0])"""


def test_the_names_and_the_numbers_of_python():
    assert python(PYTHON) == []
    assert programs.assigned_names(PYTHON, "python") == {"f1", "n", "m", "parts", "A", "piece", "B",
                                                         "i"}
    assert numbers(PYTHON, "python")[:10] == ["10", "10", "1", "7", "1", "0", "0", "1", "0", "1"]
    assert "range(len(A) - , , -)" in programs.skeleton(PYTHON, "python")


TEXTS = """\
import math
S = input()
T = "MISSISSIPPI RIVER"
A = [[1, 2], [3, 4]]
n = -17
A[0][1] = -3
big = S[0]
code = S[:3] + T[n:] + T[1:n + 2] + "@"
code = code.upper()
for ch in S:
    if not (ch == "S" or ch != "I") and n >= 12345:
        code = code.replace("a", "") + ch.lower()
    elif "a" in code and S[1] >= big and big < "N":
        n = math.floor(n) + math.sqrt(n + 1)
for r in range(len(A[0])):
    n = n + len(S)
print(code, S[1:], n)"""


def test_texts_and_signed_numbers_of_python():
    assert python(TEXTS) == []
    assert numbers(TEXTS, "python")[:7] == ["MISSISSIPPI", "RIVER", "1", "2", "3", "4", "-17"]
    assert not {"12345", "17", "N", "S", "I"} & set(numbers(TEXTS, "python"))


@pytest.mark.parametrize(("line", "problem"), [
    ('y = x + "a"', JOINS), ('y = "a" * 3', JOINS), ('y = "a" - "b"', JOINS),
    ('y = "a" "b"', f"'\"a\" \"b\"' {WORDS}"),
    ('y = "a\\n"', f"{chr(39)}\"a\\\\n\"{chr(39)} {WORDS}"),
    ('y = "a  b"', f"'\"a  b\"' {WORDS}"),
    ('y = "1"', f"'\"1\"' {WORDS}"),
    ('y = r"a"', f"{chr(39)}r\"a\"{chr(39)} {WORDS}"),
    ('y = """a"""', f"{chr(39)}{chr(34) * 3}a{chr(34) * 3}{chr(39)} {WORDS}"),
    ('x = "a"', "'x' is a text in one place and none in another"),
    ("S = 3", "'S' is a text in one place and none in another"),
    ('y = ["a"]', "a list holds no text"),
    ('A.append("a")', "append puts a number or a list into a list"),
    ('S.append(1)', "append puts a number or a list into a list"),
    ('A[0] = "a"', "an item that gets a value is a number of a list"),
    ("S[0] = 3", "an item that gets a value is a number of a list"),
    ("y = S[0][0]", "a piece of a text has no items"),
    ("y = S[S]", BELONGS), ("y = S[S:]", BELONGS), ("y = abs(S)", BELONGS),
    ("y = S[:]", PIECE), ("y = S[0:4:2]", PIECE),
    ("y = S[-1]", "UnaryOp is not part of the language"),
    ("y = len(S[1:])", "len takes one name or an item of a list"),
    ("y = len(S[0])", "len takes one name or an item of a list"),
    ("y = S.title()", "Attribute is not part of the language"),
    ("y = x.upper()", "Attribute is not part of the language"),
    ('y = "a".upper()', "Attribute is not part of the language"),
    ("y = S.upper(1)", "S.upper( … ) does not take 1 arguments"),
    ('y = S.replace("a")', "S.replace( … ) does not take 1 arguments"),
    ('y = S.replace("a", 3)', "replace takes two texts"),
    ("y = math.floor(x + 1)", "math.floor takes one name"),
    ("y = math.ceil(x)", "Attribute is not part of the language"),
    ("y = math.pi", "Attribute is not part of the language"),
    ("y = math.sqrt(S)", BELONGS),
    ("y = math.sqrt(x, 2)", "math.sqrt( … ) does not take 2 arguments"),
    ("math = 3", "'math' is not a name for a value"),
    ("y = - 3", f"'- 3' {NUMBER}"),
    ("y = -123456", f"'-123456' {NUMBER}"),
    ("y = (-3)", "UnaryOp is not part of the language"),
    ("y = [-3]", "UnaryOp is not part of the language"),
    ("y = input() + S", ONCE),
])
def test_each_fault_of_a_text_of_python_is_named(line, problem):
    text = f'import math\nx = 5\nS = "CAT"\nA = [1]\n{line}\nprint(x)'
    assert python(text) == [f"program_fence: {line!r}: {problem}"]


@pytest.mark.parametrize(("line", "problem"), [
    ("while S == 3:", "a comparison is between a text and something else"),
    ("while x in S:", "`in` stands between two texts"),
    ('while "a" not in S:', "NotIn is not part of the language"),
    ('while S[0] < "AB":', LETTERS), ("while S[1:] > S:", LETTERS), ('while S[0] < "n":', LETTERS),
    ("while S:", CONDITION), ("while x < 3 or S:", CONDITION),
    ("for S in range(3):", "'S' is a text in one place and none in another"),
    ("for x in S:", "'x' is a text in one place and none in another"),
])
def test_each_fault_of_a_block_with_texts_is_named(line, problem):
    text = f'x = 5\nS = "CAT"\n{line}\n    y = 1\nprint(x)'
    assert python(text) == [f"program_fence: {line!r}: {problem}"]


@pytest.mark.parametrize(("line", "problem"), [
    ("x = 1.5", f"'1.5' {NUMBER}"),
    ("x = 1e3", f"'1e3' {NUMBER}"),
    ("x = 3j", f"'3j' {NUMBER}"),
    ("x = 0x10", f"'0x10' {NUMBER}"),
    ("x = 1_000", f"'1_000' {NUMBER}"),
    ("x = 00", f"'00' {NUMBER}"),
    ("x = 123456", f"'123456' {NUMBER}"),
    ("x = True", f"'True' {NUMBER}"),
    ("x = False", f"'False' {NUMBER}"),
    ("x = None", f"'None' {NUMBER}"),
    ("x = 'a'", f"\"'a'\" {WORDS}"),
    ("x = f'{x}'", "JoinedStr is not part of the language"),
    ("x = 07", "it is not Python"),
    ("x = -0", "a `-` stands before a 0"),
    ("x = -3 + 1", "UnaryOp is not part of the language"),
    ("x = -x", "UnaryOp is not part of the language"),
    ("x = +3", "UnaryOp is not part of the language"),
    ("x = x - -3", "UnaryOp is not part of the language"),
    ("x = 3 / 2", "Div is not part of the language"),
    ("x = 3 ** 2", "Pow is not part of the language"),
    ("x = x & 1", "BitAnd is not part of the language"),
    ("x = x < 3", "Compare is not part of the language"),
    ("x = 1 if x < 3 else 2", "IfExp is not part of the language"),
    ("x = x < 3 and x > 1", "BoolOp is not part of the language"),
    ("x = (1, 2)", "'x' is a pair in one place and none in another"),
    ("y = 1, 2", PAIR_AT),
    ("y = (1), (2)", PAIR_AT),
    ("y = (1, 2, 3)", PAIR_AT),
    ("y = ()", PAIR_AT),
    ("A[0] = (1, 2)", PAIR_AT),
    ("y = (1, -2)", "UnaryOp is not part of the language"),
    ("y = (1, (2, 3))", "Tuple is not part of the language"),
    ("y = (1, [2])", "List is not part of the language"),
    ('y = (1, "a")', BELONGS),
    ("y = [(1, 2)]", "Tuple is not part of the language"),
    ("A.append((1, 2))", "Tuple is not part of the language"),
    ("y = abs((1, 2))", "Tuple is not part of the language"),
    ("x = {1: 2}", "Dict is not part of the language"),
    ("x = [i for i in A]", "ListComp is not part of the language"),
    ("x = lambda: 1", "Lambda is not part of the language"),
    ("x = [0] * 7", "List is not part of the language"),
    ("x = A[0:2]", "Slice is not part of the language"),
    ("x = A[-1]", "UnaryOp is not part of the language"),
    ("x = A[0][0][0]", "an item is `A[…]` or `A[…][…]` of a name"),
    ("x = A.size", "Attribute is not part of the language"),
    ("x = A.pop()", "Attribute is not part of the language"),
    ("x = (y := 3)", "NamedExpr is not part of the language"),
    ("x += 1", "AugAssign is not part of the language"),
    ("x: int = 1", "AnnAssign is not part of the language"),
    ("x = y = 1", "a line gives a value to one name or item"),
    ("a, a = 1, 2", DOUBLE), ("a, b, c = 1, 2, 3", DOUBLE), ("a, b = 1, 2, 3", DOUBLE),
    ("a, b = x", DOUBLE), ("a, A[0] = 1, 2", DOUBLE), ("a, b = (1, 2)", DOUBLE),
    ("(a, b) = 1, 2", DOUBLE), ("a, b = input().split()", DOUBLE),
    ("[a, b] = 1, 2", PAIR_AT),
    ("a, b = c, d = 1, 2", "a line gives a value to one name or item"),
    ('a, b = 1, "a"', BELONGS),
    ("a, b = 1, -2", "UnaryOp is not part of the language"),
    ("a, b = 1, (2, 3)", "Tuple is not part of the language"),
    ("a, len = 1, 2", "'len' is not a name for a value"),
    ("a, b = int(input()), 2", ONCE),
    ("len = 3", "'len' is not a name for a value"),
    ("é = 3", "it has a sign that is not ASCII"),
    ("\uff41 = 3", "it has a sign that is not ASCII"),
    ("x = print", "'print' is not a name of a value there"),
    ("x = max(1, 2)", "'max' is not a function of the language there"),
    ("x = eval(x)", "'eval' is not a function of the language there"),
    ("x = range(3)", "'range' is not a function of the language there"),
    ("x = len([1, 2])", "len takes one name or an item of a list"),
    ("x = len(obj=A)", "len takes one name or an item of a list"),
    ("x = abs(1, 2)", "abs( … ) does not take 2 arguments"),
    ("x = abs(x=1)", "a keyword argument is not part of the language"),
    ("x = abs(*A)", "Starred is not part of the language"),
    ("x = int(x)", INT),
    ("x = int(3)", INT),
    ("x = input()", "'x' is a text in one place and none in another"),
    ("A.append(1, 2)", "append takes one value"),
    ("A[0].append(1)", "Call is not part of the language"),
    ("A.sort()", "Call is not part of the language"),
    ("abs(x)", "Call is not part of the language"),
    ("print(x)", "print stands before the last line"),
    ("import os", "Import is not part of the language"),
    ("pass", "Pass is not part of the language"),
    ("del x", "Delete is not part of the language"),
    ("return 3", "Return is not part of the language"),
    ("x = 1  # one", "a comment is not part of the language"),
    ("x = 1; y = 2", "a `;` is not part of the language"),
    ("x = 1 +", "it is not Python"),
])
def test_each_fault_of_a_line_of_python_is_named(line, problem):
    assert python(f"x = 5\n{line}\nprint(x)") == [f"program_fence: {line!r}: {problem}"]


@pytest.mark.parametrize(("line", "problem"), [
    ("while x:", CONDITION),
    ("while True:", CONDITION),
    ("while not x:", CONDITION),
    ("while x < 3 and x:", CONDITION),
    ("while 1 < x < 3:", "a condition is one comparison, not a chain"),
    ("while x is not 3:", "IsNot is not part of the language"),
    ("while x in A:", "`in` stands between two texts"),
    ("while x is 3:", "Is is not part of the language"),
    ("while x > -3:", "UnaryOp is not part of the language"),
    ("for i in [1, 2]:", "a `for` goes through a range( … ) or a name"),
    ("for i in A[0]:", "a `for` goes through a range( … ) or a name"),
    ("for i, j in A:", "Tuple is not part of the language"),
    ("for i in range():", "range( … ) does not take 0 arguments"),
    ("for i in range(1, 2, 3, 4):", "range( … ) does not take 4 arguments"),
    ("for i in range(1, 9, step=2):", "a keyword argument is not part of the language"),
    ("for i in range(1, 9, 0):", "a step is not 0"),
    ("for i in range(1, 9, -0):", "a step is not 0"),
    ("for i in range(9, -1, -1):", "UnaryOp is not part of the language"),
    ("for i in range(9, 1, -x):", "UnaryOp is not part of the language"),
    ("with x:", "With is not part of the language"),
    ("class C:", "ClassDef is not part of the language"),
    ("def f(n):", "a function stands once, before every other line"),
])
def test_each_fault_of_a_block_of_python_is_named(line, problem):
    assert python(f"x = 5\n{line}\n    x = 6\nprint(x)") == [f"program_fence: {line!r}: {problem}"]


@pytest.mark.parametrize(("head", "problem"), [
    ("def f(n=1):", "a function has plain parameters and nothing else"),
    ("def f(*n):", "a function has plain parameters and nothing else"),
    ("def f(**n):", "a function has plain parameters and nothing else"),
    ("def f(n, *, m):", "a function has plain parameters and nothing else"),
    ("def f(n, /):", "a function has plain parameters and nothing else"),
    ("def f(n: int):", "a function has plain parameters and nothing else"),
    ("def f(n) -> int:", "a function has plain parameters and nothing else"),
    ("def f():", "a function has plain parameters and nothing else"),
    ("@g\ndef f(n):", "a function has plain parameters and nothing else"),
    ("def f(n, n):", "a function has one parameter twice"),
    ("def f(f):", "'f' is not a name for a value"),
    ("def len(n):", "'len' is not a name for a value"),
    ("async def f(n):", "AsyncFunctionDef is not part of the language"),
])
def test_a_function_has_plain_parameters(head, problem):
    line = head.split("\n")[-1]
    assert python(f"{head}\n    return 1\nprint(3)") == [f"program_fence: {line!r}: {problem}"]


@pytest.mark.parametrize(("body", "line", "problem"), [
    ("x = 1", "    x = 1", "Assign is not part of the language"),
    ("return", "    return", "Return is not part of the language"),
    ("return x", "    return x", "'x' is not a name of a value there"),
    ("return f", "    return f", "'f' is not a name of a value there"),
    ("return f(n, 1)", "    return f(n, 1)", "f( … ) does not take 2 arguments"),
    ("return f(n=1)", "    return f(n=1)", "a keyword argument is not part of the language"),
    ("if n < 3:\n        return 1", "def f(n):", "the function can end without `return`"),
])
def test_each_fault_of_a_functions_body_is_named(body, line, problem):
    assert python(f"def f(n):\n    {body}\nx = 1\nprint(f(3))") == [
        f"program_fence: {line!r}: {problem}"]


@pytest.mark.parametrize(("text", "line", "problem"), [
    ("x = 1", "x = 1", "the last line is not print( … )"),
    ("", "", "the last line is not print( … )"),
    ("x = 1\nprint()", "print()", "print( … ) does not take 0 arguments"),
    ("print(1, sep=2)", "print(1, sep=2)", "a keyword argument is not part of the language"),
    ("for i in range(3):\n    x = i\nelse:\n    x = 2\nprint(x)", "for i in range(3):",
     "a loop has no `else`"),
    ("x = 1\nif x < 3:\n    x = 3\nelif x:\n    x = 4\nprint(x)", "elif x:", CONDITION),
    ("x = 1\nimport math\nprint(x)", "import math", "Import is not part of the language"),
    ("import math as m\nprint(1)", "import math as m", "Import is not part of the language"),
    ("import random\nprint(1)", "import random", "Import is not part of the language"),
    ("x = 4\nprint(math.sqrt(x))", "print(math.sqrt(x))", "Attribute is not part of the language"),
    ("S = input()\nT = input()\nprint(S)", "T = input()", ONCE),
    ("while 1 < 2:\n    S = input()\nprint(1)", "    S = input()", ONCE),
    ("def f(n):\n    return \"a\"\nprint(1)", "    return \"a\"", BELONGS),
    ("x = 1 + \\\n    2\nprint(x)", "x = 1 + \\", "a `\\` is not part of the language"),
    ("x = int(input()) + 1\nprint(x)", "x = int(input()) + 1", ONCE),
    ("x = int(input())\nS = input()\nprint(x)", "S = input()", ONCE),
    ("x = int(input())\np = input().split()\nprint(x)", "p = input().split()", ONCE),
    ("p = input().split()\nx = int(input())\nprint(x)", "x = int(input())", ONCE),
    ("line = input()\np = line.split()\nx = int(input())\nprint(x)", "x = int(input())", ONCE),
    ("p = input().split()\nq = input().split()\nprint(1)", "q = input().split()", ONCE),
    ("if 1 < 2:\n    x = int(input())\nprint(1)", "    x = int(input())", ONCE),
    ("for i in range(3):\n    x = int(input())\nprint(1)", "    x = int(input())", ONCE),
    ("while 1 < 2:\n    if 1 < 2:\n        x = int(input())\nprint(1)",
     "        x = int(input())", ONCE),
    ("for i in range(3):\n    while 1 < 2:\n        x = int(input())\nprint(1)",
     "        x = int(input())", ONCE),
    ("def f(n):\n    return int(input())\nprint(1)", "    return int(input())", ONCE),
    ("A = [0]\nA[0] = int(input())\nprint(1)", "A[0] = int(input())", ONCE),
    ("x = 0\nwhile int(input()) > 0:\n    x = 1\nprint(x)", "while int(input()) > 0:", ONCE),
    ("while 1 < 2:\n    for q in input().split():\n        x = int(q)\nprint(1)",
     "    for q in input().split():", ONCE),
    ("for q in input():\n    x = 1\nprint(1)", "for q in input():",
     "a `for` goes through a range( … ) or a name"),
    ("for q in input().split(1):\n    x = 1\nprint(1)", "for q in input().split(1):",
     "a `for` goes through a range( … ) or a name"),
    ("line = input()\nwhile 1 < 2:\n    p = line.split()\nprint(1)", "    p = line.split()", ONCE),
    ("line = input()\np = line.split()\nprint(line[0])", "line = input()",
     "'line' is split, and it is used for something else too"),
    ("line = input()\np = line.split()\nq = line.split()\nprint(1)", "line = input()",
     "'line' is split, and it is used for something else too"),
    ("line = input()\nx = len(line.split())\nprint(x)", "x = len(line.split())",
     "len takes one name or an item of a list"),
    ("line = input()\np = line.split(1)\nprint(1)", "p = line.split(1)",
     "Attribute is not part of the language"),
    ('S = "CAT"\np = S.split()\nprint(1)', "p = S.split()",
     "Attribute is not part of the language"),
    ("p = input().split()\nfor q in p:\n    x = q + 1\nprint(x)", "    x = q + 1", part("q")),
    ("p = input().split()\nfor q in p:\n    x = int(q)\nfor q in range(3):\n    x = int(q)\nprint(x)",
     "    x = int(q)", INT),
])
def test_each_fault_between_lines_of_python_is_named(text, line, problem):
    assert python(text) == [f"program_fence: {line!r}: {problem}"]


@pytest.mark.parametrize("source", ["p = input().split()", "line = input()\np = line.split()"])
@pytest.mark.parametrize(("line", "problem"), [
    ("print(p[0])", part("p")), ("print(p)", part("p")),
    ("x = p[0]", part("p")), ("x = p[0] * 2", part("p")), ("x = p[0] + 2", part("p")),
    ("x = p[0] + p[1] + p[2]", part("p")), ("x = (p[0] + p[1]) * 2", part("p")),
    ('x = p[0] + "A"', part("p")), ("x = abs(p[0] + p[1])", part("p")),
    ("x = p[0] + p[i]", part("p")), ("x = p[0] - p[1]", part("p")),
    ("x, y = p[0] + p[1], 2", part("p")), ("x = (p[0], 1)", part("p")),
    ("A[0] = p[0] + p[1]", "an item that gets a value is a number of a list"),
    ("p[0] = 3", part("p")), ("x = len(p[0])", part("p")), ("x = int(p)", INT),
    ("x = int(p[i])", INT), ("x = int(p[i + 1])", INT), ("x = int(p[0][0])", INT),
    ("x = int(p[0:1])", INT), ("x = int(p[-1])", INT), ("x = int(p[0] + p[1])", INT),
    ("x = int(A[0])", INT), ("x = int(p[00])", f"'00' {NUMBER}"),
])
def test_an_item_of_the_split_input_has_two_places(source, line, problem):
    text = f"A = [1]\ni = 0\n{source}\n{line}"
    text += "" if line.startswith("print") else "\nprint(1)"
    assert python(text) == [f"program_fence: {line!r}: {problem}"]


@pytest.mark.parametrize(("line", "problem"), [
    ("print(last)", pair("last")), ("x = len(last)", pair("last")),
    ("x = len(last[0])", pair("last")), ("x = last", pair("last")),
    ("x = last[2]", pair("last")), ("x = last[i]", pair("last")), ("x = last[-1]", pair("last")),
    ("x = last[0:1]", pair("last")), ("x = last[True]", pair("last")),
    ("x = last[0][0]", pair("last")), ("x = last + last", pair("last")),
    ("x = [last]", pair("last")), ("x = (last, 1)", pair("last")), ("x = f(last)", pair("last")),
    ("A.append(last)", pair("last")), ("last.append(1)", pair("last")),
    ("last[0] = 5", "an item that gets a value is a number of a list"),
    ("last = 5", "'last' is a pair in one place and none in another"),
    ('last = "A"', "'last' is a pair in one place and none in another"),
    ("S = (1, 2)", "'S' is a pair in one place and none in another"),
    ("a, last = 1, 2", "'last' is a pair in one place and none in another"),
    ("a, b = last", DOUBLE),
])
def test_a_pair_is_read_by_its_two_numbers_alone(line, problem):
    text = f'def f(n):\n    return n\nA = [1]\nS = "CAT"\ni = 0\nlast = (0, 0)\n{line}'
    text += "" if line.startswith("print") else "\nprint(1)"
    assert python(text) == [f"program_fence: {line!r}: {problem}"]


@pytest.mark.parametrize(("line", "problem"), [
    ("while last == last:", pair("last")), ("for x in last:", pair("last")),
    ("for last in range(3):", "'last' is a pair in one place and none in another"),
    ("if last:", CONDITION),
])
def test_no_block_takes_a_pair_whole(line, problem):
    assert python(f"last = (0, 0)\n{line}\n    y = 1\nprint(1)") == [
        f"program_fence: {line!r}: {problem}"]


@pytest.mark.parametrize("block", ["for i in range(x):", "while i < 3:", "if i < 3:"])
@pytest.mark.parametrize("line", ["x, i = i, x", "x, y = 1, 2"])
def test_a_double_assignment_stands_outside_every_block(block, line):
    assert python(f"x = 5\ni = 0\n{block}\n    {line}\nprint(1)") == [
        f"program_fence: {'    ' + line!r}: {DOUBLE}"]


@pytest.mark.parametrize("text", [
    "a = 1\nb = 2\na, b = b, b + a\nprint(a, b)",
    "a, b = (1 + 2) * 3, (4)\nprint(a, b)",
    "for i in range(3):\n    x = i\nx, i = 1, 2\nprint(x, i)",
    "for i in range(3):\n    x = i\ni, x = 1, 2\nprint(x, i)",
    "last = (0, 0)\nfor i in range(last[1] + 3):\n    last_ = (i + 1, last[0])\nprint(last[0])",
    "last = ((1 + 2) * 3, (4))\na, b = last[1], last[0]\nprint(a, abs(last[0]))",
    "p = input().split()\nx = p[0] + p[12]\ny = int(p[0]) * int(p[1]) + len(p)\nprint(x, y, x[0])",
    "for q in input().split():\n    x = int(q)\nprint(1)",
    "line = input()\nfor q in line.split():\n    x = int(q)\nprint(1)",
    "x = 0\nwhile x < 3:\n    while x < 2:\n        x = int(input())\nprint(x)",
])
def test_the_new_forms_of_unit_00_parse(text):
    assert python(text) == []


def test_a_name_with_a_new_value_is_the_split_input_no_more():
    text = "p = input().split()\nfor p in range(3):\n    x = int(p[0])\nprint(1)"
    assert python(text) == [f"program_fence: '    x = int(p[0])': {INT}"]


READ = "x = int(input())"


@pytest.mark.parametrize(("text", "right", "wrong"), [
    (f"{READ}\nprint(x)", ["7", "0"], ["", "7\n8", "7 8", "7\n", "CAT"]),
    (f"{READ}\ny = int(input())\nz = int(input())\nprint(x)", ["7\n8\n9"],
     ["7\n8", "7\n8\n9\n1", "7 8 9", "7\n8\n09", "7\n\n9", "7\n8 \n9", "7\n-8\n9",
      "7\n123456\n9"]),
    (f"{READ}\nwhile x > 0:\n    {READ}\nprint(x)", ["0", "5\n1\n2\n9\n0"],
     ["", "5 0", "5\n\n0", "5\nA", "5\n0\n"]),
    ("p = input().split()\nprint(1)", ["7", "7 8"], ["7\n8", "7  8", "7 A", " 7"]),
    ("line = input()\np = line.split()\nprint(1)", ["7", "7 8"], ["7\n8", "CAT"]),
    ("for q in input().split():\n    x = 1\nprint(1)", ["7", "7 8"], ["7\n8", "CAT"]),
    ("S = input()\nprint(S)", ["CAT", "Cat"], ["7", "CAT DOG", "CAT\nDOG"]),
])
def test_the_program_decides_the_form_of_its_input(text, right, wrong):
    wanted = programs.GRAMMARS["python"].wanted_input(text)
    assert [given for given in right + wrong if wanted.fullmatch(given)] == right


# --- counted loops ------------------------------------------------------------------------------------


@pytest.mark.parametrize(("language", "text", "line", "problem"), [
    ("wdtpd", "FOR k = 1 TO n\n   n = 3\nNEXT k", "   n = 3",
     "'n' changes the bounds of the loop 'FOR k = 1 TO n'"),
    ("wdtpd", "FOR k = 1 TO 9 STEP n\n   FOR n = 1 TO 2\n      x = 3\n   NEXT n\nNEXT k",
     "   FOR n = 1 TO 2", "'n' changes the bounds of the loop 'FOR k = 1 TO 9 STEP n'"),
    ("wdtpd", "FOR k = 1 TO 9\n   k = k + 1\nNEXT k", "   k = k + 1",
     "the counter 'k' changes inside its loop"),
    ("wdtpd", "k = 1\nFOR k = k TO 9\n   x = k\nNEXT k", "FOR k = k TO 9",
     "the counter 'k' is in the loop's own bounds"),
    ("wdtpd", "FOR k = 1 TO 9\n   x = 1\nNEXT k\nx = k", "x = k",
     "the counter 'k' is read after its loop"),
    ("wdtpd", "k = 0\nFOR j = 1 TO 9\n   x = k\n   FOR k = 1 TO 3\n      y = k\n   NEXT k\nNEXT j",
     "   x = k", "the counter 'k' is read after its loop"),  # on the second pass
    ("wdtpd", "k = 0\nWHILE k < 9\n   FOR k = 1 TO 3\n      y = k\n   NEXT k\nEND WHILE",
     "WHILE k < 9", "the counter 'k' is read after its loop"),
    ("wdtpd", "FOR k = 1 TO 9\n   x = 1\nNEXT k\nIF x > 3 THEN\n   k = 1\nEND IF\nx = k", "x = k",
     "the counter 'k' is read after its loop"),  # it has a new value on one way only
    ("python", "A = [1]\nfor v in A:\n    A.append(v)", "    A.append(v)",
     "'A' changes the bounds of the loop 'for v in A:'"),
    ("python", "A = [1]\nfor i in range(len(A)):\n    A.append(i)", "    A.append(i)",
     "'A' changes the bounds of the loop 'for i in range(len(A)):'"),
    ("python", "A = [1]\nfor i in range(len(A)):\n    A = [2]", "    A = [2]",
     "'A' changes the bounds of the loop 'for i in range(len(A)):'"),
    ("python", "A = [[1]]\nfor i in range(len(A[0])):\n    A.append(1)", "    A.append(1)",
     "'A' changes the bounds of the loop 'for i in range(len(A[0])):'"),
    ("wdtpd", 'S = "CAT"\nFOR k = 1 TO len(S)\n   S = S + S[0]\nNEXT k', "   S = S + S[0]",
     "'S' changes the bounds of the loop 'FOR k = 1 TO len(S)'"),
    ("wdtpd",
     ("FOR k = 1 TO 9\n   x = 1\nNEXT k\n"
      "IF x > 3 THEN\n   x = 1\nELSE IF k > 3 THEN\n   y = 2\nEND IF"),
     "ELSE IF k > 3 THEN", "the counter 'k' is read after its loop"),
    ("python", "for i in range(3):\n    x = i\ny = i", "y = i",
     "the counter 'i' is read after its loop"),
    ("python", "for i in range(3):\n    x = i\nx, y = i, 2", "x, y = i, 2",
     "the counter 'i' is read after its loop"),
    ("python", "last = (3, 4)\nfor i in range(last[0]):\n    last = (i, 1)", "    last = (i, 1)",
     "'last' changes the bounds of the loop 'for i in range(last[0]):'"),
])
def test_a_counted_loop_keeps_its_bounds_and_its_counter(language, text, line, problem):
    last = "\nOUTPUT 1" if language == "wdtpd" else "\nprint(1)"
    assert programs.grammar_problems(text + last, language) == [f"program_fence: {line!r}: {problem}"]


@pytest.mark.parametrize("text", [
    "a = 1\nb = 9\nWHILE a < b\n   a = a * 2\n   b = b - a\nEND WHILE",  # a while loop is free
    "FOR k = 1 TO 9\n   x = k\nNEXT k\nFOR k = 2 TO 4\n   x = k\nNEXT k",
    "FOR k = 1 TO 9\n   x = k\nNEXT k\nk = 3\nx = k",
    "FOR k = 1 TO 9\n   x = k\nNEXT k\nIF x > 3 THEN\n   k = 1\nELSE\n   k = 2\nEND IF\nx = k",
    "A(1) = 3\nFOR k = 1 TO A(1)\n   A(1) = k\nNEXT k",  # an item, not a name
])
def test_what_a_loop_may_do(text):
    assert wdtpd(f"{text}\nOUTPUT 1") == []


# --- the input and the slots --------------------------------------------------------------------------

READS = "```text\nINPUT n\nx = n * 13 - 4\nWHILE x > -20\n   x = x - 7\nEND WHILE\nOUTPUT x\n```"
NOTHING = "```text\nd1 = 13\nOUTPUT d1\n```"
ONE = "```python\nn = int(input())\nwhile n < 13:\n    n = n * 7\nprint(n)\n```"
LINES = "```python\nn = int(input())\nwhile n > 13:\n    n = int(input())\nprint(n)\n```"
MANY = "```python\np = input().split()\nt = 0\nfor q in p:\n    t = t + int(q) * 13\nprint(t)\n```"
NONE = "**Input.** None: the program reads no input."
ABOVE = "**Input.** None: the array is given above."
TWO = "```text\nINPUT n, S\nOUTPUT n + 13, S\n```"
WORD = "```python\nS = input()\nprint(S[13])\n```"


def shown(numbers_: str) -> str:
    return f"**Input**\n\n```text\n{numbers_}\n```"


def item(tmp_path, source: str, language: str, *slots: tuple, value: str = "9", **changes):
    """A build whose slots are `(text, name, mark)`: the first `text` at or after `mark`. The pattern
    takes any text, so the fence's own rules must refuse a value."""
    source = f"Trace the 65 steps.\n\n{source}\n\nWhat is printed?"
    bind = []
    for text, name, mark in slots:
        at = source.count(text, 0, source.index(text, source.index(mark))) + 1
        bind.append({"text": text, "as": name, "at": [at], "pattern": r"[\s\S]{1,16}",
                     "keep": [n for n in range(1, source.count(text) + 1) if n != at]})
    example = {name: text for text, name, _mark in slots}
    sample = changes.pop("sample", repr(dict.fromkeys(example, value)))
    code = family(sample, f"'ok' if values == {example!r} else 'bad'", boundaries=f"[{example!r}]")
    changes = {"program_fence": language, "canonical": "ok", "answer_pattern": "ok|bad",
               "lexicon": NO_LEXICON, **changes}
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("tools.variants.spec.pattern_problem", lambda pattern: None)
        return build(tmp_path, code, statement=source, bind=bind, example=example, **changes)


@pytest.mark.parametrize(("source", "language", "given", "unit"), [
    (f"{READS}\n\n**Input.** `n = 7`", "wdtpd", ("7", "given", "`n ="), "unit-06-wdtpd-looping"),
    (f"{ONE}\n\n{shown('40721')}", "python", ("40721", "given", "**Input"), "unit-06-wdtpd-looping"),
    (f"{MANY}\n\n{shown('3 1 42')}", "python", ("42", "given", "**Input"), "unit-10-wdtpd-arrays"),
    (f"{LINES}\n\n{shown(chr(10).join(('30', '42', '0')))}", "python", ("42", "given", "**Input"),
     FOUNDATIONS),
    (f"{TWO}\n\n**Input.** `n = -7`, `S = \"CAT\"`", "wdtpd", ("-7", "given", "n = -7"),
     "unit-03-wdtpd-branching"),
])
def test_the_numbers_of_a_program_and_its_input_vary(tmp_path, source, language, given, unit):
    sample = "{'given': str(10000 + draw.below(90000)), 'k': str(20 + draw.below(9000))}"
    made, problems = item(tmp_path, source, language, given, ("13", "k", "13"), sample=sample,
                          lexicon=LEXICON.for_unit(unit))
    assert problems == [] and len(made.variants) == 9
    for variant in made.variants:
        k, new = variant.values["k"], variant.values["given"]
        wanted = new.join(source.replace("13", k).rsplit(given[0], 1))
        assert variant.statement_md == f"Trace the 65 steps.\n\n{wanted}\n\nWhat is printed?"


MISSING = "the program reads input, and the statement does not show it once"
FIVE = ("is not what the program reads, in whole numbers of up to 5 digits and words of up to 15 "
        "letters")


@pytest.mark.parametrize(("source", "language", "message"), [
    (READS, "wdtpd", MISSING),
    (f"{READS}\n\n{NONE}", "wdtpd", MISSING),
    (f"{READS}\n\n**Input.** `n = 7`\n\n**Input.** `n = 8`", "wdtpd", MISSING),
    (f"{READS}\n\n**Input.** `n = 7`.", "wdtpd", MISSING),
    (f"{READS}\n\n**Input.** ` n = 7 `", "wdtpd", MISSING),
    (f"{READS}\n\n**Input:** `n = 7`", "wdtpd", MISSING),
    (f"{READS}\n\n- **Input.** `n = 7`", "wdtpd", MISSING),
    (f"**Input.** `n = 7`\n\n{READS}", "wdtpd", "an input before the program"),
    (f"{READS}\n\n{shown('7')}", "wdtpd", "the statement has 2 fences, not one"),
    (f"{READS}\n\n**Input.** `m = 7`", "wdtpd", f"the input 'm = 7' {FIVE}"),
    (f"{READS}\n\n**Input.** `n = -0`", "wdtpd", f"the input 'n = -0' {FIVE}"),
    (f"{READS}\n\n**Input.** `n = - 7`", "wdtpd", f"the input 'n = - 7' {FIVE}"),
    (f"{READS}\n\n**Input.** `n = \"A\"`", "wdtpd", f"the input 'n = \"A\"' {FIVE}"),
    (f"{TWO}\n\n**Input.** `n = 7`", "wdtpd", f"the input 'n = 7' {FIVE}"),
    (f"{TWO}\n\n**Input.** `S = \"A\"`, `n = 7`", "wdtpd", f"the input 'S = \"A\", n = 7' {FIVE}"),
    (f"{TWO}\n\n**Input.** `n = 7`, `S = \"A\"`, `m = 7`", "wdtpd",
     f"the input 'n = 7, S = \"A\", m = 7' {FIVE}"),
    (f"{TWO}\n\n**Input.** `n = 7`, `S = A`", "wdtpd", f"the input 'n = 7, S = A' {FIVE}"),
    (f"{TWO}\n\n**Input.** `n = 7`, `S = \"Cat\"`", "wdtpd",
     f"the input 'n = 7, S = \"Cat\"' {FIVE}"),
    (f"{TWO}\n\n**Input.** `n = 7`, `S = \"A B\"`", "wdtpd",
     f"the input 'n = 7, S = \"A B\"' {FIVE}"),
    (f"{TWO}\n\n**Input.** `n = 7`, `S = \"{'A' * 16}\"`", "wdtpd", FIVE),
    (f"{TWO}\n\n**Input.** `n = 7, S = \"A\"`", "wdtpd", MISSING),
    (f"{TWO}\n\n**Input.** `n = 7` and `S = \"A\"`", "wdtpd", MISSING),
    (f"{TWO}\n\n**Input.** `n = 7`,\n`S = \"A\"`", "wdtpd", MISSING),
    (f"{WORD}\n\n{shown('7')}", "python", f"the input '7' {FIVE}"),
    (f"{WORD}\n\n{shown('CAT DOG')}", "python", f"the input 'CAT DOG' {FIVE}"),
    (f"{WORD}\n\n{shown('cat')}", "python", f"the input 'cat' {FIVE}"),
    (f"{WORD}\n\n{shown('CaT')}", "python", f"the input 'CaT' {FIVE}"),
    (f"{WORD}\n\n{shown('A' * 16)}", "python", FIVE),
    (f"{ONE}\n\n{shown('CAT')}", "python", f"the input 'CAT' {FIVE}"),
    (f"{NOTHING}\n\n{ABOVE}", "wdtpd", "the program reads no input, and the statement shows"),
    (f"{READS}\n\n{ABOVE}", "wdtpd", MISSING),
    (f"{READS}\n\n**Input.** `n = 7 8`", "wdtpd", f"the input 'n = 7 8' {FIVE}"),
    (f"{READS}\n\n**Input.** `n = 123456`", "wdtpd", f"the input 'n = 123456' {FIVE}"),
    (f"{NOTHING}\n\n**Input.** `n = 7`", "wdtpd", "the program reads no input"),
    (f"{NOTHING}\n\n{shown('7')}", "wdtpd", "the statement has 2 fences, not one"),
    (ONE, "python", MISSING),
    (f"{ONE}\n\n**Input.** `n = 7`", "python", MISSING),
    (f"{ONE}\n\n{shown('7')}\n\n{shown('8')}", "python", MISSING),
    (f"{ONE}\n\n{shown('7')}\n\n**Input.** `n = 7`", "python", MISSING),
    (f"{shown('7')}\n\n{ONE}", "python", "an input before the program"),
    (f"{ONE}\n\n{shown('7 8')}", "python", f"the input '7 8' {FIVE}"),
    (f"{ONE}\n\n{shown('')}", "python", f"the input '' {FIVE}"),
    (f"{ONE}\n\n{shown('123456')}", "python", f"the input '123456' {FIVE}"),
    (f"{MANY}\n\n{shown('7  8')}", "python", f"the input '7  8' {FIVE}"),
    (f"{MANY}\n\n{shown('7 08')}", "python", f"the input '7 08' {FIVE}"),
    (f"{MANY}\n\n{shown(chr(10).join('78'))}", "python", FIVE),
    (f"{ONE}\n\n{shown(chr(10).join('78'))}", "python", FIVE),
    (f"{LINES}\n\n{shown('7 8')}", "python", f"the input '7 8' {FIVE}"),
    (f"{LINES}\n\n{shown('7' + chr(10) * 2 + '8')}", "python", FIVE),
    (f"```python\nprint(13)\n```\n\n{shown('7')}", "python", "the program reads no input"),
    ("```python\nprint(13)\n```\n\n**Input.** `n = 7`", "python", "the program reads no input"),
])
def test_a_statement_shows_the_input_that_its_program_reads(tmp_path, source, language, message):
    made, problems = item(tmp_path, source, language, ("13", "k", "13"))
    assert made is None and message in problems[0]


@pytest.mark.parametrize("source", [NOTHING, f"{NOTHING}\n\n{NONE}"])
def test_a_program_without_input_may_say_so(tmp_path, source):
    sample = "{'k': str(20 + draw.below(9000))}"
    made, problems = item(tmp_path, source, "wdtpd", ("13", "k", "13"), sample=sample)
    assert problems == [] and len(made.variants) == 9


def read_again(tmp_path, source, language, slot, value, message, **changes):
    made, problems = item(tmp_path, source, language, (slot, "v", slot), value=value, **changes)
    assert made is None and message in only(problems), problems


def test_a_try_it_shows_its_input_with_a_colon(tmp_path):
    sample = "{'v': str(20 + draw.below(9000))}"
    slot = ("72", "v", "72")
    made, problems = item(tmp_path, f"{READS}\n\n**Input:** `n = 72`", "wdtpd", slot, sample=sample,
                          kind="try-it")
    assert problems == [] and "**Input:** `n = " in made.variants[0].statement_md
    made, problems = item(tmp_path, f"{READS}\n\n**Input.** `n = 72`", "wdtpd", slot, kind="try-it")
    assert made is None and MISSING in only(problems)


ENDS = ("CAT", "DOG", "EEL", "FOX", "GNU", "HEN", "OWL", "PIG", "RAT", "YAK", "BEE", "COW")


@pytest.mark.parametrize(("source", "language", "word", "unit"), [
    ('```text\nS = "HANNAH AND ANNA"\nOUTPUT S\n```', "wdtpd", "ANNA", "unit-14-wdtpd-strings"),
    ('```python\nS = "RIVER"\nprint(S)\n```', "python", "RIVER", "unit-14-wdtpd-strings"),
    (f"{WORD}\n\n{shown('PANORAMA')}", "python", "PANORAMA", "unit-03-wdtpd-branching"),
    (f"{TWO}\n\n**Input.** `n = 7`, `S = \"ANNA\"`", "wdtpd", "ANNA", "unit-14-wdtpd-strings"),
])
def test_a_word_varies(tmp_path, source, language, word, unit):
    mark = f'{word}"' if '"' in source else word
    made, problems = item(tmp_path, source, language, (word, "v", mark),
                          sample=f"{{'v': draw.pick({ENDS!r})}}", lexicon=LEXICON.for_unit(unit))
    assert problems == [] and len(made.variants) == 9


ARRAY = "The array `A` holds\n`A(1) = 4`, `A(2) = 72`, `A(3) = 0`."
USES = "```text\nA(3) = 13\nOUTPUT A(1) + A(3)\n```"


def test_the_array_above_the_program_varies(tmp_path):
    made, problems = item(tmp_path, f"{ARRAY}\n\n{USES}\n\n{ABOVE}", "wdtpd", ("72", "v", "72"),
                          sample="{'v': str(20 + draw.below(9000))}")
    assert problems == [] and len(made.variants) == 9
    assert f"`A(2) = {made.variants[0].values['v']}`, `A(3) = 0`." in made.variants[0].statement_md


@pytest.mark.parametrize(("source", "message"), [
    (f"{ARRAY}\n\n{USES}", "the array stands above the program, and "),
    (f"{ARRAY}\n\n{USES}\n\n{NONE}", "the array stands above the program, and "),
    (f"{ARRAY}\n\n{USES}\n\n{ABOVE}\n\n{ABOVE}", "the array stands above the program, and "),
    (f"{ARRAY}\n\n{TWO.replace('13', 'A(13)')}\n\n**Input.** `n = 7`, `S = \"A\"`",
     "the array stands above the program, and "),
    (f"{ARRAY}\n\n{TWO.replace('13', 'A(13)')}\n\n{ABOVE}",
     "the program reads input, and an array stands above it"),
    (f"{ARRAY.replace('`, `', ', ')}\n\n{USES}\n\n{ABOVE}", "the program reads no input"),
    (f"{ARRAY}\n\n{ARRAY}\n\n{USES}\n\n{ABOVE}", "more than one array above the program"),
    (f"{ARRAY.replace('(2)', '(3)')}\n\n{USES}\n\n{ABOVE}", "the positions do not go up"),
    (f"{ARRAY.replace('A(2)', 'B(2)')}\n\n{USES}\n\n{ABOVE}", "the line fills more than one array"),
    (f"{ARRAY.replace('72', '-72')}\n\n{USES}\n\n{ABOVE}", "is not an array in whole numbers"),
    (f"{ARRAY.replace('72', '072')}\n\n{USES}\n\n{ABOVE}", "is not an array in whole numbers"),
    (f"{ARRAY.replace('`A(1) = 4`, ', '')}\n\n{USES}\n\n{ABOVE}", "is not an array in whole"),
    (f"{ARRAY}\n\n{NOTHING}\n\n{ABOVE}", "the program does not use the array 'A'"),
    (f"{ARRAY}\n\n{USES.replace('A(3) = 13', 'A(1) = 1, A(2) = 13')}\n\n{ABOVE}",
     "an array is filled only on the first line"),
    (f"{ARRAY}\n\n{USES.replace('A(3)', 'A(3, 1)').replace('A(1)', 'A(1, 1)')}\n\n{ABOVE}",
     "the array 'A' has one position in one place and two in another"),
    (f"{ARRAY[:-1]}\n\n{USES}\n\n{ABOVE}", "the program reads no input, and the statement shows"),
    (f"- {ARRAY.replace(chr(10), ' ')}\n\n{USES}\n\n{ABOVE}", "the program reads no input"),
    (f"{USES}\n\n{ARRAY}\n\n{ABOVE}", "the program reads no input, and the statement shows"),
])
def test_an_array_above_belongs_to_its_program(tmp_path, source, message):
    made, problems = item(tmp_path, source, "wdtpd", ("13", "k", "13"))
    assert made is None and message in only(problems)


@pytest.mark.parametrize(("slot", "mark", "message"), [
    ("2", "2) =", "slot 'v' ('2') is not one whole number of the array"),
    ("7", "72", "slot 'v' ('7') is not one whole number of the array"),
    ("A", "A(1)", "slot 'v' ('A') is not one whole number of the array"),
    ("A", "A` holds", "slot 'v' is not in the program or its input"),
])
def test_a_slot_of_the_array_is_a_whole_value(tmp_path, slot, mark, message):
    made, problems = item(tmp_path, f"{ARRAY}\n\n{USES}\n\n{ABOVE}", "wdtpd", (slot, "v", mark))
    assert made is None and message in only(problems)


@pytest.mark.parametrize("value", ["-3", "12345", "03", "A"])
def test_a_value_of_the_array_is_a_whole_number(tmp_path, value):
    read_again(tmp_path, f"{ARRAY}\n\n{USES}\n\n{ABOVE}", "wdtpd", "72", value, "array")


PROGRAM = "is not one whole literal of the program"
LITERALS = """\
```text
a = -17
b = 10000
S = "HANNAH AND ANNA"
T = ""
IF S == "DOG" && a > -29 THEN
   T = "GRADE"
END IF
U = "CAT" + S
OUTPUT T + U, b, "OWL"
```"""


@pytest.mark.parametrize("slot", [
    "17", "-", "7", "10000", "-29", "HANN", "HANNAH AND", '"HANNAH', "DOG", "GRADE", "CAT", "OWL",
    '""', "&&",
])
def test_what_no_slot_covers(tmp_path, slot):
    made, problems = item(tmp_path, LITERALS, "wdtpd", (slot, "v", slot))
    assert made is None and only(problems) == f"program_fence: slot 'v' ({slot!r}) {PROGRAM}"


def test_a_keyword_in_a_text_stays(tmp_path):
    made, problems = item(tmp_path, LITERALS, "wdtpd", ("AND", "v", "AND"),
                          lexicon=LEXICON.for_unit("unit-14-wdtpd-strings"))
    assert made is None and only(problems) == "slot 'v' covers part of the operator 'AND'"


CHANGED = "change more than the program's literals"


@pytest.mark.parametrize(("slot", "value", "message"), [
    ("-17", "-0", "a `-` stands before a 0"),
    ("-17", "- 5", "a `-` stands without an operand before it"),
    ("-17", "-12345", CHANGED), ("-17", "12345", CHANGED), ("-17", "5 + 1", CHANGED),
    ("-17", '"A"', "a comparison is between a number and a text"),
    ("ANNA", "A" * 16, CHANGED), ("ANNA", "Anna", CHANGED), ("ANNA", "CAT DOG", CHANGED),
    ("ANNA", "", "is not a text in double quotes"),
    ("ANNA", "C1", "is not a text in double quotes"),
    ("ANNA", 'A" + "B', CHANGED),
])
def test_a_value_is_one_literal_of_the_same_kind(tmp_path, slot, value, message):
    problems = programs.changed_problems(
        text := LITERALS.split("\n", 1)[1].removesuffix("\n```"),
        text.replace(f"{slot}\"" if slot == "ANNA" else slot,
                     f"{value}\"" if slot == "ANNA" else value), "wdtpd")
    assert message in only(problems)


@pytest.mark.parametrize(("source", "language", "slot", "value", "message"), [
    (f"{WORD}\n\n{shown('Panorama')}", "python", "Panorama", "PANORAMA", "has not the form of"),
    (f"{WORD}\n\n{shown('PANORAMA')}", "python", "PANORAMA", "Panorama", "has not the form of"),
    (f"{WORD}\n\n{shown('PANORAMA')}", "python", "PANORAMA", "72", FIVE),
    (f"{WORD}\n\n{shown('PANORAMA')}", "python", "PANORAMA", "CAT DOG", FIVE),
    (f"{TWO}\n\n**Input.** `n = 7`, `S = \"CAT\"`", "wdtpd", "CAT", "Cat", FIVE),
    (f"{TWO}\n\n**Input.** `n = 7`, `S = \"CAT\"`", "wdtpd", '"CAT"', "9", "is not one whole"),
    (f"{TWO}\n\n**Input.** `n = -72`, `S = \"CAT\"`", "wdtpd", "-72", "-0", FIVE),
    (f"{TWO}\n\n**Input.** `n = -72`, `S = \"CAT\"`", "wdtpd", "72", "9", "is not one whole"),
    (f"{TWO}\n\n**Input.** `n = -72`, `S = \"CAT\"`", "wdtpd", "CA", "DO", "is not one whole"),
    (f"{WORD}\n\n{shown('Panorama')}", "python", "Pan", "Kan", "is not one whole number or word"),
])
def test_a_word_and_a_signed_number_of_the_input_stay_whole(tmp_path, source, language, slot, value,
                                                            message):
    read_again(tmp_path, source, language, slot, value, message)


@pytest.mark.parametrize(("slot", "message"), [
    (("1", "v", "13"), f"slot 'v' ('1') {PROGRAM}"),  # part of a number
    (("3", "v", "13"), f"slot 'v' ('3') {PROGRAM}"),
    (("n", "v", "n * 13"), f"slot 'v' ('n') {PROGRAM}"),
    (("*", "v", "n * 13"), f"slot 'v' ('*') {PROGRAM}"),
    (("-", "v", "-20"), f"slot 'v' ('-') {PROGRAM}"),
    (("-20", "v", "-20"), f"slot 'v' ('-20') {PROGRAM}"),
    (("13 - 4", "v", "13"), f"slot 'v' ('13 - 4') {PROGRAM}"),
    (("65", "v", "65"), "slot 'v' is not in the program or its input"),
    (("printed", "v", "printed"), "slot 'v' is not in the program or its input"),
    (("Input", "v", "Input"), "slot 'v' is not in the program or its input"),
    (("n", "v", "n = 72"), "slot 'v' ('n') is not one whole number or word of the input"),
    (("7", "v", "72"), "slot 'v' ('7') is not one whole number or word of the input"),
    (("n = 72", "v", "n = 72"), "slot 'v' ('n = 72') is not one whole number or word of the input"),
])
def test_a_slot_is_one_whole_number_of_the_program_or_its_input(tmp_path, slot, message):
    made, problems = item(tmp_path, f"{READS}\n\n**Input.** `n = 72`", "wdtpd", slot)
    assert made is None and only(problems) == f"program_fence: {message}"


def test_the_digits_of_a_name_are_no_number(tmp_path):
    made, problems = item(tmp_path, NOTHING, "wdtpd", ("1", "v", "d1"))
    assert made is None and f"slot 'v' ('1') {PROGRAM}" in only(problems)


@pytest.mark.parametrize(("slot", "value", "message"), [
    ("13", "07", "it is not Python"),
    ("13", "12345", "change more than the program's literals"),
    ("13", "123456", f"'123456' {NUMBER}"),
    ("13", "-3", "UnaryOp is not part of the language"),
    ("13", "n", "change more than the program's literals"),
    ("13", "3 + 1", "change more than the program's literals"),
    ("13", "3 ", "change more than the program's literals"),
    ("13", "(3)", "change more than the program's literals"),
    ("72", "08", f"the input '08' {FIVE}"),
    ("72", "123456", f"the input '123456' {FIVE}"),
    ("72", "7 2", f"the input '7 2' {FIVE}"),
    ("72", "-7", f"the input '-7' {FIVE}"),
    ("72", "7\n8", "change more than the slots' text"),
])
def test_a_program_and_its_input_are_checked_again_with_their_values(tmp_path, slot, value, message):
    made, problems = item(tmp_path, f"{ONE}\n\n{shown('72')}", "python", (slot, "v", slot),
                          value=value)
    assert made is None and only(problems).startswith("variant 2, attempt 0: ")
    assert message in only(problems)


def test_the_count_of_the_inputs_numbers_stays(tmp_path):
    """`7 2` is a legal input of the program, but not one number."""
    made, problems = item(tmp_path, f"{MANY}\n\n{shown('5 72')}", "python", ("72", "v", "72"),
                          value="7 2")
    assert made is None
    assert "slot 'v' ('7 2') is not one whole number or word of the input" in only(problems)


@pytest.mark.parametrize(("value", "message"), [
    ("7\n2", "change more than the slots' text"), ("7 2", FIVE), ("-7", FIVE), ("CAT", FIVE),
])
def test_the_count_of_the_inputs_lines_stays(tmp_path, value, message):
    read_again(tmp_path, f"{LINES}\n\n{shown(chr(10).join(('30', '72', '0')))}", "python", "72",
               value, message)


@pytest.mark.parametrize("unit", UNITS[3:])
def test_units_03_and_14_have_more_words_and_signs(unit):
    lexicon = LEXICON.for_unit(unit)
    words = re.findall(r"\w+", "elif and or not upper lower replace import math sqrt floor")
    for text in [*words, *"!^|&"]:
        assert lexicon.spans(text) == [(0, len(text))], text


@pytest.mark.parametrize("unit", (*UNITS[1:], FOUNDATIONS))
def test_the_words_and_signs_are_operators_of_the_unit(unit):
    lexicon = LEXICON.for_unit(unit)
    words = re.findall(r"[A-Za-z]+", "FOR TO STEP NEXT WHILE END IF THEN ELSE INPUT OUTPUT int abs "
                       "def return for in range while if else print len append input split")
    for text in [*words, *"+*/%<>="]:
        assert lexicon.spans(text) == [(0, len(text))], text
    assert lexicon.spans("n - 1") == []
