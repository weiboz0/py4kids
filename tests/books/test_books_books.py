"""The real books' half of `tests/test_books.py` (plan sep-020)."""

from pathlib import Path

import yaml
from test_books import FLAGS, _step1_registry_script

from tools.books import (
    aio_round,
    books_with_content_model,
    books_with_flag,
    content_model,
    qualified_concept_id_pattern,
    site_config,
    site_config_errors,
)

REPO = Path(__file__).resolve().parents[2]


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


def test_acsl_is_covered_by_the_id_guards():
    # The importable pre-merge guard and the plan-091 id guard read roots from books.yaml.
    from test_book_ids import live_files
    from test_book_ids_books import _book_roots

    assert "acsl/" in _book_roots()
    assert any(path.startswith("acsl/") for path in live_files(_book_roots()))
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


def test_qualified_concept_ids_use_registry_owners():
    pattern = qualified_concept_id_pattern(REPO)
    assert pattern.fullmatch("usaco-bronze:str-split")
    assert pattern.fullmatch("python-projects:list-literal")
    assert pattern.fullmatch("acsl:bit-string")  # registered by plan 092
    assert not pattern.fullmatch("usaco-silver:bfs")  # not registered here
    assert not pattern.fullmatch(":str-split")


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
