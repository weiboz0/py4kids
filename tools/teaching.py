"""`teaching-check`: the `teaches:` teaching markers (design 015 D4; plan site-ux-001 Phase B.2).

Each lesson cell that opens a concept's teaching section carries cell metadata
`teaches: [concept-id, ...]`. For every unit of a book:

- every manifest `concepts.introduces` id is marked exactly once, and no marker names an id
  outside the unit's `introduces:`;
- a marker sits on a markdown cell whose source begins with `### ` or `## Lesson N`
  (followed by `:`, `—`, `–` or `-`);
- a marker comes after the unit's opening hook (every cell before the first `## Lesson N`
  heading, which holds `### You will learn`) and is never on `### You will learn`;
- every `###` heading opens its cell (no `###` line after a markdown cell's first line,
  fenced code excluded), except in cell 0, the opener, which the export and the book render
  whole as one panel (plan acsl-cases-001 content review).

Concept detection (`tools.export.concepts.cell_concepts`, the scan the site export attributes
lesson blocks with) is a cross-check only: when it first finds an introduced concept in a
section other than the one its marker opens, the check prints a `WARN:` line, never a failure.
`MANUAL_ONLY` ids get no warning. The CLI fails only on `FAIL:` lines.

The rules apply to books carrying the `teaching_markers` registry flag. On any other book the
check only fails a stray `teaches:` marker (markers need the flag), like acsl-check's no-op.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

from tools.books import book_flag
from tools.concept_scan import MANUAL_ONLY, _python_fences
from tools.notebooks import _fail, _strip_markdown_fences, read_nb, unit_dirs

LESSON_HEADING = re.compile(r"## Lesson \d+\s*[:—–-]")
SECTION_HEADING = re.compile(r"### \S")
ANY_HEADING = re.compile(r"#{1,3} \S")
FLAG = "teaching_markers"
YOU_WILL_LEARN = re.compile(r"### You will learn\b")


def _warn(scope: str, detail: str) -> str:
    return f"WARN: {scope}: {detail}"


def _first_line(source: str) -> str:
    return source.split("\n", 1)[0]


def _is_marker_cell(cell) -> bool:
    if cell.cell_type != "markdown":
        return False
    first = _first_line(cell.source)
    return bool(SECTION_HEADING.match(first) or LESSON_HEADING.match(first))


def _introduces(unit_dir: Path) -> tuple[list[str] | None, str | None]:
    path = unit_dir / "manifest.yaml"
    if not path.is_file():
        return None, "missing manifest.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    concepts = data.get("concepts") if isinstance(data, dict) else None
    ids = concepts.get("introduces", []) if isinstance(concepts, dict) else []
    if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
        return None, "manifest concepts.introduces must be a list of concept ids"
    return ids, None


def _cell_detections(cell, registry) -> set[str]:
    """The registered concepts the site export attributes to this cell (override, else scan)."""
    from tools.export.concepts import cell_concepts

    override = cell.metadata.get("concepts")
    if isinstance(override, list) and all(isinstance(v, str) for v in override):
        return set(override) & registry.ids
    if cell.cell_type == "code":
        return set(cell_concepts(registry.profile, registry.ids, cell.source))
    if cell.cell_type == "markdown":
        fences, _open = _python_fences(cell.source)
        found: set[str] = set()
        for fence in fences:
            found |= set(cell_concepts(registry.profile, registry.ids, fence))
        return found
    return set()


def _registry(root: Path, book: str):
    from tools.export.concepts import book_registry

    try:
        return book_registry(root, book)
    except (OSError, KeyError, TypeError, yaml.YAMLError):
        return None


def _unit_findings(unit_dir: Path, registry) -> list[str]:
    scope = unit_dir.name
    findings: list[str] = []
    introduces, problem = _introduces(unit_dir)
    if problem:
        return [_fail(scope, problem)]
    lesson = unit_dir / "lesson.ipynb"
    if not lesson.is_file():
        return [_fail(scope, "missing lesson.ipynb")]
    cells = read_nb(lesson).cells

    # Every `###` heading opens its cell, except in cell 0: the opener, which the export and the
    # book render whole as one panel (`opener_hook`, `render_chapter`), its own headings inside it.
    for cell in cells[1:]:
        if cell.cell_type != "markdown":
            continue
        later = _strip_markdown_fences(cell.source).split("\n")[1:]
        for line in later:
            if line.startswith("###") and (len(line) == 3 or line[3] in " \t"):
                findings.append(_fail(
                    scope, f"cell {cell.get('id')}: `###` heading not at the start of its cell: "
                    f"{line.strip()!r}"))

    first_lesson = next(
        (i for i, cell in enumerate(cells)
         if cell.cell_type == "markdown" and LESSON_HEADING.match(_first_line(cell.source))),
        None,
    )
    if first_lesson is None:
        findings.append(_fail(scope, "lesson.ipynb has no `## Lesson N` heading cell"))

    marked: dict[str, list[int]] = {}
    for index, cell in enumerate(cells):
        if "teaches" not in cell.metadata:
            continue
        cell_id = cell.get("id")
        value = cell.metadata["teaches"]
        if not isinstance(value, list) or not value or not all(isinstance(v, str) for v in value):
            findings.append(_fail(
                scope, f"cell {cell_id}: teaches must be a non-empty list of concept ids"))
            continue
        if not _is_marker_cell(cell):
            findings.append(_fail(
                scope, f"cell {cell_id}: teaches marker must sit on a markdown cell that begins "
                "with `### ` or `## Lesson N`"))
        elif YOU_WILL_LEARN.match(_first_line(cell.source)):
            findings.append(_fail(
                scope, f"cell {cell_id}: teaches marker on `### You will learn`"))
        if first_lesson is not None and index < first_lesson:
            findings.append(_fail(
                scope, f"cell {cell_id}: teaches marker inside the opening hook "
                "(before the first `## Lesson N`)"))
        for concept in value:
            if concept not in introduces:
                findings.append(_fail(
                    scope, f"cell {cell_id}: teaches {concept}, which is not in this unit's "
                    "introduces"))
            marked.setdefault(concept, []).append(index)

    for concept in introduces:
        places = marked.get(concept, [])
        if not places:
            findings.append(_fail(scope, f"introduced concept {concept} has no teaches marker"))
        elif len(places) > 1:
            ids = ", ".join(str(cells[i].get("id")) for i in places)
            findings.append(_fail(
                scope, f"introduced concept {concept} is marked {len(places)} times (cells {ids})"))

    if registry is None:
        return findings
    # Detection cross-check: the section (nearest heading cell at or before) where detection
    # first finds each introduced concept should be the section its marker opens.
    opener: int | None = None
    first_seen: dict[str, tuple[int, int | None]] = {}
    for index, cell in enumerate(cells):
        if cell.cell_type == "markdown" and ANY_HEADING.match(_first_line(cell.source)):
            opener = index
        for concept in _cell_detections(cell, registry):
            first_seen.setdefault(concept, (index, opener))
    for concept in introduces:
        places = marked.get(concept, [])
        if len(places) != 1 or concept in MANUAL_ONLY or concept not in first_seen:
            continue
        index, section = first_seen[concept]
        if section != places[0]:
            findings.append(_warn(
                scope, f"concept {concept}: detection first finds it in cell "
                f"{cells[index].get('id')}, outside the section its marker (cell "
                f"{cells[places[0]].get('id')}) opens"))
    return findings


def teaching_findings(root: Path, book: str, unit: str | None = None) -> list[str]:
    """`FAIL:` findings for the teaching-marker rules, plus `WARN:` detection cross-checks."""
    units, findings = unit_dirs(root, book, unit)
    if findings:
        return findings
    if not book_flag(root, book, FLAG):
        for unit_dir in units:
            lesson = unit_dir / "lesson.ipynb"
            if lesson.is_file() and any("teaches" in c.metadata for c in read_nb(lesson).cells):
                findings.append(_fail(
                    unit_dir.name, f"teaches markers need the {FLAG!r} book flag"))
        return findings
    registry = _registry(root, book)
    for unit_dir in units:
        findings += _unit_findings(unit_dir, registry)
    return findings
