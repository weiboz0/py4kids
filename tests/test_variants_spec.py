"""`variants.yaml` and the lexicon: every rejection (design 018 D2; plan sav-001 Part 1.3)."""

from pathlib import Path

import pytest
import yaml
from variants_helpers import entry_data, only

from tools.variants.build import short_answers
from tools.variants.programs import OPCODES, RESERVED
from tools.variants.spec import load_lexicon, load_spec, pattern_problem

ROOT = Path(__file__).resolve().parents[1]


def load(tmp_path, data):
    unit = tmp_path / "unit-07-x"
    unit.mkdir(exist_ok=True)
    (unit / "variants.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")
    return load_spec(unit / "variants.yaml")


def binding(**changes) -> list[dict]:
    return [{"text": "1011", "as": "x", "at": [1], "pattern": "[01]{4}", **changes}]


SPANS = {"statement": [{"text": "`YES` or `NO`", "at": [1]}],
         "hint": [{"text": "`YES`", "at": [1]}, {"text": "`NO`", "at": [1]}]}


def choices(**changes) -> dict:
    return {"choices": "the prompt names both", "choice_spans": SPANS, **changes}


def test_each_exception_to_the_own_answer_guard_loads(tmp_path):
    allowed = {"none": None, "slots": {"slots": "a"}, "fixed": {"fixed": "b"},
               "both": {"slots": "a", "fixed": "b"}, "choices": choices()}
    spec, findings = load(tmp_path, {"complete": False, "items": {
        name: entry_data(answer_in_prompt=value) for name, value in allowed.items()}})
    assert findings == []
    assert {name: (entry.slots_reason, entry.fixed_reason, entry.choices_reason)
            for name, entry in spec.entries.items()} == {
        "none": (None, None, None), "slots": ("a", None, None), "fixed": (None, "b", None),
        "both": ("a", "b", None), "choices": (None, None, "the prompt names both")}
    assert [(span.where, span.text, span.at) for span in spec.entries["choices"].choice_spans] == [
        ("hint", "`YES`", (1,)), ("hint", "`NO`", (1,)), ("statement", "`YES` or `NO`", (1,))]


def operator(*operators: str, **changes) -> dict:
    """An entry whose one slot is the operator `*`."""
    slot = {"text": "*", "as": "o", "at": [1], "operators": list(operators), **changes}
    return entry_data(bind=[slot], example={"o": slot["text"]})


def test_an_operator_slot_derives_its_pattern(tmp_path):
    spec, findings = load(tmp_path, {"complete": False, "items": {
        "e-1": operator("*", "+", "⊕", "⊙"), "e-2": entry_data()}})
    assert findings == []
    slot, = spec.entries["e-1"].bind
    assert slot.operators == ("*", "+", "⊕", "⊙") and slot.pattern == r"\*|\+|⊕|⊙"
    assert spec.entries["e-2"].bind[0].operators == ()


@pytest.mark.parametrize(("operators", "changes", "message"), [
    (["*"], {}, "does not list at least two operators, each once"),
    (["*", "*"], {}, "does not list at least two operators, each once"),
    ([], {}, "does not list at least two operators, each once"),
    (["*", "~"], {}, "is not a list of operators from * + ⊕ ⊙"),
    (["*", "("], {}, "is not a list of operators from"),
    (["*", ")"], {}, "is not a list of operators from"),
    (["*", "="], {}, "is not a list of operators from"),
    (["*", "-"], {}, "is not a list of operators from"),
    (["*", "AND"], {}, "is not a list of operators from"),
    (["*", 1], {}, "is not a list of operators from"),
    ([], {"operators": "*+"}, "is not a list of operators from"),
    (["+", "⊕"], {}, "does not list the bound text '*'"),
    (["*", "+"], {"text": "~"}, "does not list the bound text '~'"),
    (["*", "+"], {"text": "("}, "does not list the bound text '('"),
    (["*", "+"], {"text": "* B"}, "does not list the bound text '* B'"),
    (["*", "+"], {"pattern": "[*+]"}, "a binding is {text, as, at, pattern} or"),
])
def test_an_operator_list_is_refused(tmp_path, operators, changes, message):
    spec, findings = load(tmp_path, {"complete": True, "items": {
        "e-1": operator(*operators, **changes)}})
    assert spec is None and message in only(findings)


def test_a_binding_has_a_pattern_or_operators(tmp_path):
    slot = {"text": "1011", "as": "x", "at": [1]}
    spec, findings = load(tmp_path, {"complete": True, "items": {"e-1": entry_data(bind=[slot])}})
    assert spec is None and "a binding is {text, as, at, pattern} or" in only(findings)


def test_command_fence_is_declared(tmp_path):
    spec, findings = load(tmp_path, {"complete": False, "items": {
        "e-1": entry_data(command_fence=True), "e-2": entry_data()}})
    assert findings == []
    assert [entry.command_fence for entry in spec.entries.values()] == [True, False]


@pytest.mark.parametrize("language", ["assembly", "recursion", "lisp", "wdtpd", "python"])
def test_program_fence_names_its_language(tmp_path, language):
    spec, findings = load(tmp_path, {"complete": False, "items": {
        "e-1": entry_data(program_fence=language), "e-2": entry_data()}})
    assert findings == []
    assert [entry.program_fence for entry in spec.entries.values()] == [language, None]


@pytest.mark.parametrize("language", [True, False, "", "java", "Python", "Assembly", ["assembly"], {}, 1])
def test_a_program_fence_in_another_language_is_refused(tmp_path, language):
    spec, findings = load(tmp_path, {"complete": True, "items": {
        "e-1": entry_data(program_fence=language)}})
    assert spec is None and only(findings).endswith(
        "`program_fence` is a language with a grammar (assembly, recursion, lisp, wdtpd, python) "
        f"or left out, not {language!r}")


@pytest.mark.parametrize("others", [("command_fence",), ("netlist_fence",),
                                    ("command_fence", "netlist_fence")])
def test_a_program_fence_stands_alone(tmp_path, others):
    spec, findings = load(tmp_path, {"complete": True, "items": {
        "e-1": entry_data(program_fence="assembly", **dict.fromkeys(others, True))}})
    assert spec is None
    assert only(findings).endswith("and `program_fence` never stand together")
    assert all(f"`{other}` and " in findings[0] for other in others)


def test_a_valid_file(tmp_path):
    spec, findings = load(tmp_path, {"complete": False, "items": {
        "e-1": entry_data(count=4, answer_in_prompt={"slots": "the operand may be its own answer"}),
        "e-2": {"exempt": "asks which statement is true"}}})
    assert findings == []
    assert spec.complete is False
    assert spec.entries["e-1"].count == 4 and spec.entries["e-1"].slots_reason
    assert spec.entries["e-2"].exempt == "asks which statement is true"


@pytest.mark.parametrize(("changes", "message"), [
    ({"extra": 1}, "unknown keys ['extra']"),
    ({"invariants": None}, "missing keys ['invariants']"),
    ({"answer_pattern": None}, "missing keys ['answer_pattern']"),
    ({"invariants": []}, "`invariants` names at least one domain invariant"),
    ({"generator": "flip"}, "generator 'flip' is not <module>.<family>"),
    ({"params": {"base": {1, 2}}}, "`params` is not a mapping of plain JSON values"),
    ({"count": 3}, "`count` is 4 to 10, not 3"),
    ({"count": 11}, "`count` is 4 to 10, not 11"),
    ({"count": True}, "`count` is 4 to 10, not True"),
    ({"answer_in_prompt": "slots"}, "`answer_in_prompt` is {slots: <reason>}"),
    ({"answer_in_prompt": {}}, "`answer_in_prompt` is {slots: <reason>}"),
    ({"answer_in_prompt": {"title": "why"}}, "`answer_in_prompt` is {slots: <reason>}"),
    ({"answer_in_prompt": {"slots": ""}}, "`answer_in_prompt`: `slots` gives its reason"),
    ({"answer_in_prompt": {"slots": "why", "fixed": 1}}, "`fixed` gives its reason"),
    ({"answer_in_prompt": choices(fixed="why")}, "{choices: <reason>, choice_spans: …} alone"),
    ({"answer_in_prompt": choices(slots="why")}, "{choices: <reason>, choice_spans: …} alone"),
    ({"answer_in_prompt": {"choices": "why"}}, "{choices: <reason>, choice_spans: …} alone"),
    ({"answer_in_prompt": {"fixed": "why", "choice_spans": SPANS}}, "choice_spans: …} alone"),
    ({"answer_in_prompt": choices(choices=" ")}, "`choices` gives its reason"),
    ({"answer_in_prompt": choices(choice_spans={})}, "`choice_spans` maps `statement`, `hint`"),
    ({"answer_in_prompt": choices(choice_spans={"title": SPANS["hint"]})},
     "`choice_spans` maps `statement`, `hint`"),
    ({"answer_in_prompt": choices(choice_spans={"hint": []})},
     "`choice_spans` maps `statement`, `hint`"),
    ({"answer_in_prompt": choices(choice_spans={"hint": [{"text": "YES"}]})},
     "a choice span is {text, at}"),
    ({"answer_in_prompt": choices(choice_spans={"hint": [{"text": "YES", "at": [0]}]})},
     "a choice span is {text, at}"),
    ({"command_fence": False}, "`command_fence` is true or left out"),
    ({"command_fence": "text"}, "`command_fence` is true or left out"),
    ({"netlist_fence": False}, "`netlist_fence` is true or left out"),
    ({"command_fence": True, "netlist_fence": True},
     "`command_fence` and `netlist_fence` never stand together"),
    ({"exempt": "why"}, "`exempt` stands alone and gives its reason"),
    ({"answer_pattern": "["}, "answer_pattern '[' is not a regular expression"),
    ({"bind": []}, "`bind` is a non-empty list of bindings"),
    ({"bind": binding(where=1)}, "a binding is {text, as, at, pattern}"),
    ({"bind": binding(at=[])}, "binding 'x': `at` lists occurrences"),
    ({"bind": binding(at=[0])}, "binding 'x': `at` lists occurrences"),
    ({"bind": binding(keep=[1])}, "an occurrence is in both `at` and `keep`"),
    ({"bind": binding(pattern="[01]+")}, "pattern '[01]+' repeats without a bound"),
    ({"bind": binding() + binding(text="NOT")}, "two bindings have the same `as`"),
    ({"example": {"y": "1011"}}, "`example` gives ['y'], the bindings are ['x']"),
    ({"example": {"x": 1011}}, "`example` maps each slot to its value, a quoted string"),
    ({"example": {"x": "1010"}}, "the example value '1010' is not the bound text '1011'"),
])
def test_each_rejection_names_its_reason(tmp_path, changes, message):
    # `params` with a set is dumped as a YAML set, which loads as one.
    spec, findings = load(tmp_path, {"complete": True, "items": {"e-1": entry_data(**changes)}})
    assert spec is None
    finding = only(findings)
    assert finding.startswith("FAIL: unit-07-x/variants.yaml: e-1: ")
    assert message in finding


@pytest.mark.parametrize(("data", "message"), [
    ({"complete": True, "items": {"e-1": {"exempt": "x"}}, "also": 1}, "unknown keys ['also']"),
    ({"items": {"e-1": {"exempt": "x"}}}, "`complete` is true or false"),
    ({"complete": True, "items": {}}, "`items` maps item ids to entries"),
    ([], "is not a mapping"),
])
def test_file_level_rejections(tmp_path, data, message):
    spec, findings = load(tmp_path, data)
    assert spec is None
    assert message in only(findings)


@pytest.mark.parametrize(("pattern", "problem"), [
    (".{3}", "uses `.`"),
    (r"\s", "uses a whitespace class"),
    (r"[\s0-9]{2}", "uses a whitespace class"),
    (r"\S{2}", "uses a negated class"),
    (r"\D", "uses a negated class"),
    (r"\w{2}", "uses `\\w`, which takes any word"),
    ("[^0-9]{2}", "uses a negated class"),
    ("[^0]", "uses a negated class"),
    ("[01]*", "repeats without a bound"),
    ("(?:[01]{2}|[01]{4,})", "repeats without a bound"),
    ("(0[01]+?)?", "repeats without a bound"),
    ("[01]{1,17}", "repeats more than 16 times"),
    ("[ 01]{3}", "takes whitespace"),
    ("[01] [01]", "takes whitespace"),
    ("a[ ]b", "takes whitespace"),
    ("(?:[a-z]{2}[ ]){3}", "takes whitespace"),
    ("[ -~]{1,9}", "has a range across kinds of character"),
    ("[0-z]{2}", "has a range across kinds of character"),
])
def test_a_slot_pattern_must_be_narrow(pattern, problem):
    assert pattern_problem(pattern) == problem


@pytest.mark.parametrize("pattern", ["[01]{5}", r"-\d{1,2}", "0[.][0-7]{2}", "(?:1|3)/(?:4|8)", "[0-9A-F]{6}", "[01]{16}"])
def test_narrow_patterns_pass(pattern):
    assert pattern_problem(pattern) is None


def test_lexicon(tmp_path):
    path = tmp_path / "lexicon.yaml"
    path.write_text("keywords: [NOT, OR]\nsymbols: ['⊕', '₂']\n", encoding="utf-8")
    lexicon, findings = load_lexicon(tmp_path, [])
    assert findings == []
    text = "NOT 10₂ XOR 1 OR 0"
    assert [text[a:b] for a, b in lexicon.spans(text)] == ["NOT", "₂", "OR"]  # not inside XOR
    path.write_text("keywords: [NOT]\n", encoding="utf-8")
    assert "holds exactly `keywords` and `symbols`" in only(load_lexicon(tmp_path, [])[1])


def lexicon_file(tmp_path, units: str):
    (tmp_path / "lexicon.yaml").write_text(
        f"keywords: [NOT]\nsymbols: ['+']\nunits: {units}\n", encoding="utf-8")
    return load_lexicon(tmp_path, ["unit-04-x", "unit-05-y"])


def test_a_units_entries_join_the_books_in_that_unit_alone(tmp_path):
    lexicon, findings = lexicon_file(tmp_path, "{unit-04-x: {keywords: [PUSH], symbols: ['-']}}")
    assert findings == []
    text = "NOT 1 + PUSH - 2"

    def held(unit: str) -> list[str]:
        return [text[a:b] for a, b in lexicon.for_unit(unit).spans(text)]

    assert held("unit-04-x") == ["NOT", "+", "PUSH", "-"]
    assert held("unit-05-y") == ["NOT", "+"]


@pytest.mark.parametrize(("units", "message"), [
    ("{unit-06-z: {keywords: [], symbols: ['-']}}", "units: 'unit-06-z' is no unit of the book"),
    ("[unit-04-x]", "`units` maps a unit's folder name to its entries"),
    ("{unit-04-x: {symbols: ['-']}}", "units: unit-04-x: holds exactly `keywords` and `symbols`"),
    ("{unit-04-x: {keywords: [], symbols: '-'}}", "units: unit-04-x: holds exactly `keywords`"),
    ("{unit-04-x: ['-']}", "units: unit-04-x: holds exactly `keywords` and `symbols`"),
])
def test_a_wrong_units_map_fails(tmp_path, units, message):
    lexicon, findings = lexicon_file(tmp_path, units)
    assert lexicon is None
    assert message in only(findings)


def test_every_acsl_unit_with_short_answers_is_complete():
    """Plan sav-009 registered the last ones."""
    items = {unit: short_answers(ROOT, "acsl", unit)[0] for unit in (ROOT / "acsl/units").iterdir()}
    units = {unit for unit, found in items.items() if found}
    assert len(units) == 16
    for unit in units:
        spec, findings = load_spec(unit / "variants.yaml")
        assert findings == [] and spec.complete and set(spec.entries) == set(items[unit]), unit.name


def test_the_books_lexicon_has_entries_for_twelve_units():
    """`-` is an operator in Unit 04 and part of a numeral in Units 01 and 05."""
    units = [path.name for path in (ROOT / "acsl/units").iterdir()]
    lexicon, findings = load_lexicon(ROOT / "acsl/variants", units)
    assert findings == [] and set(lexicon.units) == {
        "unit-00-acsl-foundations",
        "unit-02-recursive-functions", "unit-03-wdtpd-branching", "unit-14-wdtpd-strings",
        "unit-04-prefix-infix-postfix",
        "unit-06-wdtpd-looping", "unit-07-lisp", "unit-10-wdtpd-arrays",
        "unit-08-boolean-algebra", "unit-09-data-structures", "unit-13-digital-electronics",
        "unit-15-assembly-language"}
    for sign in ("*", "/", "-", "↑", "^", "(", ")"):
        assert lexicon.for_unit("unit-04-prefix-infix-postfix").spans(sign) == [(0, 1)]
    for word in ("if", "and", "or", "mod", "abs", "floor", "<", ">", "=", "*", "+"):
        assert lexicon.for_unit("unit-02-recursive-functions").spans(word) == [(0, len(word))]
    for word in (*RESERVED - {"-"}, "true", "'", "(", ")"):
        assert lexicon.for_unit("unit-07-lisp").spans(word) == [(0, len(word))]
    assert lexicon.for_unit("unit-07-lisp").spans("-11") == []
    for word in ("PUSH", "POP", "NIL", "-", "*", "+", "="):
        assert lexicon.for_unit("unit-09-data-structures").spans(word) == [(0, len(word))]
    for sign in ("*", "+", "⊕", "⊙", "~", "(", ")"):
        assert lexicon.for_unit("unit-08-boolean-algebra").spans(sign) == [(0, 1)]
    for word in ("NOT", "AND", "NAND", "OR", "NOR", "XOR", "XNOR", "INPUTS", "GATE"):
        assert lexicon.for_unit("unit-13-digital-electronics").spans(word) == [(0, len(word))]
    for word in OPCODES:
        assert lexicon.for_unit("unit-15-assembly-language").spans(word) == [(0, len(word))]
        assert lexicon.for_unit("unit-03-x").spans(word) == []
    for unit in ("unit-01-computer-number-systems", "unit-05-bit-string-flicking"):
        assert lexicon.for_unit(unit).spans("-11 11/16") == []
