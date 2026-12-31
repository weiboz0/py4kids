"""Program fences of ACSL pseudocode and Python, and the input of a program (design 018 D2 v19; plan
sav-007, Part 3)."""

import re
from pathlib import Path

import pytest
from variants_helpers import build, family, only

from tools.variants import programs
from tools.variants.build import short_answers
from tools.variants.markdown import Statement
from tools.variants.spec import Lexicon, load_lexicon

ROOT = Path(__file__).resolve().parents[1]
UNITS = ("unit-02-recursive-functions", "unit-06-wdtpd-looping", "unit-10-wdtpd-arrays")
LEXICON = load_lexicon(ROOT / "acsl/variants", [
    path.name for path in (ROOT / "acsl/units").iterdir()])[0]
NO_LEXICON = Lexicon(frozenset(), ())


def wdtpd(text: str) -> list[str]:
    return programs.grammar_problems(text, "wdtpd")


def python(text: str) -> list[str]:
    return programs.grammar_problems(text, "python")


def numbers(text: str, language: str) -> list[str]:
    return [text[start:end] for start, end in sorted(programs.GRAMMARS[language].literals(text))]


def test_all_33_programs_parse_with_their_inputs():
    seen = {"wdtpd": 0, "python": 0}
    inputs = {}
    for unit in UNITS:
        items, _ids = short_answers(ROOT, "acsl", ROOT / "acsl/units" / unit)
        for name, item in items.items():
            if unit == UNITS[0] and name != "e07cc1a2":
                continue
            language = "python" if "```python" in item.statement_md else "wdtpd"
            statement = Statement(item.statement_md, language)
            assert statement.place(()).render({}).source == item.statement_md
            fence, = statement.fences
            assert programs.grammar_problems(fence.content, language) == [], name
            shown = [(found.form, found.text) for found in statement.inputs]
            assert programs.input_problems(fence.content, shown, language) == [], name
            if shown and shown[0][0]:
                inputs[name] = shown[0][1]
            seen[language] += 1
    assert seen == {"wdtpd": 22, "python": 11}
    assert inputs == {"5435da91": "n = 7", "b65b7a35": "n = 100", "5290304a": "n = 11",
                      "d58a828d": "n = 6", "9b7f57ab": "40721", "7d665dc6": "6",
                      "8825c521": "3 1 4 1 5 2 6 5 3 5"}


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
NUMBER = "is not a whole number of up to 4 digits, written plainly"


def test_the_names_and_the_numbers_of_pseudocode():
    assert wdtpd(ACSL) == []
    assert programs.assigned_names(ACSL, "wdtpd") == {"A", "B", "n", "d1", "i"}
    assert numbers(ACSL, "wdtpd") == [
        "0", "4", "1", "9", "2", "12",
        "0", "1", "2", "3", "1", "2", "1", "2", "3", "20", "12", "0", "7"]
    assert "STEP -\n" in programs.skeleton(ACSL, "wdtpd")


@pytest.mark.parametrize("line", [
    "x = 9999", "x = int(3)", "x = int((x + 1) / 2 + 3 / 4)", "x = int(abs(x / 2))", "big2 = 0",
    "A(x + 1) = A(A(x)) * (3 - x)", "C(1, x) = C(x, 1)", "x = 2 - (3 - 4) % 5",
    "IF x + 1 == -3 THEN\n   x = 1\nEND IF", "FOR k = 1 TO x STEP x\n   y = k\nNEXT k",
])
def test_other_lines_of_pseudocode_parse(line):
    assert wdtpd(f"x = 5\n{line}\nOUTPUT x") == []


@pytest.mark.parametrize(("line", "problem"), [
    ("x -20", "' = ' is missing before ' -20'"),
    ("x = x -20", "' -20' does not belong there"),
    ("x = x - -20", "a `-` stands without an operand before it"),
    ("x = -20", "a `-` stands without an operand before it"),
    ("x = - 20", "a `-` stands without an operand before it"),
    ("x = (-20)", "a `-` stands without an operand before it"),
    ("x=3", "' = ' is missing before '=3'"),
    ("x = 1+2", "'+2' does not belong there"),
    ("x = 1  + 2", "'  + 2' does not belong there"),
    ("x = 07", f"'07' {NUMBER}"),
    ("x = 12345", f"'12345' {NUMBER}"),
    ("x = 1.5", "'.5' does not belong there"),
    ("x = ٣", "a number, a name or a bracket is missing before '٣'"),
    ("x = 2y", "an operator is missing before 'y'"),
    ("x = 2(y)", "an operator is missing before '(y)'"),
    ("x = y(2)", "an operator is missing before '(2)'"),
    ("x = (1 + 2", "')' is missing before ''"),
    ("x = 1 / 2", "`/` stands only inside `int( … )`"),
    ("x = abs(1 / 2)", "`/` stands only inside `int( … )`"),
    ("x = int(A(1 / 2))", "`/` stands only inside `int( … )`"),
    ("x = 1 − 2", "' − 2' does not belong there"),
    ("x = 2 ^ 3", "' ^ 3' does not belong there"),
    ("x = 1 ! 2", "' ! 2' does not belong there"),
    ("x = \"a\"", "a number, a name or a bracket is missing before '\"a\"'"),
    ("x = sqrt(4)", "'sqrt' is not a name that starts with a small letter"),
    ("x = int", "'int' is not a name that starts with a small letter"),
    ("x = A", "'(' is missing before ''"),
    ("x = AB", "'AB' is not a name that starts with a small letter"),
    ("nA = 1", "'nA' is not a name that starts with a small letter"),
    ("x = A(1, 2, 3)", "')' is missing before ', 3)'"),
    ("A = 3", "'(' is missing before ' = 3'"),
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
    ("IF x != 3 THEN", "a comparison is missing before ' != 3 THEN'"),
    ("IF x > 3 && x < 9 THEN", "' THEN' is missing before ' && x < 9 THEN'"),
    ("IF x > 3 || x < 9 THEN", "' THEN' is missing before ' || x < 9 THEN'"),
    ("IF 1 < x < 9 THEN", "' THEN' is missing before ' < 9 THEN'"),
    ("WHILE x > - 2", "a `-` stands without an operand before it"),
    ("WHILE x > -0", "a `-` stands before a 0"),
    ("WHILE x > -2 + 1", "' + 1' does not belong there"),
    ("WHILE -2 < x", "a `-` stands without an operand before it"),
])
def test_each_fault_of_a_line_of_pseudocode_is_named(line, problem):
    assert wdtpd(f"x = 5\n{line}\nOUTPUT x") == [f"program_fence: {line!r}: {problem}"]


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
    ("IF x > 3 THEN\n   x = 3\nELSE IF x > 2 THEN\n   x = 2\nEND IF\nOUTPUT x",
     "ELSE IF x > 2 THEN", "it closes no block there"),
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


@pytest.mark.parametrize(("line", "problem"), [
    ("x = 1.5", f"'1.5' {NUMBER}"),
    ("x = 1e3", f"'1e3' {NUMBER}"),
    ("x = 3j", f"'3j' {NUMBER}"),
    ("x = 0x10", f"'0x10' {NUMBER}"),
    ("x = 1_000", f"'1_000' {NUMBER}"),
    ("x = 00", f"'00' {NUMBER}"),
    ("x = 12345", f"'12345' {NUMBER}"),
    ("x = True", f"'True' {NUMBER}"),
    ("x = False", f"'False' {NUMBER}"),
    ("x = None", f"'None' {NUMBER}"),
    ("x = 'a'", f"\"'a'\" {NUMBER}"),
    ("x = f'{x}'", "JoinedStr is not part of the language"),
    ("x = 07", "it is not Python"),
    ("x = -3", "UnaryOp is not part of the language"),
    ("x = +3", "UnaryOp is not part of the language"),
    ("x = x - -3", "UnaryOp is not part of the language"),
    ("x = 3 / 2", "Div is not part of the language"),
    ("x = 3 ** 2", "Pow is not part of the language"),
    ("x = x & 1", "BitAnd is not part of the language"),
    ("x = x < 3", "Compare is not part of the language"),
    ("x = 1 if x < 3 else 2", "IfExp is not part of the language"),
    ("x = x < 3 and x", "BoolOp is not part of the language"),
    ("x = (1, 2)", "Tuple is not part of the language"),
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
    ("x, y = 1, 2", "Tuple is not part of the language"),
    ("len = 3", "'len' is not a name for a value"),
    ("é = 3", "it has a sign that is not ASCII"),
    ("\uff41 = 3", "it has a sign that is not ASCII"),
    ("x = print", "'print' is not a name of a value there"),
    ("x = max(1, 2)", "'max' is not a function of the language there"),
    ("x = eval(x)", "'eval' is not a function of the language there"),
    ("x = range(3)", "'range' is not a function of the language there"),
    ("x = len([1, 2])", "len takes one name"),
    ("x = len(obj=A)", "len takes one name"),
    ("x = abs(1, 2)", "abs( … ) does not take 2 arguments"),
    ("x = abs(x=1)", "a keyword argument is not part of the language"),
    ("x = abs(*A)", "Starred is not part of the language"),
    ("x = int(x)", "int takes input() or the name of a loop over the split input"),
    ("x = int(3)", "int takes input() or the name of a loop over the split input"),
    ("x = input()", "'input' is not a function of the language there"),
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
    ("while x:", "a condition is one comparison"),
    ("while True:", "a condition is one comparison"),
    ("while not x < 3:", "a condition is one comparison"),
    ("while x < 3 and x > 1:", "a condition is one comparison"),
    ("while 1 < x < 3:", "a condition is one comparison, not a chain"),
    ("while x != 3:", "NotEq is not part of the language"),
    ("while x in A:", "In is not part of the language"),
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


ONCE = ("`int(input())` or `input().split()` stands once, as the whole right side of a line outside "
        "every block")


@pytest.mark.parametrize(("text", "line", "problem"), [
    ("x = 1", "x = 1", "the last line is not print( … )"),
    ("", "", "the last line is not print( … )"),
    ("x = 1\nprint()", "print()", "print( … ) does not take 0 arguments"),
    ("print(1, sep=2)", "print(1, sep=2)", "a keyword argument is not part of the language"),
    ("for i in range(3):\n    x = i\nelse:\n    x = 2\nprint(x)", "for i in range(3):",
     "a loop has no `else`"),
    ("x = 1\nif x < 3:\n    x = 3\nelif x < 4:\n    x = 4\nprint(x)", "elif x < 4:",
     "`elif` is not part of the language"),
    ("x = 1 + \\\n    2\nprint(x)", "x = 1 + \\", "a `\\` is not part of the language"),
    ("x = int(input())\ny = int(input())\nprint(x)", "y = int(input())", ONCE),
    ("x = int(input()) + 1\nprint(x)", "x = int(input()) + 1", ONCE),
    ("while 1 < 2:\n    x = int(input())\nprint(x)", "    x = int(input())", ONCE),
    ("p = input().split()\nprint(p[0])", "print(p[0])",
     "'p' is a part of the input, not a number: only int( … ) reads it"),
    ("p = input().split()\nfor q in p:\n    x = q + 1\nprint(x)", "    x = q + 1",
     "'q' is a part of the input, not a number: only int( … ) reads it"),
    ("p = input().split()\nfor q in p:\n    x = int(q)\nfor q in range(3):\n    x = int(q)\nprint(x)",
     "    x = int(q)", "int takes input() or the name of a loop over the split input"),
])
def test_each_fault_between_lines_of_python_is_named(text, line, problem):
    assert python(text) == [f"program_fence: {line!r}: {problem}"]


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
    ("python", "for i in range(3):\n    x = i\ny = i", "y = i",
     "the counter 'i' is read after its loop"),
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
MANY = "```python\np = input().split()\nt = 0\nfor q in p:\n    t = t + int(q) * 13\nprint(t)\n```"
NONE = "**Input.** None: the program reads no input."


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
FIVE = "is not what the program reads, in whole numbers of up to 5 digits"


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
    (f"{READS}\n\n**Input.** `n = -7`", "wdtpd", f"the input 'n = -7' {FIVE}"),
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


PROGRAM = "is not one whole literal of the program"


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
    (("n", "v", "n = 72"), "slot 'v' ('n') is not one whole number of the input"),
    (("7", "v", "72"), "slot 'v' ('7') is not one whole number of the input"),
    (("n = 72", "v", "n = 72"), "slot 'v' ('n = 72') is not one whole number of the input"),
])
def test_a_slot_is_one_whole_number_of_the_program_or_its_input(tmp_path, slot, message):
    made, problems = item(tmp_path, f"{READS}\n\n**Input.** `n = 72`", "wdtpd", slot)
    assert made is None and only(problems) == f"program_fence: {message}"


def test_the_digits_of_a_name_are_no_number(tmp_path):
    made, problems = item(tmp_path, NOTHING, "wdtpd", ("1", "v", "d1"))
    assert made is None and f"slot 'v' ('1') {PROGRAM}" in only(problems)


@pytest.mark.parametrize(("slot", "value", "message"), [
    ("13", "07", "it is not Python"),
    ("13", "12345", f"'12345' {NUMBER}"),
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
    assert made is None and "slot 'v' ('7 2') is not one whole number of the input" in only(problems)


@pytest.mark.parametrize("unit", UNITS[1:])
def test_the_words_and_signs_are_operators_of_the_unit(unit):
    lexicon = LEXICON.for_unit(unit)
    words = re.findall(r"[A-Za-z]+", "FOR TO STEP NEXT WHILE END IF THEN ELSE INPUT OUTPUT int abs "
                       "def return for in range while if else print len append input split")
    for text in [*words, *"+*/%<>="]:
        assert lexicon.spans(text) == [(0, len(text))], text
    assert lexicon.spans("n - 1") == []
