"""The sampler's golden vectors and the grader-equivalent matcher (design 018 D2, D3.1)."""

import pytest

from tools.export.answers import format_hash
from tools.variants.draw import Draw
from tools.variants.match import shown_answers, tokens


def shown(text, answer, **answer_format):
    fmt = {"case": "sensitive", "hint": "one line", **answer_format}
    spans = shown_answers(text, answer, fmt)
    # The matcher and the grader agree on every span it reports.
    assert all(format_hash("k", text[a:b], fmt) == format_hash("k", answer, fmt) for a, b in spans)
    return [text[a:b] for a, b in spans]


@pytest.mark.parametrize(("text", "answer", "found"), [
    ("keep the 0s (`00110`, not `110`)", "00110", ["00110"]),
    ("the parts 3 2 7 here", "3 2 7", ["3 2 7"]),
    ("is 7/16 or 7 / 16", "7/16", ["7/16"]),
    ("either 0011, 1011 or", "0011, 1011", ["0011, 1011"]),
    ("77₁₆ and 177", "77", ["77"]),
    ("a 5-bit string", "5", ["5"]),
    ("15 and x5", "5", []),
])
def test_token_aligned_spans(text, answer, found):
    assert shown(text, answer) == found


def test_case_folding_follows_the_format():
    assert shown("as in 2d", "2D") == []
    assert shown("as in 2d", "2D", case="insensitive") == ["2d"]


def test_aliases_are_matched_as_the_grader_applies_them():
    assert shown("write A B ^ here", "A B ↑", aliases={"^": "↑"}) == ["A B ^"]
    # Overlapping keys: `x` alone is the answer although `is x` normalises to another text.
    assert "x" in shown("what is x", "42", aliases={"x": "42", "is x": "0"})
    # Repeated multi-token aliases: a match longer than the answer.
    assert "p q p q p q p q" in shown("p q p q p q p q", "x x x x", aliases={"p q": "x"})


def test_exact_whitespace_tries_every_position_of_a_run():
    assert shown("so   42", "  42", whitespace="exact") == ["  42"]
    assert shown("so   42", "    42", whitespace="exact") == []
    assert "42" in shown("so   42", "42", whitespace="exact")


def test_lines_whitespace_starts_on_any_line_break():
    # `lines` keeps leading blank lines, so only one of the two line breaks belongs to the answer.
    assert "\n42" in shown("so\n\n42", "\n42", whitespace="lines")
    assert shown("so\n42", "\n\n42", whitespace="lines") == []


def test_subscripts_are_split_from_their_digits():
    assert tokens("10110₂ XOR 1C5₁₆.") == ["10110", "₂", "XOR", "1C5", "₁₆", "."]


@pytest.mark.parametrize(("seed", "below", "bits", "picks"), [
    (0, [6, 6, 0, 4, 8, 7, 6, 4, 7, 5, 9, 3], [64, 17, 36, 17],
     "aeceeb"),
    (1, [2, 9, 1, 4, 1, 7, 7, 7, 6, 3, 1, 7], [3, 114, 106, 49],
     "deadcb"),
    (9223372036854775813, [5, 2, 7, 9, 1, 0, 3, 4, 4, 1, 3, 4], [109, 61, 1, 86],
     "ceedea"),
])
def test_golden_vectors(seed, below, bits, picks):
    """A Python change that altered these would silently redraw every variant."""
    draw = Draw(seed)
    assert [draw.below(10) for _ in range(12)] == below
    assert [draw.bits(7) for _ in range(4)] == bits
    assert "".join(draw.pick("abcde") for _ in range(6)) == picks


def test_below_covers_its_range():
    draw = Draw(7)
    assert {draw.below(5) for _ in range(200)} == set(range(5))
    assert draw.below(1) == 0
    with pytest.raises(ValueError, match="n must be at least 1"):
        draw.below(0)
