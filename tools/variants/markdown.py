"""Slots, and the learner-visible text of a statement (design 018 D3.1; plan sav-001 Part 1.4).

`markdown-it-py` parses a statement with the site's options (`site/src/lib/markdown.ts`,
`createMarkdown`). A short list of token types is supported, and anything else fails, so an item
that needs more waits for the plan that adds it with its parity fixtures. Plain parsing leaves the
site's own syntax (math, comments, containers, raw spans) as ordinary text, so a scan of the source
refuses that first. Only a `<` may stand in the content of a declared program fence, whose text is
never read as HTML (v17). A program of some languages has an input (v19),
or an array above it (v20), which `Statement` finds.

**Offsets.** markdown-it gives inline tokens no source position. `Statement` finds them: a content
line is a suffix of its source line, and the child tokens are then walked in order, where the source
between two of them must be exactly the delimiters they stand for. All cells of a table row carry the
row's one line, so the row is split at its `|` and each cell gets offsets of its own. A fence at the
left edge, `text` or a declared program's, is one run, line by line; whether an item may bind in it
is the builder's question (`commands.py`, `netlists.py`, `programs.py`). Nothing is ever inserted
into the source to track a position.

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
from typing import NamedTuple

from markdown_it import MarkdownIt

from .programs import info_string, takes_input

SOURCE_REFUSED = (
    ("$", "`$` math"), ("<!--", "an HTML comment"), (":::", "a `:::` container"),
    ("{=", "a raw `{=…}` span"), ("<", "a `<`"), ("\r", "a carriage return"),
)
BLOCKS = frozenset({
    "inline", "paragraph_open", "paragraph_close", "bullet_list_open", "bullet_list_close",
    "ordered_list_open", "ordered_list_close", "list_item_open", "list_item_close",
    "table_open", "table_close", "thead_open", "thead_close", "tbody_open", "tbody_close",
    "tr_open", "tr_close", "th_open", "th_close", "td_open", "td_close",
})
FENCE_INFO = "text"  # of every fence but a declared program fence, which has its language's
INPUT = "**Input"  # what an input's paragraph holds
ARRAY_BOX = re.compile(r"[A-Z]\(.*\) = ")  # how a code span of an array starts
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
    """A `text`, `code_inline` or `fence` token's content, with the source offset of each character.
    `token` is its index among the statement's token shapes, and `ending` what the token's content
    holds after the visible part (a fence's last line break)."""

    token: int
    content: str
    offsets: tuple[int, ...]
    ending: str = ""


class Input(NamedTuple):
    """A paragraph about the program's input, or the array above the program: the language whose
    form it has, or None, and the runs with the input. `text` has them with `, ` between two, or
    without a form the paragraph as written."""

    form: str | None
    text: str
    runs: tuple[Run, ...] = ()


@dataclass(frozen=True)
class Rendered:
    """A statement with values in its slots. For each character of the visible `text`, `owners`
    gives the index of the slot it belongs to, or None for fixed text, and `origins` the offset in
    the authored source of a fixed character, or None for a value or a separator."""

    source: str
    slots: tuple[Slot, ...]
    text: str
    owners: tuple[int | None, ...]
    origins: tuple[int | None, ...]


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


def _input_fences(found: list, lines: list[str]) -> set[int]:
    """The indexes of the fences that follow the paragraph `**Input**` at once."""
    return {index for index, token in enumerate(found)
            if token.type == "fence" and index > 2 and found[index - 2].content == "**Input**"
            and found[index - 1].type == "paragraph_close"
            and lines[found[index - 2].map[0]] == "**Input**"}


def _outside_fence(source: str, language: str) -> str:
    """The source without the lines inside its one program fence, or all of it when it has none or
    more."""
    found, lines = _parser().parse(source), source.split("\n")
    inputs = _input_fences(found, lines) if language == "python" else set()
    fences = [token for index, token in enumerate(found)
              if token.type == "fence" and index not in inputs]
    if len(fences) != 1:
        return source
    first, end = fences[0].map
    return "\n".join(lines[:first + 1] + lines[end - 1:])


class Statement:
    """An authored statement, parsed: its token shapes, its visible text as `pieces` (a `Run`, or
    the string that separates two of them) and its `fences`. A soft line break shows as a space, and
    a hard one or a new block as a line break. A table's cells are separated by a space and its rows
    by a line break, and a fence keeps its line breaks but the last. `program_fence` is the entry's
    declaration: with it, a `<` may stand inside the statement's one program fence, and that fence
    has the info string of that language. When the language takes an input, `inputs` has the
    paragraphs about it, all after the program; the `text` fence of a Python program's input is
    there and not in `fences`. A Try-it (`try_it`) writes `**Input:**` for `**Input.**` before a
    value. `arrays` has the arrays that paragraphs before a `wdtpd` program end with. Raises
    `MarkdownError` on an unsupported construct."""

    def __init__(self, source: str, program_fence: str | None = None, *, try_it: bool = False):
        outside = _outside_fence(source, program_fence) if program_fence else source
        for mark, construct in SOURCE_REFUSED:
            if mark in (outside if mark == "<" else source):
                _refuse(construct)
        self.info = info_string(program_fence) if program_fence else FENCE_INFO
        self.source = source
        self.lines = source.split("\n")
        found = _parse(source)
        self.shapes = _shapes(found)
        self.pieces: list[Run | str] = []
        self.fences: list[Run] = []
        self.inputs: list[Input] = []
        self.arrays: list[Input] = []
        self.input_mark = "**Input:**" if try_it else "**Input.**"
        input_fences = _input_fences(found, self.lines) if program_fence == "python" else set()
        index = column = columns = 0
        cells: list[tuple[str, int]] | None = None  # the current row's
        for number, token in enumerate(found):
            if token.type == "fence":
                self._separate("\n")
                given = number in input_fences
                run = self._fence(token, index, FENCE_INFO if given else self.info)
                self.pieces.append(run)
                if given:
                    self.inputs[-1] = Input("python", run.content, (run,))
                else:
                    self.fences.append(run)
            elif token.type not in BLOCKS:
                _refuse(token.type.removesuffix("_open"))
            elif token.type == "table_open":
                header = self._cells(token.map[0])
                columns = len(header)
                if not self.pieces and not header[0][0].strip():
                    # Nothing stands before the cell's separator, so the site shows one space less.
                    _refuse("a table with an empty first header cell at the statement's start")
            elif token.type == "tr_open":
                cells, column = self._cells(token.map[0]), 0
                if len(cells) != columns:
                    _refuse(f"a table row with {len(cells)} cells under a header with {columns}: "
                            f"{self.lines[token.map[0]]!r}")
            elif token.type == "tr_close":
                cells = None
            elif token.type == "inline" and cells is not None:
                self._separate(" " if column else "\n")
                self._walk(token, index + 1, self._cell_offsets(token, *cells[column]))
                column += 1
            elif token.type == "inline":
                self._separate("\n")
                before = len(self.pieces)
                self._walk(token, index + 1, self._offsets(token))
                if program_fence == "wdtpd" and not self.fences and token.level == 1:
                    self._array(self.pieces[before:])
            if token.type == "inline" and INPUT in token.content and takes_input(program_fence):
                paragraph = self.pieces[before:] if cells is None else []
                self.inputs.append(self._input(token, paragraph))
            index += 1 + len(token.children or ())

    def _separate(self, separator: str) -> None:
        if self.pieces:
            self.pieces.append(separator)

    def _line_start(self, number: int) -> int:
        return sum(len(before) + 1 for before in self.lines[:number])

    def _code(self, piece: Run | str) -> bool:
        return isinstance(piece, Run) and self.shapes[piece.token][0] == "code_inline"

    def _array(self, pieces: list[Run | str]) -> None:
        """The array that a paragraph ends with, in code spans with `, ` between two and a `.`."""
        runs: list[Run] = []
        while (len(pieces) > 1 and self._code(pieces[-2]) and isinstance(pieces[-1], Run)
               and pieces[-1].content == (", " if runs else ".")):
            runs.insert(0, pieces[-2])
            pieces = pieces[:-2]
        if any(ARRAY_BOX.match(run.content) for run in runs) and not any(
                "," in run.content for run in runs):
            self.arrays.append(Input("wdtpd", ", ".join(run.content for run in runs), tuple(runs)))

    def _input(self, token, pieces: list[Run | str]) -> Input:
        """The paragraph just read, about the program's input."""
        if not self.fences:
            _refuse("an input before the program")
        text = token.content
        runs = tuple(piece for piece in pieces if self._code(piece))
        shown = ", ".join(f"`{run.content}`" for run in runs)
        if (runs and self.lines[token.map[0]] == text == f"{self.input_mark} {shown}"
                and not any("," in run.content for run in runs)):
            return Input("wdtpd", ", ".join(run.content for run in runs), runs)
        return Input(None, text)

    def _fence(self, token, index: int, info: str) -> Run:
        """A closed fence with the expected info string whose delimiters start at the left edge, its
        lines as written."""
        first, end = token.map
        if token.info != info:
            _refuse(f"a fence with the info string {token.info!r}")
        if self.lines[first] != token.markup + info:
            _refuse(f"a fence that does not start at the left edge: {self.lines[first]!r}")
        closing = self.lines[end - 1].rstrip()
        if end - first < 2 or not closing.startswith(token.markup) or closing.strip(token.markup[0]):
            _refuse("a fence that is not closed at the left edge")
        lines = self.lines[first + 1:end - 1]
        if token.content != "".join(f"{line}\n" for line in lines):
            _refuse("a fence whose lines are not kept as written")
        start = self._line_start(first + 1)
        content = token.content.removesuffix("\n")
        return Run(index, content, tuple(range(start, start + len(content))),
                   token.content[len(content):])

    def _cells(self, number: int) -> list[tuple[str, int]]:
        """A table row's cells as written, each with its source offset (the parser's own split: one
        empty part before the first `|` and one after the last are no cells)."""
        line = self.lines[number]
        if "\\|" in line:
            _refuse("a `\\|` in a table")
        start = self._line_start(number) + len(line) - len(line.lstrip())
        cells = []
        for part in line.strip().split("|"):
            cells.append((part, start))
            start += len(part) + 1
        if cells[0][0] == "":
            cells.pop(0)
        if cells and cells[-1][0] == "":
            cells.pop()
        return cells

    def _cell_offsets(self, token, cell: str, start: int) -> list[int]:
        if cell.strip() != token.content:
            _refuse(f"a table cell that is not kept as written: {cell!r}")
        start += len(cell) - len(cell.lstrip())
        return list(range(start, start + len(token.content)))

    def _offsets(self, token) -> list[int]:
        """The source offset of each character of an inline token's content."""
        lines = self.lines
        content = token.content.split("\n")
        first, end = token.map
        if len(content) != end - first:
            _refuse("a paragraph whose lines do not match its source")
        offsets: list[int] = []
        for number, line in enumerate(content, start=first):
            source = lines[number].rstrip() if number == end - 1 else lines[number]
            if not source.endswith(line):
                _refuse(f"a line that is not kept as written: {lines[number]!r}")
            start = self._line_start(number) + len(source) - len(line)
            offsets.extend(range(start, start + len(line) + 1))  # the last one is its line break
        return offsets

    def _walk(self, token, index: int, offsets: list[int]) -> None:
        text, at = token.content, 0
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

    def code_around(self, slot: Slot) -> str | None:
        """The content of the code span that holds the slot, or None outside one."""
        span = tuple(range(slot.start, slot.end))
        return next((piece.content for piece in self.pieces if self._code(piece)
                     and _find(piece.offsets, span) is not None), None)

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

    def _fill(self, run: Run, values: dict[str, str]
              ) -> tuple[str, list[int | None], list[int | None]]:
        """A run's content with the values in place, and each character's slot index and origin."""
        text, owners, origins, at = "", [], [], 0
        for index, slot in enumerate(self.slots):
            start = _find(run.offsets, tuple(range(slot.start, slot.end)))
            if start is None:
                continue
            value = values[slot.name]
            text += run.content[at:start] + value
            owners += [None] * (start - at) + [index] * len(value)
            origins += [*run.offsets[at:start], *[None] * len(value)]
            at = start + slot.end - slot.start
        return (text + run.content[at:], owners + [None] * (len(run.content) - at),
                [*origins, *run.offsets[at:]])

    def render(self, values: dict[str, str]) -> Rendered:
        source, slots = self._substitute(values)
        expected = list(self.statement.shapes)
        text, owners, origins = "", [], []
        for piece in self.statement.pieces:
            if isinstance(piece, str):
                text += piece
                owners += [None] * len(piece)
                origins += [None] * len(piece)
                continue
            content, owned, origin = self._fill(piece, values)
            expected[piece.token] = (*expected[piece.token][:-1], content + piece.ending)
            text += content
            owners += owned
            origins += origin
        if _shapes(_parse(source)) != expected:
            raise MarkdownError(f"the values {values} change more than the slots' text")
        return Rendered(source, slots, text, tuple(owners), tuple(origins))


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
