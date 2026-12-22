"""Grader-equivalent matching: where a visible text shows an answer (design 018 D3.1).

The grader normalises the whole submitted string, aliases included, so no length bound on a match is
safe (`p q` -> `x` accepts `p q p q` for `x x`). Every token-aligned span of the text is therefore
normalised **on its own** and compared, which also stops one alias key from hiding another. The
texts are one item's statement, title and hint, so the quadratic number of spans is cheap.
"""

from __future__ import annotations

import re

from tools.export.normalise import normalise

# `WORD` of the answer model, with a base subscript split from its digits: `10110₂` is the tokens
# `10110` and `₂`, so an answer equal to a subscripted value's digits is seen.
TOKEN = re.compile(r"[₀-₉]+|[^\W₀-₉]+|[^\w\s]")


def tokens(text: str) -> list[str]:
    return TOKEN.findall(text)


def normal_form(text: str, answer_format: dict) -> str:
    """`text` as the grader compares it under an item's `answer_format`."""
    return normalise(text, case=answer_format.get("case", ""),
                     whitespace=answer_format.get("whitespace", "collapse"),
                     aliases=answer_format.get("aliases"))


def shown_answers(text: str, answer: str, answer_format: dict) -> list[tuple[int, int]]:
    """The spans of `text` the grader would accept as `answer`.

    A span starts and ends at token edges. In the `exact` and `lines` whitespace modes, which keep
    leading whitespace, it may also start or end anywhere inside a whitespace run."""
    found = [match.span() for match in TOKEN.finditer(text)]
    starts, ends = {a for a, _ in found}, {b for _, b in found}
    if answer_format.get("whitespace", "collapse") != "collapse":
        spaces = [i for i, char in enumerate(text) if char.isspace()]
        starts.update(spaces)
        ends.update(i + 1 for i in spaces)
    target = normal_form(answer, answer_format)
    ordered = sorted(ends)
    return [(a, b) for a in sorted(starts) for b in ordered
            if b > a and normal_form(text[a:b], answer_format) == target]
