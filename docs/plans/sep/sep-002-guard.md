# sep-002 — The merge guard, ready for a shared base

**Status:** plan gate CLOSED on v5 (2026-12-31).
**Design:** 020 v11 (weiboz0/py4aio, `docs/designs/020-full-separation.md`), step 1, first part. It binds here; this plan does not repeat it.
**Repositories:** py4kids (phases A and B), py4aio (phase C, its own branch and pull request, same plan).
**Kind:** tooling only. No unit, test paper or book content; no change of what is built.
**Autopilot** per AGENTS.md. The py4kids session reviews each pull request before its merge.

## Why first

Every later step is judged by this guard. In the way today:
1. It demands that each retired root stays listed at one fixed path, so the list cannot move.
2. Once `tools/` comes from a submodule, a fresh checkout of main has no guard in it.
3. **Holes that exist today** [all tried on throwaway repositories]:
   - The books and their content models are read from the branch alone. Deleting an AI book's entry, or renaming its folder, switches off the rule that keeps raw papers out, in one pull request or spread over two.
   - A branch brings its own wrapper. One that only prints "OK" is never stopped by the wrapper's own command; py4kids' workflow knows the safe command, py4aio's does not.
   - A symbolic link or another spelling (`aio-ml/Reference/`) gets past the path rules.
   - The guard runs inside a full checkout of main, so a file beside it can take its place: a `yaml.py` in the top folder, a changed `tools/__init__.py`, a folder `tools/guard/`. The guard itself stays untouched.

## The command that counts

In both repositories one command is the gate; the wrapper `pre-merge-guard.sh --pr` is a convenience and runs the same thing.
It fetches main, **notes its commit once**, takes the trusted script from that commit and hands the commit to it. The script uses this commit for everything and, when it ends, asks the remote (`git ls-remote`) whether main is still there; if not, it fails.
Phase A brings this. Called without a commit, as older branches and today's workflow text do, the script notes `origin/main` itself.
**Only trusted files run:** the script writes `tools/guard.py` and `tools/retired_roots.py` from the noted commit (or from the base at main's pin) into an empty temporary folder and runs them there, with PyYAML from its own isolated environment. Nothing else of any checkout can be imported.
Merges go one at a time, with `--match-head-commit` and a last look that main is still the noted commit, as py4kids' workflow already says.

## Phase A (pull request 1, py4kids) — rules that no branch can drop

- **The retired list** is read at `retired_roots.txt` and `tools/retired_roots.txt` and united. Main needs at least one.
- **A registered book stays what it is.** Each book of main's `books.yaml` is in the merged tree's with the same id, root and content model, unless its root is in the merged retired list. That covers deletion, renaming and a change of model, in one pull request or several, and the collision rules too. A real rename or change of model is then a deliberate change of the guard first.
- `books.yaml` is read strictly: known models, one plain folder name as root, no id or root twice, no key twice. What cannot be read is refused.
- **Path rules** look at the head and at the merged tree, list names with `-z`, compare without regard to case, and refuse `reference` if it is anything but a folder, and any symbolic link or submodule at or below an AI book's root.
- **The merged tree can run the next guard.** It holds, as ordinary files: the trusted script, `tools/guard.py` and `tools/retired_roots.py` (or a pin, phase B), at least one retired list, even an empty one, and a readable `books.yaml`.
  **Every retired name, main's and those that the pull request adds, stands in the merged tree at a place that the merged `retired_roots.py` reads.** A book is excused from the registry only by such a name. The places are the whole string constants of that file, found with `ast` without running it, docstrings left out. With a pin, the file is the base's at the merged pin. Else the pull request is refused, because every later one would be.
- The lists of allowed and ignored files stay in the guard's code, where main's copy alone decides. A new allowed file needs two pull requests: the permission, then the file. The message says so. `aio_tracked_path_failures` keeps its name and form; `tools/aio` uses it.
- The map of old book names and `book1/` stay as they are: removing them closes no hole and would need its own rules.

## Phase B (pull request 2, py4kids) — the list moves, the script knows a base

- `git mv tools/retired_roots.txt retired_roots.txt`.
- `scripts/pre-merge-guard-from-main.sh`, always main's copy, at the noted commit:
  1. holds the base's address in its own text;
  2. **main has no pin:** runs main's own `tools/guard.py`, as today;
  3. **main has a pin:** checks out that commit of the base and runs its guard. The commit must only exist; a tag that moved later does not stop the repository. No fallback;
  4. **The pin of the merged tree differs from main's** (never the head's: a branch cut earlier has none, and is no way back): the commit exists in the base repository, carries a tag `vX.Y.Z`, and lies on its main branch or on `release/*`. An rc is refused with its own message. A pin that moves backward prints that two reviewers are needed;
  5. **`base` is absent or a submodule entry;** a file, folder or link of that name is refused. `.gitmodules`, read with `git config --blob`, has exactly one section, `base`, with `path = base`, one `url` with the expected relative address, and nothing else; no other submodule in the tree; no pin without the file and no file without a pin. Head and merged tree both;
  6. **the way back** (the merged tree has no pin, main has one): `tools/guard.py`, `tools/retired_roots.py` and the script equal, all three, those of the newest commit without a pin on main's first-parent line, and the script runs exactly this restored guard once on the merged tree as if it were main (wrapped in a temporary commit with main and the head as parents). If that fails, for example because the list lies where the old guard does not look, it is refused.
- All fetches with `--no-recurse-submodules`.
- **The fallback to the branch's own guard is deleted.**
- There is no switch for tests in the script. Tests point git itself elsewhere (`GIT_CONFIG_GLOBAL` with `url.<dummy>.insteadOf`).

## Phase C (pull request in py4aio) — the trusted guard for py4aio

- The guard, `retired_roots.py`, both scripts and the tests as py4kids has them after phase B, with py4aio's own expectations; an empty `retired_roots.txt`.
- **Its own merge,** once, because main has no trusted script yet: (a) main's present `guard.py` is laid over a temporary checkout of the branch and run; (b) the new guard runs on the same commit in a temporary repository whose main is today's main plus the guard's files only, so that the check of the merge is not empty. Both must pass. Both reviewers see the output.
- **Open branches** of py4aio (aio-011 to aio-013, design 020) are listed, and main is merged into each before its gate; until then the command that counts judges them, not their wrapper.
- A table of every rule before and after. Known loss: the old `--pr` also looked at files that were not committed; the ordinary CI run still does.

## Governance: the owner's yes is a condition of phase C

py4aio's `docs/development-workflow.md` says nothing of the command that counts, of `--match-head-commit`, or of main standing still. It gets py4kids' paragraph. py4kids' own paragraph changes in one place: the commit of main is noted before the script is read. The exact words are shown to the owner. Phases A and B can merge before that.

## Verification (named)

**Tests through the real command,** on throwaway repositories with a dummy base; each refusal asserts its reason and has a passing twin; the guards of main and of each dummy base version print different marks, so that the test knows which one ran:
- entry deleted, folder renamed, model changed: each in one pull request and over two; a legal retirement;
- list at the new place, at both, at neither; moved; moved with a dropped root; an empty list deleted;
- trusted script, guard or `retired_roots.py` deleted, turned into a link, or a folder;
- `yaml.py` in the top folder, a changed `tools/__init__.py`, a folder `tools/guard/`, each already on main: the next forged pull request is still refused;
- link, submodule and other spelling under an AI root; quoted names in collision checks;
- a wrapper that only prints OK; main moving between note and end;
- adoption of a final tag, an rc, a stray commit; a second `.gitmodules` section, a second `url`, another address, a missing file, a second submodule; a pin moved forward and backward; a moved or deleted tag of main's pin; an unreachable base; a file under a retired root after the adoption;
- `base` as a file, a folder, a link; a branch cut before the adoption and one cut before a pin move;
- **design 020's step 4 as a whole:** `tools/` gone and the pin added, judged by main's own guard: passes;
- **its step 9 as a whole:** two entries gone from `books.yaml`, both folders deleted, both names and `aio_tools` retired, in one pull request: passes; the twin that forgets the retirement is refused;
- the way back with the right guard, with one from an older commit, with a forged one, with the list only at the new place; after a pin move (newest pin first, each step judged by the guard then in force);
- the revert of B, then of A; A's revert while B stands is refused with the order in its message; **A's revert with the list split over both places is refused, and so is one that retires a book at the same time in the place that the old guard does not read,** and its passing twin is followed by a pull request with a file under each retired name, each refused.

**Old against new,** comparing each line of output, not only verdicts: py4kids' pull requests since main has a retired list (14 commits), py4aio's five own ones with an empty list supplied; heads from `refs/pull/N/head`, the missing ones counted. `tests/test_guard_retired.py`'s test of the fallback becomes its opposite.
`scripts/ci-local.sh` in each repository (plain run). Trials after each merge run on a throwaway clone with a local remote, never as a pull request in public.

## Way back

B, then A; the active guard refuses A's revert while B stands. **C is not reverted:** a plain revert would remove the trusted script and the list, and the guard refuses it on purpose. If a rule of it does harm in py4aio, a pull request puts the earlier rule back into `guard.py` and keeps the mechanism. This is tried through the command that counts.

## Out of scope

Creating the base, the submodule itself, scope and caches, paths inside the packages (later sep- plans); `book1/` and the map of old names.

## Plan Review

### Round 1 (d0ad728a, v1)
- **[codex] gpt-6.3-astra: REJECT.** Six blocking, three further findings; all `[FIXED]` in v2.
- **[opus] Opus 5.6: REJECT,** after attacks on throwaway repositories. Three must-fix, nine should-fix, five small; all `[FIXED]` in v2.
- The py4kids session: APPROVE WITH NITS; five points, all in v2.
- Found by more than one: rules dropped over two pull requests; phase C's own merge; branches that bring their own wrapper; harmless-looking deletions that block every later merge; a comparison that could not be made.

### Round 2 (639da82c, v2)
- **[codex] gpt-6.3-astra: REJECT.** Six of nine closed; the way back, phase C's revert and a plain `base` entry `[FIXED]` in v3.
- **[opus] Opus 5.6: REJECT,** with trials. Round 1 closed but for the revert of A; two new must-fix (files that take the guard's place; phase C's revert), four should-fix, three small: all `[FIXED]` in v3. The registered-book rule held, and refuses none of the last merged commits of either repository.
- The py4kids session: no objection; its two tests are in v3.

### Round 3 (cee2151c, v3)
- **[codex] gpt-6.3-astra: REJECT** for one new escape, `[FIXED]` in v4: a list split over two places before A's revert. Round 2 closed.
- **[opus] Opus 5.6: APPROVE WITH NITS.** All closed; three notes for the implementation, in v4.

### Round 4 (987fd9fd, v4)
- **[codex] gpt-6.3-astra: REJECT** for the same escape with a name that the pull request itself adds, `[FIXED]` in v5: the rule covers the merged union.

### Round 5 (1ad5dad7, v5): CONSENSUS
- **[codex] gpt-6.3-astra: APPROVE.** No further escape found. [opus] Opus 5.6 had approved v3; v4 and v5 only tighten the rule on the retired list.

## Content Review

### Phase A, round 1 (a503c625)
- The py4kids session: APPROVE, one nit (git's variables, below).
- **[opus] Opus 5.6: APPROVE WITH NITS.**
- **[codex] gpt-6.1-terra: REJECT.**

Every test named here is in `tests/test_guard_command.py`; each was seen to fail on a503c625 first.
- `[FIXED]` [codex P1] Any string in `retired_roots.py` counted as a place that it reads. Only one plain assignment counts now, and a change of the guard's own files is announced. `test_the_reader_says_once_where_it_looks`, `test_the_reader_may_say_it_another_way`, `test_a_string_where_the_reader_wants_a_tuple`, `test_a_change_of_the_guard_itself_is_announced`.
- `[FIXED]` [codex P1] Other spellings of a path got past the AI, retirement and collision rules. Names are compared folded, and ambiguous names in a book are refused. `test_a_name_that_some_file_system_reads_as_another`, `test_a_root_is_matched_by_its_folded_name`, `test_collisions_in_another_spelling`.
- `[FIXED]` [codex P1, opus, py4kids] Git's variables and `git replace` could show another repository or commit. The script says that the operator's own git configuration is trusted. `test_variables_of_another_repository_do_not_count`, `test_a_replaced_commit_does_not_count`.
- `[FIXED]` [codex P2] A YAML merge (`<<`) hid a second value. `test_a_registry_that_cannot_be_read_strictly_is_refused`.
- `[FIXED]` [opus] A retirement excused a book that stayed under its id with another root. `test_a_retirement_does_not_excuse_a_book_that_moves`.
- `[FIXED]` [opus nits] The next run's files must parse (`test_what_the_next_run_needs_can_be_parsed`); an empty `tools/__init__.py` in the temporary folder (no test: nothing else there could take its place today); `PYTHONSAFEPATH` (`test_pythonsafepath_does_not_stop_the_guard`); a name that is not UTF-8 is named (`test_a_name_that_is_not_utf_8_is_named`).

### Phase A, round 2 (35692784)
- **[opus] Opus 5.6: APPROVE WITH NITS.**
- **[codex] gpt-6.1-terra: REJECT,** two findings; round 1 otherwise closed.

Each test was seen to fail on 35692784 first, the one of the bare command by taking its first line out.
- `[FIXED]` [codex P1] A reader that the check accepts could stop the next guard. The guard reads both forms, the test goes on to the next run, and a guard that uses what its reader does not have is refused. `test_the_reader_may_say_it_another_way`, `test_guard_and_reader_fit_each_other`.
- `[FIXED]` [codex P1] The command that counts and the wrapper asked git before its variables were cleaned. `test_the_script_is_not_taken_from_another_repository`, `test_the_script_is_not_taken_from_a_replaced_main`, both for command and wrapper.
- `[FIXED]` [opus should-fix] Two names of the merged tree that are one to some file systems are refused; a plain change of capitals passes. `test_two_names_that_are_one_elsewhere`, `test_one_line_for_two_folders`.
- `[FIXED]` [opus nit] The refusal names a hidden character. `test_the_refusal_names_what_is_hidden`.

### Phase B, round 1 (5d4c30d5)
- The py4kids session: APPROVE.
- **[opus] Opus 5.6: REJECT** for one finding; phase A's findings hold here too.
- **[codex] gpt-6.1-terra: REJECT,** for phase A's findings and the missing whole-tree trials.

The tests are in `tests/test_guard_base.py`.
- `[FIXED]` [opus must-fix] A final version whose guard cannot run here could be pinned, and then stopped every later pull request. A new pin's guard now runs once on the merged tree as if it were main. `test_a_new_pins_guard_is_tried_before_it_is_in_force`, `test_a_pinned_version_without_a_guard`, `test_a_pinned_version_whose_reader_looks_elsewhere`.
- `[FIXED]` [opus nit] On the way back two empty answers of git counted as equal files. `test_the_way_back_when_git_does_not_answer`.
- `[FIXED]` [opus nit] The fetch of a commit by its id has a test since 5d4c30d5: `test_the_tag_of_mains_pin_does_not_stop_the_repository`, case "gone from every branch".
- `[FIXED]` [codex P2] Steps 4 and 9 were only tried on small trees. Both were made as real commits on a throwaway clone of py4kids, with a dummy base that holds the real shared code, and judged by the command: both pass, and the twin of step 9 that forgets a retirement is refused. py4aio's five own pull requests are compared in phase C.

### Phase B, round 2 (24bac369)
- **[opus] Opus 5.6: APPROVE WITH NITS.**
- **[codex] gpt-6.1-terra: REJECT,** for the two findings of phase A, round 2.

- `[FIXED]` [opus nit] The script's header says that each book repository tests its script against the guard at its pin. That test runs here already, on main's own guard: `test_this_repositorys_script_fits_the_guard_in_force` in `tests/test_guard_base.py`.
- `[FIXED]` [opus nit] The header says that a version of the base may add arguments of the guard and never renames or drops one. Words only; the same test holds this repository's side.
- The trials of steps 4 and 9 and the comparison with py4kids' merged pull requests were run again on the result.
### Rounds 3 to 5, phases A and B: CONSENSUS
- **[codex] gpt-6.1-terra:** round 3 REJECT (the old-form reader in a test had no working `load`, `[FIXED]`), round 4 REJECT (that example would fail a test of the real repository, `[WONTFIX]`: it is a proposal in a throwaway repository, and the repository's tests are `ci-local.sh`'s business), round 5 **APPROVE** for A and for B.
- **[opus] Opus 5.6: APPROVE WITH NITS** in round 2 for both; its points are in.
- The py4kids session: **APPROVE** for both.
- Found while running the tests in the project's own environment: three tests of a checkout's own guard ran the installed package instead. The checkouts in them now hold `tools/__init__.py`, `[FIXED]`.

## Post-Execution Report

### Phase A (2027-01-01)

**Done:** the rules that no branch can drop, in `tools/guard.py`, `tools/retired_roots.py` and the two scripts, with their tests. Code gate closed: Codex, Opus and the py4kids session.

- **Full gate:** `scripts/ci-local.sh` at `5d40bf7c`, **ALL GREEN** in 2 h 37 min: 7,858 and 85 tests, notebooks, editions, the site's 1,017 and the runner's 144 tests, 528 + 40 + 10 browser tests, and the 1,682 solver cases with no mismatch. Later commits change only this report.
- **Four runs failed before it,** none on this phase's code:
  1. `tests/test_aio_cases_fixture.py` needs the `aio` group, and a fresh environment did not have it (sep-003 A gives it its own command).
  2. Ignored folders (the reference cache, runner packages) were not copied into the new worktree.
  3. `site-check` repeated a failure that it had stored in run 2, although its cause was gone (repair: sep-004).
  4. One solver case of 1,682 (acsl unit 13, ex10, case 1) ran into the browser's time limit of one second, while two full runs shared the machine. The next run, on a quieter machine, passed it; no limit was raised and no retry added. That load was the cause is likely, not proved.
- **Old against new:** both guards judged py4kids' 14 pull requests since main has a retired list, and py4aio's 8 (the plan counted five; three came since) with the guard's files and an empty list supplied. Every head could still be had. The output is the same line for line, and all 22 pass.
- **Not done here:** phase B, and phase C in py4aio, which waits for the owner's yes.

### Phase B (2027-01-01)

**Done:** the list of retired names stands at the top of the repository, `scripts/pre-merge-guard-from-main.sh` knows a pinned base and the way back from it, and the fallback to the branch's own guard is gone. Code gate closed: Codex, Opus and the py4kids session.

- **Full gate:** `scripts/ci-local.sh` at `ab8e50af`, **ALL GREEN** at the first run, in 2 h 52 min: 7,898 and 85 tests, notebooks, editions, the site's 1,017 and the runner's 144 tests, 528 + 40 + 10 browser tests, and the 1,682 solver cases with no mismatch. Later commits change only this report.
- **Trials:** steps 4 and 9 of design 020 as real commits on a throwaway clone with a dummy base: both pass, and step 9 without its retirement is refused.
- **Not tried:** the real base repository, which does not exist yet. Every rule about a pin has only met dummy bases.
- **Not done here:** phase C in py4aio, which waits for the owner's yes.
