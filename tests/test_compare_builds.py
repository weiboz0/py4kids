"""The comparison of two builds (plan sep-001), on small builds made here.

The search indexes come from the pinned Pagefind (tests/fixtures/compare_builds/make_indexes.py).
Everything around them is written below. `finish` makes the dependent values again after a change,
as the real builders would; `test_the_real_builders_agree` holds it against them.
"""

from __future__ import annotations

import gzip
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from tools import compare_builds as cb
from tools.export.bundle import _content_hash, dumps

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).parent / "fixtures" / "compare_builds"
_spec = importlib.util.spec_from_file_location("make_indexes", FIXTURES / "make_indexes.py")
make_indexes = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(make_indexes)

BOOKS = ["pybook", "aibook"]
SITE, RUNNER = "https://learn.example.org", "https://run.example.org"
ENTRY = "content/aibook/entries/l1.json"
OUTPUT = "/lesson/parts/0/blocks/1/output"
TIMED = "took 0.25 s, 12x\nsame? True\n"
TEMPLATE = "took <<time>> s, <<ratio>>x\nsame? True\n"


def sha(data: bytes | str) -> str:
    return hashlib.sha256(data.encode() if isinstance(data, str) else data).hexdigest()


def write(path: Path, data: bytes | str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data.encode() if isinstance(data, str) else data)


def twin(root: Path) -> Path:
    """The same build in another folder: the program refuses one folder given twice."""
    out = root.with_name(root.name + "-twin")
    shutil.copytree(root, out)
    return out


def files_of(root: Path) -> list[str]:
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())


def compact(data) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"


def edit_json(path: Path, change, form=compact) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data)
    write(path, form(data))


def edit_text(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert text.count(old) == 1
    write(path, text.replace(old, new))


# --- making builds ------------------------------------------------------------------------------


def seal_content(root: Path) -> None:
    """Each bundle's hash, and the record's digest of the content."""
    content = root / "content"
    for book in BOOKS:
        data = json.loads((content / book / "book.json").read_text(encoding="utf-8"))
        data.pop("release", None)
        parts = {p: (content / book / p).read_bytes() for p in files_of(content / book)}
        parts["book.json"] = dumps(data).encode()
        data["release"] = {"tag": "pdfs-1", "content_hash": _content_hash(parts)}
        write(content / book / "book.json", dumps(data))
    digest = sha("".join(f"{p}\0{sha((content / p).read_bytes())}\n" for p in files_of(content)))
    edit_json(root / cb.RECORD, lambda r: r.update(content_digest=digest))


def base(root: Path, stage: str) -> None:
    """The record and the content."""
    record = {"format": 1, "stage": stage, "code_commit": "1" * 40, "books_commit": "2" * 40,
              "release_tag": "pdfs-1", "target": "production",
              "origins": {"site": SITE, "runner": RUNNER}, "books": BOOKS, "content_digest": ""}
    record |= ({"release_id": ""} if stage == "sites" else
               {"notebook_runs": {"pybook": [], "aibook": [{"status": "hit"}]}})
    write(root / cb.RECORD, compact(record))
    for book in BOOKS:
        about = {"id": book} | ({"content_model": "aio"} if book == "aibook" else {})
        write(root / "content" / book / "book.json", dumps({"book": about, "entries": []}))
    for book, entry in (("pybook", "u1"), ("pybook", "u2"), ("aibook", "l1"), ("aibook", "l2")):
        blocks = [{"type": "prose", "md": "Read."},
                  {"type": "code", "code": "time()", "output": TIMED, "key": "k1"},
                  {"type": "code", "code": "print(1)", "output": "1\n", "key": "k2"}]
        write(root / "content" / book / "entries" / f"{entry}.json", dumps({
            "entry": {"id": entry}, "lesson": {"parts": [{"blocks": blocks}]},
            "items": [{"key": f"{entry}/1", "revision": "r1", "check": {"hash": "sha256:aa"}}],
            **({"packages": ["scipy", "numpy"]} if entry == "l1" else {})}))
    seal_content(root)


def make_bundles(root: Path) -> Path:
    base(root, "bundles")
    for book in BOOKS:
        write(root / "ids" / f"{book}.json", dumps([f"{book}/1", f"{book}/2"]))
    return root


def page(body: str, book_hash: str = "", assets: str = "") -> str:
    attributes = f' data-book="b" data-content-hash="{book_hash}"' if book_hash else ""
    return (f'<!doctype html><html lang="en"><head>{assets}</head>'
            f"<body{attributes}>{body}</body></html>")


def hashed(path: str, data: str) -> str:
    stem, dot, end = path.rpartition(".")
    return f"{stem}.{sha(data)[:10]}{dot}{end}"


def make_site(root: Path, index: str) -> Path:
    base(root, "sites")
    site, runner = root / "site", root / "runner"
    write(site / "_headers", f"/*\n  Content-Security-Policy: default-src 'self'; frame-src "
                             f"{RUNNER} https://run.pages.dev; object-src 'none'\n")
    roots = {"favicon.svg": "<svg/>", "favicon.ico": "ico", "scripts/theme.js": "theme()",
             "code.css": "b{}", "icons/icon-192.png": "png"}
    urls = {path: "/" + hashed(path, data) for path, data in roots.items()}
    for path, data in roots.items():
        write(site / urls[path][1:], data)
    web = json.dumps({"icons": [{"src": urls["icons/icon-192.png"]}]})
    write(site / hashed("manifest.webmanifest", web), web)
    write(site / "_astro" / "app.D9cyl1ve.js", 'import "./part.AbCd1234.js";')
    write(site / "_astro" / "part.AbCd1234.js", "part()")
    write(site / "_astro" / "about.Zz991234.js", "about()")
    assets = (f'<link rel="icon" href="{urls["favicon.svg"]}">'
              f'<link rel="icon" href="{urls["favicon.ico"]}">'
              f'<link rel="stylesheet" href="{urls["code.css"]}">'
              f'<link rel="manifest" href="/{hashed("manifest.webmanifest", web)}">'
              f'<script src="{urls["scripts/theme.js"]}"></script>'
              '<script type="module" src="/_astro/app.D9cyl1ve.js"></script>')
    write(site / "index.html", page("Home", assets=assets))
    write(site / "about" / "index.html",
          page("About", assets='<script src="/_astro/about.Zz991234.js"></script>'))
    write(site / "search" / "index.html",
          page('<section data-search data-pagefind="/pagefind/0000000000/pagefind.js">'))
    write(site / "sw.js", "worker()")
    for book in BOOKS:
        bundle = json.loads((root / "content" / book / "book.json").read_text(encoding="utf-8"))
        book_hash = bundle["release"]["content_hash"]
        write(site / book / "index.html", page("Contents", book_hash, assets))
        write(site / book / "mastery.json", compact({"items": [{"key": "1", "revision": "r1"}]}))
        for folder in make_indexes.PAGES:
            if folder.startswith(book):
                write(site / folder / "index.html", page(
                    f'<i data-revision="r1"></i>{make_indexes.main_element(folder)}', book_hash,
                    assets))
                write(site / folder / "checks.json", compact({"expected": ["sha256:aa"]}))
    shutil.copytree(FIXTURES / index, site / "pagefind" / "0000000000")
    for name in ("pagefind.js", "pagefind-worker.js", "wasm.en.pagefind", "wasm.unknown.pagefind"):
        write(site / "pagefind" / "0000000000" / name, f"stand-in for {name}")

    write(runner / "_headers", f"/*\n  Content-Security-Policy: default-src 'none'; "
                               f"frame-ancestors {SITE} https://site.pages.dev\n")
    write(runner / "index.html", "<p>runner</p>")
    write(runner / "sw.js", "runner worker()")
    write(runner / "assets" / "main-45a7c6f93bc4.js", "main()")
    write(runner / "pyodide" / "0.1" / "pyodide.js", "pyodide()")
    lock = {}
    for name in [*json.loads((ROOT / "runner" / "packages.json").read_text()), "openblas"]:
        file = f"pyodide-packages/0.1/{name}-1.whl"
        write(runner / file, f"wheel of {name}")
        lock[name] = {"file_name": f"/{file}", "depends": ["openblas"] if name == "scipy" else []}
    write(runner / "pyodide-packages" / "0.1" / "lock-abc123.json", compact({"packages": lock}))
    finish(root)
    return root


def index_folder(root: Path) -> Path:
    (folder,) = (root / "site" / "pagefind").iterdir()
    return folder


def rename_index(root: Path) -> None:
    folder = index_folder(root)
    name = sha("".join(f"pagefind/{p}\0{sha((folder / p).read_bytes())}\n"
                       for p in files_of(folder)))[:10]
    edit_text(root / "site" / "search" / "index.html", f"/{folder.name}/", f"/{name}/")
    folder.rename(folder.parent / name)


def url(path: str) -> str:
    return "/" + (path.removesuffix("index.html") if path.split("/")[-1] == "index.html" else path)


def file_at(address: str) -> str:
    return address[1:] + ("index.html" if address.endswith("/") else "")


def seal_manifest(root: Path, path: Path, manifest: dict) -> Path:
    """Count, bytes, hash and name of one manifest, from its list of files."""
    site = root / "site"
    manifest["files"].sort(key=lambda f: f["url"])
    manifest["count"] = len(manifest["files"])
    manifest["bytes"] = sum(f["bytes"] for f in manifest["files"])
    manifest["content_hash"] = sha("".join(
        f"{f['url']}\0{sha((site / file_at(f['url'])).read_bytes())}\n" for f in manifest["files"]))
    path.unlink(missing_ok=True)
    path = site / "_offline" / f"{manifest['book']}.{manifest['content_hash'][:16]}.json"
    write(path, compact(manifest))
    return path


def manifest_of(root: Path, book: str) -> Path:
    (path,) = (root / "site" / "_offline").glob(f"{book}.*.json")
    return path


def make_manifests(root: Path) -> None:
    site = root / "site"
    shutil.rmtree(site / "_offline", ignore_errors=True)
    index = f"pagefind/{index_folder(root).name}"
    for book in BOOKS:
        listed = []
        for path in files_of(site):
            if path.startswith(f"{index}/fragment/"):
                fragment = json.loads(gzip.decompress((site / path).read_bytes())[12:])
                wanted = fragment["url"].startswith(f"/{book}/")
            else:
                wanted = (path.startswith((f"{book}/", f"{index}/", "scripts/", "icons/", "favicon",
                                           "code", "manifest", "_astro/"))
                          and "about" not in path)
            if wanted:
                listed.append({"url": url(path), "bytes": (site / path).stat().st_size})
        manifest = {"book": book, "content_hash": "", "bytes": 0, "count": 0, "files": listed}
        if book == "aibook":
            manifest["packages"] = ["numpy", "scipy"]
        seal_manifest(root, site / "_offline" / "new", manifest)


def make_release(root: Path) -> None:
    site, runner = root / "site", root / "runner"

    def listing(folder: Path, paths) -> dict:
        files = [{"url": url(p), "bytes": (folder / p).stat().st_size} for p in paths]
        return {"files": files, "bytes": sum(f["bytes"] for f in files)}

    never = {"_headers", "release.json", "sw.js"}
    runner_files = [p for p in files_of(runner) if p not in never]
    packages = "pyodide-packages/0.1"
    sets = {}
    for name in json.loads((ROOT / "runner" / "packages.json").read_text()):
        names = [name, "openblas"] if name == "scipy" else [name]
        sets[name] = listing(runner, [f"{packages}/lock-abc123.json",
                                      *(f"{packages}/{n}-1.whl" for n in sorted(names))])
    pyodide = listing(runner, [p for p in runner_files if p.startswith("pyodide/")])
    shell = listing(runner, [p for p in runner_files if not p.startswith("pyodide")])
    of_runner = {"app": "runner", "shell": shell,
                 "pyodide": {"dir": "0.1", "cache": "pyodide2-0.1", **pyodide},
                 "packages": {"dir": "0.1", "cache": "packages2-0.1", "sets": sets}}
    books = {}
    for path in sorted((site / "_offline").iterdir()):
        manifest = json.loads(path.read_text())
        books[manifest["book"]] = {k: manifest[k] for k in ("content_hash", "bytes", "count")} | {
            "manifest": f"/_offline/{path.name}"}
        if "packages" in manifest:
            sizes = {f["url"]: f["bytes"] for n in manifest["packages"] for f in sets[n]["files"]}
            books[manifest["book"]] |= {"packages": manifest["packages"],
                                        "package_bytes": sum(sizes.values())}
    of_site = {"app": "site",
               "shell": listing(site, [p for p in files_of(site) if p not in never and p.split(
                   "/")[0] not in {*BOOKS, "pagefind", "_offline"}]),
               "books": books, "runner": {"bytes": shell["bytes"] + pyodide["bytes"]}}
    write(site / "release.json", compact({"release_id": "", **of_site}))
    write(runner / "release.json", compact({"release_id": "", **of_runner}))
    seal_release(root)


def seal_release(root: Path) -> None:
    """The release id of the files as they are, in both release.json files and the record."""
    rows = sorted((f"{part}/{p}", sha((root / part / p).read_bytes()))
                  for part in ("site", "runner") for p in files_of(root / part)
                  if p != "release.json")
    release_id = sha("".join(f"{p}\0{s}\n" for p, s in rows))
    for path in ("site/release.json", "runner/release.json", cb.RECORD):
        edit_json(root / path, lambda data: data.update(release_id=release_id))


def finish(root: Path) -> None:
    """The dependent values of a website, made again."""
    rename_index(root)
    make_manifests(root)
    make_release(root)


@pytest.fixture(scope="module")
def made(tmp_path_factory) -> dict[str, Path]:
    """The builds that the tests copy: `bundles`, and a website around each index."""
    folder = tmp_path_factory.mktemp("builds")
    return {"bundles": make_bundles(folder / "bundles"),
            **{name: make_site(folder / name, name) for name in "abc"}}


@pytest.fixture
def build(made, tmp_path):
    """`build("a")`: a copy of a build, to be changed."""
    def copy(name: str) -> Path:
        out = tmp_path / f"copy-{len(list(tmp_path.iterdir()))}"
        shutil.copytree(made[name], out)
        return out
    return copy


@pytest.fixture
def compare(tmp_path, capsys):
    """Run the program; returns its exit code and lines."""
    def run(old: Path, new: Path, entries: list[dict] | None = None, content: Path | None = None):
        sites = json.loads((old / cb.RECORD).read_text())["stage"] == "sites"
        arguments = ["sites" if sites else "bundles", str(old), str(new)]
        if sites:
            arguments += ["--content", str(content or old / "content")]
        if entries is not None:
            path = tmp_path / "list.yaml"
            path.write_text(json.dumps(entries), encoding="utf-8")
            arguments += ["--intended" if sites else "--noise", str(path)]
        capsys.readouterr()
        code = cb.main(arguments)
        return code, capsys.readouterr().out.splitlines()
    return run


def differing(result) -> set[str]:
    """The files that the program names; it must have answered 1."""
    code, lines = result
    assert code == 1, lines
    assert not any(line.startswith("REFUSED") for line in lines)
    return {line.removeprefix("DIFF ").split(": ")[0] for line in lines if line.startswith("DIFF")}


def has(result, *parts: str) -> bool:
    """One line holds all the parts."""
    return any(all(part in line for part in parts) for line in result[1])


def refused(result, *parts: str) -> None:
    assert result[0] == 2, result[1]
    assert any(line.startswith("REFUSED") and all(part in line for part in parts)
               for line in result[1]), result[1]


def follow(root: Path, *books: str) -> set[str]:
    """The manifests of these books: files that follow from a change."""
    return {f"site/_offline/{manifest_of(root, book).name}" for book in books}


# --- 1. equal builds ----------------------------------------------------------------------------


def test_equal_bundles(made, build, compare):
    code, lines = compare(made["bundles"], build("bundles"))
    assert code == 0
    assert "compared ids: 2 files" in lines
    assert "compared content/aibook: 3 files" in lines


@pytest.mark.parametrize(("one", "two"), ["aa", "ab", "ac", "bc"])
def test_equal_websites_around_each_index(made, build, compare, one, two):
    code, lines = compare(made[one], build(two))
    assert (code, [x for x in lines if x.startswith(("DIFF", "REFUSED"))]) == (0, [])
    assert "compared search index: 14 files" in lines
    assert "compared offline manifests: 2 files" in lines


def test_the_indexes_differ_as_files(made):
    """Otherwise the test above would show nothing."""
    a, b, c = (set(files_of(index_folder(made[n]))) for n in "abc")
    assert {p for p in a ^ b if "index/" not in p} and a & b >= {p for p in a if "index/" in p}
    assert {p for p in a ^ c if "index/" in p}


def test_the_real_builders_agree(made, build):
    """The manifests, names and release that `finish` and the program expect are the real ones."""
    node = shutil.which("node")
    if not node or int(subprocess.run([node, "-p", "process.versions.node.split('.')[0]"],
                                      capture_output=True, text=True, check=True).stdout) < 24:
        pytest.skip("needs the pinned Node")
    root = build("a")
    site = root / "site"
    shutil.rmtree(site / "_offline")
    for path in ("site/release.json", "runner/release.json"):
        (root / path).unlink()
    # Back to the names before fingerprint.ts.
    for path in files_of(site):
        if (match := cb.HASHED_NAME.fullmatch(path)) and "_astro" not in path:
            (site / path).rename(site / path.replace(f".{match[1]}.", "."))
    folder = index_folder(root)
    for path in sorted(folder.iterdir()):
        path.rename(folder.parent / path.name)
    folder.rmdir()
    for path in site.rglob("*.html"):
        text = path.read_text(encoding="utf-8").replace(f"/{folder.name}/", "/")
        write(path, re.sub(r'(="/(?:scripts/)?[a-z]+)\.[0-9a-f]{10}\.', r"\1.", text))
    edit_text(site / "manifest.webmanifest", f".{sha('png')[:10]}.", ".")
    script = f"""
      const {{ fingerprint }} = await import({json.dumps(str(ROOT / "site/scripts/fingerprint.ts"))});
      const {{ writeBookManifests }} =
        await import({json.dumps(str(ROOT / "site/scripts/offline-manifest.ts"))});
      const {{ writeRelease }} = await import({json.dumps(str(ROOT / "deploy/release.mjs"))});
      const [site, runner, content] = process.argv.slice(1);
      fingerprint(site, ['icons/icon-192.png']);
      writeBookManifests(site, content);
      writeRelease({{ site, runner }});
    """
    subprocess.run([node, "--no-warnings", "--input-type=module", "-e", script, site,
                    root / "runner", root / "content"], check=True)
    for part in ("site", "runner"):
        assert files_of(root / part) == files_of(made["a"] / part)
        for path in files_of(root / part):
            assert (root / part / path).read_bytes() == (made["a"] / part / path).read_bytes(), path


# --- 2. changed files, with everything that depends on them made again -----------------------------


def test_finds_a_changed_check_in_a_bundle(made, build, compare):
    new = build("bundles")
    edit_json(new / ENTRY, lambda d: d["items"][0]["check"].update(hash="sha256:bb"), dumps)
    seal_content(new)
    result = compare(made["bundles"], new)
    assert differing(result) == {ENTRY, "content/aibook/book.json"}
    assert has(result, ENTRY, "/items/0/check/hash", "sha256:bb")


def test_finds_a_changed_ledger(made, build, compare):
    new = build("bundles")
    write(new / "ids" / "pybook.json", dumps(["pybook/1", "pybook/3"]))
    result = compare(made["bundles"], new)
    assert differing(result) == {"ids/pybook.json"}
    assert has(result, "/1", "pybook/3")


def test_finds_a_changed_check_file(made, build, compare):
    new = build("b")
    edit_text(new / "site/aibook/l1/checks.json", "sha256:aa", "sha256:bb")
    finish(new)
    result = compare(made["a"], new)
    assert differing(result) == {"site/aibook/l1/checks.json"}  # the same size: no list changes
    assert has(result, "/expected/0", "sha256:bb")


def test_finds_a_deleted_page(made, build, compare):
    new = build("b")
    (new / "site/pybook/u2/index.html").unlink()
    finish(new)
    result = compare(made["a"], new)
    assert differing(result) == {"site/pybook/u2/index.html", *follow(new, "pybook")}
    assert has(result, "site/pybook/u2/index.html: only in old")
    assert has(result, "site/_offline/pybook.", "/pybook/u2/ only in old")


def test_finds_an_added_page(made, build, compare):
    new = build("b")
    write(new / "site/extra/index.html", page("Extra"))
    finish(new)
    result = compare(made["a"], new)
    assert differing(result) == {"site/extra/index.html", "site/release.json"}
    assert has(result, "site/extra/index.html: only in new")


def test_finds_a_changed_page(made, build, compare):
    new = build("b")
    edit_text(new / "site/pybook/index.html", "Contents", "The contents")
    finish(new)
    result = compare(made["a"], new)
    assert differing(result) == {"site/pybook/index.html", *follow(new, "pybook")}
    assert has(result, "site/pybook/index.html: line 1, byte", "The contents")


def test_finds_a_changed_revision_in_the_mastery_file(made, build, compare):
    new = build("b")
    edit_text(new / "site/aibook/mastery.json", '"r1"', '"r2"')
    finish(new)
    result = compare(made["a"], new)
    assert differing(result) == {"site/aibook/mastery.json"}
    assert has(result, "/items/0/revision", '"r2"')


def test_finds_a_changed_revision_in_a_page_alone(made, build, compare):
    new = build("b")
    edit_text(new / "site/aibook/l2/index.html", 'data-revision="r1"', 'data-revision="r2"')
    finish(new)
    result = compare(made["a"], new)
    assert differing(result) == {"site/aibook/l2/index.html"}
    assert has(result, "site/aibook/l2/index.html: line 1, byte", "r2")


def test_finds_a_changed_runner_file(made, build, compare):
    new = build("b")
    write(new / "runner/assets/main-45a7c6f93bc4.js", "main();")
    finish(new)
    result = compare(made["a"], new)
    assert differing(result) == {"runner/assets/main-45a7c6f93bc4.js", "runner/release.json"}
    assert has(result, "runner/assets/main-45a7c6f93bc4.js: line 1, byte 7")


def drop_from_manifest(root: Path, book: str, wanted) -> str:
    """Take one file out of one manifest; the manifest and the release are made to fit."""
    path = manifest_of(root, book)
    manifest = json.loads(path.read_text())
    (gone,) = [f for f in manifest["files"] if wanted(f["url"])]
    manifest["files"].remove(gone)
    seal_manifest(root, path, manifest)
    make_release(root)
    return gone["url"]


def test_finds_an_asset_missing_from_one_manifest(made, build, compare):
    new = build("b")
    drop_from_manifest(new, "aibook", lambda u: "part." in u)
    result = compare(made["a"], new)
    assert differing(result) == follow(new, "aibook")
    assert has(result, "lists /_astro/part.AbCd1234.js only in old")


# --- 3. the search index --------------------------------------------------------------------------


def encode(value) -> bytes:
    """CBOR of integers, text and lists, as Pagefind writes it."""
    def head(kind: int, number: int) -> bytes:
        if number < 24:
            return bytes([kind << 5 | number])
        width = next(w for w in (1, 2, 4, 8) if number < 1 << 8 * w)
        return bytes([kind << 5 | 24 + (1, 2, 4, 8).index(width)]) + number.to_bytes(width, "big")
    if isinstance(value, int):
        return head(0, value) if value >= 0 else head(1, -1 - value)
    if isinstance(value, str):
        return head(3, len(value.encode())) + value.encode()
    return head(4, len(value)) + b"".join(map(encode, value))


def edit_index(root: Path, pattern: str, change, number: int = 0) -> str:
    """Change what one index file says; returns its path inside the index folder."""
    path = sorted(index_folder(root).glob(pattern))[number]
    value = cb.decode_cbor(cb.unpack(path.read_bytes()))
    assert encode(value) == cb.unpack(path.read_bytes())
    change(value)
    write(path, gzip.compress(b"pagefind_dcd" + encode(value), mtime=0))
    return path.relative_to(index_folder(root)).as_posix()


def find_index(root: Path, pattern: str, wanted) -> int:
    """The number of the file (in `edit_index`) whose content fits."""
    values = [cb.decode_cbor(cb.unpack(p.read_bytes()))
              for p in sorted(index_folder(root).glob(pattern))]
    (number,) = [i for i, value in enumerate(values) if wanted(value)]
    return number


def words(chunk) -> dict:
    return {entry[0]: entry for entry in chunk[0]}


def in_index(root: Path, file: str) -> str:
    return f"site/pagefind/{index_folder(root).name}/{file}"


@pytest.mark.parametrize("old", "ac")
def test_finds_a_page_moved_to_another_book(made, build, compare, old):
    new = build("b")

    def move(value):
        lists = dict(value[1])
        lists["Python Book"].append(lists["AI Book"].pop())
        lists["Python Book"].sort()

    file = edit_index(new, "filter/*", move, find_index(new, "filter/*", lambda v: v[0] == "book"))
    finish(new)
    result = compare(made[old], new)
    assert differing(result) == {in_index(new, file)}
    assert has(result, "value 'AI Book'", "(/aibook/", "only in old")
    assert has(result, "value 'Python Book'", "(/aibook/", "only in new")


def test_finds_a_changed_fragment(made, build, compare):
    new = build("b")
    path = min(index_folder(new).glob("fragment/*"))
    page_data = json.loads(cb.unpack(path.read_bytes()))
    page_data["meta"]["title"] = "Another"
    write(path, gzip.compress(b"pagefind_dcd" + json.dumps(page_data).encode(), mtime=0))
    finish(new)
    result = compare(made["a"], new)
    assert in_index(new, f"fragment/{path.name}") in differing(result)
    assert has(result, path.name, "/meta/title", "Another")


def chunk_with(root: Path, word: str) -> int:
    return find_index(root, "index/*", lambda v: word in words(v))


@pytest.mark.parametrize("old", "ac")
def test_finds_a_word_that_lost_a_page(made, build, compare, old):
    new = build("b")
    file = edit_index(new, "index/*", lambda v: words(v)["tensor"][1].pop(),
                      chunk_with(new, "tensor"))
    finish(new)
    result = compare(made[old], new)
    assert differing(result) == {in_index(new, file)}
    assert has(result, "word 'tensor'", "only in old")


def test_finds_an_accented_word_that_lost_a_page(made, build, compare):
    new = build("b")

    def lose(value):
        ((variant, hits),) = words(value)["cafe"][2]
        assert (variant, len(hits)) == ("café", 2)
        hits.pop()

    file = edit_index(new, "index/*", lose, chunk_with(new, "cafe"))
    finish(new)
    result = compare(made["c"], new)
    assert differing(result) == {in_index(new, file)}
    assert has(result, "word 'cafe', variant 'café'", "only in old")


@pytest.mark.parametrize(("change", "message"), [
    (lambda v: words(v)["tensor"][1][0][1].append(1), "other positions"),
    (lambda v: words(v)["tensor"][1][0][1].__setitem__(0, -49), "other positions"),
    (lambda v: words(v)["tensor"][1][0][2].extend([-1, 0]), "other meta positions"),
    (lambda v: v[0].pop(), "word 'zebra': only in old"),
])
def test_finds_other_positions_and_words(made, build, compare, change, message):
    new = build("b")
    file = edit_index(new, "index/*", change, chunk_with(new, "tensor"))
    finish(new)
    result = compare(made["a"], new)
    assert has(result, message)
    # A lost word is named where the old build has it, as the new one has no place for it.
    assert {f.split("/", 3)[3] for f in differing(result)} == {file}


@pytest.mark.parametrize(("change", "message"), [
    (lambda v: v[4][0][1].reverse(), "sort key 'place'"),
    (lambda v: v[5].append("book"), "meta fields"),
    (lambda v: v[2][0].__setitem__(1, "apple"), "chunk ranges /0/1"),
])
def test_finds_a_changed_meta_file(made, build, compare, change, message):
    new = build("b")
    file = edit_index(new, "*.pf_meta", change)
    finish(new)
    result = compare(made["a"], new)
    assert differing(result) == {in_index(new, file)}
    assert has(result, message)


def test_refuses_an_entry_file_that_names_no_meta_file(made, build, compare):
    new = build("b")
    edit_json(index_folder(new) / "pagefind-entry.json",
              lambda d: d["languages"]["en"].update(hash="en_0000000000"))
    finish(new)
    refused(compare(made["a"], new), "new: site/", "pagefind-entry.json", "en_0000000000")


@pytest.mark.parametrize("kind", ["filter", "index", "fragment"])
def test_refuses_a_meta_file_that_names_a_missing_file(made, build, compare, kind):
    new = build("b")
    path = min(index_folder(new).glob(f"{kind}/*"))
    path.unlink()
    finish(new)
    refused(compare(made["a"], new), ".pf_meta", f"{kind}/{path.name}", "does not exist")


def test_refuses_a_file_that_the_meta_file_does_not_name(made, build, compare):
    new = build("b")
    path = min(index_folder(new).glob("index/*"))
    shutil.copy(path, path.parent / "en_0000000.pf_index")
    finish(new)
    refused(compare(made["a"], new), "index/en_0000000.pf_index", "no index file names it")


def test_refuses_two_swapped_chunk_names(made, build, compare):
    new = build("b")
    one, two = sorted(index_folder(new).glob("index/*"))
    first, second = one.read_bytes(), two.read_bytes()
    write(one, second)
    write(two, first)
    finish(new)
    refused(compare(made["a"], new), "index/", "outside the range")


def test_refuses_words_in_another_order(made, build, compare):
    """Each word still has its pages, so a comparison by name would call this the same."""
    new = build("b")
    file = edit_index(new, "index/*", lambda v: v[0].reverse(), chunk_with(new, "tensor"))
    finish(new)
    refused(compare(made["a"], new), f"new: {in_index(new, file)}", "not sorted")
    refused(compare(twin(new), new), f"old: {in_index(new, file)}", "not sorted")


def move_word(root: Path) -> str:
    """Move the first chunk's last word to the front of the second; returns the second's path.

    The range of the second chunk is given a lower start, as Pagefind's short range ends often
    leave room for a word of the next chunk.
    """
    moved = []

    def take(chunk):
        moved.append(chunk[0].pop())

    meta = cb.decode_cbor(cb.unpack(next(index_folder(root).glob("*.pf_meta")).read_bytes()))
    edit_index(root, f"index/{meta[2][0][2]}.pf_index", take)
    return edit_index(root, f"index/{meta[2][1][2]}.pf_index",
                      lambda chunk: chunk[0].insert(0, moved[0]))


def test_finds_a_word_in_another_chunk(made, build, compare):
    """The word keeps its pages and lies in both ranges, but the browser may read one chunk only."""
    old, new = build("a"), build("b")
    for root in (old, new):
        edit_index(root, "*.pf_meta", lambda meta: meta[2][1].__setitem__(0, "a"))
        finish(root)
    assert compare(old, new)[0] == 0
    file = move_word(new)
    finish(new)
    result = compare(old, new)
    assert differing(result) == {in_index(new, file)}
    assert has(result, "word 'appl'", "chunk 2", "chunk 1")


@pytest.mark.parametrize(("pattern", "wanted", "change", "place"), [
    ("index/*", lambda v: "tensor" in words(v),
     lambda v: words(v)["tensor"].__setitem__(1, [[1, [-25, 1], []], [-1, [-25, 1], []]]),
     "word 'tensor'"),
    ("index/*", lambda v: "tensor" in words(v),
     lambda v: words(v)["tensor"].__setitem__(1, [[1, [-25, 1], []], [0, [-25, 1], []]]),
     "word 'tensor'"),
    ("index/*", lambda v: "cafe" in words(v),
     lambda v: words(v)["cafe"][2][0].__setitem__(1, [[1, [-25, 1], []], [-1, [-25, 1], []]]),
     "word 'cafe', variant 'café'"),
    ("filter/*", lambda v: v[0] == "book", lambda v: v[1][0][1].reverse(), "value "),
])
def test_refuses_page_numbers_that_do_not_rise(made, build, compare, pattern, wanted, change,
                                               place):
    """The pages are right, but the browser's search stops with an error."""
    new = build("b")
    file = edit_index(new, pattern, change, find_index(new, pattern, wanted))
    finish(new)
    refused(compare(made["a"], new), in_index(new, file), place, "do not rise")


@pytest.mark.parametrize(("pattern", "change", "message"), [
    ("filter/*", lambda v: v[1][0][1].append(4), "page number 4 of 4"),
    ("index/*", lambda v: v[0][0][1].append([9, [-25, 1], []]), "of 4"),
    ("index/*", lambda v: v[0][0][1].append([0, [-25, 1], []]), "do not rise"),
    ("*.pf_meta", lambda v: v[4][0][1].append(-1), "page number -1 of 4"),
    ("*.pf_meta", lambda v: v[4][0][1].append(0), "a page stands twice"),
    ("*.pf_meta", lambda v: v[1].append(v[1][0]), "page_count"),
    ("*.pf_meta", lambda v: v[1].__setitem__(1, v[1][0]), "fragment"),
    ("*.pf_meta", lambda v: v.append([]), "not the known structure"),
    ("*.pf_meta", lambda v: v.__setitem__(0, "1.6.0"), "version '1.6.0'"),
])
def test_refuses_an_index_that_does_not_hold(made, build, compare, pattern, change, message):
    new = build("b")
    file = edit_index(new, pattern, change)
    finish(new)
    result = compare(made["a"], new)
    refused(result, message)
    assert has(result, message, file) or "page_count" in message


@pytest.mark.parametrize("data", [b"", b"\xf5", b"\xa0", b"\x9f\xff", b"\x82\x01", b"\x19\x01",
                                  b"\x62a", b"\x61\xff", b"\x01\x01", b"\x43abc"])
def test_the_decoder_refuses_what_it_does_not_know(data):
    with pytest.raises(cb.Refused):
        cb.decode_cbor(data)


@pytest.mark.parametrize("kind", [".pf_filter", ".pf_index", ".pf_meta", "pagefind-worker.js",
                                  "wasm.en.pagefind"])
def test_refuses_a_manifest_without_an_index_file(made, build, compare, kind):
    """The file is still in the dist, so nothing else shows that search would be broken offline."""
    new = build("b")
    names = sorted(p for p in files_of(index_folder(new)) if p.endswith(kind))
    gone = drop_from_manifest(new, "pybook", lambda u: u.endswith(names[0]))
    assert (new / "site" / gone[1:]).exists()
    refused(compare(made["a"], new), f"_offline/{manifest_of(new, 'pybook').name}", gone,
            "is missing, a file of the search index")


def test_refuses_a_manifest_without_a_file_of_its_book(made, build, compare):
    new = build("b")
    drop_from_manifest(new, "pybook", lambda u: u == "/pybook/u1/")
    refused(compare(made["a"], new), "_offline/pybook.", "/pybook/u1/ is missing, a file of the book")


def test_refuses_a_manifest_with_a_url_twice(made, build, compare):
    new = build("b")
    path = manifest_of(new, "aibook")
    manifest = json.loads(path.read_text())
    manifest["files"].append(manifest["files"][0])
    path = seal_manifest(new, path, manifest)
    make_release(new)
    refused(compare(made["a"], new), f"_offline/{path.name}", "stands twice")


# --- 4. wrong derived values --------------------------------------------------------------------


def test_refuses_a_wrong_hash_of_a_bundle(made, build, compare):
    new = build("bundles")
    edit_json(new / "content/pybook/entries/u1.json", lambda d: d.update(x=1), dumps)
    digest = cb.content_digest(cb.read_tree(new / "content", ""))
    edit_json(new / cb.RECORD, lambda r: r.update(content_digest=digest))
    refused(compare(made["bundles"], new), "new: content/pybook/book.json", "/release/content_hash")


def wrong_manifest(root: Path, change) -> None:
    path = manifest_of(root, "aibook")
    edit_json(path, change)
    make_release(root)


def rename(path: Path, old: str, new: str) -> None:
    path.rename(path.parent / path.name.replace(old, new))


def wrong_asset_name(root: Path) -> None:
    write(next((root / "site").glob("code.*.css")), "i{}")
    finish(root)


def unhashed_asset(root: Path) -> None:
    write(root / "site" / "extra.css", "i{}")
    finish(root)


def wrong_index_name(root: Path) -> None:
    write(index_folder(root) / "pagefind.js", "another loader")
    make_manifests(root)
    make_release(root)


def wrong_page_hash(root: Path) -> None:
    text = (root / "site/aibook/l1/index.html").read_text(encoding="utf-8")
    write(root / "site/aibook/l1/index.html", text.replace("sha256:", "sha256:0", 1))
    finish(root)


def wrong_manifest_name(root: Path) -> None:
    rename(manifest_of(root, "aibook"), "aibook.", "aibook.0")
    make_release(root)


def wrong_release_id(root: Path) -> None:
    for path in ("site/release.json", "runner/release.json", cb.RECORD):
        edit_json(root / path, lambda d: d.update(release_id="0" * 64))


def in_release(part: str, change):
    return lambda root: edit_json(root / part / "release.json", change)


@pytest.mark.parametrize(("spoil", "parts"), [
    (wrong_asset_name, ["site/code.", "the hash in its name"]),
    (unhashed_asset, ["site/extra.css", "no hash in its name"]),
    (wrong_index_name, ["site/pagefind/", "the folder's name"]),
    (wrong_page_hash, ["site/aibook/l1/index.html", "data-content-hash"]),
    (wrong_manifest_name, ["_offline/aibook.0", "must be named"]),
    (lambda r: wrong_manifest(r, lambda m: m["files"][0].update(url="/none")),
     ["_offline/aibook.", "/files/0", "/none"]),
    (lambda r: wrong_manifest(r, lambda m: m["files"][0].update(bytes=1)),
     ["_offline/aibook.", "/files/0/bytes"]),
    (lambda r: wrong_manifest(r, lambda m: m.update(count=1)), ["_offline/aibook.", "/count"]),
    (lambda r: wrong_manifest(r, lambda m: m.update(bytes=1)), ["_offline/aibook.", "/bytes"]),
    (lambda r: wrong_manifest(r, lambda m: m["packages"].pop()),
     ["_offline/aibook.", "/packages"]),
    (lambda r: wrong_manifest(r, lambda m: m.update(content_hash="0" * 64)),
     ["_offline/aibook.", "/content_hash"]),
    (in_release("site", lambda d: d["shell"]["files"].pop()), ["site/release.json", "/shell/files"]),
    (in_release("site", lambda d: d["shell"]["files"][0].update(bytes=1)),
     ["site/release.json", "/shell/files/0/bytes"]),
    (in_release("site", lambda d: d["shell"].update(bytes=1)),
     ["site/release.json", "/shell/bytes"]),
    (in_release("site", lambda d: d["books"]["pybook"].update(count=1)),
     ["site/release.json", "/books/pybook/count"]),
    (in_release("site", lambda d: d["books"]["aibook"].update(package_bytes=1)),
     ["site/release.json", "/books/aibook/package_bytes"]),
    (in_release("site", lambda d: d["runner"].update(bytes=1)),
     ["site/release.json", "/runner/bytes"]),
    (in_release("site", lambda d: d.update(release_id="0" * 64)),
     ["site/release.json", "/release_id"]),
    (in_release("runner", lambda d: d["shell"]["files"].pop()),
     ["runner/release.json", "/shell/files"]),
    (in_release("runner", lambda d: d["pyodide"].update(bytes=1)),
     ["runner/release.json", "/pyodide/bytes"]),
    (in_release("runner", lambda d: d["packages"]["sets"]["scipy"]["files"].pop()),
     ["runner/release.json", "/packages/sets/scipy/files"]),
    (in_release("runner", lambda d: d["packages"]["sets"].pop("scipy")),
     ["runner/release.json", "/packages/sets/scipy"]),
    (wrong_release_id, ["build-record.json", "release_id"]),
])
def test_refuses_each_wrong_derived_value(made, build, compare, spoil, parts):
    """Each alone: what depends on it was made again. The same fault on both sides is no excuse."""
    new = build("b")
    spoil(new)
    refused(compare(made["a"], new), "new: ", *parts)
    refused(compare(twin(new), new), "old: ", *parts)


# --- 5. noise -----------------------------------------------------------------------------------


def noise(**other) -> list[dict]:
    return [{"file": ENTRY, "pointer": OUTPUT, "template": TEMPLATE, **other}]


def with_output(root: Path, text: str, change=lambda entry: None) -> Path:
    def edit(entry):
        entry["lesson"]["parts"][0]["blocks"][1]["output"] = text
        change(entry)

    edit_json(root / ENTRY, edit, dumps)
    seal_content(root)
    return root


OTHER_TIME = "took 1.5 s, 3x\nsame? True\n"


def test_accepts_listed_noise(made, build, compare):
    new = with_output(build("bundles"), OTHER_TIME)
    result = compare(made["bundles"], new, noise(reason="wall clock"))
    assert result[0] == 0, result[1]
    assert has(result, "noise used", ENTRY, OUTPUT)
    assert has(result, "content/aibook/book.json", "/release/content_hash differs")
    assert differing(compare(made["bundles"], new)) == {ENTRY, "content/aibook/book.json"}


@pytest.mark.parametrize(("change", "pointer"), [
    (lambda e: e["lesson"]["parts"][0]["blocks"][2].update(output="2\n"),
     "/lesson/parts/0/blocks/2/output"),
    (lambda e: e["items"][0].update(revision="r2"), "/items/0/revision"),
    (lambda e: e.update(extra=1), "/extra"),
])
def test_finds_a_second_change_beside_noise(made, build, compare, change, pointer):
    new = with_output(build("bundles"), OTHER_TIME, change)
    result = compare(made["bundles"], new, noise())
    assert differing(result) == {ENTRY}
    assert has(result, ENTRY, pointer)


def test_finds_another_file_of_the_book_beside_noise(made, build, compare):
    new = with_output(build("bundles"), OTHER_TIME)
    edit_json(new / "content/aibook/book.json", lambda d: d.update(entries=["x"]), dumps)
    edit_json(new / "content/aibook/entries/l2.json", lambda d: d.update(x=1), dumps)
    seal_content(new)
    result = compare(made["bundles"], new, noise())
    assert differing(result) == {"content/aibook/book.json", "content/aibook/entries/l2.json"}
    assert has(result, "content/aibook/book.json: /entries")


@pytest.mark.parametrize("text", [
    "took 1.5 s, 3x\nsame? False\n",
    "took 1.5 s, 3x\nsame? True\nmore\n",
    "took 1.5.2 s, 3x\nsame? True\n",
    "took soon s, 3x\nsame? True\n",
    "took  1.5 s, 3x\nsame? True\n",
])
def test_finds_what_the_template_does_not_allow(made, build, compare, text):
    new = with_output(build("bundles"), text)
    result = compare(made["bundles"], new, noise())
    assert ENTRY in differing(result)
    assert has(result, ENTRY, OUTPUT, "does not match the noise template")


@pytest.mark.parametrize("entry", [
    {"pointer": "/items/0/check/hash"},
    {"pointer": "/items/0/revision"},
    {"pointer": "/lesson/parts/0/blocks/1/key"},
    {"pointer": "/lesson/parts/0/blocks/1/code"},
    {"pointer": "/lesson/parts/0/blocks/01/output"},
    {"pointer": "/lesson/parts/*/blocks/1/output"},
    {"file": "content/aibook/book.json", "pointer": "/release/content_hash"},
    {"file": "ids/aibook.json", "pointer": "/0"},
    {"file": "content/aibook/entries/../entries/l1.json"},
    {"file": "content/pybook/entries/u1.json"},
    {"template": "took 0.25 s"},
    {"template": "took <<a>><<b>>"},
    {"template": "took <<a>> s, <<a>>x\nsame? True\n"},
])
def test_refuses_noise_for_anything_else(made, build, compare, entry):
    new = with_output(build("bundles"), OTHER_TIME)
    refused(compare(made["bundles"], new, noise(**entry)), "list.yaml: entry 1")


def test_a_template_place_is_one_whole_number():
    pattern = cb.template_pattern("a <<n>>s b")
    for good in ("1", "-0.5", "+3", "1e-05", "2.5E+3"):
        assert pattern.fullmatch(f"a {good}s b")
    for bad in ("", "1.", ".5", "1 2", "1,000", "nan", "True", "0x1f"):
        assert not pattern.fullmatch(f"a {bad}s b")
    assert not cb.template_pattern("a 1<<n>>").fullmatch("a 12")  # not a part of a number
    assert not cb.template_pattern("<<n>>5").fullmatch("15")
    assert not cb.template_pattern("<<n>>.5").fullmatch("1.5")


# --- 6. intended differences ----------------------------------------------------------------------


def intended(root_old: Path, root_new: Path, file: str) -> list[dict]:
    sides = [sha((r / file).read_bytes()) if (r / file).exists() else "absent"
             for r in (root_old, root_new)]
    return [{"file": file, "old": sides[0], "new": sides[1]}]


def test_accepts_an_intended_page(made, build, compare):
    new = build("b")
    edit_text(new / "site/about/index.html", "About", "About us, at length")
    finish(new)
    entries = intended(made["a"], new, "site/about/index.html")
    result = compare(made["a"], new, entries)
    assert result[0] == 0, result[1]
    assert has(result, "intended difference used: site/about/index.html")
    assert differing(compare(made["a"], new)) == {"site/about/index.html", "site/release.json"}
    # Any other content is a difference.
    edit_text(new / "site/about/index.html", "length", "lengths")
    finish(new)
    result = compare(made["a"], new, entries)
    assert "site/about/index.html" in differing(result)
    assert has(result, "site/about/index.html", "not that of the intended difference")


@pytest.mark.parametrize("file", ["site/extra/index.html", "site/_redirects"])
def test_accepts_an_intended_new_file(made, build, compare, file):
    new = build("b")
    write(new / file, "/old /new 301\n")
    finish(new)
    assert compare(made["a"], new, intended(made["a"], new, file))[0] == 0
    assert compare(new, made["a"], intended(new, made["a"], file))[0] == 0


def test_accepts_intended_headers(made, build, compare):
    new = build("b")
    edit_text(new / "site/_headers", "object-src 'none'", "object-src 'none'; base-uri 'none'")
    finish(new)
    assert compare(made["a"], new, intended(made["a"], new, "site/_headers"))[0] == 0
    assert differing(compare(made["a"], new)) == {"site/_headers"}


@pytest.mark.parametrize("file", [
    "site/sw.js", "site/_astro/app.D9cyl1ve.js", "site/aibook/l1/index.html",
    "site/aibook/mastery.json", "site/release.json", "site/search/index.html", "runner/index.html",
    "runner/_headers", "runner/sw.js", "site/_offline/x.html", "site/pagefind/x.html",
    "site/./aibook/index.html", "site//aibook/index.html", "about/index.html",
])
def test_refuses_an_intended_difference_for_anything_else(made, build, compare, file):
    new = build("b")
    edit_text(new / "site/about/index.html", "About", "About us")
    if (new / file).is_file() and file.endswith(".js"):
        write(new / file, "changed()")
    finish(new)
    entries = [{"file": file, "old": "0" * 64, "new": "1" * 64}]
    refused(compare(made["a"], new, entries), "list.yaml: entry 1", file)


# --- 7. refusals ----------------------------------------------------------------------------------


def test_refuses_a_stale_noise_entry(made, build, compare):
    refused(compare(made["bundles"], build("bundles"), noise()), ENTRY, "not used")
    new = with_output(build("bundles"), TIMED, lambda e: e.update(extra=1))
    refused(compare(made["bundles"], new, noise()), ENTRY, OUTPUT, "not used")
    for pointer in (OUTPUT.replace("blocks/1", "blocks/9"), OUTPUT.replace("blocks/1", "blocks/0")):
        refused(compare(made["bundles"], new, noise(pointer=pointer)), pointer, "not used")
    refused(compare(made["bundles"], new, noise(file="content/aibook/entries/l9.json")),
            "l9.json", "not used")


@pytest.mark.parametrize("file", ["site/about/index.html", "site/none/index.html"])
def test_refuses_a_stale_intended_difference(made, compare, file):
    entries = [{"file": file, "old": "0" * 64, "new": "1" * 64}]
    refused(compare(made["a"], made["b"], entries), file, "not used")


@pytest.mark.parametrize("entries", [{}, ["x"], [{"file": "site/a.html"}],
                                     [{"file": "site/a.html", "old": "x", "new": "absent"}],
                                     [{"file": "site/a.html", "old": "absent", "new": "absent"}],
                                     [{"file": "site/a.html", "old": "absent", "new": "0" * 64}] * 2])
def test_refuses_a_malformed_list(made, compare, entries):
    refused(compare(made["a"], made["b"], entries), "list.yaml")


@pytest.mark.parametrize(("key", "value"), [
    ("release_tag", "pdfs-2"), ("target", "local"),
    ("origins", {"site": SITE, "runner": "https://other.example.org"}),
    ("origins", {"site": "https://other.example.org", "runner": RUNNER}),
    ("books", BOOKS[::-1]), ("books", BOOKS[:1]), ("books_commit", "3" * 40),
])
@pytest.mark.parametrize("name", ["bundles", "a"])
def test_refuses_records_that_do_not_belong_together(made, build, compare, name, key, value):
    new = build(name)

    def change(record):
        record[key] = value
        if "notebook_runs" in record:
            record["notebook_runs"] = {b: [] for b in record["books"]}

    edit_json(new / cb.RECORD, change)
    refused(compare(made[name], new), f"build-record.json: {key}: old")


@pytest.mark.parametrize(("key", "value", "parts"), [
    ("release_tag", "pdfs-2", ["content/pybook/book.json", "/release/tag"]),
    ("books", [*BOOKS, "third"], ["content/", "third"]),
    ("content_digest", "0" * 64, ["build-record.json", "content_digest"]),
    ("release_id", "0" * 64, ["build-record.json", "release_id"]),
    ("origins", {"site": SITE, "runner": "https://other.example.org"},
     ["site/_headers", "frame-src"]),
    ("origins", {"site": "https://other.example.org", "runner": RUNNER},
     ["runner/_headers", "frame-ancestors"]),
    ("target", "local", ["_headers"]),
])
def test_refuses_a_record_that_does_not_fit_its_build(build, compare, key, value, parts):
    """Both records say the same, so only the builds show that they are wrong."""
    old, new = build("a"), build("b")
    for root in (old, new):
        edit_json(root / cb.RECORD, lambda r: r.update({key: value}))
    refused(compare(old, new), *parts)


@pytest.mark.parametrize("change", [
    lambda r: r.update(format=2), lambda r: r.update(stage="bundles"), lambda r: r.pop("target"),
    lambda r: r.update(more=1), lambda r: r.update(code_commit="abc"), lambda r: r.update(books=[]),
])
def test_refuses_an_unknown_record(made, build, compare, change):
    new = build("a")
    edit_json(new / cb.RECORD, change)
    refused(compare(made["a"], new), "new: build-record.json")


@pytest.mark.parametrize("name", ["bundles", "a"])
def test_refuses_one_build_given_twice(made, build, compare, tmp_path, name):
    (tmp_path / "elsewhere").mkdir()
    for again in (made[name], tmp_path / "elsewhere" / ".." / build(name).name):
        refused(compare(again.resolve(), again), "the same folder")


@pytest.mark.parametrize("name", ["bundles", "a"])
def test_says_when_both_builds_are_of_the_same_code(made, build, compare, name):
    new = build(name)
    line = f"note: both builds are of the same code, {'1' * 40}"
    assert line in compare(made[name], new)[1]
    edit_json(new / cb.RECORD, lambda r: r.update(code_commit="4" * 40))
    code, lines = compare(made[name], new)
    assert code == 0 and not any("the same code" in x for x in lines)


def test_refuses_an_unknown_target(made, build, compare):
    new = build("a")
    edit_json(new / cb.RECORD, lambda r: r.update(target="stand-in"))
    refused(compare(made["a"], new), "new: build-record.json: target: bad value")


def test_refuses_other_content_than_the_builds(made, build, compare):
    other = build("a")
    edit_json(other / "content/pybook/entries/u1.json", lambda d: d.update(x=1), dumps)
    refused(compare(made["a"], made["b"], content=other / "content"), "content_digest")


@pytest.mark.parametrize(("name", "part"), [("bundles", "ids"), ("bundles", "content"),
                                            ("a", "site"), ("a", "runner"), ("a", "content")])
@pytest.mark.parametrize("how", ["empty", "missing"])
def test_refuses_an_empty_part(build, compare, name, part, how):
    old, new = build(name), build(name)
    for root in (old, new):
        shutil.rmtree(root / part)
        if how == "empty":
            (root / part).mkdir()
    refused(compare(old, new, content=Path("unused")), f"new: {part}")


def test_refuses_a_missing_ledger_and_an_unknown_part(made, build, compare):
    new = build("bundles")
    (new / "ids/aibook.json").unlink()
    refused(compare(made["bundles"], new), "new: ids/aibook.json: missing")
    new = build("bundles")
    (new / "notes").mkdir()
    refused(compare(made["bundles"], new), "new: notes")


@pytest.mark.parametrize("path", ["site/about/index.html", "site/aibook/l1", "runner/sw.js",
                                  "content/pybook/book.json", "site", cb.RECORD])
def test_refuses_a_symbolic_link(made, build, compare, path):
    new = build("a")
    target = new / path
    target.rename(new.parent / "moved")
    target.symlink_to(new.parent / "moved")
    refused(compare(made["a"], new), f"new: {path}", "symbolic link")


def test_a_crash_is_a_refusal_and_not_a_difference(made, build, compare):
    new = build("bundles")
    edit_json(new / "content/pybook/book.json", lambda d: d.update(book=None), dumps)
    seal_content(new)
    refused(compare(made["bundles"], new), "cannot be read")


def test_long_lists_of_places_are_cut(build, compare):
    old, new = build("bundles"), build("bundles")
    write(old / "ids/pybook.json", dumps([str(i) for i in range(50)]))
    write(new / "ids/pybook.json", dumps([f"x{i}" for i in range(50)]))
    code, lines = compare(old, new)
    assert (code, sum(line.startswith("DIFF") for line in lines)) == (1, cb.MAX_PLACES + 1)
    assert "DIFF ids/pybook.json: 30 more places" in lines
