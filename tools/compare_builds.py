"""Say whether two versions of the shared code build the same thing (plan sep-001).

    python -m tools.compare_builds bundles OLD NEW [--noise LIST]
    python -m tools.compare_builds sites OLD NEW --content CONTENT [--intended LIST]

OLD and NEW are folders made by `scripts/build-for-compare.sh`; docs/plans/sep/build-record.md
describes them. `bundles` compares the exported books (`content/`) and the id ledgers (`ids/`).
`sites` compares two websites and runners built from one content folder, CONTENT.

Each build is first checked on its own. This file computes the derived values again (hashes, sizes,
download manifests, release description) by rules of its own. It never calls the builders, so that
a fault in them cannot hide itself. A rule that changes there makes this program refuse.

Exit code 0: the same. 1: differences, one line per place. 2: refused; no answer can be trusted.

**The noise list** (YAML) excuses numbers in the stored output of a code block of an AI lesson:

    - file: content/aio-ml/entries/01-F1-scientific-python.json
      pointer: /lesson/parts/1/blocks/3/output
      template: |
        list comprehension: <<loop>> seconds
        same first five results? True

A place `<<name>>` stands for one number. Both outputs must match the whole template.

**The list of intended differences** (YAML) names pages outside the books, `_headers` or
`_redirects`, with the SHA-256 of each side or `absent`:

    - file: site/about/index.html
      old: 0f3c...
      new: 91ab...

An entry of either list may also have a `reason`, for its readers; it is not printed.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import re
import sys
import zlib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import yaml

RECORD = "build-record.json"
RELEASE = "release.json"
SEARCH_PAGE = "search/index.html"
PACKAGE_LIST = Path(__file__).resolve().parents[1] / "runner" / "packages.json"
PAGEFIND_VERSION = "1.5.2"
PAGEFIND_SIGNATURE = b"pagefind_dcd"
# Dist files that no service worker keeps, so they are in no list of the release description.
NEVER_CACHED = {"_headers", RELEASE, "sw.js"}
MAX_PLACES = 20
WORKERS = min(16, (os.cpu_count() or 4) + 4)


class Refused(Exception):
    """The builds, records or lists do not allow an answer."""

    def __init__(self, *lines: str):
        super().__init__("; ".join(lines))
        self.lines = list(lines)


class Report:
    """What the comparison found, printed at the end."""

    def __init__(self):
        self.diffs: dict[str, list[str]] = {}
        self.refusals: list[str] = []
        self.notes: list[str] = []
        self.counts: list[tuple[str, int]] = []

    def diff(self, file: str, message: str) -> None:
        self.diffs.setdefault(file, []).append(message)

    def count(self, part: str, files: int) -> None:
        if files == 0:
            self.refusals.append(f"{part}: no files to compare")
        self.counts.append((part, files))

    def finish(self) -> int:
        for note in self.notes:
            print(f"note: {note}")
        for file, messages in self.diffs.items():
            for message in messages[:MAX_PLACES]:
                print(f"DIFF {file}: {message}")
            if len(messages) > MAX_PLACES:
                print(f"DIFF {file}: {len(messages) - MAX_PLACES} more places")
        for line in self.refusals:
            print(f"REFUSED {line}")
        for part, files in self.counts:
            print(f"compared {part}: {files} files")
        total = sum(files for _part, files in self.counts)
        if self.refusals:
            print(f"refused: {len(self.refusals)} problems ({total} files compared)")
            return 2
        if self.diffs:
            print(f"different: {len(self.diffs)} files with differences ({total} files compared)")
            return 1
        print(f"the same ({total} files compared)")
        return 0


# --- files --------------------------------------------------------------------------------------


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def js_order(text: str) -> bytes:
    """The sort key of JavaScript's string order (UTF-16 code units)."""
    return text.encode("utf-16-be")


@dataclass
class Tree:
    """A folder's files: path to (size, sha256)."""

    root: Path
    name: str  # how messages name it, such as "old: site"
    files: dict[str, tuple[int, str]]

    def read(self, path: str) -> bytes:
        return (self.root / path).read_bytes()

    def size(self, path: str) -> int:
        return self.files[path][0]


def read_tree(root: Path, name: str) -> Tree:
    if root.is_symlink():
        raise Refused(f"{name}: is a symbolic link")
    if not root.is_dir():
        raise Refused(f"{name}: no such folder ({root})")
    paths: list[str] = []
    problems: list[str] = []

    def walk(folder: str, prefix: str) -> None:
        for entry in os.scandir(folder):
            path = prefix + entry.name
            if entry.is_symlink():
                problems.append(f"{name}/{path}: a symbolic link")
            elif entry.is_dir():
                walk(entry.path, path + "/")
            elif entry.is_file():
                paths.append(path)
            else:
                problems.append(f"{name}/{path}: not a regular file")

    walk(str(root), "")
    if problems:
        raise Refused(*sorted(problems))
    if not paths:
        raise Refused(f"{name}: has no files")

    def measure(path: str) -> tuple[int, str]:
        data = (root / path).read_bytes()
        return len(data), sha256(data)

    paths.sort()
    with ThreadPoolExecutor(WORKERS) as pool:
        return Tree(root, name, dict(zip(paths, pool.map(measure, paths), strict=True)))


def parse_json(data: bytes, name: str):
    def pairs(items):
        out = dict(items)
        if len(out) != len(items):
            raise ValueError("a key stands twice in one object")
        return out

    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=pairs)
    except ValueError as error:
        raise Refused(f"{name}: not readable as JSON ({error})") from error


def bundle_dumps(data) -> bytes:
    """The one JSON form of the exported bundles."""
    return (json.dumps(data, sort_keys=True, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def site_dumps(data) -> bytes:
    """JavaScript's `JSON.stringify(data)` and a line end."""
    return (json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


# --- places of a difference ---------------------------------------------------------------------


def excerpt(old: str, new: str, sides=("old", "new")) -> str:
    """The two texts around their first different character."""
    at = next((i for i, (a, b) in enumerate(zip(old, new, strict=False)) if a != b),
              min(len(old), len(new)))
    start = max(0, at - 20)
    cut = [json.dumps(t[start:at + 40], ensure_ascii=False) for t in (old, new)]
    where = f"character {at + 1}: " if start else ""
    return f"{where}{sides[0]} {cut[0]}, {sides[1]} {cut[1]}"


def json_differences(old, new, pointer: str = "", sides=("old", "new")):
    """(JSON pointer, message) for each place where the two values differ."""
    if isinstance(old, dict) and isinstance(new, dict):
        for key in sorted(old.keys() | new.keys()):
            place = f"{pointer}/{key.replace('~', '~0').replace('/', '~1')}"
            if key not in old:
                yield place, f"only in {sides[1]}"
            elif key not in new:
                yield place, f"only in {sides[0]}"
            else:
                yield from json_differences(old[key], new[key], place, sides)
    elif isinstance(old, list) and isinstance(new, list):
        if len(old) != len(new):
            yield pointer, f"{sides[0]} has {len(old)} values, {sides[1]} has {len(new)}"
        for i, (a, b) in enumerate(zip(old, new, strict=False)):
            yield from json_differences(a, b, f"{pointer}/{i}", sides)
    elif isinstance(old, str) and isinstance(new, str):
        if old != new:
            yield pointer, excerpt(old, new, sides)
    elif type(old) is not type(new) or old != new:
        cut = [json.dumps(v, ensure_ascii=False)[:60] for v in (old, new)]
        yield pointer, f"{sides[0]} {cut[0]}, {sides[1]} {cut[1]}"


def describe(path: str, old: bytes, new: bytes) -> list[str]:
    """Where two different files differ: JSON pointers, or the first different byte."""
    try:
        if path.endswith(".pf_fragment"):
            values = [json.loads(unpack(data)) for data in (old, new)]
        elif path.endswith(".json"):
            values = [json.loads(data) for data in (old, new)]
        else:
            values = []
        if values:
            places = [f"{p or '/'}: {m}" for p, m in json_differences(*values)]
            return places or ["the same JSON in another form"]
    except (ValueError, Refused, OSError, EOFError):
        pass
    at = next((i for i, (a, b) in enumerate(zip(old, new, strict=False)) if a != b),
              min(len(old), len(new)))
    start = max(0, at - 20)
    cut = [json.dumps(d[start:at + 40].decode("utf-8", "replace"), ensure_ascii=False)
           for d in (old, new)]
    line = old.count(b"\n", 0, at) + 1
    return [f"line {line}, byte {at + 1}: old {cut[0]}, new {cut[1]}"]


def compare_files(report: Report, old: Tree, new: Tree, prefix: str, *, skip=lambda path: False,
                  rename=lambda tree, path: path, special: dict | None = None) -> int:
    """Byte for byte, all files but the skipped ones; returns how many names were compared.

    `rename(tree, path)` gives the name under which a file is compared; `special` maps such a name
    to a function that reports on two different files itself.
    """
    sides = [{rename(tree, p): p for p in tree.files if not skip(p)} for tree in (old, new)]
    names = sorted(sides[0].keys() | sides[1].keys())
    for name in names:
        if name not in sides[1]:
            report.diff(f"{prefix}/{sides[0][name]}", "only in old")
        elif name not in sides[0]:
            report.diff(f"{prefix}/{sides[1][name]}", "only in new")
        elif old.files[sides[0][name]] != new.files[sides[1][name]]:
            before, after = old.read(sides[0][name]), new.read(sides[1][name])
            if special and name in special:
                special[name](before, after)
                continue
            for message in describe(name, before, after):
                report.diff(f"{prefix}/{sides[1][name]}", message)
    return len(names)


# --- the build record ---------------------------------------------------------------------------


@dataclass
class Build:
    side: str  # "old" or "new"
    root: Path
    record: dict
    content: Tree
    ids: Tree | None = None
    site: Tree | None = None
    runner: Tree | None = None
    books: dict[str, dict] = field(default_factory=dict)  # book id: book.json
    index: Index | None = None
    manifests: dict[str, tuple[str, dict]] = field(default_factory=dict)  # book: (path, manifest)
    release: dict[str, dict] = field(default_factory=dict)  # "site" and "runner"


COMMON_FIELDS = {"format", "stage", "code_commit", "books_commit", "release_tag", "target",
                 "origins", "books", "content_digest"}
STAGES = {"bundles": ("notebook_runs", ("content", "ids")),
          "sites": ("release_id", ("content", "site", "runner"))}


def read_record(root: Path, side: str, stage: str) -> dict:
    name = f"{side}: {RECORD}"
    path = root / RECORD
    if path.is_symlink():
        raise Refused(f"{name}: a symbolic link")
    if not path.is_file():
        raise Refused(f"{name}: missing in {root}")
    record = parse_json(path.read_bytes(), name)
    if not isinstance(record, dict):
        raise Refused(f"{name}: not an object")
    if record.get("format") != 1:
        raise Refused(f"{name}: format {record.get('format')!r}, this program reads 1")
    if record.get("stage") != stage:
        raise Refused(f"{name}: stage {record.get('stage')!r}, not {stage!r}")
    wanted = COMMON_FIELDS | {STAGES[stage][0]}
    if record.keys() != wanted:
        odd = ", ".join(sorted(record.keys() ^ wanted))
        raise Refused(f"{name}: missing or unknown fields: {odd}")

    def text(value, pattern: str) -> bool:
        return isinstance(value, str) and re.fullmatch(pattern, value) is not None

    books = record["books"]
    good = {
        "code_commit": text(record["code_commit"], r"[0-9a-f]{40}"),
        "books_commit": text(record["books_commit"], r"[0-9a-f]{40}"),
        "release_tag": text(record["release_tag"], r"\S+"),
        "target": record["target"] in ("production", "stand-in", "local"),
        "origins": isinstance(record["origins"], dict)
        and record["origins"].keys() == {"site", "runner"}
        and all(text(o, r"https?://[^\s/;]+") for o in record["origins"].values()),
        "books": isinstance(books, list) and bool(books)
        and all(text(b, r"[A-Za-z0-9][\w.-]*") for b in books) and len(set(books)) == len(books),
        "content_digest": text(record["content_digest"], r"[0-9a-f]{64}"),
    }
    if stage == "sites":
        good["release_id"] = text(record["release_id"], r"[0-9a-f]{64}")
    elif good["books"]:
        runs = record["notebook_runs"]
        good["notebook_runs"] = (isinstance(runs, dict) and runs.keys() == set(books)
                                 and all(isinstance(r, list) for r in runs.values()))
    bad = [f"{name}: {key}: bad value {json.dumps(record[key])[:80]}" for key, ok in good.items()
           if not ok]
    if bad:
        raise Refused(*bad)
    return record


def check_pair(old: dict, new: dict) -> None:
    """Two records that do not belong to one comparison are refused."""
    lines = [f"{RECORD}: {key}: old {json.dumps(old[key])}, new {json.dumps(new[key])}"
             for key in ("release_tag", "target", "origins", "books", "books_commit")
             if old[key] != new[key]]
    if lines:
        raise Refused(*lines)


def content_digest(tree: Tree) -> str:
    return sha256("".join(f"{p}\0{tree.files[p][1]}\n" for p in sorted(tree.files)).encode("utf-8"))


def open_build(root: Path, side: str, stage: str) -> Build:
    if root.is_symlink():
        raise Refused(f"{side}: {root}: a symbolic link")
    if not root.is_dir():
        raise Refused(f"{side}: no such folder: {root}")
    record = read_record(root, side, stage)
    parts = STAGES[stage][1]
    extra = sorted({p.name for p in root.iterdir()} - set(parts) - {RECORD})
    if extra:
        raise Refused(*(f"{side}: {name}: not a part of a build of stage {stage}" for name in extra))
    trees = {part: read_tree(root / part, f"{side}: {part}") for part in parts}
    return Build(side, root, record, **trees)


# --- checks of one build: the content ------------------------------------------------------------


def check_content(build: Build) -> list[str]:
    """The bundles fit the record, and each carries its own hash."""
    tree, record = build.content, build.record
    problems = []
    if (digest := content_digest(tree)) != record["content_digest"]:
        problems.append(f"{build.side}: {RECORD}: content_digest: the folder content/ has {digest}")
    by_book: dict[str, list[str]] = {}
    for path in tree.files:
        by_book.setdefault(path.split("/")[0] if "/" in path else "", []).append(path)
    if by_book.keys() != set(record["books"]):
        odd = ", ".join(sorted(name or "loose files" for name in by_book.keys()
                               ^ set(record["books"])))
        problems.append(f"{build.side}: content/ does not hold exactly the record's books: {odd}")
    for book in record["books"]:
        name = f"{tree.name}/{book}/book.json"
        if f"{book}/book.json" not in tree.files:
            problems.append(f"{name}: missing")
            continue
        data = parse_json(tree.read(f"{book}/book.json"), name)
        release = data.get("release") if isinstance(data, dict) else None
        if not isinstance(release, dict) or release.keys() != {"tag", "content_hash"}:
            problems.append(f"{name}: /release: must hold a tag and a content_hash")
            continue
        build.books[book] = data
        if data.get("book", {}).get("id") != book:
            problems.append(f"{name}: /book/id: not {book}")
        if release["tag"] != record["release_tag"]:
            problems.append(f"{name}: /release/tag: {release['tag']!r}, the record has "
                            f"{record['release_tag']!r}")
        # The hash covers every file of the bundle; book.json as it was before it got its release.
        contents = {p[len(book) + 1:]: tree.root / p for p in by_book[book]}
        digest = hashlib.sha256()
        for path in sorted(contents):
            part = (bundle_dumps({k: v for k, v in data.items() if k != "release"})
                    if path == "book.json" else contents[path].read_bytes())
            digest.update(f"{path}\0{len(part)}\0".encode() + part)
        if release["content_hash"] != f"sha256:{digest.hexdigest()}":
            problems.append(f"{name}: /release/content_hash: {release['content_hash']}, its files "
                            f"give sha256:{digest.hexdigest()}")
    return problems


def check_ids(build: Build) -> list[str]:
    return [f"{build.ids.name}/{book}.json: missing" for book in build.record["books"]
            if f"{book}.json" not in build.ids.files]


# --- the search index ---------------------------------------------------------------------------


def unpack(data: bytes) -> bytes:
    """A Pagefind file's content: gzip, then the signature."""
    try:
        raw = gzip.decompress(data)
    except (OSError, EOFError, zlib.error) as error:
        raise Refused(f"not a whole gzip file ({error})") from error
    if not raw.startswith(PAGEFIND_SIGNATURE):
        raise Refused("no pagefind_dcd signature")
    return raw[len(PAGEFIND_SIGNATURE):]


def decode_cbor(data: bytes):
    """Plain CBOR: integers, text and arrays of known length. Anything else is refused."""
    size = len(data)

    def item(at: int):
        if at >= size:
            raise Refused("CBOR ends too early")
        kind, number = data[at] >> 5, data[at] & 31
        at += 1
        if number >= 24:
            if number > 27:
                raise Refused(f"unknown CBOR byte {data[at - 1]:#04x} at {at - 1}")
            width = 1 << (number - 24)
            if at + width > size:
                raise Refused("CBOR ends too early")
            number = int.from_bytes(data[at:at + width], "big")
            at += width
        if kind == 0:
            return number, at
        if kind == 1:
            return -1 - number, at
        if kind == 3:
            if at + number > size:
                raise Refused("CBOR ends too early")
            try:
                return data[at:at + number].decode("utf-8"), at + number
            except UnicodeDecodeError as error:
                raise Refused(f"CBOR text is not UTF-8 ({error})") from error
        if kind == 4:
            values = []
            for _ in range(number):
                value, at = item(at)
                values.append(value)
            return values, at
        raise Refused(f"unknown CBOR type {kind} at {at - 1}")

    value, end = item(0)
    if end != size:
        raise Refused(f"{size - end} bytes after the CBOR value")
    return value


def fits(value, shape) -> bool:
    """`shape`: a type, `[shape]` for a list of them, or a tuple for a list of that length."""
    if isinstance(shape, tuple):
        return (isinstance(value, list) and len(value) == len(shape)
                and all(fits(v, s) for v, s in zip(value, shape, strict=True)))
    if isinstance(shape, list):
        return isinstance(value, list) and all(fits(v, shape[0]) for v in value)
    return type(value) is shape


META_SHAPE = (str, [(str, int)], [(str, str, str)], [(str, str)], [(str, [int])], [str])
FILTER_SHAPE = (str, [(str, [int])])
HITS_SHAPE = [(int, [int], [int])]
CHUNK_SHAPE = ([(str, HITS_SHAPE, [(str, HITS_SHAPE)])],)


@dataclass
class Language:
    """One language of the index, with each page number replaced by the page's fragment."""

    meta_path: str
    pages: dict[str, int]  # fragment: word count
    ranges: list[tuple[str, str]]
    filters: dict[str, tuple[str, dict[str, set[str]]]]  # name: (path, value: fragments)
    sorts: dict[str, list[str]]
    fields: list[str]
    # word: (chunk path, hits, variant: hits); hits are fragment: (positions, meta positions)
    words: dict[str, tuple[str, dict, dict]]


@dataclass
class Index:
    folder: str  # "pagefind/<name>"
    plain: set[str]  # files compared byte for byte: loader, worker, WebAssembly, fragments
    derived: set[str]  # meta, filter and chunk files
    entry_path: str
    entry: dict
    languages: dict[str, Language]
    urls: dict[str, str]  # fragment: its page's URL


def check_index(build: Build) -> Index:
    """Follow every reference from the search page down; refuse an index that does not hold."""
    site = build.site
    name = site.name
    if SEARCH_PAGE not in site.files:
        raise Refused(f"{name}/{SEARCH_PAGE}: missing")
    named = re.findall(rb'\sdata-pagefind="([^"]*)"', site.read(SEARCH_PAGE))
    match = re.fullmatch(rb"/(pagefind/([0-9a-f]{10}))/pagefind\.js", named[0]) if named else None
    if len(named) != 1 or not match:
        raise Refused(f"{name}/{SEARCH_PAGE}: no single data-pagefind with an index folder")
    folder = match[1].decode()
    everything = {p for p in site.files if p.startswith("pagefind/")}
    files = {p for p in everything if p.startswith(f"{folder}/")}
    if not files:
        raise Refused(f"{name}/{SEARCH_PAGE}: data-pagefind names {folder}/, which does not exist")
    if stray := sorted(everything - files):
        raise Refused(*(f"{name}/{p}: outside the index folder {folder}/" for p in stray))

    framed = "".join(
        f"{p}\0{sha}\n" for p, sha in sorted(
            (("pagefind/" + p[len(folder) + 1:], site.files[p][1]) for p in files),
            key=lambda row: js_order(row[0])))
    if (digest := sha256(framed.encode("utf-8"))[:10]) != match[2].decode():
        raise Refused(f"{name}/{folder}: the folder's name is not the hash of its files, {digest}")

    def need(path: str, by: str) -> str:
        if path not in files:
            raise Refused(f"{name}/{by}: names {path}, which does not exist")
        return path

    def decode(path: str, shape):
        try:
            value = decode_cbor(unpack(site.read(path)))
        except Refused as error:
            raise Refused(f"{name}/{path}: {error}") from error
        if not fits(value, shape):
            raise Refused(f"{name}/{path}: not the known structure")
        return value

    for script in ("pagefind.js", "pagefind-worker.js", "pagefind-entry.json",
                   "wasm.unknown.pagefind"):
        if f"{folder}/{script}" not in files:
            raise Refused(f"{name}/{folder}/{script}: missing")
    entry_path = f"{folder}/pagefind-entry.json"
    entry = parse_json(site.read(entry_path), f"{name}/{entry_path}")
    languages = entry.get("languages") if isinstance(entry, dict) else None
    if (not isinstance(languages, dict) or not languages
            or entry.keys() != {"version", "languages", "include_characters"}
            or not all(isinstance(v, dict) and v.keys() == {"hash", "wasm", "page_count"}
                       for v in languages.values())):
        raise Refused(f"{name}/{entry_path}: not the known structure")
    if entry["version"] != PAGEFIND_VERSION:
        raise Refused(f"{name}/{entry_path}: /version: {entry['version']!r}, this program reads "
                      f"{PAGEFIND_VERSION}")

    plain = {f"{folder}/{s}" for s in ("pagefind.js", "pagefind-worker.js",
                                       "wasm.unknown.pagefind")}
    derived: set[str] = set()
    urls: dict[str, str] = {}
    out: dict[str, Language] = {}
    for language, info in languages.items():
        if info["wasm"] is not None:
            plain.add(need(f"{folder}/wasm.{info['wasm']}.pagefind", entry_path))
        meta_path = need(f"{folder}/pagefind.{info['hash']}.pf_meta", entry_path)
        derived.add(meta_path)
        version, pages, chunks, filters, sorts, fields = decode(meta_path, META_SHAPE)
        where = f"{name}/{meta_path}"
        if version != PAGEFIND_VERSION:
            raise Refused(f"{where}: version {version!r}, this program reads {PAGEFIND_VERSION}")
        if info["page_count"] != len(pages):
            raise Refused(f"{name}/{entry_path}: /languages/{language}/page_count: "
                          f"{info['page_count']}, the meta file has {len(pages)} pages")
        for what, values in (("fragment", [p[0] for p in pages]), ("chunk", [c[2] for c in chunks]),
                             ("filter", [f[0] for f in filters]),
                             ("filter file", [f[1] for f in filters]),
                             ("sort key", [s[0] for s in sorts]), ("meta field", fields)):
            if twice := [v for v, n in Counter(values).items() if n > 1]:
                raise Refused(*(f"{where}: {what} {v} stands twice" for v in twice))
        numbers = [p[0] for p in pages]

        for fragment, words in pages:
            path = need(f"{folder}/fragment/{fragment}.pf_fragment", meta_path)
            if fragment in urls:
                raise Refused(f"{where}: fragment {fragment} stands in two languages")
            plain.add(path)
            try:
                page = parse_json(unpack(site.read(path)), "its content")
            except Refused as error:
                raise Refused(f"{name}/{path}: {error}") from error
            if not isinstance(page, dict) or not isinstance(page.get("url"), str):
                raise Refused(f"{name}/{path}: has no url")
            if page.get("word_count") != words:
                raise Refused(f"{name}/{path}: /word_count: {page.get('word_count')}, the meta "
                              f"file has {words}")
            urls[fragment] = page["url"]

        def page_at(number: int, path: str, what: str, numbers=numbers) -> str:
            if not 0 <= number < len(numbers):
                raise Refused(f"{name}/{path}: {what}: page number {number} of {len(numbers)}")
            return numbers[number]

        def page_list(listed: list[int], path: str, what: str) -> list[str]:
            found = [page_at(n, path, what) for n in listed]
            if len(set(found)) != len(found):
                raise Refused(f"{name}/{path}: {what}: a page stands twice")
            return found

        def hits(listed: list, path: str, what: str) -> dict:
            number, found = 0, {}
            for difference, positions, in_meta in listed:
                number += difference
                fragment = page_at(number, path, what)
                if fragment in found:
                    raise Refused(f"{name}/{path}: {what}: a page stands twice")
                found[fragment] = (positions, in_meta)
            return found

        read_filters = {}
        for filter_name, file in filters:
            path = need(f"{folder}/filter/{file}.pf_filter", meta_path)
            derived.add(path)
            own_name, values = decode(path, FILTER_SHAPE)
            if own_name != filter_name:
                raise Refused(f"{name}/{path}: holds filter {own_name!r}, the meta file says "
                              f"{filter_name!r}")
            read = {v: set(page_list(listed, path, f"value {v!r}")) for v, listed in values}
            if len(read) != len(values):
                raise Refused(f"{name}/{path}: a value stands twice")
            read_filters[filter_name] = (path, read)

        # Pagefind sorts the words through all chunks, however it numbers the pages. The order of a
        # word's variants does follow the page numbers, so variants are compared by name only.
        words_read: dict[str, tuple[str, dict, dict]] = {}
        before = ""
        for first, last, file in chunks:
            path = need(f"{folder}/index/{file}.pf_index", meta_path)
            derived.add(path)
            (entries,) = decode(path, CHUNK_SHAPE)
            for word, listed, variants in entries:
                # The ends of a range are cut short: "b" to "distanc" holds "banana", "distance".
                if not (first <= word and word[:len(last)] <= last):
                    raise Refused(f"{name}/{path}: word {word!r} is outside the range {first!r} to "
                                  f"{last!r} of the meta file")
                if word in words_read:
                    raise Refused(f"{name}/{path}: word {word!r} stands twice in the index")
                if word < before:
                    raise Refused(f"{name}/{path}: word {word!r} stands after {before!r}: the words "
                                  "are not sorted")
                before = word
                read = {v: hits(h, path, f"word {word!r}, variant {v!r}") for v, h in variants}
                if len(read) != len(variants):
                    raise Refused(f"{name}/{path}: word {word!r}: a variant stands twice")
                words_read[word] = (path, hits(listed, path, f"word {word!r}"), read)

        out[language] = Language(
            meta_path, {p[0]: p[1] for p in pages}, [(c[0], c[1]) for c in chunks], read_filters,
            {key: page_list(listed, meta_path, f"sort key {key!r}") for key, listed in sorts},
            fields, words_read)

    if unnamed := sorted(files - plain - derived - {entry_path}):
        raise Refused(*(f"{name}/{p}: in the index folder, but no index file names it"
                        for p in unnamed))
    return Index(folder, plain, derived, entry_path, entry, out, urls)


def swapped_pages(one: Language, two: Language) -> tuple[str, str] | None:
    """Two pages whose exchange in `two` would make all its filters, sort keys and words equal."""
    pairs = [(values, two.filters[key][1]) for key, (_path, values) in one.filters.items()
             if key in two.filters]
    pairs += [({key: pages}, {key: two.sorts[key]}) for key, pages in one.sorts.items()
              if key in two.sorts]
    for word, (_path, hits, variants) in one.words.items():
        if word in two.words:
            pairs.append(({"": hits, **variants}, {"": two.words[word][1], **two.words[word][2]}))
    changed = [(a, b) for a, b in pairs if a != b]
    touched: set[str] = set()
    for a, b in changed:
        if a.keys() != b.keys():
            return None
        for key, pages in a.items():
            if isinstance(pages, list):
                touched |= {f for x in zip(pages, b[key], strict=False) if x[0] != x[1] for f in x}
            elif isinstance(pages, set):
                touched |= pages ^ b[key]
            else:
                touched |= {f for f in pages.keys() | b[key].keys()
                            if pages.get(f) != b[key].get(f)}
        if len(touched) > 2:
            return None
    if len(touched) != 2:
        return None
    first, second = sorted(touched)
    other = {first: second, second: first}

    def exchanged(pages):
        if isinstance(pages, dict):
            return {other.get(f, f): hit for f, hit in pages.items()}
        return type(pages)(other.get(f, f) for f in pages)

    if all(a == {key: exchanged(pages) for key, pages in b.items()} for a, b in changed):
        return first, second
    return None


def compare_index(report: Report, old: Build, new: Build) -> int:
    """The two indexes by what they say; returns how many files were compared."""
    a, b = old.index, new.index
    short = {id(old.site): a.folder, id(new.site): b.folder}
    plain = a.plain | b.plain
    compare_files(report, old.site, new.site, "site", skip=lambda p: p not in plain,
                  rename=lambda tree, p: p[len(short[id(tree)]):])

    def without_hash(entry: dict) -> dict:
        return {**entry, "languages": {k: {**v, "hash": "<meta>"}
                                       for k, v in entry["languages"].items()}}

    def same_form(build: Build) -> bytes:
        raw = build.site.read(build.index.entry_path)
        for info in build.index.entry["languages"].values():
            raw = raw.replace(f'"{info["hash"]}"'.encode(), b'"<meta>"')
        return raw

    places = list(json_differences(without_hash(a.entry), without_hash(b.entry)))
    if not places and same_form(old) != same_form(new):
        places = [("/", "the same JSON in another form")]
    for pointer, message in places:
        report.diff(f"site/{b.entry_path}", f"{pointer}: {message}")

    def page(fragment: str) -> str:
        return f"page {fragment} ({a.urls.get(fragment) or b.urls[fragment]})"

    def compare_hits(file: str, what: str, one: dict, two: dict) -> None:
        if one == two:
            return
        for fragment in sorted(one.keys() | two.keys()):
            if fragment not in two:
                report.diff(file, f"{what}: {page(fragment)} only in old")
            elif fragment not in one:
                report.diff(file, f"{what}: {page(fragment)} only in new")
            elif one[fragment] != two[fragment]:
                part = "positions" if one[fragment][0] != two[fragment][0] else "meta positions"
                report.diff(file, f"{what}: {page(fragment)}: other {part}")

    def compare_names(file: str, what: str, one, two) -> list:
        """Report the names on one side only; returns the common ones."""
        for key in sorted(one.keys() ^ two.keys()):
            side = "old" if key in one else "new"
            report.diff(file(key) if callable(file) else file, f"{what} {key!r}: only in {side}")
        return sorted(one.keys() & two.keys())

    for language in sorted(a.languages.keys() & b.languages.keys()):
        one, two = a.languages[language], b.languages[language]
        meta = f"site/{two.meta_path}"
        for fragment in sorted(one.pages.keys() | two.pages.keys()):
            counts = [side.pages.get(fragment) for side in (one, two)]
            if None in counts:
                side = "new" if counts[0] is None else "old"
                report.diff(meta, f"{page(fragment)} only in {side}")
            elif counts[0] != counts[1]:
                report.diff(meta, f"{page(fragment)}: word count old {counts[0]}, new {counts[1]}")
        if swapped := swapped_pages(one, two):
            report.diff(meta, f"{page(swapped[0])} and {page(swapped[1])} have changed places: with "
                              "the two exchanged, all filters and words are equal")
        for what, x, y in (("chunk ranges", one.ranges, two.ranges),
                           ("meta fields", one.fields, two.fields)):
            for place, message in json_differences(json.loads(json.dumps(x)),
                                                   json.loads(json.dumps(y))):
                report.diff(meta, f"{what} {place}: {message}")
        for key in compare_names(meta, "sort key", one.sorts, two.sorts):
            if one.sorts[key] != two.sorts[key]:
                report.diff(meta, f"sort key {key!r}: another order or other pages")
        for key in compare_names(meta, "filter", one.filters, two.filters):
            (_path, before), (path, after) = one.filters[key], two.filters[key]
            file = f"site/{path}"
            for value in compare_names(file, f"filter {key!r}, value", before, after):
                for fragment in sorted(before[value] ^ after[value]):
                    side = "old" if fragment in before[value] else "new"
                    report.diff(file, f"filter {key!r}, value {value!r}: {page(fragment)} only in "
                                      f"{side}")

        def chunk_file(word: str, one=one, two=two) -> str:
            return f"site/{(two.words.get(word) or one.words[word])[0]}"

        for word in compare_names(chunk_file, "word", one.words, two.words):
            (_path, hits, variants), (path, hits2, variants2) = one.words[word], two.words[word]
            if hits == hits2 and variants == variants2:
                continue
            file = f"site/{path}"
            compare_hits(file, f"word {word!r}", hits, hits2)
            what = f"word {word!r}, variant"
            for variant in compare_names(file, what, variants, variants2):
                compare_hits(file, f"{what} {variant!r}", variants[variant], variants2[variant])
    # Fragments keep their names, so the union of the names is what was compared; the meta, filter
    # and chunk files have other names on each side and are counted once.
    return (len({p[len(a.folder):] for p in a.plain} | {p[len(b.folder):] for p in b.plain}) + 1
            + max(len(a.derived), len(b.derived)))


# --- checks of one build: the site and the runner ------------------------------------------------


def url_of(path: str) -> str:
    """The URL that serves a dist file: `a/index.html` is `/a/`."""
    return f"/{path[:-len('index.html')]}" if f"/{path}".endswith("/index.html") else f"/{path}"


def check_origins(build: Build) -> list[str]:
    """The two `_headers` files are for the record's origins."""
    problems = []
    for tree, directive, other in ((build.site, "frame-src", "runner"),
                                   (build.runner, "frame-ancestors", "site")):
        where = f"{tree.name}/_headers"
        if "_headers" not in tree.files:
            problems.append(f"{where}: missing")
            continue
        policies = re.findall(r"^\s+Content-Security-Policy:(.*)$",
                              tree.read("_headers").decode("utf-8"), re.MULTILINE)
        lists = [d.split()[1:] for p in policies for d in p.split(";")
                 if d.split()[:1] == [directive]]
        origin = build.record["origins"][other]
        # The first origin is the build's own; only production may add its preview host.
        if (len(lists) != 1 or lists[0][:1] != [origin]
                or (len(lists[0]) > 1 and build.record["target"] != "production")):
            problems.append(f"{where}: {directive}: {lists}, the record's {other} origin is "
                            f"{origin}")
    return problems


def check_pages(build: Build) -> list[str]:
    """Each page of a book says the content hash of its bundle."""
    site = build.site
    problems = []
    wanted = {book: data["release"]["content_hash"] for book, data in build.books.items()}
    pages = [p for p in site.files if p.endswith(".html") and p.split("/")[0] in wanted]
    for book in wanted:
        if f"{book}/index.html" not in site.files:
            problems.append(f"{site.name}/{book}/index.html: missing")

    def found(page: str) -> list[bytes]:
        return re.findall(rb'<body[^>]*\sdata-content-hash="([^"]*)"', site.read(page))

    with ThreadPoolExecutor(WORKERS) as pool:
        for page, hashes in zip(pages, pool.map(found, pages), strict=True):
            expected = wanted[page.split("/")[0]]
            if hashes != [expected.encode()]:
                shown = b", ".join(hashes).decode("utf-8", "replace") or "nothing"
                problems.append(f"{site.name}/{page}: data-content-hash: {shown}, its bundle has "
                                f"{expected}")
    return problems


STABLE_NAME = re.compile(r"(?:.*/)?index\.html|_headers|_redirects|release\.json|sw\.js")
ASTRO_NAME = re.compile(r"_astro/[^/]+\.[A-Za-z0-9_-]{8,}\.[a-z0-9]+")
HASHED_NAME = re.compile(r".+\.([0-9a-f]{10})\.[a-z0-9]+")


def check_names(build: Build) -> list[str]:
    """A file outside the books has a stable name, a name from Astro, or its own hash as name."""
    problems = []
    for path, (_size, sha) in build.site.files.items():
        top = path.split("/")[0]
        if (top in build.record["books"] or top in ("pagefind", "_offline")
                or STABLE_NAME.fullmatch(path) or ASTRO_NAME.fullmatch(path)):
            continue
        match = HASHED_NAME.fullmatch(path)
        if not match:
            problems.append(f"{build.site.name}/{path}: has no hash in its name")
        elif match[1] != sha[:10]:
            problems.append(f"{build.site.name}/{path}: the hash in its name is not that of its "
                            f"content, {sha[:10]}")
    return problems


def book_packages(build: Build, book: str) -> list[str]:
    """The scientific packages that the entries of a book's bundle name."""
    names: set[str] = set()
    for path in build.content.files:
        if re.fullmatch(rf"{re.escape(book)}/entries/[^/]+\.json", path):
            entry = parse_json(build.content.read(path), f"{build.content.name}/{path}")
            names.update(entry.get("packages") or [])
    return sorted(names, key=js_order)


def check_manifests(build: Build) -> list[str]:
    """Each book's download manifest: its values, its name, and nothing essential missing."""
    site, problems = build.site, []
    paths = {url_of(p): p for p in site.files}
    index_files = build.index.derived | {build.index.entry_path} | {
        p for p in build.index.plain if "/fragment/" not in p}
    found: dict[str, str] = {}
    for path in sorted(p for p in site.files if p.startswith("_offline/")):
        where = f"{site.name}/{path}"
        manifest = parse_json(site.read(path), where)
        book = manifest.get("book") if isinstance(manifest, dict) else None
        if book not in build.record["books"]:
            problems.append(f"{where}: /book: {book!r} is not a book of the record")
            continue
        if book in found:
            problems.append(f"{where}: a second manifest of {book}, beside {found[book]}")
            continue
        found[book] = path
        files = manifest.get("files")
        if not isinstance(files, list) or not all(
                isinstance(f, dict) and f.keys() == {"url", "bytes"} and isinstance(f["url"], str)
                for f in files):
            problems.append(f"{where}: /files: not the known structure")
            continue
        before = len(problems)
        urls = [f["url"] for f in files]
        problems += [f"{where}: /files: {url} stands twice" for url, n in Counter(urls).items()
                     if n > 1]
        for i, entry in enumerate(files):
            if entry["url"] not in paths:
                problems.append(f"{where}: /files/{i}: {entry['url']} is not a file of the site")
            elif entry["bytes"] != site.size(paths[entry["url"]]):
                problems.append(f"{where}: /files/{i}/bytes: {entry['url']} has "
                                f"{site.size(paths[entry['url']])} bytes, not {entry['bytes']}")
        listed = {paths.get(url) for url in urls}
        problems += [f"{where}: /files: {url_of(p)} is missing, a file of the book"
                     for p in site.files if p.startswith(f"{book}/") and p not in listed]
        problems += [f"{where}: /files: {url_of(p)} is missing, a file of the search index"
                     for p in sorted(index_files) if p not in listed]
        if len(problems) > before:
            continue
        ordered = sorted(urls, key=js_order)
        sizes = [site.size(paths[url]) for url in ordered]
        digest = sha256("".join(f"{url}\0{site.files[paths[url]][1]}\n"
                                for url in ordered).encode("utf-8"))
        packages = book_packages(build, book)
        expected = {
            "book": book, "content_hash": digest, "bytes": sum(sizes), "count": len(ordered),
            "files": [{"url": u, "bytes": n} for u, n in zip(ordered, sizes, strict=True)],
            **({"packages": packages} if packages else {}),
        }
        problems += unlike(where, site.read(path), manifest, expected)
        name = f"_offline/{book}.{digest[:16]}.json"
        if path != name:
            problems.append(f"{where}: must be named {name}")
        build.manifests[book] = (path, manifest)
    problems += [f"{site.name}/_offline: no manifest of {book}" for book in build.record["books"]
                 if book not in found]
    return problems


def unlike(where: str, raw: bytes, value, expected) -> list[str]:
    """The places where a derived file is not what this program computed."""
    places = [f"{where}: {p or '/'}: {m}"
              for p, m in json_differences(value, expected, sides=("the file", "the computation"))]
    if not places and raw != site_dumps(expected):
        places = [f"{where}: the right values, but not in the form of the builder"]
    return places[:MAX_PLACES]


def url_set(tree: Tree, paths: list[str]) -> dict:
    files = [{"url": url_of(p), "bytes": tree.size(p)} for p in paths]
    return {"files": files, "bytes": sum(f["bytes"] for f in files)}


def one_version(tree: Tree, paths: list[str], folder: str) -> str:
    versions = {p.split("/")[1] for p in paths}
    if len(versions) != 1:
        raise Refused(f"{tree.name}/{folder}: not exactly one versioned folder: "
                      f"{', '.join(sorted(versions)) or 'none'}")
    return versions.pop()


def describe_runner(runner: Tree) -> dict:
    """What the runner's release.json must say, without the release id."""
    files = sorted(runner.files, key=js_order)
    pyodide = [p for p in files if p.startswith("pyodide/")]
    version = one_version(runner, pyodide, "pyodide")
    shell = [p for p in files if p not in NEVER_CACHED
             and not p.startswith(("pyodide/", "pyodide-packages/"))]
    out = {"app": "runner", "shell": url_set(runner, shell),
           "pyodide": {"dir": version, "cache": f"pyodide2-{version}", **url_set(runner, pyodide)}}
    served = [p for p in files if p.startswith("pyodide-packages/")]
    if not served:
        return out
    version = one_version(runner, served, "pyodide-packages")
    locks = [p for p in served if re.search(r"/lock-[0-9a-f]+\.json$", p)]
    if len(locks) != 1:
        raise Refused(f"{runner.name}/pyodide-packages: {len(locks)} lockfiles, not one")
    lock = parse_json(runner.read(locks[0]), f"{runner.name}/{locks[0]}")["packages"]

    def closure(name: str, seen: set[str]) -> set[str]:
        if name not in seen:
            if name not in lock:
                raise Refused(f"{runner.name}/{locks[0]}: no package {name}")
            seen.add(name)
            for other in lock[name]["depends"]:
                closure(other, seen)
        return seen

    sets, used = {}, set()
    for name in json.loads(PACKAGE_LIST.read_text(encoding="utf-8")):
        paths = [locks[0]] + [lock[key]["file_name"].removeprefix("/")
                              for key in sorted(closure(name, set()), key=js_order)]
        if missing := [p for p in paths if p not in runner.files]:
            raise Refused(*(f"{runner.name}/{p}: missing, package {name} needs it"
                            for p in missing))
        used.update(paths)
        sets[name] = url_set(runner, paths)
    if stray := [p for p in served if p not in used]:
        raise Refused(*(f"{runner.name}/{p}: in no package set" for p in stray))
    return {**out, "packages": {"dir": version, "cache": f"packages2-{version}", "sets": sets}}


def check_release(build: Build) -> list[str]:
    """Both release.json files, and the release id of the record."""
    site, runner, problems = build.site, build.runner, []
    digests = sorted(((f"{name}/{path}", sha) for name, tree in (("site", site), ("runner", runner))
                      for path, (_size, sha) in tree.files.items() if path != RELEASE),
                     key=lambda row: js_order(row[0]))
    release_id = sha256("".join(f"{p}\0{sha}\n" for p, sha in digests).encode("utf-8"))
    if build.record["release_id"] != release_id:
        problems.append(f"{build.side}: {RECORD}: release_id: {build.record['release_id']}, the "
                        f"files give {release_id}")
    of_runner = describe_runner(runner)
    books = {}
    for book, (path, manifest) in sorted(build.manifests.items(), key=lambda r: js_order(r[1][0])):
        summary = {key: manifest[key] for key in ("content_hash", "bytes", "count")}
        summary["manifest"] = url_of(path)
        if packages := manifest.get("packages"):
            sets = of_runner.get("packages", {}).get("sets", {})
            if unknown := [name for name in packages if name not in sets]:
                raise Refused(*(f"{site.name}/{path}: /packages: the runner has no package {name}"
                                for name in unknown))
            sizes = {f["url"]: f["bytes"] for name in packages for f in sets[name]["files"]}
            summary |= {"packages": packages, "package_bytes": sum(sizes.values())}
        books[book] = summary
    shell = [p for p in sorted(site.files, key=js_order) if p not in NEVER_CACHED
             and p.split("/")[0] not in {*books, "pagefind", "_offline"}]
    of_site = {"app": "site", "shell": url_set(site, shell), "books": books,
               "runner": {"bytes": of_runner["shell"]["bytes"] + of_runner["pyodide"]["bytes"]}}
    for tree, name, expected in ((site, "site", of_site), (runner, "runner", of_runner)):
        where = f"{tree.name}/{RELEASE}"
        if RELEASE not in tree.files:
            problems.append(f"{where}: missing")
            continue
        raw = tree.read(RELEASE)
        value = parse_json(raw, where)
        problems += unlike(where, raw, value, {"release_id": release_id, **expected})
        build.release[name] = value
    return problems


def check_site(build: Build) -> None:
    """Every check of a stage-2 build; raises with all that it found."""
    problems = check_origins(build) + check_pages(build) + check_names(build)
    try:
        build.index = check_index(build)
        # The release description is made from the manifests, and they from the index.
        found = check_manifests(build)
        problems += found or check_release(build)
    except Refused as error:
        problems += error.lines
    if problems:
        raise Refused(*problems)


# --- the two lists ------------------------------------------------------------------------------


def read_list(path: Path | None, fields: set[str]) -> list[dict]:
    if path is None:
        return []
    try:
        entries = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, yaml.YAMLError) as error:
        raise Refused(f"{path}: not readable ({' '.join(str(error).split())})") from error
    entries = [] if entries is None else entries
    if not isinstance(entries, list):
        raise Refused(f"{path}: not a list")
    for i, entry in enumerate(entries, 1):
        if (not isinstance(entry, dict) or entry.keys() - {"reason"} != fields
                or not all(isinstance(v, str) for v in entry.values())):
            raise Refused(f"{path}: entry {i}: needs the texts {', '.join(sorted(fields))} and may "
                          "have a reason")
    return entries


NUMBER = r"(?<![\w.])[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?(?!\d|\.\d|[eE][+-]?\d)"
PLACE = re.compile(r"<<([a-z][a-z0-9_]*)>>")


def template_pattern(template: str) -> re.Pattern:
    """The template as a regular expression: literal text, and one whole number per place."""
    names = PLACE.findall(template)
    if not names:
        raise Refused("the template has no place for a number")
    if len(set(names)) != len(names):
        raise Refused("the template names a place twice")
    if re.search(r">><<", template):
        raise Refused("two places of the template touch")
    parts = PLACE.split(template)
    return re.compile("".join(re.escape(part) if i % 2 == 0 else NUMBER
                              for i, part in enumerate(parts)))


NOISE_FILE = re.compile(r"content/([^/]+)/(entries/[^/]+\.json)")
NOISE_POINTER = re.compile(r"/lesson/parts/(0|[1-9]\d*)/blocks/(0|[1-9]\d*)/output")


def read_noise(path: Path | None, old: Build, new: Build) -> dict[str, dict[str, re.Pattern]]:
    """File below content/: pointer: pattern. Refuses an entry for anything but such an output."""
    out: dict[str, dict[str, re.Pattern]] = {}
    for i, entry in enumerate(read_list(path, {"file", "pointer", "template"}), 1):
        where = f"{path}: entry {i} ({entry['file']} {entry['pointer']})"
        match = NOISE_FILE.fullmatch(entry["file"])
        if not match or not NOISE_POINTER.fullmatch(entry["pointer"]):
            raise Refused(f"{where}: noise is only allowed in the output of a lesson's code block")
        book = match[1]
        if not all(b.books.get(book, {}).get("book", {}).get("content_model") == "aio"
                   for b in (old, new)):
            raise Refused(f"{where}: {book} is not an AI book of both builds")
        try:
            pattern = template_pattern(entry["template"])
        except Refused as error:
            raise Refused(f"{where}: {error}") from error
        places = out.setdefault(f"{book}/{match[2]}", {})
        if entry["pointer"] in places:
            raise Refused(f"{where}: stands twice")
        places[entry["pointer"]] = pattern
    return out


def lesson_block(entry, pointer: str) -> dict | None:
    """The code block whose output the pointer names."""
    part, block = map(int, NOISE_POINTER.fullmatch(pointer).groups())
    try:
        found = entry["lesson"]["parts"][part]["blocks"][block]
    except (KeyError, IndexError, TypeError):
        return None
    good = isinstance(found, dict) and found.get("type") == "code" and isinstance(
        found.get("output"), str)
    return found if good else None


def read_intended(path: Path | None, old: Build, new: Build) -> dict[str, tuple]:
    """Site path: (old sha or None, new sha or None). Refuses what may never be excused."""
    out: dict[str, tuple] = {}
    books = set(old.record["books"])
    for i, entry in enumerate(read_list(path, {"file", "old", "new"}), 1):
        where = f"{path}: entry {i} ({entry['file']})"
        root, _, file = entry["file"].partition("/")
        top = file.split("/")[0]
        allowed = root == "site" and (file in ("_headers", "_redirects") or (
            file.endswith(".html") and file != SEARCH_PAGE
            and top not in books | {"_astro", "_offline", "pagefind"}))
        if not allowed or any(part in ("", ".", "..") for part in file.split("/")):
            raise Refused(f"{where}: only HTML pages outside the books (not the search page), "
                          "site/_headers and site/_redirects may be listed")
        if file in out:
            raise Refused(f"{where}: stands twice")
        sides = [entry["old"], entry["new"]]
        if not all(re.fullmatch(r"[0-9a-f]{64}|absent", s) for s in sides) or sides[0] == sides[1]:
            raise Refused(f"{where}: old and new must be two different SHA-256 values, or one "
                          "'absent'")
        out[file] = tuple(None if s == "absent" else s for s in sides)
    return out


# --- stage 1 ------------------------------------------------------------------------------------


def compare_noisy_entry(report: Report, path: str, before: bytes, after: bytes,
                        patterns: dict[str, re.Pattern]) -> bool:
    """An entry with listed noise. Returns whether any of it was used."""
    file = f"content/{path}"
    old, new = json.loads(before), json.loads(after)
    used, clean = False, True
    for pointer, pattern in patterns.items():
        one, two = lesson_block(old, pointer), lesson_block(new, pointer)
        if one is None or two is None or one["output"] == two["output"]:
            report.refusals.append(f"{file}: {pointer}: the noise entry is not used: "
                                   + ("no difference there" if one and two
                                      else "no output of a code block there"))
            clean = False
            continue
        misfits = [side for side, block in (("old", one), ("new", two))
                   if not pattern.fullmatch(block["output"])]
        if misfits:
            report.diff(file, f"{pointer}: the {' and the '.join(misfits)} output does not match "
                              f"the noise template: {excerpt(one['output'], two['output'])}")
            clean = False
        else:
            report.notes.append(f"noise used: {file} {pointer}")
            used = True
        two["output"] = one["output"]  # judged: what is left is compared as usual
    for pointer, message in json_differences(old, new):
        report.diff(file, f"{pointer}: {message}")
        clean = False
    if clean and bundle_dumps(new) != before:
        report.diff(file, "the same JSON in another form")
    # The new file itself must have the bundles' form, or its form was lost in parsing it.
    elif clean and bundle_dumps(json.loads(after)) != after:
        report.diff(file, "the new file is not in the form of the exporter")
    return used


def compare_bundles(old: Build, new: Build, noise_list: Path | None) -> Report:
    report = Report()
    for build in (old, new):
        statuses = Counter(str(run.get("status")) if isinstance(run, dict) else "unknown"
                           for runs in build.record["notebook_runs"].values() for run in runs)
        shown = ", ".join(f"{n} {status}" for status, n in sorted(statuses.items())) or "none"
        report.notes.append(f"{build.side}: code {build.record['code_commit']}; outputs of AI "
                            f"notebooks: {shown}")
    noise = read_noise(noise_list, old, new)
    report.count("ids", compare_files(report, old.ids, new.ids, "ids"))
    books_with_noise = set()
    special = {}
    for path, patterns in noise.items():
        sides = [b.content.files.get(path) for b in (old, new)]
        if None in sides or sides[0] == sides[1]:
            why = "the file is missing" if None in sides else "the two files are equal"
            report.refusals.append(f"content/{path}: the noise entry is not used: {why}")
            continue

        def judge(before: bytes, after: bytes, path=path, patterns=patterns) -> None:
            if compare_noisy_entry(report, path, before, after, patterns):
                books_with_noise.add(path.split("/")[0])

        special[path] = judge

    for book in old.record["books"]:
        def book_file(before: bytes, after: bytes, book=book) -> None:
            file = f"content/{book}/book.json"
            one, two = json.loads(before), json.loads(after)
            hashes = [d["release"]["content_hash"] for d in (one, two)]
            if book in books_with_noise and hashes[0] != hashes[1]:
                report.notes.append(f"{file}: /release/content_hash differs, as the book has noise; "
                                    "both hashes fit their files")
                one["release"]["content_hash"] = hashes[1]
                if bundle_dumps(one) == after and bundle_dumps(json.loads(before)) == before:
                    return
            places = list(json_differences(one, two)) or [("/", "the same JSON in another form")]
            for pointer, message in places:
                report.diff(file, f"{pointer}: {message}")

        # The entries first: whether the book's hash may differ depends on them.
        def other_part(path: str, book=book) -> bool:
            return not path.startswith(f"{book}/") or path == f"{book}/book.json"

        files = compare_files(report, old.content, new.content, "content", skip=other_part,
                              special=special)
        files += compare_files(report, old.content, new.content, "content",
                               skip=lambda p, book=book: p != f"{book}/book.json",
                               special={f"{book}/book.json": book_file})
        report.count(f"content/{book}", files)
    return report


# --- stage 2 ------------------------------------------------------------------------------------


def compare_sites(old: Build, new: Build, intended_list: Path | None) -> Report:
    report = Report()
    for build in (old, new):
        report.notes.append(f"{build.side}: code {build.record['code_commit']}; release "
                            f"{build.record['release_id']}")
    intended = read_intended(intended_list, old, new)
    excused: set[str] = set()
    for path, sides in intended.items():
        found = tuple(b.site.files.get(path, (0, None))[1] for b in (old, new))
        if found == sides:
            excused.add(path)
            report.notes.append(f"intended difference used: site/{path}")
        elif found[0] == found[1]:
            report.refusals.append(f"site/{path}: the intended difference is not used: the file is "
                                   "the same or absent in both builds")
        else:
            report.diff(f"site/{path}", "its content is not that of the intended difference")
    gone = {url_of(path) for path in excused}

    def apart(path: str) -> bool:
        return path == RELEASE or path in excused or path.startswith(("pagefind/", "_offline/"))

    def search_page(before: bytes, after: bytes) -> None:
        texts = []
        for build, raw in ((old, before), (new, after)):
            name = f' data-pagefind="/{build.index.folder}/'.encode()
            texts.append(re.sub(rb"\s" + re.escape(name[1:]), b' data-pagefind="/<index>/', raw))
        if texts[0] != texts[1]:
            for message in describe(SEARCH_PAGE, *texts):
                report.diff(f"site/{SEARCH_PAGE}", message)

    report.count("site", compare_files(report, old.site, new.site, "site", skip=apart,
                                       special={SEARCH_PAGE: search_page}) + len(excused))
    report.count("search index", compare_index(report, old, new))

    def listing(build: Build, files: list[dict]) -> dict[str, int]:
        """URL: bytes, with the index folder's name replaced and its derived files left out."""
        folder = f"/{build.index.folder}/"
        left_out = {url_of(p) for p in build.index.derived} | gone
        return {("/pagefind/<index>/" + f["url"][len(folder):] if f["url"].startswith(folder)
                 else f["url"]): f["bytes"] for f in files if f["url"] not in left_out}

    def compare_listings(file: str, one: dict[str, int], two: dict[str, int]) -> None:
        for url in sorted(one.keys() | two.keys()):
            if url not in two:
                report.diff(file, f"lists {url} only in old")
            elif url not in one:
                report.diff(file, f"lists {url} only in new")
            elif one[url] != two[url]:
                report.diff(file, f"{url}: old {one[url]} bytes, new {two[url]}")

    for book in old.record["books"]:
        (_path, one), (path, two) = old.manifests[book], new.manifests[book]
        compare_listings(f"site/{path}", listing(old, one["files"]), listing(new, two["files"]))
        for pointer, message in json_differences(one.get("packages", []), two.get("packages", []),
                                                 "/packages"):
            report.diff(f"site/{path}", f"{pointer}: {message}")
    report.count("offline manifests", len(old.record["books"]))

    one, two = old.release["site"], new.release["site"]
    compare_listings(f"site/{RELEASE}", listing(old, one["shell"]["files"]),
                     listing(new, two["shell"]["files"]))
    sides = [{**{b: {k: v for k, v in s.items() if k in ("packages", "package_bytes")}
                 for b, s in release["books"].items()}} for release in (one, two)]
    for pointer, message in json_differences(*sides, "/books"):
        report.diff(f"site/{RELEASE}", f"{pointer}: {message}")
    sides = [{k: v for k, v in b.release["runner"].items() if k != "release_id"}
             for b in (old, new)]
    for pointer, message in json_differences(*sides):
        report.diff(f"runner/{RELEASE}", f"{pointer}: {message}")
    report.count("release.json", 2)
    report.count("runner", compare_files(report, old.runner, new.runner, "runner",
                                         skip=lambda p: p == RELEASE))
    return report


# --- the command line ---------------------------------------------------------------------------


def run(arguments: argparse.Namespace) -> int:
    stage = arguments.stage
    builds, problems = [], []
    for side in ("old", "new"):
        try:
            builds.append(open_build(getattr(arguments, side), side, stage))
        except Refused as error:
            problems += error.lines
    if problems:
        raise Refused(*problems)
    old, new = builds
    check_pair(old.record, new.record)
    for build in builds:
        problems += check_content(build)
        if stage == "bundles":
            problems += check_ids(build)
    if problems:
        raise Refused(*problems)
    if stage == "bundles":
        return compare_bundles(old, new, arguments.noise).finish()
    digest = content_digest(read_tree(arguments.content, "the content folder"))
    for build in builds:
        if build.record["content_digest"] != digest:
            problems.append(f"{build.side}: {RECORD}: content_digest: "
                            f"{build.record['content_digest']}, {arguments.content} has {digest}")
    if problems:
        raise Refused(*problems)
    for build in builds:
        try:
            check_site(build)
        except Refused as error:
            problems += error.lines
    if problems:
        raise Refused(*problems)
    return compare_sites(old, new, arguments.intended).finish()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tools.compare_builds",
                                     description="Compare two builds of the same books.")
    stages = parser.add_subparsers(dest="stage", required=True)
    for stage in STAGES:
        command = stages.add_parser(stage)
        command.add_argument("old", type=Path)
        command.add_argument("new", type=Path)
        if stage == "bundles":
            command.add_argument("--noise", type=Path)
        else:
            command.add_argument("--content", type=Path, required=True)
            command.add_argument("--intended", type=Path)
    arguments = parser.parse_args(argv)
    try:
        return run(arguments)
    except Refused as error:
        lines = error.lines
    except Exception as error:  # noqa: BLE001 - a crash would end with 1, "differences"
        lines = [f"this build cannot be read: {type(error).__name__}: {error}"]
    for line in lines:
        print(f"REFUSED {' '.join(line.split())}")
    print(f"refused: {len(lines)} problems; nothing was compared")
    return 2


if __name__ == "__main__":
    sys.exit(main())
