"""The real books' half of `tests/test_variants_programs_wdtpd.py` (plan sep-020)."""

import re
from pathlib import Path

import pytest
from test_variants_programs_wdtpd import FOUNDATIONS, numbers

from tools.variants import programs
from tools.variants.build import short_answers
from tools.variants.markdown import Statement
from tools.variants.spec import load_lexicon

ROOT = Path(__file__).resolve().parents[2]
LEXICON = load_lexicon(ROOT / "acsl/variants", [
    path.name for path in (ROOT / "acsl/units").iterdir()])[0]
UNITS = ("unit-02-recursive-functions", "unit-06-wdtpd-looping", "unit-10-wdtpd-arrays",
         "unit-03-wdtpd-branching", "unit-14-wdtpd-strings")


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
