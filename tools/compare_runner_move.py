"""Look inside the runner's files that plan sep-003's phase A renames or changes.

    python -m tools.compare_runner_move OLD NEW

This script belongs to that one plan (docs/plans/sep/sep-003-aio-tools.md, phase A) and can go when
phase A is done: phase B deletes it with its test, tests/test_compare_runner_move.py. Phase A moves
the grader to `runner/py/`. The runner's worker and page then get new names, and
`tools.compare_builds` shows a renamed file only as "only in old" and "only in new". This script
compares those files in full.

OLD and NEW are two builds of stage "sites" (`scripts/build-for-compare.sh`): the code before phase
A and the code of phase A, from the same content. Of each, only `site/` and `runner/` are read.

- **The worker:** NEW's equals OLD's after the `EDITS`, which are the changes of phase A to the
  Python files that the worker carries as text.
- **The page's script and `index.html`:** equal after the old name inside is replaced by the new.
- **`runner/release.json`:** computed here from OLD's, with the new names, sizes and release id.
- **Every other file of `runner/`:** the same name and the same bytes.
- **`site/release.json`:** only what names the runner, which is the release id, the runner's size and
  the size of each book's packages, computed in the same way.

**This is no verdict on the site.** The rest of `site/` is `tools.compare_builds`' to judge: the search
index comes out with other bytes and names on every build, and that program compares it by content.

Exit code 0: these differences in the runner and no other. 1: another difference, one line per place; `old` there
is OLD's text after the named changes. 2: refused: OLD or NEW is not what this script is for.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from tools.compare_builds import (
    RELEASE,
    Refused,
    Tree,
    describe,
    js_order,
    json_differences,
    parse_json,
    read_tree,
    sha256,
    site_dumps,
)

# (file in runner/py/, the text before phase A, the text after it).
EDITS = (
    ("harness.py",
     '''loaded once. The
    worker takes this folder off ``sys.path``; in the repository ``case_program`` is in tools/aio."""
''',
     '''loaded once. The
    worker takes this folder off ``sys.path``."""
'''),
    ("harness.py",
     '''            here = os.path.dirname(os.path.abspath(__file__))
            folders = (here, os.path.join(here, "..", "..", "tools", "aio"))
            path = next(path for folder in folders if os.path.isfile(path := os.path.join(folder, f"{each}.py")))
''',
     '''            path = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"{each}.py")
'''),
    ("program_runs.py",
     "in ``case_program`` (``tools/aio/case_program.py``), the\n",
     "in ``case_program`` (``runner/py/case_program.py``), the\n"),
)
INDEX = "index.html"


def in_script(text: str) -> str:
    """`text` as it stands in the built worker, where each Python file is a template literal."""
    return text.replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${")


def replaced(text: str, old: str, new: str, where: str) -> str:
    if (found := text.count(old)) != 1:
        raise Refused(f"{where}: {old.strip()[:60]!r} stands there {found} times, not once")
    return text.replace(old, new)


def asset(runner: Tree, kind: str) -> str:
    """The path of the one `assets/<kind>-<hash>.js`, whose name fits its content."""
    found = [p for p in runner.files if p.startswith(f"assets/{kind}-")]
    if len(found) != 1:
        raise Refused(f"{runner.name}: {len(found)} files assets/{kind}-*, not one")
    if found[0] != (right := f"assets/{kind}-{runner.files[found[0]][1][:12]}.js"):
        raise Refused(f"{runner.name}/{found[0]}: its content gives the name {right}")
    return found[0]


def release_id(site: Tree, runner: Tree) -> str:
    """The id of two dists, by the rule in deploy/release.mjs."""
    rows = [(f"{part}/{path}", digest) for part, tree in (("site", site), ("runner", runner))
            for path, (_size, digest) in tree.files.items() if path != RELEASE]
    rows.sort(key=lambda row: js_order(row[0]))
    return sha256("".join(f"{path}\0{digest}\n" for path, digest in rows).encode("utf-8"))


def of_runner(site_release: dict) -> dict:
    """What the site's release.json says of the runner; the rest is of the site."""
    packages = {book: row["package_bytes"] for book, row in site_release["books"].items()
                if "package_bytes" in row}
    return {"release_id": site_release["release_id"], "runner": site_release["runner"],
            "package_bytes": packages}


def expected_releases(old: tuple[Tree, Tree], new: tuple[Tree, Tree],
                      renamed: dict[str, str]) -> tuple[dict, bytes]:
    """What NEW's site/release.json must say of the runner, and the whole of its runner/release.json:
    OLD's with what follows from the renamed files."""
    data = []
    for tree in old:
        raw = tree.read(RELEASE)
        data.append(parse_json(raw, f"{tree.name}/{RELEASE}"))
        if site_dumps(data[-1]) != raw:
            raise Refused(f"{tree.name}/{RELEASE}: not in the form that the build writes")
    site, runner = data
    if not site["release_id"] == runner["release_id"] == release_id(*old):
        raise Refused(f"old: {RELEASE}: release_id does not fit the files")
    growth = 0
    for row in runner["shell"]["files"]:
        if (path := row["url"].removeprefix("/")) in renamed:
            size = new[1].size(renamed[path])
            growth += size - row["bytes"]
            row.update(url=f"/{renamed[path]}", bytes=size)
    runner["shell"]["bytes"] += growth
    site["runner"]["bytes"] += growth
    site["release_id"] = runner["release_id"] = release_id(*new)
    return of_runner(site), site_dumps(runner)


def compare(old: tuple[Tree, Tree], new: tuple[Tree, Tree]) -> tuple[list[str], list[str]]:
    """(the named differences that were found, every other one in the runner). OLD and NEW are each
    (site, runner)."""
    worker, main = ([asset(runner, kind) for runner in (old[1], new[1])] for kind in ("worker", "main"))
    renamed = dict((worker, main))

    def text(path: str) -> str:
        return old[1].read(path).decode("utf-8")

    script = text(worker[0])
    for file, before, after in EDITS:
        script = replaced(script, in_script(before), in_script(after), f"{old[1].name}, {file}")
    page = replaced(text(main[0]), f"/{worker[0]}", f"/{worker[1]}", f"{old[1].name}/{main[0]}")
    index = replaced(text(INDEX), f"/{main[0]}", f"/{main[1]}", f"{old[1].name}/{INDEX}")
    in_site, in_runner = expected_releases(old, new, renamed)
    expected = {worker[1]: script.encode(), main[1]: page.encode(), INDEX: index.encode(),
                RELEASE: in_runner}

    named, other = [], []
    for path, wanted in expected.items():
        if path not in new[1].files:
            raise Refused(f"{new[1].name}/{path}: missing")
        if (found := new[1].read(path)) == wanted:
            named.append(f"runner/{path}")
        else:
            other += [f"runner/{path}: not what follows from the old one: {place}"
                      for place in describe(path, wanted, found)]
    names = {renamed.get(path, path): path for path in old[1].files}
    for path in sorted((names.keys() | new[1].files.keys()) - expected.keys()):
        if path not in new[1].files:
            other.append(f"runner/{path}: only in old")
        elif path not in names:
            other.append(f"runner/{path}: only in new")
        elif old[1].files[names[path]] != new[1].files[path]:
            other.append(f"runner/{path}: differs")

    raw = new[0].read(RELEASE)
    release = parse_json(raw, f"{new[0].name}/{RELEASE}")
    places = [f"not what follows from the old one: {place}: {message}"
              for place, message in json_differences(in_site, of_runner(release))]
    if site_dumps(release) != raw:
        places.append("not in the form that the build writes")
    if places:
        other += [f"site/{RELEASE}: {place}" for place in places]
    else:
        named.append(f"site/{RELEASE} (only what it says of the runner)")
    return named, other


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tools.compare_runner_move")
    parser.add_argument("old", type=Path)
    parser.add_argument("new", type=Path)
    args = parser.parse_args(argv)
    try:
        old, new = (tuple(read_tree(root / part, f"{side}: {part}") for part in ("site", "runner"))
                    for side, root in (("old", args.old), ("new", args.new)))
        named, other = compare(old, new)
    except (Refused, OSError, KeyError, TypeError, UnicodeDecodeError) as error:
        print(f"REFUSED {error}", file=sys.stderr)
        return 2
    for line in named:
        print(f"as named: {line}")
    for line in other:
        print(f"DIFF {line}")
    print(f"{len(other)} other differences in the runner; the site is compared by tools.compare_builds, not here")
    return 1 if other else 0


if __name__ == "__main__":
    sys.exit(main())
