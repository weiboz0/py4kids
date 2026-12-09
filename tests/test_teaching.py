"""teaching-check: the lesson `teaches:` markers (design 015 D4; plan site-ux-001 Phase B.2)."""

from __future__ import annotations

from pathlib import Path

import nbformat
import pytest
import yaml
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

from tools.cli import main
from tools.teaching import teaching_findings

REPO = Path(__file__).resolve().parents[1]
BOOK = "tb"
UNIT = "unit-01-choices"


def md(source, teaches=None):
    cell = new_markdown_cell(source)
    if teaches is not None:
        cell.metadata["teaches"] = teaches
    return cell


def default_cells():
    return [
        md("# Choices\n\nA hook that opens the unit."),
        md("### You will learn\n\n- choose with `if`\n- repeat with `while`"),
        md("## Lesson 1: Choose and repeat"),
        md("### Choosing with `if`\n\nAn `if` runs its block when the test is true.",
           teaches=["if-statement"]),
        new_code_cell("x = 1\nif x > 0:\n    print('positive')"),
        md("### Repeating with `while`\n\nA `while` loop repeats.", teaches=["while-loop"]),
        new_code_cell("n = 0\nwhile n < 3:\n    n = n + 1"),
    ]


def build(root: Path, cells, introduces=("if-statement", "while-loop"), flagged=True) -> Path:
    unit_dir = root / BOOK / "units" / UNIT
    unit_dir.mkdir(parents=True, exist_ok=True)
    manifest = {"id": UNIT, "kind": "unit",
                "concepts": {"introduces": list(introduces), "requires": [], "practices": []}}
    (unit_dir / "manifest.yaml").write_text(yaml.safe_dump(manifest), encoding="utf-8")
    curriculum = root / BOOK / "curriculum"
    curriculum.mkdir(parents=True, exist_ok=True)
    (curriculum / "concepts.yaml").write_text(yaml.safe_dump({"concepts_version": 1, "concepts": [
        {"id": "if-statement", "name": "if statements", "category": "control"},
        {"id": "while-loop", "name": "while loops", "category": "loops"},
        {"id": "comparison", "name": "Comparison operators", "category": "control"},
        {"id": "print", "name": "Printing output", "category": "io"},
    ]}), encoding="utf-8")
    nbformat.write(new_notebook(cells=cells), unit_dir / "lesson.ipynb")
    (root / "books.yaml").write_text(yaml.safe_dump({"books_version": 2, "books": [
        {"id": BOOK, "number": 1, "root": BOOK, "title": "T", "subtitle": "t",
         "depends_on": [], "teaching_markers": flagged},
    ]}), encoding="utf-8")
    return root


def fails(findings):
    return [f for f in findings if f.startswith("FAIL:")]


def test_a_well_marked_unit_passes(tmp_path):
    assert teaching_findings(build(tmp_path, default_cells()), BOOK) == []
    assert main(["--root", str(tmp_path), "--book", BOOK, "teaching-check"]) == 0


def test_a_missing_marker_fails(tmp_path):
    cells = default_cells()
    del cells[5].metadata["teaches"]
    found = fails(teaching_findings(build(tmp_path, cells), BOOK))
    assert found == [f"FAIL: {UNIT}: introduced concept while-loop has no teaches marker"]
    assert main(["--root", str(tmp_path), "--book", BOOK, "teaching-check"]) == 1


def test_a_duplicate_marker_fails(tmp_path):
    cells = default_cells()
    cells[5].metadata["teaches"] = ["while-loop", "if-statement"]
    found = fails(teaching_findings(build(tmp_path, cells), BOOK))
    assert len(found) == 1 and "if-statement is marked 2 times" in found[0]


def test_a_foreign_id_fails(tmp_path):
    cells = default_cells()
    cells[5].metadata["teaches"] = ["while-loop", "comparison"]
    found = fails(teaching_findings(build(tmp_path, cells), BOOK))
    assert len(found) == 1 and "teaches comparison, which is not in this unit's introduces" in found[0]


def test_a_mid_section_marker_fails(tmp_path):
    cells = default_cells()
    del cells[5].metadata["teaches"]
    cells.insert(6, md("**Notice:** the loop stops at 3.", teaches=["while-loop"]))
    found = fails(teaching_findings(build(tmp_path, cells), BOOK))
    assert len(found) == 1 and "must sit on a markdown cell that begins with" in found[0]


def test_a_marker_on_a_code_cell_fails(tmp_path):
    cells = default_cells()
    del cells[5].metadata["teaches"]
    cells[6].metadata["teaches"] = ["while-loop"]
    found = fails(teaching_findings(build(tmp_path, cells), BOOK))
    assert len(found) == 1 and "must sit on a markdown cell" in found[0]


@pytest.mark.parametrize("separator", [":", "—", "–", "-"])
def test_a_marker_on_the_lesson_heading_passes(tmp_path, separator):
    cells = default_cells()
    del cells[3].metadata["teaches"]
    cells[2] = md(f"## Lesson 1{separator} Choose and repeat", teaches=["if-statement"])
    assert fails(teaching_findings(build(tmp_path, cells), BOOK)) == []


def test_a_marker_in_the_hook_fails(tmp_path):
    cells = default_cells()
    del cells[3].metadata["teaches"]
    cells.insert(1, md("### Why choices matter", teaches=["if-statement"]))
    found = fails(teaching_findings(build(tmp_path, cells), BOOK))
    assert len(found) == 1 and "inside the opening hook" in found[0]


def test_a_marker_on_you_will_learn_fails(tmp_path):
    cells = default_cells()
    del cells[3].metadata["teaches"]
    cells[1].metadata["teaches"] = ["if-statement"]
    found = fails(teaching_findings(build(tmp_path, cells), BOOK))
    assert any("on `### You will learn`" in f for f in found)
    assert any("inside the opening hook" in f for f in found)


def test_a_mid_cell_section_heading_fails(tmp_path):
    cells = default_cells()
    cells[4:6] = [md("Trailing text of the if section.\n\n### Repeating with `while`\n\nRepeat.",
                     teaches=None)]
    cells.insert(4, new_code_cell("x = 1\nif x > 0:\n    print('positive')"))
    cells[5].metadata["teaches"] = ["while-loop"]
    found = fails(teaching_findings(build(tmp_path, cells), BOOK))
    assert any("`###` heading not at the start of its cell" in f for f in found)
    assert any("must sit on a markdown cell that begins with" in f for f in found)


def test_the_opener_cell_may_hold_section_headings(tmp_path):
    """Cell 0 is the opener: one panel in the site and the book, so its `###` sections (Input,
    Sample, Constraints) stay inside it; any other cell's mid-cell `###` still fails."""
    cells = default_cells()
    cells[0] = md(cells[0].source + "\n\n### Input\n\nOne line.\n\n### Constraints\n\nSmall.",
                  teaches=None)
    assert fails(teaching_findings(build(tmp_path, cells), BOOK)) == []
    cells[1] = md(cells[1].source + "\n\n### Sample\n\nx", teaches=None)
    found = fails(teaching_findings(build(tmp_path, cells), BOOK))
    assert any("`###` heading not at the start of its cell" in f for f in found)


def test_a_hash_comment_inside_a_fence_is_not_a_heading(tmp_path):
    cells = default_cells()
    cells.insert(4, md("Read this program:\n\n```python\n### a comment\nx = 1\n```"))
    assert fails(teaching_findings(build(tmp_path, cells), BOOK)) == []


def test_a_detection_mismatch_warns_but_passes(tmp_path):
    cells = default_cells()
    # The `if` section's example also loops, so detection first sees while-loop there.
    cells[4] = new_code_cell("x = 1\nwhile x < 3:\n    x = x + 1\nif x > 0:\n    print(x)")
    findings = teaching_findings(build(tmp_path, cells), BOOK)
    assert fails(findings) == []
    assert len(findings) == 1 and findings[0].startswith(f"WARN: {UNIT}: concept while-loop")
    assert main(["--root", str(tmp_path), "--book", BOOK, "teaching-check"]) == 0


def test_manual_only_ids_get_no_warning(tmp_path):
    # `print` is first used in the `if` section's code, before its own (later) section; it is
    # MANUAL_ONLY, so detection does not warn about it.
    cells = default_cells()
    cells.append(md("### Printing", teaches=["print"]))
    cells.append(new_code_cell("print('hello')"))
    root = build(tmp_path, cells, introduces=("if-statement", "while-loop", "print"))
    assert teaching_findings(root, BOOK) == []


def test_an_unflagged_book_only_rejects_stray_markers(tmp_path):
    cells = default_cells()
    del cells[5].metadata["teaches"]  # would be a missing marker on a flagged book
    found = teaching_findings(build(tmp_path, cells, flagged=False), BOOK)
    assert found == [f"FAIL: {UNIT}: teaches markers need the 'teaching_markers' book flag"]
    del cells[3].metadata["teaches"]
    assert teaching_findings(build(tmp_path, cells, flagged=False), BOOK) == []


def test_python_concepts_markers_pass():
    assert fails(teaching_findings(REPO, "python-concepts")) == []


def test_ci_local_runs_teaching_check_for_flagged_books():
    text = (REPO / "scripts/ci-local.sh").read_text(encoding="utf-8")
    step4 = text[text.index('step "4/7'):text.index('step "5/7')]
    guard = step4.index('if has_flag teaching_markers "$flags"; then')
    assert step4.index('book_run "$book" teaching-check', guard) > guard
    books = {b["id"]: b for b in yaml.safe_load((REPO / "books.yaml").read_text())["books"]}
    assert books["python-concepts"].get("teaching_markers") is True
