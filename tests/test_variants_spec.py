"""`variants.yaml` and the lexicon: every rejection (design 018 D2; plan sav-001 Part 1.3)."""

import pytest
import yaml
from variants_helpers import entry_data, only

from tools.variants.spec import load_lexicon, load_spec, pattern_problem


def load(tmp_path, data):
    unit = tmp_path / "unit-07-x"
    unit.mkdir(exist_ok=True)
    (unit / "variants.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")
    return load_spec(unit / "variants.yaml")


def binding(**changes) -> list[dict]:
    return [{"text": "1011", "as": "x", "at": [1], "pattern": "[01]{4}", **changes}]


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
    ({"answer_in_prompt": {"slots": ""}}, "`answer_in_prompt` is {slots: <reason>}"),
    ({"answer_in_prompt": {"fixed": "why"}}, "`fixed` and `choices` are not supported yet"),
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
    lexicon, findings = load_lexicon(tmp_path)
    assert findings == []
    text = "NOT 10₂ XOR 1 OR 0"
    assert [text[a:b] for a, b in lexicon.spans(text)] == ["NOT", "₂", "OR"]  # not inside XOR
    path.write_text("keywords: [NOT]\n", encoding="utf-8")
    assert "holds exactly `keywords` and `symbols`" in only(load_lexicon(tmp_path)[1])
