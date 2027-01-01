"""Assemble, validate and write a book's site bundle (design 012 D3, D5, D7; plan 101 E).

Layout under `out_dir`:

- `book.json`: the book manifest (`book`, `release`, `entries` in syllabus order, `concepts`,
  `glossary`, `reference_md`, `settings`, `pdfs`).
- `entries/<entry-id>.json`: one unit, checkpoint or project (`lesson`, `intro`, `items`, `outro`,
  `cards`, `files`). A unit's `items` are its exercises and challenges, then its in-class Try-its
  (schema 3.0.0; plan tryit-001 B.2): each Try-it item (`kind: try-it`, label `Try it: <title>`,
  `number` its order among the unit's Try-its, `before: []`, `answer_visibility: none`) names its
  lesson `tryit-panel` block in `block` (`…/lesson/<id>#panel`), and every panel is named by exactly
  one Try-it item of its entry (`tryit_panel_findings`). A glossary concept card sits in the entry of its term's first unit.
  A registered short answer (design 018; schema 3.3.0) carries `variants`: its generated versions
  2…K as `{n, statement_md, hash}` rows (`variant_rows`), never an answer.
  `entry.concepts` (schema 2.1.0) is the manifest's `introduces`/`practices` (a checkpoint's or
  project's `practices` only), a foreign id qualified as `<book>:<id>` (`concepts.entry_concepts`).
- `files/<entry-id>/<path>`: every file a block or item lists, plus a `fixtures` item's pairs as
  `files/<entry-id>/fixtures/<stem>/<n>.in|.out` (never a converted `stdin-cases` item's: its
  inputs travel in its `cases` and its expected outputs only as hashes; plan acsl-cases-001). Only git-tracked files `allowed_source(…,
  'student')` admits (plus tracked fixtures) are copied; a solution source, `assets/verify/**` or a
  `solutions*` file is never copied (`_shippable_source` asserts it).

Determinism: JSON is written with `sort_keys=True, ensure_ascii=False, indent=1` and a trailing
newline, lists keep document order, sets are sorted, and nothing holds a timestamp or an absolute
path. `content_hash` is sha256 over the sorted `(relative path, bytes)` of every bundle file, with
`book.json` hashed without its `release` object (`_content_hash` gives the exact framing).

The report (probe statuses, unattributed concepts (items per check kind; short answers, which have
no code, are counted as exempt), classification, self-check reasons, derived
formats, fixture notes, one-token numeric `expected-output` outputs to confirm
(`single_token_outputs`), distractor fallbacks, the statement-tie `FAIL:`s (`metadata_findings`)) goes to `build/site-report/<book>.json`, never into
the bundle; `site-check` turns it into findings.

A book of another content model branches right after the `site` gate to the exporter that
`books.yaml` names for its model (`content_models`; design 014 D7, plan sep-004), before any
py4kids-only reader, and shares only the tail (`_finish`): the content hash, schema validation,
duplicate keys, the exporter's own guard, the write. `BookExport` is what such an exporter returns.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Protocol

import nbformat
from jsonschema import Draft202012Validator

from tools.books import (
    book_flag,
    book_path,
    book_subtitle,
    book_title,
    content_model,
    model_code,
    output_pdf_name,
    publication_config,
)
from tools.publish import (
    allowed_source,
    entries,
    is_hidden_solution_file,
    read_source,
)
from tools.variants.build import ItemVariants, book_variants

from . import SCHEMA_VERSION, ExportError
from .answers import SINGLE_TOKEN_NOTE, format_hash, statement_tie_findings
from .cards import concept_cards, glossary_records, predict_cards
from .classify import tag_findings
from .concepts import QualificationError, book_registry, entry_concepts
from .ids import duplicate_key_findings, missing_id_findings, panel_key
from .items import STEM, entry_content, export_item, item_concept_findings
from .lesson import lesson_export
from .probe import ProbeResult, tracked_files
from .timing import TimingCache

SCHEMA_PATH = Path(__file__).parent / "schema" / "bundle.schema.json"
PDF_EDITIONS = ("student-print", "student", "answer-key", "teacher")
RELEASE_URL = "https://github.com/weiboz0/py4kids/releases/download/{release}/{name}"
UNRELEASED = "unreleased"
ENTRY_NUMBER = re.compile(r"^(?:unit|checkpoint|project)-(\d+)-")


@dataclass
class ExportResult:
    out_dir: Path
    content_hash: str
    keys: list[str]  # every block, side-block, item and card key, in bundle order
    report: dict
    # The learner-visible text of every variant (`variant_text`), or None without variants.
    variant_text: dict | None = None


@dataclass
class Assembly:
    """A book's bundle in memory, before its content hash (`assemble_book`)."""

    book_doc: dict
    documents: dict[str, dict]  # `entries/<id>.json` -> entry
    files: dict[str, bytes]  # `files/...` -> content
    keys: list[str]
    report: dict


class ExportGuard(Protocol):
    """Reads everything that would ship."""

    def check(self, contents: dict[str, bytes]) -> None:
        """Raise `ExportError` unless the bundle's files (path -> bytes) may be written."""


class BookExport(Protocol):
    """What the exporter of a content model returns from `exporter(root, book)`.

    An exporter fails with `ExportError`. A subclass of it has no `__init__` of its own: `findings`
    must stay a list of whole `FAIL:` lines, by which `site-check` and the command line know a failure."""

    book_doc: dict  # book.json without `release`
    documents: dict[str, dict]  # `entries/<id>.json` -> entry
    files: dict[str, bytes]  # `files/...` -> content
    keys: list[str]  # every block, side-block, item and card key, in bundle order
    report: dict  # with every one of REPORT_KEYS
    guard: ExportGuard


# What `site-check` reads of a report (`check.py` `_compute`).
REPORT_KEYS = ("tag_findings", "metadata_findings", "concept_findings", "classification", "probes",
               "over_budget", "unmatched_samples", "browser_runs")


def dumps(data) -> str:
    """The bundle's one JSON encoding."""
    return json.dumps(data, sort_keys=True, ensure_ascii=False, indent=1) + "\n"


@cache
def _schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def schema_findings(relative: str, data, definition: str) -> list[str]:
    """`FAIL:` per schema error of one bundle file (`definition`: `book_file` or `entry_file`)."""
    schema = _schema()
    validator = Draft202012Validator(schema).evolve(schema=schema["$defs"][definition])
    out = []
    for error in sorted(validator.iter_errors(data), key=lambda e: (list(map(str, e.absolute_path)),
                                                                      e.message)):
        where = "/".join(str(part) for part in error.absolute_path) or "(root)"
        out.append(f"FAIL: {relative}: schema: {where}: {error.message}")
    return out


def pdf_links(book: str, release: str) -> dict | None:
    """Release PDF links by edition; None while unreleased."""
    if release == UNRELEASED:
        return None
    return {edition: RELEASE_URL.format(release=release, name=output_pdf_name(book, edition))
            for edition in PDF_EDITIONS}


def _entry_kind(entry_id: str) -> str:
    return entry_id.split("-", 1)[0]


def _entry_number(entry_id: str) -> int | None:
    match = ENTRY_NUMBER.match(entry_id)
    return int(match[1]) if match else None


def _statement_title(entry_dir: Path, kind: str) -> str:
    path = entry_dir / f"{STEM[kind]}.ipynb"
    if not path.is_file():
        return entry_dir.name
    notebook = nbformat.read(path, as_version=4)
    for cell in notebook.cells:
        if cell.cell_type == "markdown" and cell.source.startswith("# "):
            return cell.source.splitlines()[0].removeprefix("# ").strip()
    return entry_dir.name


def _shippable_source(bundle_path: str, source: Path, tracked: set[str], entry_dir: Path,
                      fixture: bool) -> None:
    """Raise unless `source` may ship: never a hidden solution file (`is_hidden_solution_file`:
    a solution source, `assets/verify/**`, a solution notebook, a `solutions*` asset or notes)."""
    relative = Path(source).resolve().relative_to(Path(entry_dir).resolve())
    if is_hidden_solution_file(relative):
        raise ValueError(f"FAIL: {bundle_path}: a solution source never ships ({relative.as_posix()})")
    if relative.as_posix() not in tracked:
        raise ValueError(f"FAIL: {bundle_path}: not a tracked student file ({relative.as_posix()})")
    if not fixture and not allowed_source(source, "student"):
        raise ValueError(f"FAIL: {bundle_path}: not a tracked student file "
                         f"(allowed_source rejects {relative.as_posix()})")


def _content_hash(contents: dict[str, bytes]) -> str:
    """sha256 over `path NUL length NUL bytes` per bundle file, in sorted path order."""
    digest = hashlib.sha256()
    for relative in sorted(contents):
        data = contents[relative]
        digest.update(relative.encode("utf-8") + b"\0" + str(len(data)).encode("ascii") + b"\0")
        digest.update(data)
    return "sha256:" + digest.hexdigest()


def _settings(root: Path, book: str) -> dict:
    heading = ""
    if book_flag(root, book, "publication"):
        heading = publication_config(root, book).lesson_heading or ""
    settings: dict = {"lesson_heading": heading}
    if book_flag(root, book, "acsl"):
        from tools.acsl import load_season

        season, _findings = load_season(root, book)
        if season and isinstance(season.get("ladder"), list):
            settings["acsl_divisions"] = list(season["ladder"])
    return settings


def _back_matter(base: Path, name: str) -> str:
    path = base / "back-matter" / name
    return read_source(path, "student") if path.is_file() else ""


def _keys_of(entry: dict) -> list[str]:
    keys = [block["key"] for block in (entry["lesson"] or {}).get("blocks", [])]
    keys += [block["key"] for block in entry["intro"]]
    for item in entry["items"]:
        keys += [block["key"] for block in item["before"]]
        keys.append(item["key"])
    keys += [block["key"] for block in entry["outro"]]
    keys += [card["key"] for card in entry["cards"]]
    return keys


def tryit_panel_findings(entry_id: str, entry: dict) -> list[str]:
    """The Try-it item <-> panel association, both ways (plan tryit-001 "Keys and identity"): every
    `try-it` item's `block` is its own key plus `#panel` and names a `tryit-panel` block of the same
    entry's lesson, and every `tryit-panel` block is named by exactly one `try-it` item."""
    lesson = entry.get("lesson") or {}
    blocks = [*lesson.get("blocks", []),  # an aio lesson has its blocks in parts
              *(block for part in lesson.get("parts", []) for block in part["blocks"])]
    panels = [block["key"] for block in blocks if block.get("type") == "tryit-panel"]
    named: dict[str, int] = {}
    findings = []
    for item in entry["items"]:
        if item.get("kind") != "try-it":
            if "block" in item:
                findings.append(f"FAIL: {item['key']}: only a Try-it item names a panel block")
            continue
        block = item.get("block")
        if block != panel_key(item["key"]):
            findings.append(f"FAIL: {item['key']}: a Try-it's block is its key plus #panel, "
                            f"not {block}")
        if block not in panels:
            findings.append(f"FAIL: {item['key']}: names no tryit-panel block of {entry_id} "
                            f"({block})")
        named[block] = named.get(block, 0) + 1
    for panel in panels:
        if named.get(panel, 0) != 1:
            findings.append(f"FAIL: {panel}: a tryit-panel block is named by "
                            f"{named.get(panel, 0)} Try-it items of {entry_id}, not 1")
    return findings


def _note_lists(report: dict, key: str, notes: list[str]) -> None:
    for note in notes:
        if note.startswith("answer_format: derived"):
            report["derived_formats"].append(key)
        elif note.startswith("fixtures: no pair matches"):
            report["unmatched_samples"].append(key)
        elif note.startswith(SINGLE_TOKEN_NOTE):
            report["single_token_outputs"].append(key)
    if notes:
        report["notes"][key] = list(notes)


def variant_rows(key: str, made: ItemVariants) -> list[dict]:
    """A registered item's shipped rows (design 018 D4): each hash is salted with the item key and
    the variant's number, and the answer itself stays here."""
    return [{"n": variant.n, "statement_md": variant.statement_md,
             "hash": format_hash(f"{key}#v{variant.n}", variant.answer, made.answer_format)}
            for variant in made.variants]


def variant_text(book: str, content_hash: str, made: dict[str, ItemVariants]) -> dict:
    """The vectors the site's build test compares its rendered variants with (plan sav-001 Part 5):
    one row per item and variant, in bundle order, with its learner-visible text (a soft line break
    is a space; a hard one or a new block is a line break). `content_hash` is the bundle's, so a
    stale file shows."""
    return {"book": book, "content_hash": content_hash,
            "rows": [{"key": key, "n": variant.n, "text": variant.text}
                     for key, item in made.items() for variant in item.variants]}


def write_variant_text(content_dir: Path, book: str, vectors: dict | None) -> Path:
    """Write the vectors to `variant-text/<book>.json` beside the content directory (`site/content`),
    or remove the file of a book without variants. It is never part of the bundle."""
    path = Path(content_dir).parent / "variant-text" / f"{book}.json"
    if vectors is None:
        path.unlink(missing_ok=True)
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(dumps(vectors), encoding="utf-8")
    return path


def export_book(root: Path, book: str, out_dir: Path, release: str = UNRELEASED,
                measure: bool = False, measure_missing: bool = False) -> ExportResult:
    """Export `book` as a bundle under `out_dir` (replacing its `book.json`, `entries/`, `files/`).

    `check.cpu_ms` comes from the committed timing cache (`tools/export/timings/<book>.json`); with
    `measure`, every fixtures solver is re-measured and the cache rewritten; with
    `measure_missing`, only the items with no entry or a stale one are (`timing.py`)."""
    root, out_dir = Path(root), Path(out_dir)
    if not book_flag(root, book, "site"):
        raise ValueError(f"{book} is not a site book (books.yaml site: true)")
    model = content_model(root, book)
    if model != "py4kids":
        return _export_packaged(root, book, model, out_dir, release)
    variants, findings = book_variants(root, book)
    if findings:
        raise ExportError(findings)
    timings = TimingCache(root, book, measure=measure, measure_missing=measure_missing)
    made = assemble_book(root, book, release, timings, variants)
    result = _finish(root, book, out_dir, release, made.book_doc, made.documents, made.files,
                     made.keys, made.report, before_write=lambda _contents: timings.save())
    if variants:
        result.variant_text = variant_text(book, result.content_hash, variants)
    return result


def assemble_book(root: Path, book: str, release: str, timings: TimingCache,
                  variants: dict[str, ItemVariants],
                  probes: dict[str, dict[str, ProbeResult]] | None = None) -> Assembly:
    """The bundle's documents and files, in memory: nothing is written.

    `probes` (entry id -> cell id -> result) stands in for running the lessons' cells. The answer
    model assembles its variant-free projection this way, with no `variants` and the shipped
    bundle's probe results (design 018 D3.6; plan sav-001 Part 2.4)."""
    base = book_path(root, book)
    registry = book_registry(root, book)
    entry_list = entries(base, "student")

    concept_lists: dict[str, dict[str, list[str]]] = {}
    unqualified: list[str] = []
    for entry_id, entry_dir in entry_list:
        try:
            concept_lists[entry_id] = entry_concepts(root, book, entry_dir, _entry_kind(entry_id))
        except QualificationError as error:
            unqualified += str(error).splitlines()
    if unqualified:
        raise ExportError(unqualified)

    missing = [finding for entry_id, entry_dir in entry_list
               for stem in ("lesson", STEM[_entry_kind(entry_id)])
               if (entry_dir / f"{stem}.ipynb").is_file()
               for finding in missing_id_findings(entry_dir / f"{stem}.ipynb")]
    if missing:
        raise ExportError(missing)

    glossary = glossary_records(_back_matter(base, "glossary.md"))
    cards_by_unit: dict[int, list[dict]] = {}
    concept_card_list = concept_cards(list(registry.concepts), glossary, book=book)
    for record, card in zip(glossary, concept_card_list, strict=True):
        cards_by_unit.setdefault(min(record["units"]), []).append(card)
    unit_numbers = {_entry_number(entry_id) for entry_id, _ in entry_list
                    if _entry_kind(entry_id) == "unit"}
    orphan = sorted(set(cards_by_unit) - unit_numbers)
    if orphan:
        raise ValueError(f"FAIL: {book}: glossary cites units with no syllabus entry: {orphan}")

    report: dict = {
        "book": book, "probes": {}, "concept_findings": [], "tag_findings": [], "metadata_findings": [],
        "unattributed": {"blocks": [], "items": {}, "short_answer_exempt": 0},
        "classification": {},
        "self_check": {}, "derived_formats": [], "unmatched_samples": [], "single_token_outputs": [],
        "over_budget": {},
        "notes": {}, "distractor_fallbacks": {}, "tryits": {},
        "browser_runs": [],  # every block of a Python book runs: there is nothing to verify
    }
    classification = {"total": 0, "confirmed": 0, "by_kind": {}, "unconfirmed": []}
    documents: dict[str, dict] = {}
    copies: dict[str, Path] = {}
    keys: list[str] = []
    book_entries = []

    for entry_id, entry_dir in entry_list:
        kind = _entry_kind(entry_id)
        if kind == "unit":
            # A judge book's unit cases.yaml is validated whenever it exists, with or without
            # Try-it material (plan acsl-tryit-001): only `try-its:`, well formed.
            from tools.cases import judge_unit_cases_findings

            problems = judge_unit_cases_findings(root, book, entry_dir)
            if problems:
                raise ExportError(problems)
        tracked = set(tracked_files(entry_dir))
        lesson = None
        if kind == "unit" and (entry_dir / "lesson.ipynb").is_file():
            lesson = lesson_export(root, book, entry_dir, registry=registry,
                                   probes=None if probes is None else probes.get(entry_id, {}))
            report["concept_findings"] += lesson.findings
            report["unattributed"]["blocks"] += lesson.unattributed
            for key, result in lesson.probes.items():
                report["probes"][key] = {"status": result.status, "detail": result.detail}
        intro: list[dict] = []
        outro: list[dict] = []
        item_data: list[dict] = []
        fixture_sources: dict[str, Path] = {}
        if (entry_dir / f"{STEM[kind]}.ipynb").is_file():
            content = entry_content(root, book, entry_dir, kind)
            intro, outro = content.intro, content.outro
            report["concept_findings"] += item_concept_findings(root, book, content.items)
            for item in content.items:
                report["tag_findings"] += tag_findings(item)
                exported = export_item(root, book, item, timings)
                data = exported.data
                report["metadata_findings"] += statement_tie_findings(item, exported.kind)
                item_data.append(data)
                key = data["key"]
                if key in variants:
                    data["variants"] = variant_rows(key, variants[key])
                classification["total"] += 1
                classification["by_kind"][exported.kind] = (
                    classification["by_kind"].get(exported.kind, 0) + 1)
                if exported.confirmed:
                    classification["confirmed"] += 1
                else:
                    classification["unconfirmed"].append(key)
                if exported.kind == "self-check":
                    report["self_check"][key] = exported.reason
                if not data["concepts"]:
                    # A short answer has no code to attribute concepts from: not content work.
                    if exported.kind == "answer":
                        report["unattributed"]["short_answer_exempt"] += 1
                    else:
                        report["unattributed"]["items"].setdefault(exported.kind, []).append(key)
                if data["check"]["kind"] == "fixtures":
                    from .answers import fixture_files

                    sources = dict(fixture_files(root, book, item))
                    for case in data["check"]["cases"]:
                        for field in ("in_file", "out_file"):
                            fixture_sources[case[field]] = sources[case[field]]
                    if data["check"]["over_budget"]:
                        report["over_budget"][key] = list(data["check"]["over_budget"])
                _note_lists(report, key, exported.notes)
        # The unit's Try-its, after its exercises (plan tryit-001 B.2). Their kind comes from
        # cases.yaml (`answers.tryit_kind`), so they stay out of the check-* classification counts.
        for item in (lesson.tryits if lesson else []):
            report["tag_findings"] += tag_findings(item)
            exported = export_item(root, book, item, timings)
            data = exported.data
            data["block"] = panel_key(data["key"])
            if data["key"] in variants:
                data["variants"] = variant_rows(data["key"], variants[data["key"]])
            report["metadata_findings"] += statement_tie_findings(item, exported.kind)
            report["tryits"][data["key"]] = exported.kind
            item_data.append(data)
            _note_lists(report, data["key"], exported.notes)

        cards = predict_cards(lesson.blocks) if lesson else []
        if kind == "unit":
            cards += cards_by_unit.get(_entry_number(entry_id), [])
        blocks = lesson.blocks if lesson else []
        listed: list[str] = []
        for block in [*blocks, *intro, *outro]:
            listed += block.get("files", [])
        for data in item_data:
            listed += data["files"]
            for block in data["before"]:
                listed += block.get("files", [])
        listed += list(fixture_sources)
        prefix = f"files/{entry_id}/"
        for bundle_path in listed:
            if not bundle_path.startswith(prefix):
                raise ValueError(f"FAIL: {bundle_path}: listed outside its entry {entry_id}")
            fixture = bundle_path in fixture_sources
            source = fixture_sources[bundle_path] if fixture else entry_dir / bundle_path[len(prefix):]
            _shippable_source(bundle_path, source, tracked, entry_dir, fixture)
            copies[bundle_path] = source

        title = lesson.title if lesson else _statement_title(entry_dir, kind)
        entry = {
            "schema_version": SCHEMA_VERSION,
            "entry": {"id": entry_id, "kind": kind, "title": title,
                      "concepts": concept_lists[entry_id]},
            "lesson": {"blocks": blocks} if lesson else None,
            "intro": intro, "items": item_data, "outro": outro, "cards": cards,
            "files": sorted(set(listed)),
        }
        association = tryit_panel_findings(entry_id, entry)
        if association:
            raise ExportError(association)
        documents[f"entries/{entry_id}.json"] = entry
        keys += _keys_of(entry)
        book_entries.append({"id": entry_id, "kind": kind, "title": title,
                             "number": _entry_number(entry_id), "file": f"entries/{entry_id}.json"})

    for card in concept_card_list:
        report["distractor_fallbacks"].update(
            {card["key"]: len(card["distractors"])} if len(card["distractors"]) < 3 else {})
    report["classification"] = classification

    book_doc = {
        "schema_version": SCHEMA_VERSION,
        "book": {"id": book, "title": book_title(root, book), "subtitle": book_subtitle(root, book),
                 "flags": {"acsl": book_flag(root, book, "acsl"),
                           "judge": book_flag(root, book, "judge")}},
        "entries": book_entries,
        "concepts": [dict(concept) for concept in registry.concepts],
        "glossary": glossary,
        "reference_md": _back_matter(base, "quick-reference.md"),
        "settings": _settings(root, book),
        "pdfs": pdf_links(book, release),
    }

    files = {bundle_path: source.read_bytes() for bundle_path, source in copies.items()}
    return Assembly(book_doc, documents, files, keys, report)


def export_findings(book: str, made: BookExport) -> list[str]:
    """`FAIL:` for each part of `BookExport` that an exporter left out."""
    missing = [name for name in BookExport.__annotations__ if not hasattr(made, name)]
    if "guard" not in missing and not callable(getattr(made.guard, "check", None)):
        missing.append("guard.check")
    found = [f"FAIL: {book}: its exporter returns no {name}" for name in missing]
    if "report" in missing:
        return found
    if not isinstance(made.report, dict):
        return [*found, f"FAIL: {book}: its exporter returns a report that is no mapping"]
    return found + [f"FAIL: {book}: its exporter returns no report[{key!r}]" for key in REPORT_KEYS
                    if key not in made.report]


def failure_lines(book: str, error: ValueError) -> list[str]:
    """What a failed export says: always with a `FAIL:` line, by which the callers know the failure, also when
    an exporter's error has no text or forgot the word."""
    if isinstance(error, ExportError) and any(line.startswith("FAIL:") for line in error.findings):
        return list(error.findings)
    lines = error.findings if isinstance(error, ExportError) else str(error).splitlines()
    lines = [line if line.startswith("FAIL:") else f"FAIL: {book}: export: {line}" for line in lines if line.strip()]
    return lines or [f"FAIL: {book}: export: {type(error).__name__} without a message"]


def _export_packaged(root: Path, book: str, model: str, out_dir: Path, release: str) -> ExportResult:
    """A book whose model has its own exporter: that builds the entries and book fields, and its guard
    runs on the final contents before the write; the tail is shared."""
    made: BookExport = model_code(root, model, "exporter")(root, book)
    if problems := export_findings(book, made):
        raise ExportError(problems)
    return _finish(root, book, out_dir, release, made.book_doc, made.documents, made.files,
                   made.keys, made.report, before_write=made.guard.check)


def _finish(root: Path, book: str, out_dir: Path, release: str, book_doc: dict,
            documents: dict[str, dict], files: dict[str, bytes], keys: list[str], report: dict,
            before_write) -> ExportResult:
    """The shared tail: content hash, schema validation, duplicate keys, `before_write`, the write
    and the report."""
    contents: dict[str, bytes] = {"book.json": dumps(book_doc).encode("utf-8")}
    for relative, document in documents.items():
        contents[relative] = dumps(document).encode("utf-8")
    for bundle_path, data in files.items():
        contents[bundle_path] = data
    content_hash = _content_hash(contents)
    book_doc["release"] = {"tag": release, "content_hash": content_hash}
    contents["book.json"] = dumps(book_doc).encode("utf-8")

    problems = schema_findings("book.json", json.loads(contents["book.json"]), "book_file")
    for relative in documents:
        problems += schema_findings(relative, json.loads(contents[relative]), "entry_file")
    problems += duplicate_key_findings(keys)
    if problems:
        raise ExportError(problems)
    before_write(contents)

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "book.json").unlink(missing_ok=True)
    for part in ("entries", "files"):
        shutil.rmtree(out_dir / part, ignore_errors=True)
    for relative in sorted(contents):
        path = out_dir / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(contents[relative])

    report_path = root / "build" / "site-report" / f"{book}.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(dumps(report), encoding="utf-8")
    return ExportResult(out_dir, content_hash, keys, json.loads(dumps(report)))
