"""Slots, and the learner-visible text of a statement (design 018 D3.1; plan sav-001 Part 1.4).

`markdown-it-py` parses a statement with the site's options (`site/src/lib/markdown.ts`,
`createMarkdown`). A short list of token types is supported, and anything else fails, so an item
that needs more waits for the plan that adds it with its parity fixtures. Plain parsing leaves the
site's own syntax (math, comments, containers, raw spans) as ordinary text, so a scan of the source
refuses that first.

**Offsets.** markdown-it gives inline tokens no source position. `Statement` finds them: a content
line is a suffix of its source line, and the child tokens are then walked in order, where the source
between two of them must be exactly the delimiters they stand for. Nothing is ever inserted into the
source to track a position.

**The independent check.** `Placement.render` substitutes the values, parses the result again and
requires the authored token sequence with only the slots' text replaced, so a wrong offset, a new
list marker or a changed code span cannot pass.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, replace
from functools import cache
from itertools import pairwise

from markdown_it import MarkdownIt

SOURCE_REFUSED = (
    ("$", "`$` math"), ("<!--", "an HTML comment"), (":::", "a `:::` container"),
    ("{=", "a raw `{=…}` span"), ("<", "a `<`"), ("\r", "a carriage return"),
)
BLOCKS = frozenset({
    "inline", "paragraph_open", "paragraph_close", "bullet_list_open", "bullet_list_close",
    "ordered_list_open", "ordered_list_close", "list_item_open", "list_item_close",
})
DELIMITERS = frozenset({"em_open", "em_close", "strong_open", "strong_close"})
SPECIAL = {"escape": "a backslash escape", "entity": "an entity", "s": "strikethrough"}
SOFTBREAK = re.compile(r" ?\n[ \t]*")
HARDBREAK = re.compile(r"(?: {2,}|\\)\n[ \t]*")


class MarkdownError(ValueError):
    """The statement holds a construct this module does not place, or a variant changes its shape."""


@cache
def _parser() -> MarkdownIt:
    # Without `text_join`, an escape or an entity stays a `text_special` token, so it can be refused.
    options = {"html": False, "linkify": False, "typographer": False}
    return MarkdownIt("default", options).disable("text_join")


@dataclass(frozen=True)
class Slot:
    """One varying span `[start, end)` of a statement's source; `name` is its value's name."""

    name: str
    start: int
    end: int


@dataclass(frozen=True)
class Run:
    """A `text` or `code_inline` token's content, with the source offset of each character.
    `token` is its index among the statement's token shapes."""

    token: int
    content: str
    offsets: tuple[int, ...]


@dataclass(frozen=True)
class Rendered:
    """A statement with values in its slots. `owners` gives, for each character of the visible
    `text`, the index of the slot it belongs to, or None for fixed text."""

    source: str
    slots: tuple[Slot, ...]
    text: str
    owners: tuple[int | None, ...]


def _refuse(construct: str):
    raise MarkdownError(f"unsupported Markdown in the statement: {construct}")


def _parse(source: str) -> list:
    env: dict = {}
    found = _parser().parse(source, env)
    if env.get("references"):
        _refuse("a link reference definition")
    return found


def _shapes(found: list) -> list[tuple]:
    """Every token, block and inline in order, as a comparable tuple; its content comes last."""
    out = []
    for token in found:
        for part in (token, *(token.children or ())):
            content = "" if part.type == "inline" else part.content
            out.append((part.type, part.tag, part.nesting, tuple(sorted(part.attrs.items())),
                        part.level, part.markup, part.info, part.hidden,
                        tuple(part.map) if part.map else None, content))
    return out


def _code_text(raw: str) -> tuple[str, int]:
    """A code span's content and how many characters it drops at each end (the renderer's rule)."""
    text = raw.replace("\n", " ")
    trimmed = len(text) > 2 and text[0] == text[-1] == " " and text.strip(" ") != ""
    return (text[1:-1], 1) if trimmed else (text, 0)


class Statement:
    """An authored statement, parsed: its token shapes and its visible text as `pieces` (a `Run`,
    or the string that separates two of them). A soft line break shows as a space, and a hard one
    or a new block as a line break. Raises `MarkdownError` on an unsupported construct."""

    def __init__(self, source: str):
        for mark, construct in SOURCE_REFUSED:
            if mark in source:
                _refuse(construct)
        self.source = source
        found = _parse(source)
        self.shapes = _shapes(found)
        self.pieces: list[Run | str] = []
        index = 0
        for token in found:
            if token.type not in BLOCKS:
                _refuse(token.type.removesuffix("_open"))
            if token.type == "inline":
                if self.pieces:
                    self.pieces.append("\n")
                self._walk(token, index + 1)
            index += 1 + len(token.children or ())

    def _offsets(self, token) -> list[int]:
        """The source offset of each character of an inline token's content."""
        lines = self.source.split("\n")
        content = token.content.split("\n")
        first, end = token.map
        if len(content) != end - first:
            _refuse("a paragraph whose lines do not match its source")
        offsets: list[int] = []
        for number, line in enumerate(content, start=first):
            source = lines[number].rstrip() if number == end - 1 else lines[number]
            if not source.endswith(line):
                _refuse(f"a line that is not kept as written: {lines[number]!r}")
            start = sum(len(before) + 1 for before in lines[:number]) + len(source) - len(line)
            offsets.extend(range(start, start + len(line) + 1))  # the last one is its line break
        return offsets

    def _walk(self, token, index: int) -> None:
        text, offsets, at = token.content, self._offsets(token), 0
        for child in token.children:
            if child.type == "text_special":
                _refuse(SPECIAL.get(child.info, child.info))
            if child.type == "text":
                size, content = len(child.content), child.content
                if text[at:at + size] != content:
                    _refuse(f"text that is not kept as written: {content!r}")
                self.pieces.append(Run(index, content, tuple(offsets[at:at + size])))
                at += size
            elif child.type in DELIMITERS:
                if not text.startswith(child.markup, at):
                    _refuse(f"an unplaced {child.markup!r}")
                at += len(child.markup)
            elif child.type in ("softbreak", "hardbreak"):
                match = (SOFTBREAK if child.type == "softbreak" else HARDBREAK).match(text, at)
                if match is None:
                    _refuse(f"an unplaced {child.type}")
                self.pieces.append(" " if child.type == "softbreak" else "\n")
                at = match.end()
            elif child.type == "code_inline":
                ticks = child.markup
                span = re.compile(rf"{ticks}(?!`)([\s\S]*?)(?<!`){ticks}(?!`)").match(text, at)
                content, trimmed = _code_text(span[1]) if span else ("", 0)
                if span is None or content != child.content:
                    _refuse(f"an unplaced code span: {child.content!r}")
                start = span.start(1) + trimmed
                self.pieces.append(Run(index, content, tuple(offsets[start:start + len(content)])))
                at = span.end()
            else:
                name = child.type.removesuffix("_open")
                _refuse(SPECIAL.get(name, name))
            index += 1
        if at != len(text):
            _refuse(f"unplaced text: {text[at:]!r}")

    def place(self, slots: Iterable[Slot]) -> Placement:
        """The statement with its slots. Each must lie wholly inside one text or code run."""
        ordered = tuple(sorted(slots, key=lambda slot: slot.start))
        for slot in ordered:
            span = tuple(range(slot.start, slot.end))
            if not any(isinstance(piece, Run) and _find(piece.offsets, span) is not None
                       for piece in self.pieces):
                raise MarkdownError(f"slot {slot.name!r} ({self.source[slot.start:slot.end]!r}) is "
                                    "not wholly inside one run of text or code")
        return Placement(self, ordered)


def _find(offsets: tuple[int, ...], span: tuple[int, ...]) -> int | None:
    """Where `span` starts in a run's offsets, or None. Offsets increase, so its start decides."""
    if span[0] not in offsets:
        return None
    start = offsets.index(span[0])
    return start if offsets[start:start + len(span)] == span else None


@dataclass(frozen=True)
class Placement:
    """A parsed statement and its slots, in source order."""

    statement: Statement
    slots: tuple[Slot, ...]

    def _substitute(self, values: dict[str, str]) -> tuple[str, tuple[Slot, ...]]:
        """The source with every slot replaced in one pass, and where the slots now are."""
        source, out, slots, at = self.statement.source, "", [], 0
        for slot in self.slots:
            out += source[at:slot.start]
            slots.append(replace(slot, start=len(out), end=len(out) + len(values[slot.name])))
            out += values[slot.name]
            at = slot.end
        return out + source[at:], tuple(slots)

    def _fill(self, run: Run, values: dict[str, str]) -> tuple[str, list[int | None]]:
        """A run's content with the values in place, and each character's slot index."""
        text, owners, at = "", [], 0
        for index, slot in enumerate(self.slots):
            start = _find(run.offsets, tuple(range(slot.start, slot.end)))
            if start is None:
                continue
            value = values[slot.name]
            text += run.content[at:start] + value
            owners += [None] * (start - at) + [index] * len(value)
            at = start + slot.end - slot.start
        return text + run.content[at:], owners + [None] * (len(run.content) - at)

    def render(self, values: dict[str, str]) -> Rendered:
        source, slots = self._substitute(values)
        expected = list(self.statement.shapes)
        text, owners = "", []
        for piece in self.statement.pieces:
            if isinstance(piece, str):
                text += piece
                owners += [None] * len(piece)
                continue
            content, owned = self._fill(piece, values)
            expected[piece.token] = (*expected[piece.token][:-1], content)
            text += content
            owners += owned
        if _shapes(_parse(source)) != expected:
            raise MarkdownError(f"the values {values} change more than the slots' text")
        return Rendered(source, slots, text, tuple(owners))


def occurrences(text: str, source: str) -> list[tuple[int, int]]:
    """The non-overlapping spans of `text` in `source`, left to right (D2)."""
    return [match.span() for match in re.finditer(re.escape(text), source)]


def bind_slots(source: str, bindings) -> tuple[list[Slot], list[str]]:
    """The slots `variants.yaml` binds, and the problems: every occurrence of a bound text is in
    `at`, in `keep` or inside another binding's slot, and slots never overlap (D2)."""
    problems: list[str] = []
    slots: list[Slot] = []
    found = {binding.name: occurrences(binding.text, source) for binding in bindings}
    for binding in bindings:
        spans = found[binding.name]
        for number in (*binding.at, *binding.keep):
            if number > len(spans):
                problems.append(f"binding {binding.name!r}: {binding.text!r} has no occurrence "
                                f"{number} in the statement ({len(spans)} found)")
        slots += [Slot(binding.name, *spans[n - 1]) for n in binding.at if n <= len(spans)]
    slots.sort(key=lambda slot: slot.start)
    for left, right in pairwise(slots):
        if right.start < left.end:
            problems.append(f"slots {left.name!r} and {right.name!r} overlap at "
                            f"{source[left.start:right.end]!r}")
    for binding in bindings:
        for number, (start, end) in enumerate(found[binding.name], start=1):
            inside = any(slot.name != binding.name and slot.start <= start and end <= slot.end
                         for slot in slots)
            if number not in (*binding.at, *binding.keep) and not inside:
                problems.append(f"binding {binding.name!r}: occurrence {number} of "
                                f"{binding.text!r} is unaccounted for (not in `at`, in `keep` or "
                                "inside another slot)")
    return slots, problems
