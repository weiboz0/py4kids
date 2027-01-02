from pathlib import Path

import pytest
import yaml

from tools.books import (
    SLIDE_DEFAULTS,
    SiteConfigError,
    SlideAllow,
    SlideConfig,
    aio_round,
    books_with_content_model,
    books_with_flag,
    content_model,
    publication_config_errors,
    qualified_concept_id_pattern,
    site_config,
    site_config_errors,
)

REPO = Path(__file__).resolve().parents[1]
FLAGS = ("publication", "judge", "patterns", "acsl", "site", "runs_code", "labs", "teaching_markers",
         "test_cases", "try_its_complete", "answer_variants")


def test_dependency_group_is_a_string_not_a_flag():
    # `dependency_group` is a routing VALUE, not a boolean feature flag (design 011 §7): it names
    # the pyproject [dependency-groups] entry ci-local runs the book's heavy commands under. So it
    # must NOT be one of FLAGS (else the step-1 flag tuple would break).
    assert "dependency_group" not in FLAGS
    text = (REPO / "books.yaml").read_text(encoding="utf-8")
    assert "`dependency_group`" in text  # documented in the registry comment block


def test_ci_local_reads_dependency_group_separately_from_the_flags():
    text = (REPO / "scripts/ci-local.sh").read_text(encoding="utf-8")
    # Read as a SEPARATE value line, leaving the boolean-flag tuple intact.
    assert 'book.get("dependency_group")' in text
    assert "uv run --group" in text


def test_registry_documents_every_flag():
    text = (REPO / "books.yaml").read_text(encoding="utf-8")
    for flag in FLAGS:
        assert f"#   {flag}:" in text
    assert "coverage-map v2" in text  # `patterns` covers the markdown concept scan too
    assert "`peers`" in text


def test_ci_local_reads_every_flag():
    text = (REPO / "scripts/ci-local.sh").read_text(encoding="utf-8")
    assert ('for flag in ("publication", "judge", "patterns", "acsl", "site", "runs_code", "labs", '
            '"teaching_markers", "test_cases", "try_its_complete", "answer_variants")') in text
    assert 'has_flag acsl "$flags"' in text and "acsl-check" in text
    assert 'has_flag labs "$flags"' in text and "lab-check" in text
    assert 'has_flag teaching_markers "$flags"' in text and "teaching-check" in text
    assert 'has_flag test_cases "$flags"' in text and "cases-check" in text
    # An aio book may have test cases, teaching markers and Try-its (design 019).
    assert '("judge", "patterns", "acsl", "labs", "answer_variants") if flag in book' in text


def test_qualified_concept_ids_use_registry_owners(tmp_path):
    from tools.books import qualified_concept_id_pattern

    (tmp_path / "books.yaml").write_text(
        "books_version: 2\nbooks:\n- {id: usaco-silver, root: usaco-silver, depends_on: []}\n",
        encoding="utf-8",
    )
    assert qualified_concept_id_pattern(tmp_path).fullmatch("usaco-silver:bfs")
    assert not qualified_concept_id_pattern(tmp_path / "empty").fullmatch(":x")


# --- the `site` flag and per-book site.yaml (design 012 D1, plan 101 A) ----------------------


AIO_ROW = {"exporter": "aio_tools.site_export:export_aio", "cli": "aio_tools.cli:main"}


def make_registry(tmp_path: Path, books: list[dict], models: object = None) -> Path:
    """Write a minimal `books.yaml` (books_version 2) and one folder per book under tmp_path; `models` is
    its `content_models`."""
    entries = [{"root": book["id"], "depends_on": [], **book} for book in books]
    top = {} if models is None else {"content_models": models}
    (tmp_path / "books.yaml").write_text(
        yaml.safe_dump({"books_version": 2, **top, "books": entries}, sort_keys=False), encoding="utf-8"
    )
    for book in books:
        (tmp_path / book["id"]).mkdir(exist_ok=True)
    return tmp_path


def test_site_config_validation(tmp_path):
    root = make_registry(tmp_path, books=[{"id": "b", "site": True}])
    path = tmp_path / "b" / "site.yaml"
    path.write_text("classification: maybe\nfixture_budget_kb: 130\n")
    assert site_config_errors(root, "b") == [
        "FAIL: b/site.yaml: classification must be one of: proposed, confirmed"
    ]
    path.write_text("classification: proposed\nfixture_budget_kb: 130\nextra: 1\n")
    assert site_config_errors(root, "b") == ["FAIL: b/site.yaml: unknown key: extra"]
    path.write_text("classification: confirmed\nfixture_budget_kb: 0\n")
    assert site_config_errors(root, "b") == [
        "FAIL: b/site.yaml: fixture_budget_kb must be a positive integer"
    ]
    path.write_text("classification: proposed\n")
    assert site_config_errors(root, "b") == ["FAIL: b/site.yaml: missing key: fixture_budget_kb"]
    path.write_text("[1, 2]\n")
    assert site_config_errors(root, "b") == ["FAIL: b/site.yaml: must be a mapping"]
    path.write_text("classification: confirmed\nfixture_budget_kb: 64\n")
    assert site_config_errors(root, "b") == []
    config = site_config(root, "b")
    assert (config.classification, config.fixture_budget_kb) == ("confirmed", 64)
    with pytest.raises(AttributeError):
        config.classification = "proposed"  # frozen


def test_site_config_invalid_raises(tmp_path):
    root = make_registry(tmp_path, books=[{"id": "b", "site": True}])
    (tmp_path / "b" / "site.yaml").write_text("classification: maybe\nfixture_budget_kb: 130\n")
    with pytest.raises(SiteConfigError, match="classification must be one of"):
        site_config(root, "b")


def test_site_book_needs_site_yaml(tmp_path):
    root = make_registry(tmp_path, books=[{"id": "b", "site": True}])
    with pytest.raises(SiteConfigError, match="site: true but b/site.yaml is missing"):
        site_config(root, "b")
    assert site_config_errors(root, "b") == [
        "FAIL: b: site: true but b/site.yaml is missing (design 012 D1)"
    ]


# --- the optional `slides:` block (plan 103 D6) ---------------------------------------------


def test_slide_defaults_match_the_site():
    """The site's slide rules (site/src/lib/slides.ts DEFAULT_LIMITS) use the same defaults."""
    text = (REPO / "site" / "src" / "lib" / "slides.ts").read_text(encoding="utf-8")
    for key, value in SLIDE_DEFAULTS.items():
        camel = "".join(part.capitalize() if i else part for i, part in enumerate(key.split("_")))
        assert f"  {camel}: {value}," in text
    assert SLIDE_DEFAULTS == {"max_words": 90, "max_unit_words": 150, "max_table_rows": 12,
                              "max_code_lines": 40}


def test_slides_default_when_absent(tmp_path):
    root = make_registry(tmp_path, books=[{"id": "b", "site": True}])
    (tmp_path / "b" / "site.yaml").write_text("classification: proposed\nfixture_budget_kb: 130\n")
    assert site_config(root, "b").slides == SlideConfig()
    assert SlideConfig().max_words == 90 and SlideConfig().allow == ()


def test_slides_block_valid(tmp_path):
    root = make_registry(tmp_path, books=[{"id": "b", "site": True}])
    (tmp_path / "b" / "site.yaml").write_text(
        "classification: proposed\nfixture_budget_kb: 130\nslides:\n  max_words: 80\n"
        "  max_code_lines: 50\n  allow:\n    - key: b/unit-01-x/lesson/c1\n      reason: ' one table '\n"
    )
    assert site_config_errors(root, "b") == []
    slides = site_config(root, "b").slides
    assert slides == SlideConfig(max_words=80, max_unit_words=150, max_table_rows=12, max_code_lines=50,
                                 allow=(SlideAllow(key="b/unit-01-x/lesson/c1", reason="one table"),))


@pytest.mark.parametrize(("block", "error"), [
    ("slides: 3", "slides: must be a mapping"),
    ("slides:\n  max_lines: 3", "slides: unknown key: max_lines"),
    ("slides:\n  max_words: 0", "slides: max_words must be a positive integer"),
    ("slides:\n  max_table_rows: true", "slides: max_table_rows must be a positive integer"),
    ("slides:\n  max_unit_words: 2.5", "slides: max_unit_words must be a positive integer"),
    ("slides:\n  max_words: 200", "slides: max_words (200) must not exceed max_unit_words (150)"),
    ("slides:\n  allow: {key: a}", "slides: allow must be a list of {key, reason} mappings"),
    ("slides:\n  allow: [a]", "slides: allow[0]: must be a mapping with key and reason"),
    ("slides:\n  allow: [{key: a}]", "slides: allow[0]: reason must be a non-empty string (a)"),
    ("slides:\n  allow: [{reason: r}]", "slides: allow[0]: key must be a non-empty string"),
    ("slides:\n  allow: [{key: a, reason: r, why: x}]", "slides: allow[0]: unknown key: why"),
    ("slides:\n  allow: [{key: a, reason: r}, {key: a, reason: s}]", "slides: allow[1]: duplicate key: a"),
])
def test_slides_block_invalid(tmp_path, block, error):
    root = make_registry(tmp_path, books=[{"id": "b", "site": True}])
    (tmp_path / "b" / "site.yaml").write_text(f"classification: proposed\nfixture_budget_kb: 130\n{block}\n")
    assert site_config_errors(root, "b") == [f"FAIL: b/site.yaml: {error}"]
    with pytest.raises(SiteConfigError, match="slides"):
        site_config(root, "b")


# --- content_model / aio_round (design 014 D1, plan aio-001 Phase C) --------------------------


def test_content_model_helpers_default_and_malformed(tmp_path):
    root = make_registry(tmp_path, [
        {"id": "a"},
        {"id": "d", "content_model": "aio", "aio_round": 1, "site": True},
        {"id": "b", "content_model": "aio", "aio_round": 2, "site": True},
        {"id": "c", "content_model": "weird", "aio_round": True},
    ])
    assert [content_model(root, b) for b in "abc"] == ["py4kids", "aio", "py4kids"]
    assert [aio_round(root, b) for b in "abc"] == [None, 2, None]
    # the registry's order, which is no alphabet's
    assert books_with_content_model(root, "aio") == ["d", "b"]
    assert books_with_flag(root, "site") == ["d", "b"]
    assert content_model(root, "unregistered") == "py4kids"


def test_aio_books_are_not_py4kids_concept_owners_or_publications():
    pattern = qualified_concept_id_pattern(REPO)
    assert pattern.fullmatch("python-projects:list-literal")
    assert not pattern.fullmatch("aio-ml:linear-regression")
    for book in ("aio-ml", "aio-dl"):
        assert publication_config_errors(REPO, book) == [
            f"{book}/publication.yaml: a content_model aio book is not py4kids-published (design 014)"
        ]


def test_py4kids_build_book_refuses_an_aio_publication_book_before_rendering():
    import subprocess

    # Plan aio-002 A.4: with `publication: true` an aio book passes the flag gate, so the
    # py4kids publisher must stop at its publication.yaml check; aio_tools/ publishes it.
    result = subprocess.run(["bash", "scripts/build-book.sh", "--book", "aio-ml"], cwd=REPO,
                            capture_output=True, text=True, check=False, timeout=60)
    assert result.returncode == 2
    assert "not py4kids-published (design 014)" in result.stderr
    assert "render" not in result.stdout


def test_ci_local_reads_content_model_separately_from_the_flags():
    text = (REPO / "scripts/ci-local.sh").read_text(encoding="utf-8")
    # Design 014 D2 / plan ci-003: content_model is a VALUE on its own line ("<id> <model>"),
    # never a boolean flag.
    assert 'print(book["id"], book.get("content_model") or "py4kids")' in text
    assert "declare -A MODEL" in text
    flags_line = next(line for line in text.splitlines() if line.strip().startswith("flags = ["))
    assert "content_model" not in flags_line and "aio_round" not in flags_line


def _step1_registry_script() -> str:
    text = (REPO / "scripts/ci-local.sh").read_text(encoding="utf-8")
    start = text.index("books=\"$(uv run python - <<'PY'\n") + len("books=\"$(uv run python - <<'PY'\n")
    return text[start:text.index("\nPY\n", start)]


def _run_step1(tmp_path: Path, books: list[dict], models: object = {"aio": AIO_ROW}):
    import subprocess
    import sys

    make_registry(tmp_path, books, models)
    script = tmp_path / "step1.py"
    script.write_text(_step1_registry_script(), encoding="utf-8")
    return subprocess.run(
        [sys.executable, str(script)], cwd=tmp_path, capture_output=True, text=True, check=False
    )


def test_ci_local_step1_accepts_valid_models(tmp_path):
    result = _run_step1(tmp_path, [
        {"id": "a", "judge": True, "answer_variants": True},
        {"id": "b", "content_model": "py4kids"},
        {"id": "c", "content_model": "aio", "aio_round": 1, "publication": True},
    ])
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["a judge answer_variants", "b", "c publication"]


@pytest.mark.parametrize(
    ("entry", "message"),
    [
        ({"content_model": "usaaio"}, "content_model must be 'py4kids' or 'aio'"),
        ({"content_model": "aio"}, "an aio book requires a positive integer aio_round"),
        ({"content_model": "aio", "aio_round": "1"}, "requires a positive integer aio_round"),
        ({"content_model": "aio", "aio_round": True}, "requires a positive integer aio_round"),
        ({"aio_round": 1}, "aio_round is allowed only on a content_model: aio book"),
        ({"content_model": "py4kids", "aio_round": 2}, "aio_round is allowed only"),
        ({"content_model": "aio", "aio_round": 1, "judge": True}, "not allowed on an aio book: judge"),
        ({"content_model": "aio", "aio_round": 1, "patterns": True}, "not allowed on an aio book: patterns"),
        ({"content_model": "aio", "aio_round": 1, "acsl": True}, "not allowed on an aio book: acsl"),
        ({"content_model": "aio", "aio_round": 1, "labs": True}, "not allowed on an aio book: labs"),
        ({"content_model": "aio", "aio_round": 1, "answer_variants": True},
         "not allowed on an aio book: answer_variants"),
        ({"content_model": "aio", "aio_round": 1, "runs_code": "true"}, "runs_code must be a boolean"),
        ({"runs_code": True}, "runs_code is allowed only on a content_model: aio book"),
    ],
)
def test_ci_local_step1_rejects_bad_aio_entries(tmp_path, entry, message):
    result = _run_step1(tmp_path, [{"id": "ok"}, {"id": "bad", **entry}])
    assert result.returncode != 0
    assert "FAIL: book 'bad':" in result.stderr and message in result.stderr


ROWS = [
    (None, "book 'c': content_models has no row for its content_model aio"),
    ({}, "book 'c': content_models has no row for its content_model aio"),
    ([], "content_models: must be a mapping"),
    ({"aio": AIO_ROW, "py4kids": AIO_ROW}, "content_models: no row is allowed for 'py4kids', only for: aio"),
    ({"aio": AIO_ROW, "third": AIO_ROW}, "content_models: no row is allowed for 'third', only for: aio"),
    ({"aio": "aio_tools.cli:main"}, "content_models: aio: must have exactly the keys exporter, cli"),
    ({"aio": {"exporter": AIO_ROW["exporter"]}}, "content_models: aio: must have exactly the keys exporter, cli"),
    ({"aio": {**AIO_ROW, "more": "a.b:c"}}, "content_models: aio: must have exactly the keys exporter, cli"),
    *(({"aio": {**AIO_ROW, "exporter": value}}, f"content_models: aio: exporter: must be package.module:name, not {value!r}")
      for value in ("aio_tools.site_export", "aio_tools:export_aio", "aio_tools/site_export.py:export_aio", 3)),
]


@pytest.mark.parametrize(("models", "message"), ROWS)
def test_ci_local_step1_rejects_a_wrong_or_missing_row(tmp_path, models, message):
    """Plan sep-004: the row says where the code of an aio book lies, and makes no new model."""
    books = [{"id": "a"}, {"id": "c", "content_model": "aio", "aio_round": 1}]
    result = _run_step1(tmp_path, books, models)
    assert result.returncode == 1 and result.stderr == f"FAIL: books.yaml: {message}\n"
    assert _run_step1(tmp_path, books).returncode == 0


def test_a_row_makes_no_new_content_model(tmp_path):
    root = make_registry(tmp_path, [{"id": "c", "content_model": "third"}], {"third": AIO_ROW})
    assert content_model(root, "c") == "py4kids"  # as for any unknown value
    result = _run_step1(tmp_path, [{"id": "c", "content_model": "third"}], {"third": AIO_ROW})
    assert result.returncode == 1 and "content_model must be 'py4kids' or 'aio', got 'third'" in result.stderr


@pytest.mark.parametrize(
    ("entry", "message"),
    [
        ({"teaching_markers": True, "try_its_complete": True},
         "try_its_complete requires test_cases and teaching_markers"),
        ({"test_cases": True, "try_its_complete": True},
         "try_its_complete requires test_cases and teaching_markers"),
        ({"test_cases": True, "teaching_markers": True, "try_its_complete": "true"},
         "try_its_complete must be a boolean"),
        ({"content_model": "aio", "aio_round": 1, "try_its_complete": True},
         "try_its_complete requires test_cases and teaching_markers"),
    ],
    ids=["without-test-cases", "without-teaching-markers", "non-boolean", "aio-book"],
)
def test_ci_local_step1_rejects_bad_try_its_complete(tmp_path, entry, message):
    """Plan tryit-004 Phase 0.2: the book-wide completeness flag needs both Try-it flags, is a
    real boolean, and is not allowed on an aio book."""
    result = _run_step1(tmp_path, [{"id": "ok"}, {"id": "bad", **entry}])
    assert result.returncode != 0
    assert "FAIL: book 'bad':" in result.stderr and message in result.stderr


def test_ci_local_step1_accepts_try_its_complete(tmp_path):
    result = _run_step1(tmp_path, [
        {"id": "a", "test_cases": True, "teaching_markers": True, "try_its_complete": True},
        {"id": "b", "test_cases": True, "teaching_markers": True, "try_its_complete": False},
    ])
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["a teaching_markers test_cases try_its_complete",
                                          "b teaching_markers test_cases"]
