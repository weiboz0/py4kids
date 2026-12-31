"""A unit's `variants.yaml` and the book's operator lexicon (design 018 D2, D3.4).

```yaml
complete: true                  # every unit short answer and short-answer Try-it is listed
items:
  e-012:                        # an exercise's heading cell id, or a Try-it's id
    generator: bits.circulate   # <book>/variants/bits.py, class `circulate`
    params: {direction: left, length: 7}
    bind:                       # the slots: a text of the statement, its value's name, which
      - {text: "11", as: k, at: [1], pattern: '[0-9]{1,2}'}   # occurrences vary (`at`) or are
      - {text: "1011001", as: x, at: [1], pattern: '[01]{7}'} # kept (`keep`), and its syntax
    example: {k: "11", x: "1011001"}
    invariants: [rotation_exceeds_length, same_length]
    answer_pattern: '^[01]{7}$'
    count: 10                   # optional, 4 to 10, variant 1 included
    command_fence: true         # optional: slots may lie in the statement's PUSH and POP commands
    netlist_fence: true         # optional: slots may be gate inputs
    program_fence: assembly     # optional: slots may be the literals of a program in this language
                                # (assembly, recursion, lisp, wdtpd, python), of the input it reads
                                # and of an array above it (wdtpd)
    answer_in_prompt: {slots: "the reason"}   # optional: where a prompt may show its own answer
  e-020: {exempt: "the reason"}
```

An entry has at most one of the three `*_fence` keys.

A binding whose slot is a two-input operator of a Boolean expression lists the operators it may
become, its own among them, in place of `pattern` (v15). They are the only slots that may hold a text
of the lexicon:

```yaml
      - {text: "*", as: op, at: [1], operators: ["*", "+"]}
```

`answer_in_prompt` (D3.1) allows a match, each with its reason: `slots`, wholly inside one slot;
`fixed`, wholly in the statement's fixed text; or both. `choices` stands alone, for an answer that
the prompt offers, and says where, in the statement and in the answer format's hint:

```yaml
    answer_in_prompt:
      choices: "the reason"
      choice_spans:
        statement: [{text: "`YES` or `NO`", at: [1]}]
        hint: [{text: "`YES` or `NO`", at: [1]}]
```

`<book>/variants/lexicon.yaml` holds the texts that never vary: `keywords`, matched as whole tokens
(`OR` is not found inside `XOR`), and `symbols`, base subscripts included, matched by character. Its
optional `units:` maps a unit's folder name to `keywords` and `symbols` of that unit alone, used
together with the book's.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from re import _constants as sre
from re import _parser as sre_parser

import yaml

from .match import TOKEN
from .operators import OPERATORS
from .programs import LANGUAGES

VARIANTS_FILE = "variants.yaml"
LEXICON_FILE = "lexicon.yaml"
MIN_COUNT, MAX_COUNT = 4, 10
TOP_KEYS = {"complete", "items"}
REQUIRED = {"generator", "params", "bind", "example", "invariants", "answer_pattern"}
OPTIONAL = {"count", "answer_in_prompt", "command_fence", "netlist_fence", "program_fence"}
FENCES = ("command_fence", "netlist_fence", "program_fence")  # an entry declares at most one
CHOICE_TEXTS = {"statement", "hint"}
LEXICON_KEYS = {"keywords", "symbols"}
BIND_REQUIRED = {"text", "as", "at"}
BIND_SYNTAX = {"pattern", "operators"}  # a binding has exactly one of them
BIND_KEYS = BIND_REQUIRED | BIND_SYNTAX | {"keep"}
GENERATOR = re.compile(r"([a-z][a-z0-9_]*)\.([A-Za-z][A-Za-z0-9_]*)")


@dataclass(frozen=True)
class Binding:
    text: str
    name: str
    at: tuple[int, ...]
    pattern: str
    keep: tuple[int, ...] = ()
    operators: tuple[str, ...] = ()  # of an operator slot, whose `pattern` is derived from them


@dataclass(frozen=True)
class ChoiceSpan:
    """Where the prompt offers the choices: occurrences of `text` in the statement or the hint."""

    where: str  # one of CHOICE_TEXTS
    text: str
    at: tuple[int, ...]


@dataclass(frozen=True)
class Entry:
    """One listed item: `exempt` with its reason, or a registration."""

    id: str
    exempt: str | None = None
    generator: str = ""
    params: dict = field(default_factory=dict)
    bind: tuple[Binding, ...] = ()
    example: dict[str, str] = field(default_factory=dict)
    invariants: tuple[str, ...] = ()
    answer_pattern: str = ""
    count: int = MAX_COUNT
    command_fence: bool = False
    netlist_fence: bool = False
    program_fence: str | None = None  # the language
    # `answer_in_prompt`
    slots_reason: str | None = None
    fixed_reason: str | None = None
    choices_reason: str | None = None
    choice_spans: tuple[ChoiceSpan, ...] = ()


@dataclass(frozen=True)
class UnitSpec:
    complete: bool
    entries: dict[str, Entry]


@dataclass(frozen=True)
class Lexicon:
    keywords: frozenset[str]
    symbols: tuple[str, ...]
    units: dict[str, Lexicon] = field(default_factory=dict)  # each unit's additions

    def for_unit(self, unit: str) -> Lexicon:
        """The book's entries together with those of one unit."""
        extra = self.units.get(unit)
        if extra is None:
            return Lexicon(self.keywords, self.symbols)
        return Lexicon(self.keywords | extra.keywords,
                       tuple(dict.fromkeys(self.symbols + extra.symbols)))

    def spans(self, text: str) -> list[tuple[int, int]]:
        """Where `text` holds a lexicon entry."""
        found = [match.span() for match in TOKEN.finditer(text) if match[0] in self.keywords]
        for symbol in self.symbols:
            found += [match.span() for match in re.finditer(re.escape(symbol), text)]
        return sorted(found)


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _positions(value: object) -> bool:
    return (isinstance(value, list) and len(set(map(str, value))) == len(value)
            and all(isinstance(n, int) and not isinstance(n, bool) and n >= 1 for n in value))


def _pattern_nodes(node):
    """Every (operator, argument) of a parsed regular expression, nested ones included."""
    if isinstance(node, sre_parser.SubPattern):
        for part in node:
            yield part
            yield from _pattern_nodes(part[1])
    elif isinstance(node, (list, tuple)):
        for part in node:
            yield from _pattern_nodes(part)


def _regex_problem(pattern: object) -> str | None:
    if not _text(pattern):
        return "is not a regular expression"
    try:
        re.compile(pattern)
    except re.error as error:
        return f"is not a regular expression ({error})"
    return None


REPEATS = (sre.MAX_REPEAT, sre.MIN_REPEAT, sre.POSSESSIVE_REPEAT)
MAX_REPEAT = 16  # longer than any numeral or bit string a slot holds


def _one_kind(low: int, high: int) -> bool:
    """A class range stays inside the digits, the capital or the small letters."""
    return any(first <= chr(low) and chr(high) <= last for first, last in ("09", "AZ", "az"))


def pattern_problem(pattern: object) -> str | None:
    """Why a slot's `pattern` is not narrow (D2), or None. A slot's text is not leak-counted, so
    the pattern may only repeat a small number of times and name the characters it takes: no
    whitespace, and no range across digits, capitals and small letters."""
    problem = _regex_problem(pattern)
    if problem:
        return problem
    for operator, argument in _pattern_nodes(sre_parser.parse(pattern)):
        if operator is sre.ANY:
            return "uses `.`"
        if operator in REPEATS and argument[1] is sre.MAXREPEAT:
            return "repeats without a bound"
        if operator in REPEATS and argument[1] > MAX_REPEAT:
            return f"repeats more than {MAX_REPEAT} times"
        if operator is sre.LITERAL and chr(argument).isspace():
            return "takes whitespace"  # the parser also reads the class `[ ]` as this
        if operator is sre.NOT_LITERAL:
            return "uses a negated class"
        if operator is sre.IN:
            if (sre.NEGATE, None) in argument:
                return "uses a negated class"
            for kind, category in argument:
                if kind is sre.LITERAL and chr(category).isspace():
                    return "takes whitespace"
                if kind is sre.RANGE and not _one_kind(*category):
                    return "has a range across kinds of character"
                if kind is not sre.CATEGORY or category is sre.CATEGORY_DIGIT:
                    continue
                if category is sre.CATEGORY_SPACE:
                    return "uses a whitespace class"
                if category is sre.CATEGORY_WORD:
                    return "uses `\\w`, which takes any word"
                return "uses a negated class"
    return None


def operators_problem(operators: object, text: str) -> str | None:
    """Why an operator slot's list is refused (D2, v15), or None."""
    if not isinstance(operators, list) or not all(sign in OPERATORS for sign in operators):
        return f"is not a list of operators from {' '.join(OPERATORS)}"
    if len(operators) < 2 or len(set(operators)) != len(operators):
        return "does not list at least two operators, each once"
    if text not in operators:
        return f"does not list the bound text {text!r}"
    return None


def _binding(raw: object) -> tuple[Binding | None, list[str]]:
    if (not isinstance(raw, dict) or not BIND_REQUIRED <= set(raw) <= BIND_KEYS
            or len(BIND_SYNTAX & set(raw)) != 1):
        return None, [("a binding is {text, as, at, pattern} or {text, as, at, operators}, and an "
                       f"optional keep, not {raw!r}")]
    if not _text(raw["text"]) or not _text(raw["as"]):
        return None, [f"a binding's `text` and `as` are non-empty strings: {raw!r}"]
    name, problems = raw["as"], []
    if not _positions(raw["at"]) or not raw["at"]:
        problems.append(f"binding {name!r}: `at` lists occurrences, counted from 1")
    if not _positions(raw.get("keep", [])):
        problems.append(f"binding {name!r}: `keep` lists occurrences, counted from 1")
    if not problems and set(raw["at"]) & set(raw.get("keep", [])):
        problems.append(f"binding {name!r}: an occurrence is in both `at` and `keep`")
    key, = BIND_SYNTAX & set(raw)
    refused = (pattern_problem(raw[key]) if key == "pattern"
               else operators_problem(raw[key], raw["text"]))
    if refused:
        problems.append(f"binding {name!r}: {key} {raw[key]!r} {refused}")
    if problems:
        return None, problems
    operators = tuple(raw.get("operators", ()))
    pattern = "|".join(map(re.escape, operators)) if operators else raw["pattern"]
    return Binding(raw["text"], name, tuple(raw["at"]), pattern, tuple(raw.get("keep", [])),
                   operators), []


def _choice_spans(raw: object) -> tuple[tuple[ChoiceSpan, ...], list[str]]:
    """`choice_spans`: at least one span, in the statement, the hint or both."""
    if not isinstance(raw, dict) or not raw or not set(raw) <= CHOICE_TEXTS or not all(
            isinstance(spans, list) and spans for spans in raw.values()):
        return (), ["`choice_spans` maps `statement`, `hint` or both to a non-empty list of spans"]
    found, problems = [], []
    for where, spans in sorted(raw.items()):
        for span in spans:
            if (isinstance(span, dict) and set(span) == {"text", "at"} and _text(span["text"])
                    and _positions(span["at"]) and span["at"]):
                found.append(ChoiceSpan(where, span["text"], tuple(span["at"])))
            else:
                problems.append(f"a choice span is {{text, at}}, its occurrences counted from 1, "
                                f"not {span!r}")
    return tuple(found), problems


def _answer_in_prompt(raw: object) -> tuple[dict, list[str]]:
    """The `Entry` fields of `answer_in_prompt`, and the problems."""
    keys = set(raw) if isinstance(raw, dict) else set()
    if not keys or not (keys <= {"slots", "fixed"} or keys == {"choices", "choice_spans"}):
        return {}, [("`answer_in_prompt` is {slots: <reason>}, {fixed: <reason>}, both of them, or "
                     "{choices: <reason>, choice_spans: …} alone")]
    reasons = {key: raw[key] for key in keys - {"choice_spans"}}
    problems = [f"`answer_in_prompt`: `{key}` gives its reason"
                for key, reason in sorted(reasons.items()) if not _text(reason)]
    fields: dict = {f"{key}_reason": reason for key, reason in reasons.items()}
    if "choice_spans" in keys:
        fields["choice_spans"], found = _choice_spans(raw["choice_spans"])
        problems += found
    return fields, problems


def _entry(ident: str, raw: object) -> tuple[Entry | None, list[str]]:
    if not isinstance(raw, dict):
        return None, ["an item is a mapping"]
    if "exempt" in raw:
        if set(raw) != {"exempt"} or not _text(raw["exempt"]):
            return None, ["`exempt` stands alone and gives its reason"]
        return Entry(ident, exempt=raw["exempt"]), []
    problems = []
    unknown, missing = set(raw) - REQUIRED - OPTIONAL, REQUIRED - set(raw)
    if unknown:
        problems.append(f"unknown keys {sorted(map(str, unknown))}")
    if missing:
        problems.append(f"missing keys {sorted(missing)}")
    if problems:
        return None, problems
    if not isinstance(raw["generator"], str) or not GENERATOR.fullmatch(raw["generator"]):
        problems.append(f"generator {raw['generator']!r} is not <module>.<family>")
    try:
        if not isinstance(raw["params"], dict) or json.loads(json.dumps(raw["params"])) != raw["params"]:
            problems.append("`params` is not a mapping of plain JSON values")
    except (TypeError, ValueError):
        problems.append("`params` is not a mapping of plain JSON values")
    bindings: list[Binding] = []
    if not isinstance(raw["bind"], list) or not raw["bind"]:
        problems.append("`bind` is a non-empty list of bindings")
    else:
        for part in raw["bind"]:
            binding, found = _binding(part)
            problems += found
            if binding is not None:
                bindings.append(binding)
    names = [binding.name for binding in bindings]
    if len(set(names)) != len(names):
        problems.append("two bindings have the same `as`")
    example = raw["example"]
    if not isinstance(example, dict) or not all(isinstance(v, str) for v in example.values()):
        problems.append("`example` maps each slot to its value, a quoted string")
    elif not problems:
        if set(example) != set(names):
            problems.append(f"`example` gives {sorted(map(str, example))}, the bindings are "
                            f"{sorted(names)}")
        else:
            problems += [f"binding {b.name!r}: the example value {example[b.name]!r} is not the "
                         f"bound text {b.text!r}" for b in bindings if example[b.name] != b.text]
    invariants = raw["invariants"]
    if not isinstance(invariants, list) or not invariants or not all(map(_text, invariants)):
        problems.append("`invariants` names at least one domain invariant")
    pattern = _regex_problem(raw["answer_pattern"])
    if pattern:
        problems.append(f"answer_pattern {raw['answer_pattern']!r} {pattern}")
    count = raw.get("count", MAX_COUNT)
    if isinstance(count, bool) or not isinstance(count, int) or not MIN_COUNT <= count <= MAX_COUNT:
        problems.append(f"`count` is {MIN_COUNT} to {MAX_COUNT}, not {count!r}")
    fences = [fence for fence in FENCES if fence in raw]
    problems += [f"`{fence}` is true or left out" for fence in fences
                 if fence != "program_fence" and raw[fence] is not True]
    if "program_fence" in raw and raw["program_fence"] not in LANGUAGES:
        problems.append(f"`program_fence` is a language with a grammar ({', '.join(LANGUAGES)}) or "
                        f"left out, not {raw['program_fence']!r}")
    if len(fences) > 1:
        problems.append(f"{' and '.join(f'`{fence}`' for fence in fences)} never stand together")
    allowed: dict = {}
    if "answer_in_prompt" in raw:
        allowed, found = _answer_in_prompt(raw["answer_in_prompt"])
        problems += found
    if problems:
        return None, problems
    return Entry(ident, generator=raw["generator"], params=raw["params"], bind=tuple(bindings),
                 example=dict(example), invariants=tuple(invariants),
                 answer_pattern=raw["answer_pattern"], count=count,
                 command_fence="command_fence" in raw, netlist_fence="netlist_fence" in raw,
                 program_fence=raw.get("program_fence"), **allowed), []


def _load_yaml(path: Path, scope: str) -> tuple[dict, list[str]]:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        return {}, [f"FAIL: {scope}: cannot be read: {error}"]
    if not isinstance(data, dict):
        return {}, [f"FAIL: {scope}: is not a mapping"]
    return data, []


def load_spec(path: Path) -> tuple[UnitSpec | None, list[str]]:
    """A unit's `variants.yaml` and its `FAIL:` lines (None with any of them)."""
    scope = f"{path.parent.name}/{VARIANTS_FILE}"
    data, findings = _load_yaml(path, scope)
    if findings:
        return None, findings
    unknown = set(data) - TOP_KEYS
    if unknown:
        findings.append(f"FAIL: {scope}: unknown keys {sorted(map(str, unknown))}")
    if not isinstance(data.get("complete"), bool):
        findings.append(f"FAIL: {scope}: `complete` is true or false")
    items = data.get("items")
    if not isinstance(items, dict) or not items:
        return None, [*findings, f"FAIL: {scope}: `items` maps item ids to entries"]
    entries = {}
    for ident, raw in items.items():
        entry, problems = _entry(str(ident), raw)
        findings += [f"FAIL: {scope}: {ident}: {problem}" for problem in problems]
        if entry is not None:
            entries[str(ident)] = entry
    return (None, findings) if findings else (UnitSpec(data["complete"], entries), [])


def _lexicon_lists(data: object, keys: set[str]) -> bool:
    """Whether `data` holds exactly `keys`, with `keywords` and `symbols` as lists of strings."""
    return isinstance(data, dict) and set(data) == keys and all(
        isinstance(data[key], list) and all(map(_text, data[key])) for key in LEXICON_KEYS)


def load_lexicon(package: Path, units: Iterable[str]) -> tuple[Lexicon | None, list[str]]:
    """The book's operator lexicon, `<book>/variants/lexicon.yaml`; `units` are the folder names of
    the book's units, the only ones it may add entries for."""
    scope = f"{package.name}/{LEXICON_FILE}"
    data, findings = _load_yaml(package / LEXICON_FILE, scope)
    if findings:
        return None, findings
    if not _lexicon_lists(data, LEXICON_KEYS | set(data) & {"units"}):
        return None, [(f"FAIL: {scope}: holds exactly `keywords` and `symbols`, lists of strings, "
                       "and an optional `units`")]
    extra = data.get("units", {})
    if not isinstance(extra, dict):
        return None, [f"FAIL: {scope}: `units` maps a unit's folder name to its entries"]
    known = set(units)
    for unit, lists in extra.items():
        if unit not in known:
            findings.append(f"FAIL: {scope}: units: {unit!r} is no unit of the book")
        if not _lexicon_lists(lists, LEXICON_KEYS):
            findings.append(f"FAIL: {scope}: units: {unit}: holds exactly `keywords` and "
                            "`symbols`, lists of strings")
    if findings:
        return None, findings
    return Lexicon(frozenset(data["keywords"]), tuple(data["symbols"]),
                   {unit: Lexicon(frozenset(lists["keywords"]), tuple(lists["symbols"]))
                    for unit, lists in extra.items()}), []
