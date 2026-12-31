"""The generation loop: every registered item's variants 2…K, or findings (design 018 D3).

`book_variants` is the one entry point. The export ships its rows, the answer-model audit calls it
again to rebuild them, and `variants-check` reports its findings. It is a pure function of the
repository, so two calls reject the same draws in the same order (`ItemVariants.rejected`).

A draw is retried only for a property of the values drawn: an invariant, no unique answer, a
duplicate (as shown, or by the family's `key`), or a prompt that shows an answer the grader would
accept. Malformed output (a missing value, a value outside its `pattern`, an answer outside
`answer_pattern`, a changed Markdown shape, expression or fence) is a generator defect and fails
at once, so a valid next draw cannot mask it.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

from tools.books import book_flag, book_path
from tools.notebooks import unit_dirs

from . import commands, netlists, operators, programs
from .confine import run_family
from .markdown import (
    MarkdownError,
    Placement,
    Rendered,
    Run,
    Slot,
    Statement,
    bind_slots,
    occurrences,
)
from .match import normal_form, shown_answers, tokens
from .spec import FENCES, VARIANTS_FILE, Entry, Lexicon, load_lexicon, load_spec

FLAG = "answer_variants"
PACKAGE = "variants"  # <book>/variants/: the generators and the lexicon
MAX_ATTEMPTS = 1000
# How many attempts of one variant each run of the child draws, until MAX_ATTEMPTS.
FIRST_BATCH, NEXT_BATCH = 8, 128
FENCE_RULES = {"command_fence": commands, "netlist_fence": netlists,
               "program_fence": programs}


@dataclass(frozen=True)
class Variant:
    """One row: `n` is 2…K, and `slots` are the values' spans in `statement_md`. `answer` never
    ships (only its salted hash does)."""

    n: int
    values: dict[str, str]
    statement_md: str
    slots: tuple[Slot, ...]
    text: str  # the learner-visible text
    answer: str


@dataclass(frozen=True)
class Boundary:
    """A deterministic edge case for the reviewers' blind solve; it never ships (D3.5)."""

    values: dict[str, str]
    statement_md: str
    answer: str


@dataclass
class ItemVariants:
    key: str
    title: str
    statement_md: str  # as authored: variant 1
    slots: tuple[Slot, ...]  # their spans in it
    answer_format: dict
    variants: list[Variant] = field(default_factory=list)
    boundaries: list[Boundary] = field(default_factory=list)
    rejected: list[tuple[int, int, str]] = field(default_factory=list)  # (n, attempt, reason)


class VariantError(ValueError):
    """The item cannot be built; `problems` say why."""

    def __init__(self, *problems: str):
        self.problems = problems
        super().__init__("\n".join(problems))


def variant_seed(key: str, generator: str, n: int, attempt: int) -> int:
    """D3.3. The parent computes it, so the confined child cannot choose its own."""
    text = f"py4kids/variant/1\n{key}\n{generator}\n{n}\n{attempt}"
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")


class _Family:
    """One item's generator family: its opening reply, and its draws, fetched in batches."""

    def __init__(self, package: Path, key: str, entry: Entry, statement_md: str):
        self.package, self.key, self.entry = package, key, entry
        module, family = entry.generator.split(".")
        self.request = {"module": module, "family": family, "params": entry.params,
                        "invariants": list(entry.invariants)}
        if not (package / f"{module}.py").is_file():
            raise VariantError(f"generator {entry.generator!r}: no {package.name}/{module}.py")
        numbers = range(2, entry.count + 1)
        self.opening = self._run([(n, a) for n in numbers for a in range(FIRST_BATCH)],
                                 example=entry.example, statement_md=statement_md)
        draws = self.opening["draws"]
        self.drawn = {n: draws[i * FIRST_BATCH:(i + 1) * FIRST_BATCH]
                      for i, n in enumerate(numbers)}

    def _run(self, wanted: list[tuple[int, int]], **opening) -> dict:
        seeds = [variant_seed(self.key, self.entry.generator, n, a) for n, a in wanted]
        reply, problems = run_family(self.package, {**self.request, **opening, "seeds": seeds})
        if problems:
            raise VariantError(*problems)
        return reply

    def draws(self, n: int) -> Iterator[tuple[int, dict]]:
        """(attempt, outcome) of variant `n`, up to MAX_ATTEMPTS."""
        for attempt in range(MAX_ATTEMPTS):
            if attempt == len(self.drawn[n]):
                more = range(attempt, min(attempt + NEXT_BATCH, MAX_ATTEMPTS))
                self.drawn[n] += self._run([(n, a) for a in more])["draws"]
            yield attempt, self.drawn[n][attempt]


def _result(outcome: dict, what: str):
    """A guarded call's result (`child.guarded`)."""
    if "error" in outcome:
        raise VariantError(f"{what}: the generator failed: {outcome['error']}")
    return outcome["result"]


class ItemBuilder:
    """One registered item's checks, over its authored material."""

    def __init__(self, item, canonical: str, answer_format: dict, entry: Entry, lexicon: Lexicon,
                 package: Path):
        self.entry, self.lexicon, self.package = entry, lexicon, package
        self.canonical, self.format = canonical, answer_format
        self.key, self.title, self.source = item.key, item.title, item.statement_md
        self.try_it = item.kind == "try-it"
        self.hint = answer_format.get("hint", "")
        self.patterns = {binding.name: binding.pattern for binding in entry.bind}
        self.operators = {binding.name for binding in entry.bind if binding.operators}
        self.fence = next((kind for kind in FENCES if getattr(entry, kind)), None)
        # What the fence's rules take after their other arguments: a program's language.
        self.language = (entry.program_fence,) if entry.program_fence else ()
        self.choices = {"statement": self._choice_spans("statement", self.source),
                        "hint": self._choice_spans("hint", self.hint)}

    # --- before any draw ---------------------------------------------------------------------

    def _choice_spans(self, where: str, text: str) -> list[tuple[int, int]]:
        """The option lists of `answer_in_prompt: {choices: …}` in the statement or the hint."""
        spans = []
        for choice in self.entry.choice_spans:
            if choice.where != where:
                continue
            found = occurrences(choice.text, text)
            for number in choice.at:
                if number > len(found):
                    raise VariantError(f"choice_spans: {choice.text!r} has no occurrence {number} "
                                       f"in the {where} ({len(found)} found)")
                spans.append(found[number - 1])
        return spans

    def _fence_problems(self, statement: Statement, slots: list[Slot]) -> list[str]:
        """Whether the item may have its fences, and which values of one it may bind."""
        fences = statement.fences
        if self.fence is None:
            return [("the statement has a fence, and the entry has no `command_fence: true`, "
                     "`netlist_fence: true` or `program_fence: <language>`")] if fences else []
        if len(fences) != 1:
            return [f"{self.fence}: the statement has {len(fences)} fences, not one"]
        rules, text = FENCE_RULES[self.fence], fences[0].content
        problems = rules.grammar_problems(text, *self.language)
        if problems:
            return problems
        inside, spans = _slots_in(fences[0], slots)
        problems = rules.slot_problems(text, spans, *self.language)
        if programs.takes_input(self.entry.program_fence):
            return problems + self._input_problems(
                statement, [slot for slot in slots if slot not in inside])
        names = rules.assigned_names(text, *self.language)
        return problems + [
            f"{self.fence}: slot {slot.name!r} varies {rules.NAMES}"
            for slot in slots if slot not in inside
            and names & set(tokens(statement.source[slot.start:slot.end]))]

    def _input_problems(self, statement: Statement, slots: list[Slot]) -> list[str]:
        """Whether the statement shows the input that its program reads, or the array above it, and
        the slots outside the program are numbers or words of them."""
        problems = programs.input_problems(statement.fences[0].content, [
            (shown.form, shown.text) for shown in statement.inputs], *self.language,
            [array.text for array in statement.arrays])
        if problems:
            return problems
        inside: list[Slot] = []
        for given, rule in ((statement.inputs, programs.input_slot_problems),
                            (statement.arrays, programs.array_slot_problems)):
            for run in (run for shown in given for run in shown.runs):
                found, spans = _slots_in(run, slots)
                inside += found
                problems += rule(run.content, spans)
        return problems + [f"program_fence: slot {slot.name!r} is not in the program or its input"
                           for slot in slots if slot not in inside]

    def _operator_problems(self, statement: Statement, slots: list[Slot]) -> list[str]:
        """Whether each operator slot lies in a code span that is a Boolean expression."""
        problems = []
        for slot in slots:
            if slot.name not in self.operators:
                continue
            code = statement.code_around(slot)
            problems += [f"operator slot {slot.name!r} is not in a code span"] if code is None else [
                f"slot {slot.name!r}: {problem}" for problem in operators.grammar_problems(code)]
        return problems

    def _fixed_entries(self, source: str, slots: Iterable[Slot]) -> list[tuple[str, int, int]]:
        """The lexicon entries outside the operator slots, in order: each one's text, how many slots
        come before it, and its distance from the last of them."""
        slots = sorted(slots, key=lambda slot: slot.start)
        free = {(slot.start, slot.end) for slot in slots if slot.name in self.operators}
        found = []
        for start, end in self.lexicon.spans(source):
            if (start, end) not in free:
                ends = [0, *(slot.end for slot in slots if slot.end <= start)]
                found.append((source[start:end], len(ends) - 1, start - ends[-1]))
        return found

    def place(self) -> Placement:
        """The authored statement's checks: the slots, the operators, the title, the patterns."""
        slots, problems = bind_slots(self.source, self.entry.bind)
        for slot in slots:
            for start, end in self.lexicon.spans(self.source):
                whole = slot.name in self.operators and (start, end) == (slot.start, slot.end)
                if slot.start < end and start < slot.end and not whole:
                    problems.append(f"slot {slot.name!r} covers part of the operator "
                                    f"{self.source[start:end]!r}")
        fold = str.casefold if self.format.get("case") == "insensitive" else str
        title = tokens(fold(self.title))
        for name, value in self.entry.example.items():
            wanted = tokens(fold(value))
            if any(title[i:i + len(wanted)] == wanted for i in range(len(title))):
                problems.append(f"the example value {value!r} of {name!r} is in the title "
                                f"{self.title!r}")
            if not re.fullmatch(self.patterns[name], value):
                problems.append(f"the example value {value!r} of {name!r} does not match its "
                                f"pattern {self.patterns[name]!r}")
        if not normal_form(self.canonical, self.format):
            problems.append("the authored answer is empty once normalised")
        problems += [f"slot {slot.name!r} covers part of a choice span" for slot in slots
                     for start, end in self.choices["statement"]
                     if slot.start < end and start < slot.end]
        try:
            statement = Statement(self.source, self.entry.program_fence, try_it=self.try_it)
            problems += self._fence_problems(statement, slots)
            problems += self._operator_problems(statement, slots)
            placement = statement.place(slots)
        except MarkdownError as error:
            problems.append(str(error))
        if problems:
            raise VariantError(*problems)
        if placement.render(self.entry.example).source != self.source:
            raise VariantError("substituting the example does not reproduce the statement")
        return placement

    def agree(self, opening: dict) -> dict:
        """The generator's agreement with the authored item (D3.2, D3.4): the params the statement
        shows, the invariants, and the answer, equal to the authored canonical text exactly.
        Returns the example's outcome."""
        problems = [f"check_params: {problem}"
                    for problem in _result(opening["check_params"], "check_params")]
        if problems:
            raise VariantError(*problems)
        example = _result(opening["example"], "the example")
        if example["failed"]:
            raise VariantError(*(f"invariant {name} is false on the example"
                                 for name in example["failed"]))
        if example["answer"] != self.canonical:
            raise VariantError(f"the generator answers the example with {example['answer']!r}, "
                               "not the authored answer")
        if not re.fullmatch(self.entry.answer_pattern, self.canonical):
            raise VariantError("the authored answer does not match answer_pattern "
                               f"{self.entry.answer_pattern!r}")
        return example

    # --- one set of values ----------------------------------------------------------------------

    def check_values(self, values: object, where: str) -> None:
        if not isinstance(values, dict) or set(values) != set(self.patterns):
            given = sorted(values) if isinstance(values, dict) else values
            raise VariantError(f"{where}: the generator gives {given!r}, the bindings are "
                               f"{sorted(self.patterns)}")
        problems = []
        for name, value in values.items():
            if not isinstance(value, str) or not re.fullmatch(self.patterns[name], value):
                problems.append(f"{where}: the value {value!r} of {name!r} does not match its "
                                f"pattern {self.patterns[name]!r}")
            elif name not in self.operators and self.lexicon.spans(value):
                problems.append(f"{where}: the value {value!r} of {name!r} holds an operator of "
                                "the lexicon")
        if problems:
            raise VariantError(*problems)

    def check_answer(self, answer: object, where: str) -> None:
        if (not isinstance(answer, str) or not re.fullmatch(self.entry.answer_pattern, answer)
                or not normal_form(answer, self.format)):
            raise VariantError(f"{where}: the answer {answer!r} does not match answer_pattern "
                               f"{self.entry.answer_pattern!r}")

    def check_key(self, outcome: dict, where: str) -> str | None:
        """The family's `key` for one outcome, or None from a family without it."""
        if "key" in outcome and not isinstance(outcome["key"], str):
            raise VariantError(f"{where}: the generator's key {outcome['key']!r} is not a string")
        return outcome.get("key")

    def render(self, placement: Placement, values: dict[str, str], where: str) -> Rendered:
        try:
            rendered = placement.render(values)
            problems = self._changed_problems(placement, rendered)
        except MarkdownError as error:
            raise VariantError(f"{where}: {error}") from error
        if problems:
            raise VariantError(*(f"{where}: {problem}" for problem in problems))
        return rendered

    def _changed_problems(self, placement: Placement, rendered: Rendered) -> list[str]:
        """The second checks, on the statement with its values: the fence, the expressions around
        operator slots, and the lexicon entries outside those slots."""
        authored, problems = placement.statement, []
        if self.fence or self.operators:
            statement = Statement(rendered.source, self.entry.program_fence, try_it=self.try_it)
            if self.fence:
                problems += FENCE_RULES[self.fence].changed_problems(
                    authored.fences[0].content, statement.fences[0].content, *self.language)
            if not problems and programs.takes_input(self.entry.program_fence):
                problems += self._fence_problems(statement, list(rendered.slots))
            if not problems:
                problems += programs.changed_input_problems(
                    [shown.text for shown in authored.inputs],
                    [shown.text for shown in statement.inputs])
            for old, new in zip(placement.slots, rendered.slots, strict=True):
                if old.name in self.operators:
                    problems += operators.changed_problems(authored.code_around(old),
                                                           statement.code_around(new))
        if (self._fixed_entries(rendered.source, rendered.slots)
                != self._fixed_entries(authored.source, placement.slots)):
            problems.append("the values change the lexicon's operators outside the operator slots")
        return list(dict.fromkeys(problems))

    def shows(self, rendered: Rendered, answer: str) -> bool:
        """Whether the prompt shows an answer the grader would accept (D3.1): the statement as
        rendered, and the title and the hint as written. `answer_in_prompt` has the exceptions: the
        title has none, and the hint only its choice spans."""
        if any(not self._allowed(rendered, start, end)
               for start, end in shown_answers(rendered.text, answer, self.format)):
            return True
        if any(not _within(range(start, end), self.choices["hint"])
               for start, end in shown_answers(self.hint, answer, self.format)):
            return True
        return bool(shown_answers(self.title, answer, self.format))

    def _allowed(self, rendered: Rendered, start: int, end: int) -> bool:
        """Whether the entry allows the match `[start, end)` of the visible text. One that crosses a
        slot edge never is."""
        owners = set(rendered.owners[start:end])
        if len(owners) > 1:
            return False
        if owners != {None}:
            return self.entry.slots_reason is not None
        return (self.entry.fixed_reason is not None
                or _within(rendered.origins[start:end], self.choices["statement"]))

    # --- the loop -------------------------------------------------------------------------------

    def build(self) -> ItemVariants:
        placement = self.place()
        family = _Family(self.package, self.key, self.entry, self.source)
        example = self.agree(family.opening)
        made = ItemVariants(self.key, self.title, self.source, placement.slots, self.format)
        seen = {_shown(placement.render(self.entry.example).text)}
        keys = {self.check_key(example, "the example")} - {None}
        for n in range(2, self.entry.count + 1):
            made.variants.append(self._draw(n, family, placement, seen, keys, made.rejected))
        self._half_differ(made.variants)
        made.boundaries = self._boundaries(family.opening, placement)
        return made

    def _draw(self, n: int, family: _Family, placement: Placement, seen: set[str],
              keys: set[str], rejected: list[tuple[int, int, str]]) -> Variant:
        for attempt, outcome in family.draws(n):
            where = f"variant {n}, attempt {attempt}"
            drawn = _result(outcome, where)
            values, answer = drawn["values"], drawn["answer"]
            self.check_values(values, where)
            if drawn["failed"]:
                rejected.append((n, attempt, f"invariant {drawn['failed'][0]}"))
                continue
            key = self.check_key(drawn, where)
            if answer is None:
                rejected.append((n, attempt, "no unique answer"))
                continue
            self.check_answer(answer, where)
            rendered = self.render(placement, values, where)
            if _shown(rendered.text) in seen or key in keys:
                rejected.append((n, attempt, "duplicate"))
                continue
            if self.shows(rendered, answer):
                rejected.append((n, attempt, "shows its answer"))
                continue
            seen.add(_shown(rendered.text))
            if key is not None:
                keys.add(key)
            return Variant(n, values, rendered.source, rendered.slots, rendered.text, answer)
        last = ", ".join(sorted({reason for number, _, reason in rejected if number == n}))
        raise VariantError(f"variant {n}: no draw is accepted in {MAX_ATTEMPTS} attempts ({last})")

    def _half_differ(self, variants: list[Variant]) -> None:
        authored = normal_form(self.canonical, self.format)
        differ = sum(normal_form(v.answer, self.format) != authored for v in variants)
        if 2 * differ < len(variants):
            raise VariantError(f"only {differ} of {len(variants)} variants have another answer "
                               "than the authored item (at least half must)")

    def _boundaries(self, opening: dict, placement: Placement) -> list[Boundary]:
        kept = []
        for number, fixture in enumerate(_result(opening["boundaries"], "boundaries"), start=1):
            if fixture["answer"] is None:  # an invariant fails, or there is no unique answer
                continue
            where = f"boundary {number}"
            self.check_values(fixture["values"], where)
            self.check_answer(fixture["answer"], where)
            rendered = self.render(placement, fixture["values"], where)
            kept.append(Boundary(fixture["values"], rendered.source, fixture["answer"]))
        if not kept:
            raise VariantError("no boundary fixture satisfies the item's invariants")
        return kept


def _slots_in(run: Run, slots: list[Slot]) -> tuple[list[Slot], list[tuple[str, int, int]]]:
    """The slots inside a run, and each one's name and place in its content."""
    first = run.offsets[0]
    inside = [slot for slot in slots
              if first <= slot.start and slot.end <= first + len(run.content)]
    return inside, [(slot.name, slot.start - first, slot.end - first) for slot in inside]


def _within(offsets: Iterable[int | None], spans: list[tuple[int, int]]) -> bool:
    """Whether every offset lies in one of the spans, the same for all."""
    offsets = list(offsets)
    return any(all(at is not None and start <= at < end for at in offsets) for start, end in spans)


def _shown(text: str) -> str:
    """A visible text as a page lays it out: runs of whitespace look like one space."""
    return " ".join(text.split())


def short_answers(root: Path, book: str, unit_dir: Path) -> tuple[dict[str, object], set[str]]:
    """The unit's short answers by item id (exercises, then Try-its; D8), and every item id of the
    unit. An exercise and a Try-it with one id would be ambiguous, so that raises."""
    from tools.export.classify import item_kind
    from tools.export.items import site_items

    found: dict[str, object] = {}
    ids: set[str] = set()
    for item in site_items(root, book, unit_dir, "unit"):
        ident = item.key.rsplit("/", 1)[-1]
        if ident in ids:
            raise ValueError(f"FAIL: {item.key}: variants: two items of the unit have this id")
        ids.add(ident)
        if item.kind in ("unit", "try-it") and item_kind(root, book, item)[0] == "answer":
            found[ident] = item
    return found, ids


def _unit_variants(root: Path, book: str, unit_dir: Path, package: Path,
                   lexicon: Lexicon) -> tuple[dict[str, ItemVariants], list[str]]:
    from tools.export import answers

    spec, findings = load_spec(unit_dir / VARIANTS_FILE)
    if spec is None:
        return {}, findings
    try:
        items, ids = short_answers(root, book, unit_dir)
    except ValueError as error:
        return {}, str(error).splitlines()
    scope = f"{unit_dir.name}/{VARIANTS_FILE}"
    for ident in spec.entries:
        if ident not in items:
            why = "is not a short answer" if ident in ids else "is no item of the unit"
            findings.append(f"FAIL: {scope}: {ident}: {why}")
    if spec.complete:
        findings += [f"FAIL: {scope}: {ident}: a short answer of a complete unit is not listed"
                     for ident in items if ident not in spec.entries]
    made = {}
    for ident, item in items.items():
        entry = spec.entries.get(ident)
        if entry is None or entry.exempt is not None:
            continue
        try:
            canonical = answers.canonical_text(item, "answer")
            answer_format, _notes = answers.answer_format(item, canonical)
        except ValueError as error:
            findings += str(error).splitlines()
            continue
        try:
            made[item.key] = ItemBuilder(item, canonical, answer_format, entry, lexicon, package).build()
        except VariantError as error:
            findings += [f"FAIL: {item.key}: variants: {problem}" for problem in error.problems]
    return made, findings


def book_variants(root: Path, book: str, unit: str | None = None
                  ) -> tuple[dict[str, ItemVariants], list[str]]:
    """Every registered item's `ItemVariants` by item key, in unit and lesson order, and the
    `FAIL:` findings. Nothing may ship with a finding. A book without the `answer_variants` flag
    has none (`check.presence_findings` refuses its sources)."""
    root = Path(root)
    if not book_flag(root, book, FLAG):
        return {}, []
    units, findings = unit_dirs(root, book, unit)
    units = [path for path in units if (path / VARIANTS_FILE).is_file()]
    if findings or not units:
        return {}, findings
    package = book_path(root, book) / PACKAGE
    every, findings = unit_dirs(root, book)
    if findings:
        return {}, findings
    lexicon, findings = load_lexicon(package, [path.name for path in every])
    if lexicon is None:
        return {}, findings
    made: dict[str, ItemVariants] = {}
    for unit_dir in units:
        items, found = _unit_variants(root, book, unit_dir, package,
                                      lexicon.for_unit(unit_dir.name))
        made.update(items)
        findings += found
    return made, findings
