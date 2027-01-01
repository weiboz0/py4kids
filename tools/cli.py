"""Command-line entry point for course verification."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from tools.books import ContentModelError, PublicationConfigError, model_code
from tools.checks import CHECKS, UNIT_ONLY_CHECKS
from tools.notebooks import fill_outputs_findings, lesson_outputs_findings, project_dirs

# Mirrors tools.publish.EDITIONS (kept literal so the parser need not import the publisher).
EDITION_CHOICES = ("student", "student-print", "answer-key", "teacher")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="py4kids-tools")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="book-registry root (defaults to the repository root)",
    )
    parser.add_argument("--book", required=True)
    parser.add_argument("--unit")
    parser.add_argument("check", choices=(*CHECKS, "fill-outputs", "lesson-outputs-check", "publish",
                                          "publish-audit", "fixture-outputs", *SITE_COMMANDS))
    parser.add_argument("--edition", choices=EDITION_CHOICES)
    # The site export (design 012; plan 101): `export`, `classify`, `site-check`.
    parser.add_argument("--out", type=Path, help="export: bundle directory (default site/content/<book>)")
    parser.add_argument("--release", default="unreleased", help="export: the release tag (PDF links)")
    parser.add_argument("--update-ledger", action="store_true",
                        help="export: write site/ids/<book>.json from the bundle's keys")
    parser.add_argument("--measure", action="store_true",
                        help="export: re-measure every fixtures solver and rewrite "
                             "tools/export/timings/<book>.json (check.cpu_ms)")
    parser.add_argument("--measure-missing", action="store_true",
                        help="export: measure only the items with no timing entry or a stale "
                             "one, keeping every other entry of tools/export/timings/<book>.json")
    parser.add_argument("--apply", action="store_true",
                        help="classify: write each proposed check-* tag to its heading cell")
    # The content gate's listings (design 018 D3.5), prompts and answers apart.
    parser.add_argument("--list", action="store_true",
                        help="variants-check: write a listing to build/variants/")
    listing = parser.add_mutually_exclusive_group()
    listing.add_argument("--prompts", dest="listing", action="store_const", const="prompts",
                         help="variants-check --list: the statements, without answers")
    listing.add_argument("--answers", dest="listing", action="store_const", const="answers",
                         help="variants-check --list: the answers, by row number")
    return parser


SITE_COMMANDS = ("export", "classify", "site-check")


BOOK_LEVEL_CHECKS = {
    "prereq-check",
    "coverage-check",
    "concept-scan",
    "technique-spiral",
    "pattern-marker",
    "patterns-doc-check",
    "milestone-check",
}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["aio"]:
        # Design 014 D4 / plan aio-001 Phase D: `py4kids-tools aio …` delegates, before the
        # py4kids parser (which requires --book), to the ported usaaio CLI with its own
        # --book/--all grammar. The registry of the folder it runs in says where that CLI lies
        # (plan sep-004); `--root` is the CLI's own argument. Imported lazily: the group-free run
        # never loads it. Exit codes pass through unchanged (3 = SKIP).
        try:
            aio_main = model_code(Path.cwd(), "aio", "cli")
        except ContentModelError as error:
            print(error, file=sys.stderr)
            return 2
        return aio_main(list(argv[1:]))
    try:
        arguments = _parser().parse_args(argv)
    except SystemExit as error:
        return int(error.code)
    if arguments.check in SITE_COMMANDS:
        return _site_command(arguments)
    if (arguments.list or arguments.listing) and not (
            arguments.list and arguments.listing and arguments.check == "variants-check"):
        print("usage: variants-check --list takes --prompts or --answers", file=sys.stderr)
        return 2
    if arguments.unit and arguments.check in BOOK_LEVEL_CHECKS:
        print(f"usage: --unit does not apply to book-level check {arguments.check}",
              file=sys.stderr)
        return 2
    if arguments.unit and arguments.unit.startswith("project-"):
        _, project_findings = project_dirs(arguments.root, arguments.book, arguments.unit)
        if project_findings:
            for finding in project_findings:
                print(finding)
            return 1
    if (
        arguments.unit
        and arguments.unit.startswith(("checkpoint-", "project-"))
        and (arguments.check in (UNIT_ONLY_CHECKS | {"fill-outputs", "lesson-outputs-check"})
             # fixture-outputs takes a unit or (plan acsl-cases-005) a checkpoint id, never a project's
             or (arguments.check == "fixture-outputs" and arguments.unit.startswith("project-")))
    ):
        kind = arguments.unit.split("-", 1)[0]
        print(
            f"usage: --unit {kind} id does not apply to unit-only check {arguments.check}",
            file=sys.stderr,
        )
        return 2
    if arguments.check == "publish":
        from tools.publish import build
        if not arguments.edition:
            print("usage: publish requires --edition", file=sys.stderr)
            return 2
        try:
            print(build(arguments.root, arguments.book, arguments.edition))
        except PublicationConfigError as error:
            print(error, file=sys.stderr)
            return 1
        return 0
    if arguments.check == "publish-audit":
        from tools.publish_audit import audit
        try:
            findings = audit(arguments.root, arguments.book)
        except PublicationConfigError as error:
            print(error, file=sys.stderr)
            return 1
        for finding in findings:
            print(finding)
        if findings and any(finding.startswith("FAIL:") for finding in findings):
            return 1
        return 0
    if arguments.check == "fixture-outputs":
        # Plan acsl-cases-001: write each program item's missing fixture `.out` from its
        # solver (a unit or, plan acsl-cases-005, a checkpoint id selects one entry); an existing `.out` that differs is refused (FAIL) or, when it differs only in
        # what the judge ignores, left (WARN). Fails only on a FAIL: line.
        from tools.cases import write_fixture_outputs

        lines = write_fixture_outputs(arguments.root, arguments.book, arguments.unit)
        for line in lines:
            print(line)
        if any(line.startswith("FAIL:") for line in lines):
            return 1
        print(f"fixture-outputs: {sum(line.startswith('wrote:') for line in lines)} written")
        return 0
    if arguments.list:
        from tools.variants.check import write_listing

        path, findings = write_listing(arguments.root, arguments.book, arguments.listing,
                                       arguments.unit)
        print("\n".join(findings) if path is None else path)
        return 1 if path is None else 0
    if arguments.check == "fill-outputs":
        findings = fill_outputs_findings(arguments.root, arguments.book, arguments.unit)
    elif arguments.check == "lesson-outputs-check":
        findings = lesson_outputs_findings(arguments.root, arguments.book, arguments.unit)
    else:
        findings = CHECKS[arguments.check](arguments.root, arguments.book, arguments.unit)
    if findings == ["SKIP (plan 086)"]:
        print(f"{arguments.check}: SKIP (plan 086)")
        return 0
    if findings:
        for finding in findings:
            print(finding)
        # A `WARN:` line (teaching-check's detection cross-check) is advisory, never a failure.
        if any(not finding.startswith("WARN:") for finding in findings):
            return 1
    print(f"{arguments.check}: PASS")
    return 0


def _site_command(arguments) -> int:
    from tools.books import book_flag

    root, book = arguments.root, arguments.book
    try:
        is_site = book_flag(root, book, "site")
    except (KeyError, ValueError):
        is_site = False
    if not is_site:
        print(f"usage: {book} is not a site book (books.yaml site: true)", file=sys.stderr)
        return 2
    if arguments.check == "export":
        from tools.export.bundle import ExportError, export_book, write_variant_text
        from tools.export.ids import write_ledger

        out = arguments.out or root / "site" / "content" / book
        try:
            result = export_book(root, book, out, release=arguments.release,
                                 measure=arguments.measure,
                                 measure_missing=arguments.measure_missing)
        except ExportError as error:
            print("\n".join(error.findings))
            return 1
        except ValueError as error:
            print(error)
            return 1
        if arguments.out is None:
            write_variant_text(out.parent, book, result.variant_text)
        if arguments.update_ledger:
            write_ledger(root, book, result.keys)
        print(f"export: {book}: {len(result.keys)} keys, {result.content_hash} -> {out}")
        if arguments.measure or arguments.measure_missing:
            from tools.export.timing import cache_path

            what = "timings measured" if arguments.measure else "missing timings measured"
            print(f"export: {book}: {what} -> {cache_path(root, book)}")
        return 0
    if arguments.check == "classify":
        from tools.export.classify import apply_proposals, classification_rows

        try:
            if arguments.apply:
                for key in apply_proposals(root, book, arguments.unit):
                    print(f"tagged {key}")
                return 0
            for row in classification_rows(root, book, arguments.unit):
                print("\t".join(row))
        except ValueError as error:
            print(error, file=sys.stderr)
            return 1
        return 0
    from tools.export.check import site_check_findings

    findings = site_check_findings(root, book)
    for finding in findings:
        print(finding)
    if any(finding.startswith("FAIL:") for finding in findings):
        return 1
    print("site-check: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
