"""Faults put in on purpose, to see what tools/compare_builds.py says (plan sep-001, Phase B item 4).

    .venv/bin/python docs/plans/sep/sep-001-faults/make_faults.py \
        --cmp CMP --tree TREE [--work DIR] [--jobs N] [--only NAME...]

CMP holds the four builds a-bundles, b-bundles, a-sites and b-sites of scripts/build-for-compare.sh.
TREE is a worktree that made one of them: its own code makes the dependent values again. `node` must
be on PATH. DIR (default /dev/shm/sep1-faults) gets the copies and the full output of each run.

Each fault works on a real copy of a "b" build. It makes one change, then makes again what the
builders derive from it, writes the new release id or digest into the copy's record, and compares
the copy with the "a" build. So the comparison has to find the change, not the check of one build.

A run is judged by two things: its exit code, and whether a line names the changed file and place.
`CONSEQUENCES` means: the right exit code, but the changed place itself is not named. For 12a that
is what is expected, and counts as found.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
SIGNATURE = b"pagefind_dcd"
MANIFESTS = """
const { writeBookManifests } = await import(process.argv[1]);
writeBookManifests(process.argv[2], process.argv[3]);
"""
BUNDLE_HASH = """
import json, sys
from pathlib import Path
from tools.export.bundle import _content_hash, dumps
book = Path(sys.argv[1])
doc = json.loads((book / "book.json").read_text(encoding="utf-8"))
release = doc.pop("release")
contents = {p.relative_to(book).as_posix(): p.read_bytes() for p in book.rglob("*") if p.is_file()}
contents["book.json"] = dumps(doc).encode("utf-8")
doc["release"] = {"tag": release["tag"], "content_hash": _content_hash(contents)}
(book / "book.json").write_bytes(dumps(doc).encode("utf-8"))
"""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def once(path: Path, old: str, new: str) -> None:
    """Replace a text that stands exactly once in the file."""
    text = path.read_bytes().decode("utf-8")
    assert text.count(old) == 1, f"{path}: {old!r} stands {text.count(old)} times"
    path.write_bytes(text.replace(old, new).encode("utf-8"))


def one(folder: Path, pattern: str) -> Path:
    found = sorted(folder.glob(pattern))
    assert len(found) == 1, f"{folder}/{pattern}: {len(found)} files"
    return found[0]


def other_hex(text: str) -> str:
    """The same hexadecimal text with another last digit."""
    return text[:-1] + ("0" if text[-1] != "0" else "1")


# --- the index files: CBOR of integers, texts and arrays ------------------------------------------


def decode(data: bytes, at: int = 0):
    kind, number = data[at] >> 5, data[at] & 31
    at += 1
    if number >= 24:
        width = 1 << (number - 24)
        number = int.from_bytes(data[at:at + width], "big")
        at += width
    if kind == 0:
        return number, at
    if kind == 1:
        return -1 - number, at
    if kind == 3:
        return data[at:at + number].decode("utf-8"), at + number
    assert kind == 4, f"CBOR type {kind}"
    values = []
    for _ in range(number):
        value, at = decode(data, at)
        values.append(value)
    return values, at


def encode(value) -> bytes:
    def head(kind: int, number: int) -> bytes:
        if number < 24:
            return bytes([kind << 5 | number])
        for code, width in ((24, 1), (25, 2), (26, 4), (27, 8)):
            if number < 1 << (8 * width):
                return bytes([kind << 5 | code]) + number.to_bytes(width, "big")
        raise AssertionError(number)

    if isinstance(value, int):
        return head(0, value) if value >= 0 else head(1, -1 - value)
    if isinstance(value, str):
        data = value.encode("utf-8")
        return head(3, len(data)) + data
    return head(4, len(value)) + b"".join(encode(v) for v in value)


def read_index(path: Path):
    raw = gzip.decompress(path.read_bytes())
    assert raw.startswith(SIGNATURE)
    value, end = decode(raw, len(SIGNATURE))
    assert end == len(raw) and encode(value) == raw[len(SIGNATURE):], f"{path}: not read exactly"
    return value


def write_index(path: Path, value) -> None:
    """The file keeps its name: Pagefind's own hash in it is not made again."""
    path.write_bytes(gzip.compress(SIGNATURE + encode(value), mtime=0))


# --- a copy and its dependent values ---------------------------------------------------------------


class Copy:
    def __init__(self, root: Path, tree: Path):
        self.root, self.tree = root, tree
        self.site, self.runner, self.content = root / "site", root / "runner", root / "content"

    @property
    def index(self) -> Path:
        return one(self.site / "pagefind", "*")

    def record(self, **values: str) -> None:
        path = self.root / "build-record.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        assert values.keys() <= data.keys()
        path.write_text(json.dumps(data | values, indent=1, ensure_ascii=False) + "\n",
                        encoding="utf-8")

    def index_folder(self) -> None:
        """The index folder's new name, as site/scripts/fingerprint.ts gives it, in the search page."""
        folder = self.index
        rows = sorted((f"pagefind/{p.relative_to(folder).as_posix()}", sha256(p.read_bytes()))
                      for p in folder.rglob("*") if p.is_file())
        name = sha256("".join(f"{p}\0{s}\n" for p, s in rows).encode("utf-8"))[:10]
        if name != folder.name:
            once(self.site / "search/index.html", f'"/pagefind/{folder.name}/pagefind.js"',
                 f'"/pagefind/{name}/pagefind.js"')
            folder.rename(folder.with_name(name))

    def manifests(self) -> None:
        run(["node", "--input-type=module", "-e", MANIFESTS,
             str(self.tree / "site/scripts/offline-manifest.ts"), str(self.site), str(self.content)])

    def release(self, record: bool = True) -> None:
        run(["node", str(self.tree / "deploy/release.mjs"), str(self.site), str(self.runner)])
        if record:
            data = json.loads((self.site / "release.json").read_text(encoding="utf-8"))
            self.record(release_id=data["release_id"])

    def remake(self) -> None:
        """Everything that follows from a changed file of stage "sites"."""
        self.index_folder()
        self.manifests()
        self.release()

    def manifest_without(self, book: str, wanted) -> str:
        """Take one entry out of a manifest and redo its count, bytes, hash and name.

        `writeBookManifests` would put it back."""
        path = one(self.site / "_offline", f"{book}.*.json")
        data = json.loads(path.read_text(encoding="utf-8"))
        gone = next(f for f in data["files"] if wanted(f["url"]))
        data["files"].remove(gone)
        self.write_manifest(path, data)
        return gone["url"]

    def write_manifest(self, path: Path, data: dict, content_hash: str | None = None) -> None:
        def file(url: str) -> Path:
            return self.site / (url[1:] + "index.html" if url.endswith("/") else url[1:])

        rows = [f"{f['url']}\0{sha256(file(f['url']).read_bytes())}\n" for f in data["files"]]
        data["content_hash"] = content_hash or sha256("".join(rows).encode("utf-8"))
        data["count"] = len(data["files"])
        data["bytes"] = sum(f["bytes"] for f in data["files"])
        path.unlink()
        path.with_name(f"{data['book']}.{data['content_hash'][:16]}.json").write_bytes(
            (json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8"))

    def bundle(self, book: str) -> None:
        """Everything that follows from a changed file of stage "bundles"."""
        run([str(self.tree / ".venv/bin/python"), "-c", BUNDLE_HASH, str(self.content / book)],
            cwd=self.tree)
        files = sorted((p.relative_to(self.content).as_posix(), p) for p in self.content.rglob("*")
                       if p.is_file())
        text = "".join(f"{name}\0{sha256(p.read_bytes())}\n" for name, p in files)
        self.record(content_digest=sha256(text.encode("utf-8")))


def run(command: list[str], **options) -> None:
    done = subprocess.run(command, capture_output=True, text=True, check=False, **options)
    if done.returncode != 0:
        raise RuntimeError(f"{command[0]} ended with {done.returncode}: {done.stdout}{done.stderr}")


# --- the faults ------------------------------------------------------------------------------------
# Each returns a regular expression for the line that names the changed file and place.

UNIT = "acsl/unit-01-computer-number-systems"
GIVEN = re.escape


def control(c: Copy) -> str:
    """No fault: making the dependent values again changes nothing, and the builds are the same."""
    def state():
        return {p.relative_to(c.root): sha256(p.read_bytes()) for p in c.root.rglob("*") if p.is_file()}

    before = state()
    c.remake()
    assert {k: v for k, v in state().items() if k.name != "build-record.json"} == {
        k: v for k, v in before.items() if k.name != "build-record.json"}
    return r"^the same \("


def check_file(c: Copy) -> str:
    """1. The answer hash in one check file of an ACSL exercise."""
    path = f"{UNIT}/practice/check/exercise-14.json"
    value = json.loads((c.site / path).read_text(encoding="utf-8"))["hash"]
    once(c.site / path, value, other_hex(value))
    c.remake()
    return f"^DIFF {GIVEN(f'site/{path}: /hash: ')}"


def deleted_page(c: Copy) -> str:
    """2. A book's reference page is gone."""
    (c.site / "acsl/reference/index.html").unlink()
    c.remake()
    return f"^DIFF {GIVEN('site/acsl/reference/index.html: only in old')}"


def added_page(c: Copy) -> str:
    """3. A second copy of the reference page at a new address."""
    shutil.copytree(c.site / "acsl/reference", c.site / "acsl/reference-2")
    c.remake()
    return f"^DIFF {GIVEN('site/acsl/reference-2/index.html: only in new')}"


def changed_word(c: Copy) -> str:
    """4. One word of a lesson's text."""
    once(c.site / UNIT / "index.html", "claims theirs is the biggest", "claims theirs is the smallest")
    c.remake()
    return f"^DIFF {GIVEN(f'site/{UNIT}/index.html: line ')}.*biggest.*smallest"


def mastery_revision(c: Copy) -> str:
    """5. One item's revision in the progress map of usaco-bronze."""
    path = c.site / "usaco-bronze/mastery.json"
    key, item = list(json.loads(path.read_text(encoding="utf-8"))["items"].items())[40]
    text = f'"{key}":{json.dumps(item, separators=(",", ":"), ensure_ascii=False)}'
    once(path, text, text.replace(item["revision"], other_hex(item["revision"])))
    c.remake()
    pointer = f"/items/{key.replace('~', '~0').replace('/', '~1')}/revision: "
    return f"^DIFF {GIVEN(f'site/usaco-bronze/mastery.json: {pointer}')}"


def page_revision(c: Copy) -> str:
    """6. One data-revision in a practice page, and nowhere else."""
    path = c.site / UNIT / "practice/index.html"
    text = path.read_text(encoding="utf-8")
    found = [v for v in re.findall(r'data-revision="(sha256:[0-9a-f]{64})"', text)
             if text.count(v) == 1]
    once(path, found[3], other_hex(found[3]))
    c.remake()
    return f"^DIFF {GIVEN(f'site/{UNIT}/practice/index.html: line ')}.*{found[3][-12:]}"


def runner_script(c: Copy) -> str:
    """7. The runner's worker script, one comment longer, under its old name."""
    path = one(c.runner / "assets", "worker-*.js")
    path.write_bytes(path.read_bytes() + b"/* x */\n")
    c.remake()
    return f"^DIFF {GIVEN(f'runner/assets/{path.name}: line ')}"


def manifest_asset(c: Copy) -> str:
    """8. A script that the pages load is missing from one book's download list."""
    url = c.manifest_without("python-concepts", lambda u: u.startswith("/_astro/ProgressIsland."))
    c.release()
    return f"^DIFF site/_offline/python-concepts\\.[0-9a-f]+\\.json: lists {GIVEN(url)} only in old"


def filter_page(c: Copy) -> str:
    """9. A page of ACSL stands under USACO Bronze in the search filter."""
    path = one(c.index / "filter", "*")
    name, values = read_index(path)
    pages = dict(values)
    moved = pages["Contest Python: ACSL"].pop(5)
    pages["Contest Python: USACO Bronze"].append(moved)
    pages["Contest Python: USACO Bronze"].sort()
    write_index(path, [name, values])
    c.remake()
    return rf"^DIFF site/pagefind/\w+/filter/{path.name}: .*'Contest Python: ACSL'.*only in old"


def chunk_page(c: Copy) -> str:
    """10. A word of the search index lost one of its pages."""
    path = sorted((c.index / "index").iterdir())[30]
    (words,) = read_index(path)
    word = next(w for w in words if len(w[1]) >= 4)
    gone = word[1].pop(1)
    word[1][1][0] += gone[0]  # page numbers are stored as differences
    write_index(path, [words])
    c.remake()
    return (rf"^DIFF site/pagefind/\w+/index/{path.name}: word {GIVEN(repr(word[0]))}: page \S+ "
            r"\(.*\) only in old")


ENTRY = "content/acsl/entries/unit-01-computer-number-systems.json"


def bundle_answer(c: Copy) -> str:
    """11a. Stage "bundles": the answer hash of one exercise."""
    items = json.loads((c.root / ENTRY).read_text(encoding="utf-8"))["items"]
    at = next(i for i, item in enumerate(items) if item["check"]["kind"] == "answer")
    once(c.root / ENTRY, items[at]["check"]["hash"], other_hex(items[at]["check"]["hash"]))
    c.bundle("acsl")
    return f"^DIFF {GIVEN(f'{ENTRY}: /items/{at}/check/hash: ')}"


def bundle_variant(c: Copy) -> str:
    """11b. Stage "bundles": one number in the text of one variant."""
    once(c.root / ENTRY, "What is 11110\u2082 in base 10?", "What is 11010\u2082 in base 10?")
    c.bundle("acsl")
    return f"^DIFF {GIVEN(ENTRY)}: /items/\\d+/variants/\\d+/statement_md: "


def bundle_id(c: Copy) -> str:
    """11c. Stage "bundles": one key is lost from the id ledger."""
    path = c.root / "ids/acsl.json"
    keys = json.loads(path.read_text(encoding="utf-8"))
    once(path, f' "{keys[200]}",\n', "")
    # The message cuts long texts, so it shows the end of the lost key. The list moves up by one
    # from there on, and every later place differs too.
    return rf'^DIFF ids/acsl\.json: /200: .*old "[^"]*{GIVEN(keys[200][-12:])}"'


def swapped_pages(c: Copy) -> str:
    """12a. Two pages change places in the index's page list: search results open the wrong page."""
    path = one(c.index, "*.pf_meta")
    meta = read_index(path)
    meta[1][10], meta[1][120] = meta[1][120], meta[1][10]
    write_index(path, meta)
    c.remake()
    return rf"^DIFF site/pagefind/\w+/{GIVEN(path.name)}: "


def saved_books_worker(c: Copy) -> str:
    """12b. The site's service worker looks for saved books under another name."""
    once(c.site / "sw.js", '"book-"', '"bock-"')
    c.remake()
    return f"^DIFF {GIVEN('site/sw.js: line ')}"


def manifest_fragment(c: Copy) -> str:
    """12c. A saved book lacks the search entry of one of its own pages."""
    url = c.manifest_without("aio-ml", lambda u: "/fragment/" in u)
    c.release()
    tail = url.split("/", 3)[3]
    return rf"^DIFF site/_offline/aio-ml\.[0-9a-f]+\.json: lists \S+/{GIVEN(tail)} only in old"


def item_key(c: Copy) -> str:
    """12d. One exercise's key in its page: a student's stored progress is no longer found."""
    path = c.site / UNIT / "practice/index.html"
    key = "acsl/unit-01-computer-number-systems/exercises/e-066"
    text = path.read_text(encoding="utf-8")
    at = text.index(f'data-item-key="{key}"')
    path.write_bytes((text[:at] + f'data-item-key="{key}x"'
                      + text[at + len(f'data-item-key="{key}"'):]).encode("utf-8"))
    c.remake()
    return f"^DIFF {GIVEN(f'site/{UNIT}/practice/index.html: line ')}.*e-066x"


def word_order(c: Copy) -> str:
    """12e. The words of one index chunk stand in reverse order; nothing else differs.

    Pagefind always sorts them, so the check of the build itself refuses this."""
    path = sorted((c.index / "index").iterdir())[30]
    (words,) = read_index(path)
    write_index(path, [words[::-1]])
    c.remake()
    return rf"^REFUSED new: site/pagefind/\w+/index/{path.name}: .*not sorted"


def move_words(c: Copy, start: int, count: int) -> str:
    """Move the first words of chunk `start` (counted from 1 in the meta file) to the one before."""
    chunks = read_index(one(c.index, "*.pf_meta"))[2]
    before, after = (c.index / "index" / f"{chunks[i][2]}.pf_index" for i in (start - 2, start - 1))
    (kept,), (words,) = read_index(before), read_index(after)
    write_index(before, [kept + words[:count]])
    write_index(after, [words[count:]])
    c.remake()
    return (rf"^DIFF site/pagefind/\w+/index/{before.name}: word {GIVEN(repr(words[0][0]))}: in "
            f"chunk {start - 1} .*in chunk {start}$")


def moved_word(c: Copy) -> str:
    """13a. One word stands in the chunk before its own; both ranges allow it."""
    return move_words(c, 16, 1)


def moved_words(c: Copy) -> str:
    """13b. 800 words stand in the chunk before their own; both ranges allow them."""
    return move_words(c, 48, 800)


def falling_pages(c: Copy) -> str:
    """14. One word's pages are stored in falling order; they are the right pages."""
    path = sorted((c.index / "index").iterdir())[30]
    (words,) = read_index(path)
    word = next(w for w in words if len(w[1]) >= 4)
    number, pages = 0, []
    for difference, *rest in word[1]:
        number += difference
        pages.insert(0, [number, *rest])
    word[1] = [[p[0] - (pages[i - 1][0] if i else 0), *p[1:]] for i, p in enumerate(pages)]
    write_index(path, [words])
    c.remake()
    return (rf"^REFUSED new: site/pagefind/\w+/index/{path.name}: word {GIVEN(repr(word[0]))}: .*"
            "do not rise")


def same_folder(c: Copy) -> str:
    """15. The same build is given twice, so nothing can differ."""
    return r"^REFUSED .*the same folder"


def wrong_release_id(c: Copy) -> str:
    """R1. Both release.json and the record agree on a release id that the files do not give."""
    value = json.loads((c.site / "release.json").read_text(encoding="utf-8"))["release_id"]
    for folder in (c.site, c.runner):
        once(folder / "release.json", value, other_hex(value))
    c.record(release_id=other_hex(value))
    return r"^REFUSED new: build-record\.json: release_id: "


def wrong_manifest_hash(c: Copy) -> str:
    """R2. A manifest with a hash that its files do not give; name, release and record follow it."""
    path = one(c.site / "_offline", "usaco-bronze.*.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    c.write_manifest(path, data, "0" + data["content_hash"][1:])
    c.release()
    return r"^REFUSED new: site/_offline/usaco-bronze\.\w+\.json: /content_hash: "


def stale_record(c: Copy) -> str:
    """R3. A changed page with everything made again, but the record has the old release id."""
    once(c.site / UNIT / "index.html", "claims theirs is the biggest", "claims theirs is the smallest")
    c.manifests()
    c.release(record=False)
    return r"^REFUSED new: build-record\.json: release_id: "


def dangling_meta(c: Copy) -> str:
    """R4. The index's entry file names a meta file that does not exist."""
    path = c.index / "pagefind-entry.json"
    value = json.loads(path.read_text(encoding="utf-8"))["languages"]["en"]["hash"]
    once(path, value, other_hex(value))
    c.remake()
    return rf"^REFUSED new: site/\S+/pagefind-entry\.json: names \S+{other_hex(value)}\.pf_meta"


@dataclass
class Fault:
    make: object
    stage: str
    expected: int
    verdict: str = "ok"
    twice: bool = False  # compare the copy with itself


FAULTS = {f.make.__name__: f for f in [
    Fault(control, "sites", 0),
    *(Fault(f, "sites", 1) for f in (check_file, deleted_page, added_page, changed_word,
                                     mastery_revision, page_revision, runner_script, manifest_asset,
                                     filter_page, chunk_page)),
    *(Fault(f, "bundles", 1) for f in (bundle_answer, bundle_variant, bundle_id)),
    Fault(swapped_pages, "sites", 1, "CONSEQUENCES"),
    *(Fault(f, "sites", 1) for f in (saved_books_worker, manifest_fragment, item_key)),
    Fault(word_order, "sites", 2),
    *(Fault(f, "sites", 1) for f in (moved_word, moved_words)),
    Fault(falling_pages, "sites", 2),
    Fault(same_folder, "sites", 2, twice=True),
    *(Fault(f, "sites", 2) for f in (wrong_release_id, wrong_manifest_hash,
                                     stale_record, dangling_meta)),
]}


def try_fault(name: str, options: argparse.Namespace) -> tuple[str, str, int | None, list[str], float]:
    """(name, verdict, exit code, the output's lines, seconds of the comparison)."""
    fault = FAULTS[name]
    root = options.work / name
    shutil.rmtree(root, ignore_errors=True)
    try:
        shutil.copytree(options.cmp / f"b-{fault.stage}", root)
        pattern = fault.make(Copy(root, options.tree))
        command = [sys.executable, "-m", "tools.compare_builds", fault.stage,
                   str(root if fault.twice else options.cmp / f"a-{fault.stage}"), str(root)]
        if fault.stage == "sites":
            command += ["--content", str(options.cmp / "a-bundles/content")]
        started = time.monotonic()
        done = subprocess.run(command, cwd=REPO, capture_output=True, text=True, check=False)
        seconds = time.monotonic() - started
        (options.work / f"{name}.log").write_text(done.stdout + done.stderr, encoding="utf-8")
        lines = done.stdout.splitlines()
        named = [line for line in lines if re.search(pattern, line)]
        verdict = ("MISSED" if done.returncode != fault.expected
                   else "ok" if named else "CONSEQUENCES")
        return name, verdict, done.returncode, named[:1] + [
            line for line in lines if line.startswith(("DIFF", "REFUSED")) and line not in named[:1]
        ], seconds
    except Exception as error:  # noqa: BLE001 - one broken fault must not hide the others
        return name, "NOT MADE", None, [f"{type(error).__name__}: {error}"], 0.0
    finally:
        shutil.rmtree(root, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cmp", type=Path, required=True)
    parser.add_argument("--tree", type=Path, required=True)
    parser.add_argument("--work", type=Path, default=Path("/dev/shm/sep1-faults"))
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--only", nargs="+", choices=FAULTS, default=list(FAULTS))
    options = parser.parse_args()
    options.cmp, options.tree = options.cmp.resolve(), options.tree.resolve()
    options.work.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    with ThreadPoolExecutor(options.jobs) as pool:
        results = list(pool.map(lambda name: try_fault(name, options), options.only))
    for name, verdict, code, lines, seconds in results:
        fault = FAULTS[name]
        print(f"{verdict:12} {name}: expected {fault.expected}, got {code}, {seconds:.1f} s, "
              f"{len(lines)} lines\n             {fault.make.__doc__.splitlines()[0]}")
        for line in lines[:4]:
            print(f"             {line[:230]}")
    bad = [r for r in results if r[1] != FAULTS[r[0]].verdict]
    print(f"{len(results) - len(bad)} of {len(results)} as expected, {time.monotonic() - started:.0f} s")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
