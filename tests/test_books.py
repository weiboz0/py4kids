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


def load_catalog():
    return yaml.safe_load((REPO / "books.yaml").read_text(encoding="utf-8"))


def test_registry_ids_order_and_dependencies():
    catalog = load_catalog()
    assert catalog["books_version"] == 2
    books = catalog["books"]
    assert [b["id"] for b in books] == [
        "python-projects", "python-concepts", "usaco-bronze", "acsl", "aio-ml", "aio-dl",
    ]  # recsys and roar moved to weiboz0/py4rec and weiboz0/py4roar (design 016)
    assert [b["number"] for b in books] == [1, 1, 2, 2, 4, 4]  # a series ordinal only; drives no tooling
    assert books[0]["depends_on"] == []  # python-projects
    assert books[1]["depends_on"] == []  # python-concepts: self-contained variant of python-projects
    assert books[2]["depends_on"] == ["python-projects"]  # usaco-bronze
    assert books[3]["depends_on"] == ["python-projects"]  # acsl: the Python books only
    # the two contest books are symmetric peers (design 008 D3 / 009 D5)
    assert books[2]["peers"] == ["acsl"]
    assert books[3]["peers"] == ["usaco-bronze"]
    # python-concepts is a finished fastforward variant (the buildout flag was removed, plan 078)
    assert books[1]["variant_of"] == "python-projects"
    assert books[1]["prereq_policy"] == "fastforward"
    assert books[1].get("buildout", False) is False
    # the imported olympiad books (design 014 D1): aio-dl builds on aio-ml only
    assert books[4]["depends_on"] == []  # aio-ml
    assert books[5]["depends_on"] == ["aio-ml"]  # aio-dl


def test_dependency_group_is_a_string_not_a_flag():
    # `dependency_group` is a routing VALUE, not a boolean feature flag (design 011 §7): it names
    # the pyproject [dependency-groups] entry ci-local runs the book's heavy commands under. It must
    # be a string, and must NOT be one of FLAGS (else test_registry_feature_flags_are_booleans and
    # the step-1 flag tuple would break). the aio books declare one (recsys and roar did, before they moved out, design 016).
    books = {b["id"]: b for b in load_catalog()["books"]}
    assert "dependency_group" not in FLAGS
    assert books["aio-ml"]["dependency_group"] == books["aio-dl"]["dependency_group"] == "aio"
    for book_id, book in books.items():
        value = book.get("dependency_group")
        assert value is None or isinstance(value, str), book_id
    declared = {i for i, b in books.items() if b.get("dependency_group")}
    assert declared == {"aio-ml", "aio-dl"}
    text = (REPO / "books.yaml").read_text(encoding="utf-8")
    assert "`dependency_group`" in text  # documented in the registry comment block


def test_ci_local_reads_dependency_group_separately_from_the_flags():
    text = (REPO / "scripts/ci-local.sh").read_text(encoding="utf-8")
    # Read as a SEPARATE value line, leaving the boolean-flag tuple intact.
    assert 'book.get("dependency_group")' in text
    assert "uv run --group" in text


def test_registry_ids_are_roots_and_unique():
    books = load_catalog()["books"]
    ids = [b["id"] for b in books]
    assert len(ids) == len(set(ids))
    for book in books:
        assert book["root"] == book["id"]


def test_registry_titles_and_subtitles():
    books = {b["id"]: b for b in load_catalog()["books"]}
    for book in books.values():
        for key in ("title", "subtitle"):
            assert isinstance(book.get(key), str) and book[key].strip(), f"{book['id']} {key}"
    assert books["python-projects"]["title"] == "Python by Projects"
    assert books["python-projects"]["subtitle"] == "Learn Python by building things"
    assert books["python-concepts"]["title"] == "Python, Concept by Concept"
    assert books["python-concepts"]["subtitle"] == "Learn Python one idea at a time"
    assert books["usaco-bronze"]["title"] == "Contest Python: USACO Bronze"
    assert books["usaco-bronze"]["subtitle"] == "Algorithms for your first programming contests"
    assert books["acsl"]["title"] == "Contest Python: ACSL"
    assert books["acsl"]["subtitle"] == "From Elementary to Senior, one contest at a time"
    # unchanged from the usaaio registry (design 014 D1)
    assert books["aio-ml"]["title"] == "Machine Learning for the AI Olympiad"
    assert books["aio-ml"]["subtitle"] == "Round 1: Foundations, Models, and Practice"
    assert books["aio-dl"]["title"] == "Deep Learning for the AI Olympiad"
    assert books["aio-dl"]["subtitle"] == (
        "Round 2: Transformers, Generative Models, and Open-Ended Modeling"
    )


def test_registry_feature_flags_are_booleans():
    books = {b["id"]: b for b in load_catalog()["books"]}
    for book in books.values():
        for flag in FLAGS:
            assert isinstance(book.get(flag, False), bool), f"{book['id']} {flag}"
    enabled = {flag: [i for i, b in books.items() if b.get(flag)] for flag in FLAGS}
    assert enabled == {
        "publication": ["python-projects", "python-concepts", "usaco-bronze", "acsl", "aio-ml", "aio-dl"],
        "judge": ["usaco-bronze", "acsl"],
        "patterns": ["python-projects"],
        "acsl": ["acsl"],
        "site": ["python-projects", "python-concepts", "usaco-bronze", "acsl", "aio-ml", "aio-dl"],
        "runs_code": ["aio-ml", "aio-dl"],
        "labs": [],  # roar, the only labs book, moved to weiboz0/py4roar (design 016)
        "teaching_markers": ["python-concepts", "acsl"],
        "test_cases": ["python-concepts", "acsl", "aio-ml", "aio-dl"],
        "try_its_complete": ["python-concepts", "acsl"],
        "answer_variants": ["acsl"],
    }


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


def test_acsl_is_covered_by_the_id_guards():
    # The importable pre-merge guard and the plan-091 id guard read roots from books.yaml.
    from test_book_ids import _book_roots, live_files

    assert "acsl/" in _book_roots()
    assert any(path.startswith("acsl/") for path in live_files())
    guard = (REPO / "tools/guard.py").read_text(encoding="utf-8")
    assert 'registry["books"]' in guard and "book_roots" in guard


def test_acsl_season_map_records_source_and_contests():
    season = yaml.safe_load((REPO / "acsl/curriculum/season.yaml").read_text(encoding="utf-8"))
    assert season["source"].startswith("https://www.acsl.org/")
    assert season["retrieved"] == "2026-09-29"
    contests = {c["contest"]: c for c in season["contests"]}
    assert sorted(contests) == [0, 1, 2, 3, 4]
    names = {n: [u["name"] for u in c["units"]] for n, c in contests.items()}
    assert names[0] == ["Foundations"] and "categories" not in contests[0]
    for number in (1, 2, 3, 4):
        assert set(contests[number]["categories"]) == set(season["divisions"])
        assert "Practice" not in names[number]
    assert names[2][-1] == "LISP"
    assert names[3][-1] == "FSAs and Regular Expressions"
    assert names[4][-1] == "Assembly Language"
    # the official acsl.org strings (design 009 D2)
    assert [contests[n]["categories"]["elementary"] for n in (1, 2, 3, 4)] == [
        ["Elementary Computer Number Systems"], ["Elementary Prefix/Infix/Postfix Notation"],
        ["Elementary Boolean Algebra"], ["Elementary Graph Theory"],
    ]
    assert contests[1]["categories"]["classroom"] == [
        "Computer Number Systems", "Recursive Functions", "What Does This Program Do?"
    ]
    assert contests[2]["categories"]["classroom"] == [
        "Prefix/Infix/Postfix Notation", "Bit-String Flicking", "LISP"
    ]
    for number, topic in ((2, "Looping"), (3, "Arrays"), (4, "Strings")):
        assert contests[number]["categories"]["junior"][-1] == (
            f"What Does This Program Do? - {topic}"
        )


def test_book_roots_have_required_layout():
    # projects/ + checkpoints/ are the py4kids layout; an aio book has units/ + mocktests/ instead
    # (design 014 D1), and its required-root-files list is aio_tools's (aio-001 Phase D).
    for book in load_catalog()["books"]:
        root = REPO / book["root"]
        model = book.get("content_model", "py4kids")
        subs = ("curriculum", "units", "reference", "docs")
        subs += ("projects", "checkpoints") if model == "py4kids" else ("mocktests",)
        for sub in subs:
            assert (root / sub).is_dir(), f"{book['id']} missing {sub}/"
        assert (root / "syllabus.md").is_file(), f"{book['id']} missing syllabus.md"


def test_qualified_concept_ids_use_registry_owners(tmp_path):
    from tools.books import qualified_concept_id_pattern

    pattern = qualified_concept_id_pattern(REPO)
    assert pattern.fullmatch("usaco-bronze:str-split")
    assert pattern.fullmatch("python-projects:list-literal")
    assert pattern.fullmatch("acsl:bit-string")  # registered by plan 092
    assert not pattern.fullmatch("usaco-silver:bfs")  # not registered here
    assert not pattern.fullmatch(":str-split")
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


def test_site_flag_books():
    assert books_with_flag(REPO, "site") == [
        "python-projects", "python-concepts", "usaco-bronze", "acsl", "aio-ml", "aio-dl",
    ]


def test_site_config_real_books():
    for book in books_with_flag(REPO, "site"):
        assert site_config_errors(REPO, book) == []
        config = site_config(REPO, book)
        if content_model(REPO, book) != "py4kids":
            assert config.classification == "proposed"  # aio-004/005 confirm (design 014 D7)
            continue
        assert config.classification == "confirmed"  # plan 102 flipped all four
        assert config.fixture_budget_kb == 130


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


def test_real_slide_allow_lists():
    """The reviewed exceptions (plan 103 Phase C): each key belongs to its book and has a reason."""
    allowed = {book: site_config(REPO, book).slides.allow for book in books_with_flag(REPO, "site")}
    assert {book: len(entries) for book, entries in allowed.items()} == {
        "python-projects": 2, "python-concepts": 0, "usaco-bronze": 4, "acsl": 8,
        "aio-ml": 4, "aio-dl": 15,
    }
    for book, entries in allowed.items():
        for entry in entries:
            assert entry.key.startswith(f"{book}/")
            if content_model(REPO, book) == "py4kids":
                assert "/lesson/" in entry.key
            else:  # an aio lesson part's key: <book>/<unit>/<lesson stem>/<cell id> (plan aio-003)
                assert len(entry.key.split("/")) == 4
            assert len(entry.reason) > 40


def test_slide_tags_only_on_lesson_cells():
    """`slide-break` / `slide-skip` are lesson-cell tags (the slide player reads lesson blocks)."""
    import json

    found: dict[str, int] = {}
    for path in sorted(REPO.glob("*/units/*/*.ipynb")) + sorted(REPO.glob("*/projects/*/*.ipynb")):
        for cell in json.loads(path.read_text(encoding="utf-8"))["cells"]:
            tags = set(cell.get("metadata", {}).get("tags", [])) & {"slide-break", "slide-skip"}
            if tags:
                assert path.name == "lesson.ipynb", path
                key = str(path.parent.relative_to(REPO))
                found[key] = found.get(key, 0) + 1
    assert found == {
        "python-projects/units/unit-03-turtle-art-studio": 1,
        "python-projects/units/unit-05-function-factory": 1,
        "python-projects/units/unit-07-high-score-hall": 1,
        "python-projects/units/unit-09-save-point": 2,
        "usaco-bronze/units/unit-01-reading-the-input": 1,
        "usaco-bronze/units/unit-10-stacks-queues-deques": 1,
    }


# --- content_model / aio_round (design 014 D1, plan aio-001 Phase C) --------------------------


def test_registry_content_model_and_aio_round():
    books = {b["id"]: b for b in load_catalog()["books"]}
    assert "content_model" not in FLAGS and "aio_round" not in FLAGS  # values, not flags
    assert books_with_content_model(REPO, "aio") == ["aio-ml", "aio-dl"]
    assert books_with_content_model(REPO, "py4kids") == [
        "python-projects", "python-concepts", "usaco-bronze", "acsl",
    ]
    assert [aio_round(REPO, book) for book in ("aio-ml", "aio-dl")] == [1, 2]
    for book_id, book in books.items():
        if book.get("content_model") != "aio":
            assert "content_model" not in book and "aio_round" not in book, book_id
            assert content_model(REPO, book_id) == "py4kids" and aio_round(REPO, book_id) is None
            continue
        assert not any(flag in book for flag in ("judge", "patterns", "acsl", "labs", "answer_variants")), book_id
        assert book.get("publication") is True, book_id  # aio editions (design 014 D6, plan aio-002)
        assert book.get("site") is True, book_id  # the website (design 014 D7, plan aio-003)
    text = (REPO / "books.yaml").read_text(encoding="utf-8")
    assert "`content_model`" in text and "`aio_round`" in text  # documented in the header


def test_content_model_helpers_default_and_malformed(tmp_path):
    root = make_registry(tmp_path, [
        {"id": "a"},
        {"id": "b", "content_model": "aio", "aio_round": 2},
        {"id": "c", "content_model": "weird", "aio_round": True},
    ])
    assert [content_model(root, b) for b in "abc"] == ["py4kids", "aio", "py4kids"]
    assert [aio_round(root, b) for b in "abc"] == [None, 2, None]
    assert books_with_content_model(root, "aio") == ["b"]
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


def test_ci_local_step1_accepts_the_real_registry():
    import subprocess
    import sys

    result = subprocess.run(
        [sys.executable, "-c", _step1_registry_script()],
        cwd=REPO, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "aio-ml publication site runs_code test_cases\n" in result.stdout
    assert "aio-dl publication site runs_code test_cases\n" in result.stdout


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
