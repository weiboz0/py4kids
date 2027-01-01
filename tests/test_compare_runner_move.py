"""The script that looks inside the files which plan sep-003 renames (tools/compare_runner_move.py),
on small builds made here."""

import hashlib
import json

import pytest

from tools import compare_runner_move as move

WORKER = "(()=>{" + "".join(
    f"var {name}=`{move.in_script(body)}`;" for name, body in (
        ("a", "# harness\n" + "    # between\n".join(e[1] for e in move.EDITS[:2]) + "x = '\\n${y}'\n"),
        ("b", "# program runs\n" + move.EDITS[2][1]), ("c", "# the grader\n"))) + "})();\n"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dump(path, data):
    path.write_bytes((json.dumps(data, separators=(",", ":")) + "\n").encode())


def build(root, worker, main="const w='/%s';\n", index="<script src='/%s'></script>\n", site=None):
    """A build whose names, sizes and release id fit its files, whatever is in them."""
    assets = root / "runner/assets"
    assets.mkdir(parents=True)
    for name, text in (site or {"index.html": "<p>hé</p>\n"}).items():
        (root / "site" / name).parent.mkdir(parents=True, exist_ok=True)
        (root / "site" / name).write_text(text)
    (root / "runner/sw.js").write_text("sw\n")
    worker_name = f"assets/worker-{sha(worker.encode())[:12]}.js"
    (root / "runner" / worker_name).write_text(worker)
    page = main % worker_name
    main_name = f"assets/main-{sha(page.encode())[:12]}.js"
    (root / "runner" / main_name).write_text(page)
    (root / "runner/index.html").write_text(index % main_name)
    seal(root)
    return root


def seal(root):
    files = {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*")
             if p.is_file() and p.name != "release.json"}
    release = sha("".join(f"{p}\0{sha(files[p])}\n" for p in sorted(files)).encode())
    shell = [{"url": "/" + p.removeprefix("runner/").removesuffix("index.html"), "bytes": len(files[p])}
             for p in sorted(files) if p.startswith("runner/") and p != "runner/sw.js"]
    size = sum(row["bytes"] for row in shell)
    dump(root / "runner/release.json", {"release_id": release, "app": "runner",
                                        "shell": {"files": shell, "bytes": size}})
    pages = [{"url": f"/{p.removeprefix('site/')}", "bytes": len(files[p])} for p in sorted(files)
             if p.startswith("site/")]
    dump(root / "site/release.json", {
        "release_id": release, "app": "site", "shell": {"files": pages, "bytes": sum(r["bytes"] for r in pages)},
        "books": {"plain": {"count": 3}, "aio": {"count": 4, "package_bytes": 90}}, "runner": {"bytes": size + 7}})


def edited(worker):
    for _file, before, after in move.EDITS:
        worker = worker.replace(move.in_script(before), move.in_script(after))
    return worker


@pytest.fixture
def old(tmp_path):
    return build(tmp_path / "old", WORKER)


def said(capsys, old, new):
    code = move.main([str(old), str(new)])
    out = capsys.readouterr()
    return code, out.out + out.err


def test_the_named_differences_pass(tmp_path, old, capsys):
    code, out = said(capsys, old, build(tmp_path / "new", edited(WORKER)))
    assert code == 0, out
    assert out.count("as named: ") == 5 and "\n0 other differences in the runner; the site is" in out


MORE = {
    "worker": ({"worker": edited(WORKER).replace("# the grader", "# the grader.")}, "runner/assets/worker-"),
    "worker, in an edit": ({"worker": edited(WORKER).replace("off \\`\\`sys.path", "of \\`\\`sys.path")},
                           "runner/assets/worker-"),
    "main": ({"main": "const w='/%s'; \n"}, "runner/assets/main-"),
    "index.html": ({"index": "<script src='/%s'> </script>\n"}, "runner/index.html"),
}


@pytest.mark.parametrize("change, file", MORE.values(), ids=MORE)
def test_one_more_changed_character_is_found_though_all_else_fits_it(tmp_path, old, capsys, change, file):
    """The names, the sizes and the release id are made from the changed file, as a build would."""
    code, out = said(capsys, old, build(tmp_path / "new", **{"worker": edited(WORKER), **change}))
    assert code == 1, out
    assert f"DIFF {file}" in out


def index_of(name):
    """A site as the build makes it: the search index has another folder on every build."""
    return {"index.html": "<p>hé</p>\n", f"pagefind/{name}/words.pf_index": f"words {name}",
            "search/index.html": f"<div data-index='/pagefind/{name}/'></div>\n",
            "_offline/plain.json": json.dumps({"files": [f"/pagefind/{name}/words.pf_index"]})}


def test_another_search_index_is_not_this_scripts_business(tmp_path, capsys):
    old = build(tmp_path / "old", WORKER, site=index_of("1a2b"))
    new = build(tmp_path / "new", edited(WORKER), site=index_of("3c4d5"))
    shells = [json.loads((root / "site/release.json").read_text())["shell"] for root in (old, new)]
    assert shells[0]["bytes"] != shells[1]["bytes"] and shells[0]["files"] != shells[1]["files"]
    code, out = said(capsys, old, new)
    assert code == 0, out
    assert out.count("as named: ") == 5 and "compared by tools.compare_builds, not here" in out
    for number, (change, file) in enumerate(MORE.values()):  # and the runner's faults are found beside it
        faulty = build(tmp_path / f"faulty{number}", **{"worker": edited(WORKER), "site": index_of("5e"), **change})
        code, out = said(capsys, old, faulty)
        assert code == 1 and f"DIFF {file}" in out


@pytest.mark.parametrize("part, before, after", [
    ("runner", '"app":"', '"app":"x'), ("runner", '"bytes":', '"bytes":1'),
    ("runner", '"release_id":"', '"release_id":"0'), ("runner", ",", ", "),
    ("site", '"runner":{"bytes":', '"runner":{"bytes":1'), ("site", '"package_bytes":', '"package_bytes":1'),
    ("site", '"release_id":"', '"release_id":"0'), ("site", ",", ", ")])
def test_one_more_changed_character_in_a_release_json_is_found(tmp_path, old, capsys, part, before, after):
    new = build(tmp_path / "new", edited(WORKER))
    path = new / part / "release.json"
    path.write_text(path.read_text().replace(before, after, 1))
    code, out = said(capsys, old, new)
    assert code == 1, out
    assert f"DIFF {part}/release.json" in out and "\n1 other differences in the runner" in out


def test_every_edit_must_have_been_made(tmp_path, old, capsys):
    for number, (_file, before, after) in enumerate(move.EDITS):
        worker = edited(WORKER).replace(move.in_script(after), move.in_script(before))
        code, out = said(capsys, old, build(tmp_path / f"new{number}", worker))
        assert code == 1 and "DIFF runner/assets/worker-" in out


def test_an_added_and_a_lost_file_are_found(tmp_path, old, capsys):
    new = build(tmp_path / "new", edited(WORKER))
    (new / "runner/more.js").write_text("x")
    (new / "runner/sw.js").unlink()
    seal(new)
    code, out = said(capsys, old, new)
    assert code == 1
    assert "DIFF runner/more.js: only in new" in out and "DIFF runner/sw.js: only in old" in out


@pytest.mark.parametrize("part", ["site", "runner"])
def test_an_old_release_json_in_another_form_is_refused(tmp_path, old, capsys, part):
    """The new one is computed from it, in the form that the build writes."""
    path = old / part / "release.json"
    path.write_text(json.dumps(json.loads(path.read_text())) + "\n")  # the same values, with spaces
    code, out = said(capsys, old, build(tmp_path / "new", edited(WORKER)))
    assert code == 2 and f"old: {part}/release.json: not in the form that the build writes" in out


def test_builds_that_are_not_these_two_are_refused(tmp_path, old, capsys):
    new = build(tmp_path / "new", edited(WORKER))
    assert said(capsys, new, old)[0] == 2  # the wrong way round: no old text to edit
    worker = next((new / "runner/assets").glob("worker-*"))
    worker.write_text(worker.read_text() + " ")
    code, out = said(capsys, old, new)
    assert code == 2 and "its content gives the name" in out
    (old / "site/index.html").write_text("other")
    code, out = said(capsys, old, build(tmp_path / "again", edited(WORKER)))
    assert code == 2 and "release_id does not fit" in out
