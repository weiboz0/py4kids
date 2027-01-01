"""One-item builds for the variant tests (design 018; plan sav-001 Part 5)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from tools.variants.build import ItemBuilder, ItemVariants, VariantError
from tools.variants.spec import Lexicon, _entry, load_lexicon

LEXICON = Lexicon(frozenset({"NOT", "AND", "OR", "XOR", "LCIRC"}),
                  ("⊕", "&", "~", "₂", "₈", "₁", "₀", "₆", "+"))
# A byte copy of `acsl/variants/lexicon.yaml`, and the names of the units that it may name (plan
# sep-020). The tests in `tests/books/` read the book's own.
COPIED_LEXICON = Path(__file__).resolve().parent / "fixtures" / "variants"
FORMAT = {"case": "sensitive", "hint": "one line"}


def copied_lexicon() -> Lexicon:
    units = (COPIED_LEXICON / "units.txt").read_text(encoding="utf-8").split()
    lexicon, findings = load_lexicon(COPIED_LEXICON, units)
    assert findings == [], findings
    return lexicon


def family(sample: str, answer: str, *, invariants: str = '{"domain": lambda v, p: True}',
           check: str = "[]", boundaries: str | None = None, top: str = "",
           key: str | None = None) -> str:
    """A generator module `gen.py` with one family `item`, from the expressions its functions return
    (over `draw`, `params`, `values`, `example`, `statement_md`); `key` is left out without one."""
    same = "" if key is None else f"""
    @staticmethod
    def key(values, params):
        return {key}
"""
    edges = boundaries or "[{'x': '1111'}]"
    return f"""{top}
class item:
    INVARIANTS = {invariants}

    @staticmethod
    def sample(draw, params):
        return {sample}

    @staticmethod
    def answer(values, params):
        return {answer}

    @staticmethod
    def check_params(example, params, statement_md):
        return {check}

    @staticmethod
    def boundaries(params):
        return {edges}
{same}"""


SAMPLE = "{'x': format(draw.bits(4), '04b')}"
FLIP = "''.join('10'[int(bit)] for bit in values['x'])"


def entry_data(**changes) -> dict:
    """The registration of the default item, "Evaluate `NOT 1011`."."""
    data = {"generator": "gen.item", "params": {},
            "bind": [{"text": "1011", "as": "x", "at": [1], "pattern": "[01]{4}"}],
            "example": {"x": "1011"}, "invariants": ["domain"], "answer_pattern": "[01]{4}"}
    data.update(changes)
    return {key: value for key, value in data.items() if value is not None}


def build(tmp_path: Path, code: str | None = None, *, statement: str = "Evaluate `NOT 1011`.",
          canonical: str = "0100", title: str = "Flip", answer_format: dict | None = None,
          lexicon: Lexicon = LEXICON, kind: str = "unit",
          **changes) -> tuple[ItemVariants | None, list[str]]:
    """The item's variants, or None and the build's problems."""
    package = tmp_path / "variants"
    package.mkdir(exist_ok=True)
    (package / "gen.py").write_text(code or family(SAMPLE, FLIP), encoding="utf-8")
    entry, problems = _entry("e-1", entry_data(**changes))
    assert not problems, problems
    item = SimpleNamespace(key="demo/unit-07/exercises/e-1", title=title, statement_md=statement,
                           kind=kind)
    try:
        return ItemBuilder(item, canonical, answer_format or FORMAT, entry, lexicon,
                           package).build(), []
    except VariantError as error:
        return None, list(error.problems)


def only(problems: list[str]) -> str:
    assert len(problems) == 1, problems
    return problems[0]
