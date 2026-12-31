"""Programs in ACSL pseudocode and in Python: the family `output`, which asks for the printed line.

`wdtpd_reading.py` reads the two languages, and `wdtpd_running.py` works the programs out.

The program is a template in `params["program"]`, in the language `params["language"]` ("wdtpd" for
the pseudocode, or "python"), with slots such as "{a}". `params["given"]` is the template of an
array that the question fills above the program, and `params["input"]` that of the input. A slot is
a whole number; its value has a minus sign only where the slot is the whole right side of an
assignment or a number of a pseudocode input. In a text that is assigned outside every block, or
in the input, a slot is one whole word. What a slot may hold is in one of:

- `params["ranges"]`: the lowest and the highest number;
- `params["choices"]`: the numbers or the words themselves;
- `params["authored"]`: words that only the authored question has;
- `params["one_more"]`: another slot; this one holds that number and 1;
- `params["apart"]`: another slot and two numbers; this one is larger by one of these or by a
  number between them;
- `params["strings"]`: `sizes` (the lengths), `build` (a name of BUILDS) and perhaps `letters`, for
  a word that is put together letter by letter.

What `sample` aims for, besides the rules:

- `params["often"]`: rules that two draws out of three pass;
- `params["weights"]`: printed line -> whole number; the draw picks its line first;
- `params["branches"]`: a whole number for each branch of the one `IF` that stands outside every
  block, in the order of the text; the draw picks its branch first;
- `params["both_parities"]`: a slot for words, of even and of odd length equally often;
- `params["solve"]`: a slot that gets a number with which all the rules hold.

With `params["key"]`, a list of slots, only these make two draws different questions, and with
`params["key_counts"]` also what the first loop counts. With `params["tie_fixture"]` one fixture has
a tie for the most frequent number, and with `params["negative_fixture"]` the last printed number of
one is below 0.
"""

import itertools
import math
import re
from collections import Counter
from fractions import Fraction
from functools import lru_cache

from expressions import (SLOT, check_shape, draw_distinct, fill, first_valid, holds, retry,
                         slots_of, unique)
from wdtpd_reading import FILLED, NUMBER, NUMERAL, ProgramError, parse_program
from wdtpd_running import only_if, run_text

DRAWN_LETTERS = "BDLMNPRTVY"  # without vowels, so that hardly any piece reads as a word
ALLOWED_LETTERS = "ABCDEFGHIJKLMNOPRSTUVWY"
NOT_IN_STRINGS = ("ACAB", "CACA", "DMN")


# ---- reading an item

PLACES = {"plain": NUMERAL, "signed": NUMBER, "word": re.compile(r"[A-Z]{1,15}"),
          "any word": re.compile(r"[A-Z]{1,15}|[A-Z][a-z]{1,14}")}


@lru_cache(maxsize=64)
def places_of(program, language, given):
    """Slot name -> what fits in all its places, a key of PLACES; `given` is the input."""
    found = {"signed": re.findall(r"^ *[^=\n]+ = \{(\w+)\}$", program, re.M),
             "word": slots_of(re.findall(r'^\w+ = "([^"\n]*)"$', program, re.M)), "any word": []}
    if language == "wdtpd":
        found["signed"] += re.findall(r"\b[a-z][a-z0-9]* = \{(\w+)\}(?=, |$)", given)
        found["word"] += re.findall(r'\b[A-Z] = "\{(\w+)\}"', given)
    elif SLOT.fullmatch(given) and not re.search(r"int\(input\(\)\)|\.split\(\)", program):
        found["any word"] = slots_of(given)
    counts = Counter(SLOT.findall(f"{program}\n{given}"))
    return {name: next((place for place, names in found.items() if names.count(name) == count),
                       "plain") for name, count in counts.items()}


def slot_places(params):
    return places_of(params["program"], params["language"], params.get("input", ""))


def program_text(values, params):
    """The filled program, with the array above it as its first line."""
    lines = [params["given"]] if "given" in params else []
    return fill("\n".join([*lines, params["program"].rstrip("\n")]), values)


def run_with_rest(values, params, reading=""):
    """The run of the filled program, or None when it is not clean; input may be left over."""
    places = slot_places(params)
    if not all(isinstance(value, str) and PLACES[places.get(name, "plain")].fullmatch(value)
               for name, value in values.items()):
        return None
    return run_text(program_text(values, params), params["language"],
                    fill(params.get("input", ""), values), reading)


def run_of(values, params, reading=""):
    """The run of the filled program, or None when it is not clean."""
    run = run_with_rest(values, params, reading)
    return None if run is None or run["unread"] else run


def pools(params):
    """Slot name -> what it may hold, in order; the slots of `one_more`, `apart` and `strings` have
    nothing listed."""
    found = {name: range(low, high + 1) for name, (low, high) in params.get("ranges", {}).items()}
    return {**found, **params.get("choices", {})}


def with_one_more(values, params):
    """The values as strings, with the slots of `one_more` added."""
    found = {name: str(values[other] + 1) for name, other in params.get("one_more", {}).items()}
    return {**{name: str(value) for name, value in values.items()}, **found}


# ---- the branches of the outer IF

def bodies_of(statement):
    """The innermost bodies of an `if`: those that are not again one `if` and nothing else."""
    return [inner for body in statement[2:]
            for inner in (bodies_of(body[0]) if only_if(body) else [body])]


def branch_of(statement, truths):
    """Which of its innermost bodies ran, counted from 0; `truths` says how the tests came out."""
    (first, *others), (_, _, body, other) = truths, statement
    taken = body if first else other
    before = 0 if first else len(bodies_of(("if", None, body, ()))) - 1
    return before + (branch_of(taken[0], others) if only_if(taken) else 0)


def outer_if(values, params):
    """The `if` that stands outside every block, or None when there is not exactly one."""
    (statements, _, _), _ = parse_program(program_text(values, params), params["language"])
    found = [statement for statement in statements if statement[0] == "if"]
    others = [statement for statement in statements if statement[0] in ("while", "count", "each")]
    return found[0] if len(found) == 1 and not others else None


# ---- the rules

def rule(test_run):
    """A rule from `test_run(run, values, params)`; it is False on a run that is not clean."""
    def passes(values, params):
        run = run_of(values, params)
        return run is not None and test_run(run, values, params)
    return passes


def matters(reading):
    """A rule: this misreading, one of `Runner`, prints something else, or never gets to the end."""
    def differs(run, values, params):
        other = run_of(values, params, reading)
        return other is None or other["line"] != run["line"]
    return rule(differs)


def on_names(good):
    """A rule on the last values of the variables: `good(names)`."""
    return rule(lambda run, values, params: good(run["names"]))


def passes_within(run, values, params):
    """The passes of the first loops lie between their limits."""
    return all(low <= passes <= high
               for passes, (low, high) in zip(run["passes"], params["passes"]))


def fits_string(value, wanted):
    """True when a word has a length and letters that `strings` allows."""
    return (len(value) in wanted["sizes"]
            and all(letter in wanted.get("letters", ALLOWED_LETTERS) for letter in value)
            and (wanted["build"] != "distinct" or len(dict.fromkeys(value)) == len(value))
            and not any(piece in value for piece in NOT_IN_STRINGS))


def middle_matters(run, values, params):
    """Reading `S[a:b]` as the other language does prints something else, inside the text too."""
    other = run_of(values, params, "other middle")
    return other is not None and other["line"] != run["line"]


def in_range(run, values, params):
    """Each number or word is one that its slot may hold, or the `authored` one, never drawn."""
    authored = params.get("authored", {})
    return (all((int(values[name]) if NUMBER.fullmatch(values[name]) else values[name]) in pool
                or values[name] == authored.get(name) for name, pool in pools(params).items())
            and all(fits_string(values[name], wanted)
                    for name, wanted in params.get("strings", {}).items()))


def one_inner_zero(run, values, params):
    """The number has exactly one 0, not as its first or last digit."""
    number = "".join(values.values())
    return number.count("0") == 1 and "0" in number[1:-1]


def odd_and_even(run, values, params):
    """The number has an odd digit, and an even digit that is not 0."""
    number = "".join(values.values())
    return any(digit in "13579" for digit in number) and any(digit in "2468" for digit in number)


def different(run, values, params):
    """The listed slots hold different numbers."""
    held = [values[name] for name in params["all_different"]]
    return len(dict.fromkeys(held)) == len(held)


def one_heaviest_row(run, values, params):
    """One row of the grid has the largest sum alone, and it is not row 0."""
    sums = [sum(row) for row in run["names"]["grid"]]
    return sums.count(max(sums)) == 1 and sums[0] < max(sums)


def big_on_odd_square(names):
    """A value above 5 stands on a square whose row and column make an odd sum."""
    return any(value > 5 for at, row in enumerate(names["grid"]) for value in row[1 - at % 2::2])


def pairs_of(names):
    """The pairs of letters of `S`, each with what stands in `T` at its place."""
    return [(names["S"][at:at + 2], names["T"][at:at + 2]) for at in range(0, len(names["S"]), 2)]


RULES = {
    "runs_cleanly": rule(lambda run, values, params: True),
    "in_range": rule(in_range),
    "one_more": rule(lambda run, values, params:
                     all(int(values[name]) == int(values[other]) + 1
                         for name, other in params["one_more"].items())),
    "apart": rule(lambda run, values, params:
                  all(low <= int(values[name]) - int(values[other]) <= high
                      for name, (other, low, high) in params["apart"].items())),
    # misreadings
    "end_is_hit": rule(lambda run, values, params: run["ends_hit"][0]),
    "end_matters": matters("other end"),
    "floor_matters": matters("toward zero"),
    "ties_matter": matters("strict"),
    "equals_matter": matters("loose"),
    "direction_matters": matters("downward"),
    "old_values_matter": matters("old boxes"),
    "sorting_matters": matters("full sort"),
    "else_if_matters": matters("else if"),
    "later_test_matters": matters("last true"),
    "tail_matters": matters("other tail"),
    "middle_matters": rule(middle_matters),
    "box_change_matters": matters("fixed boxes"),
    # numbers
    "passes_within": rule(passes_within),
    "stored_within": rule(lambda run, values, params:
                          all(low <= run["names"][name] <= high
                              for name, (low, high) in params["stored"].items())),
    "truths_within": rule(lambda run, values, params:
                          params["truths"][0] <= sum(run["truths"]) <= params["truths"][1]),
    "counts_some_passes": rule(lambda run, values, params:
                               0 < run["names"]["count"] < run["passes"][0]),
    "counts_odd_and_even": rule(lambda run, values, params:
                                sorted({count % 2 for count in run["counts"][0]}) == [0, 1]),
    "counts_two_squares": rule(lambda run, values, params:
                               sum(math.isqrt(n) ** 2 == n for n in run["counts"][0]) >= 2),
    "one_inner_zero": rule(one_inner_zero),
    "no_zero_digit": rule(lambda run, values, params: "0" not in "".join(values.values())),
    "odd_and_even": rule(odd_and_even),
    "digits_differ": rule(lambda run, values, params:
                          all(len(dict.fromkeys(number)) == len(number)
                              for number in values.values())),
    "best_not_last": rule(lambda run, values, params: run["names"]["where"] != run["passes"][0]),
    "bonus_lifts": on_names(lambda names: names["score"] < 90 <= names["score"] + names["bonus"]),
    "negative_before_abs": rule(lambda run, values, params: any(size < 0 for size in run["sizes"])),
    "quotient_not_whole": rule(lambda run, values, params:
                               isinstance(run["printed"][0], Fraction)
                               and run["printed"][0].denominator > 1),
    "last_above_zero": rule(lambda run, values, params: run["printed"][-1] > 0),
    "last_two_differ": rule(lambda run, values, params:
                            run["printed"][-1] != run["printed"][-2]),
    "remainder_not_zero": rule(lambda run, values, params: run["printed"][1] != 0),
    "printed_differ": rule(lambda run, values, params:
                           len(dict.fromkeys(run["printed"])) == len(run["printed"])),
    "counts_two": on_names(lambda names: names["count"] >= 2),
    # lists
    "equals_position": rule(lambda run, values, params:
                            any(value == at for at, value in enumerate(run["names"]["A"]))),
    "different": rule(different),
    "swaps_within": rule(lambda run, values, params:
                         params["swaps"][0] <= run["names"]["swaps"] <= params["swaps"][1]),
    "enough_values": rule(lambda run, values, params:
                          len(dict.fromkeys(values.values())) >= params["least_values"]),
    "one_heaviest_row": rule(one_heaviest_row),
    "big_on_odd_square": on_names(big_on_odd_square),
    # texts
    "enough_letters": rule(lambda run, values, params:
                           len(dict.fromkeys(run["line"])) >= params["least_letters"]),
    "swap_shows": on_names(lambda names: "a" in names["middle"] and "@" in names["code"]),
    "both_letters": on_names(lambda names: "S" in names["S"] and "I" in names["S"]),
    "stops_before_middle": on_names(lambda names: names["i"] < names["j"]),
    "pair_turned": on_names(lambda names: any(one != other for one, other in pairs_of(names))),
    "pair_kept": on_names(lambda names: any(one == other for one, other in pairs_of(names))),
}

# The parameter that a rule reads, for the rules that have one.
RULE_PARAMS = {"one_more": "one_more", "apart": "apart", "passes_within": "passes",
               "stored_within": "stored", "truths_within": "truths", "different": "all_different",
               "swaps_within": "swaps", "enough_values": "least_values",
               "enough_letters": "least_letters"}

# The variables of the program that a rule reads.
RULE_NAMES = {"counts_some_passes": ["count"], "best_not_last": ["where"], "equals_position": ["A"],
              "swaps_within": ["swaps"], "one_heaviest_row": ["grid"],
              "big_on_odd_square": ["grid"], "bonus_lifts": ["score", "bonus"],
              "swap_shows": ["middle", "code"], "both_letters": ["S"],
              "stops_before_middle": ["i", "j"], "pair_turned": ["S", "T"],
              "pair_kept": ["S", "T"], "counts_two": ["count"]}


# ---- drawing

def mirrored(draw, letters, size):
    """Letters of which about every second pair, from the two ends inward, is equal."""
    left = [draw.pick(letters) for _ in range(size - size // 2)]
    right = [letter if draw.below(2) else draw.pick(letters) for letter in left[:size // 2]]
    return left + right[::-1]


def repeated(draw, letters, size):
    """A block of letters, again and again, and cut at the end."""
    block = [draw.pick(letters) for _ in range(2 + draw.below(size - 2))]
    return (block * size)[:size]


def of_three(draw, letters, size):
    """Only three different letters, or fewer."""
    three = draw_distinct(draw, letters, 3)
    return [draw.pick(three) for _ in range(size)]


BUILDS = {"mirrored": mirrored, "repeated": repeated, "of_three": of_three,
          "distinct": draw_distinct}


def draw_string(draw, wanted):
    """A word that `strings` describes."""
    letters, size = wanted.get("letters", DRAWN_LETTERS), draw.pick(wanted["sizes"])
    return "".join(BUILDS[wanted["build"]](draw, letters, size))


def draw_one(draw, params, name, pool):
    """One element of the pool; with `both_parities`, the parity of its length comes first."""
    if name == params.get("both_parities"):
        parity = draw.below(2)
        pool = [word for word in pool if len(word) % 2 == parity]
    return draw.pick(pool)


def draw_values(draw, params):
    """One value for every slot; the slots of `all_different` get different ones."""
    found, names, solved = pools(params), params.get("all_different", []), params.get("solve")
    apart = draw_distinct(draw, found[names[0]], len(names)) if names else []
    others = {name: draw_one(draw, params, name, pool) for name, pool in found.items()
              if name not in names and name != solved}
    values = {**dict(zip(names, apart)), **others}
    for name, (other, low, high) in params.get("apart", {}).items():
        values[name] = values[other] + low + draw.below(high - low + 1)
    for name, wanted in params.get("strings", {}).items():
        values[name] = draw_string(draw, wanted)
    if solved:
        fitting = [number for number in found[solved]
                   if holds(output, with_one_more({**values, solved: number}, params), params)]
        values[solved] = draw.pick(fitting or found[solved])
    return with_one_more(values, params)


class Steady:
    """Stands in for a `Draw` where the params are checked: always the same numbers."""

    def __init__(self):
        self.state = 1

    def below(self, n):
        self.state = self.state * 48271 % 2147483647
        return self.state % n

    def pick(self, sequence):
        return sequence[self.below(len(sequence))]


def scan(params, step=1):
    """Every choice of values, from the low end (step 1) or from the high end (step -1). Words of
    `strings` are too many: some of the shortest or the longest stand for them."""
    if "strings" in params:
        edge = {name: {**wanted, "sizes": wanted["sizes"][::step][:1]}
                for name, wanted in params["strings"].items()}
        steady = Steady()
        for _ in range(5000):
            yield draw_values(steady, {**params, "strings": edge})
        return
    found, names = pools(params), params.get("all_different", [])
    others = [name for name in found if name not in names]
    gaps = [(name, other, range(low, high + 1)[::step])
            for name, (other, low, high) in params.get("apart", {}).items()]
    for apart in itertools.permutations(found[names[0]][::step] if names else [], len(names)):
        for held in itertools.product(*(found[name][::step] for name in others)):
            values = dict(zip([*names, *others], [*apart, *held]))
            for sizes in itertools.product(*(gap for _, _, gap in gaps)):
                added = {name: values[other] + size for (name, other, _), size in zip(gaps, sizes)}
                yield with_one_more({**values, **added}, params)


def pick_weighted(draw, weights):
    """One key, each as often as its weight says; the order of the dict does not matter."""
    left = draw.below(sum(weights.values()))
    for name in sorted(weights):
        if left < weights[name]:
            break
        left -= weights[name]
    return name


def branch_weights(params):
    """The weights of `branches`, by the number of the branch, counted from 0."""
    return dict(enumerate(params["branches"]))


def hits(target, values, params):
    """True when the values print the line that was picked, or run its branch."""
    if "weights" in params:
        return output.answer(values, params) == target
    run = run_of(values, params)
    return run is not None and branch_of(outer_if(values, params), run["truths"]) == target


def has_tie(values):
    """True when two numbers stand in the slots most often."""
    counts = [list(values.values()).count(number) for number in dict.fromkeys(values.values())]
    return counts.count(max(counts)) > 1


# ---- checking the params

INTROS = {"floor": "Remember: ACSL's `int(x)` is the greatest integer less than or equal to `x`.",
          "from_zero": "This array starts at position `0`.",
          "pieces": "Remember ACSL's substring rules: `S[:n]` is the first `n` characters, `S[n:]` "
                    "is the **last** `n` characters, and `S[a:b]` is positions `a` **through** "
                    "`b`, both included.\nPositions start at 0.",
          "python_pieces": "This program is in **Python**, so Python's slicing rules apply.",
          "alphabet": "Capital letters compare by their order in the alphabet.",
          "grid_4": "The 2D array `A` has rows 1 to 4 and columns 1 to 4.",
          "grid_3": "The 2D array `A` has rows 1 to 3 and columns 1 to 3.\n"
                    "Positions in the string `S` start at 0.",
          "shuffle": "The program cuts the word into two halves and deals them out like cards, one "
                     "from each half in turn, until the word comes back to how it started."}
QUESTIONS = {
    "wdtpd": "What **exactly** is output? Trace it by hand, using ACSL's rules; "
             "write the output exactly as it appears.",
    "python": "What **exactly** does the program print? Work it out by hand first; "
              "write the output exactly as it appears."}
SHORT_QUESTION = "What **exactly** does the program print? Work it out by hand first."


def code_spans(text):
    """The parts of a list such as `x = 1, y = 2`, each in its own code span."""
    return ", ".join(f"`{part}`" for part in text.split(", "))


def statement_template(params):
    """The whole statement, with its slots still open. `intro` names the sentences before the
    program, `note` those after it; `try_it` puts a colon after the word Input."""
    given, language = params.get("input"), params["language"]
    program = params["program"].rstrip("\n")
    parts = [INTROS[params["intro"]]] if "intro" in params else []
    if "given" in params:
        parts.append(f"The array `{params['given'][0]}` starts at position 1 and holds\n"
                     f"{code_spans(params['given'])}.")
    parts.append(f"```{'python' if language == 'python' else 'text'}\n{program}\n```")
    if "note" in params:
        parts.append(INTROS[params["note"]])
    if params.get("short_question"):
        return "\n\n".join([*parts, SHORT_QUESTION])
    if "given" in params:
        parts.append("**Input.** None: the array is given above.")
    elif given is None:
        parts.append("**Input.** None: the program reads no input.")
    elif language == "python":
        parts.append(f"**Input**\n\n```text\n{given}\n```")
    else:
        parts.append(f"**Input{':' if params.get('try_it') else '.'}** {code_spans(given)}")
    return "\n\n".join([*parts, QUESTIONS[language]])


def fits_place(pool, place):
    """True when a pool has different elements that all fit in a place, a key of PLACES."""
    if not isinstance(pool, range) and any(type(one) is not type(pool[0]) for one in pool):
        return False
    edges = (pool[0], pool[-1]) if isinstance(pool, range) and pool else pool
    return (0 < len(pool) == len(dict.fromkeys(pool))
            and isinstance(edges[0], str) == place.endswith("word")
            and all(PLACES[place].fullmatch(str(one)) for one in edges))


def check_domains(example, params, slots):
    """Problems with the kinds of the slots and with what they may hold."""
    kinds = [name for kind in ("ranges", "choices", "one_more", "apart", "strings")
             for name in params.get(kind, {})]
    if sorted(kinds) != sorted(slots):
        return ["each slot must be in exactly one of ranges, choices, one_more, apart and strings"]
    found, apart, places = pools(params), params.get("all_different", []), slot_places(params)
    problems = [f"the slot {name} must hold what fits in its places, each once"
                for name, pool in found.items() if not fits_place(pool, places.get(name, "plain"))]
    others = {**params.get("one_more", {}),
              **{name: gap[0] for name, gap in params.get("apart", {}).items()}}
    problems += [f"{name} is larger than {other}, which is no slot with numbers of its own"
                 for name, other in others.items() if other not in found]
    if any(name not in found or found[name] != found[apart[0]] for name in apart):
        problems.append("the slots of all_different must hold the same numbers")
    problems += [f"key names {name}, which is no slot" for name in params.get("key", [])
                 if name not in slots]
    problems += [f"the string {name} has no such build, or its sizes or place do not fit"
                 for name, wanted in params.get("strings", {}).items()
                 if wanted.get("build") not in BUILDS or not wanted.get("sizes")
                 or not 3 <= min(wanted["sizes"]) <= max(wanted["sizes"]) <= 15
                 or places[name] != "word"]
    if params.get("both_parities") not in (None, *params.get("choices", {})):
        problems.append("both_parities must name a slot with words of its own")
    authored = params.get("authored", {})
    if not isinstance(authored, dict) or any(
            name not in params.get("choices", {}) or word != example[name] or word in found[name]
            for name, word in authored.items()):
        problems.append("authored holds words of the example that its slots never draw")
    if params.get("solve") not in (None, *found):
        problems.append("solve must name a slot with numbers of its own")
    return problems


def check_words(params):
    """Problems with the language, the wording and the places of the slots."""
    problems = []
    if params["language"] not in QUESTIONS or any(
            params.get(key, "floor") not in INTROS for key in ("intro", "note")):
        problems.append("unknown language, intro or note")
    if params.get("short_question") and (params["language"] != "python" or "input" in params):
        problems.append("the short question is for Python without input")
    if params.get("try_it") and (params["language"] != "wdtpd" or "input" not in params):
        problems.append("try_it is for pseudocode with input")
    if "given" in params:
        parts = [FILLED.fullmatch(SLOT.sub("1", part)) for part in params["given"].split(", ")]
        if (params["language"] != "wdtpd" or "input" in params or not all(parts)
                or any(part.group(1, 2) != (parts[0].group(1), str(at))
                       for at, part in enumerate(parts, 1))
                or f"{parts[0].group(1)}(" not in params["program"]):
            problems.append("the array above the program is not one that it uses, filled from 1 on")
    for template in (params["program"], params.get("input", ""), params.get("given", "")):
        for found in re.finditer(r"[\w.}]\{\w+\}|\{\w+\}[\w.{]", template):
            problems.append(f"a slot must be a whole number or word: {found.group()}")
        problems += [f"the text of the slot {name} may not change"
                     for name in slots_of(re.findall(r'"([^"\n]*)"', template))
                     if slot_places(params)[name] != "word"]
    return problems


def check_rules(params, run):
    """Problems between the rules, their parameters and the program of the example."""
    problems = [f"the rule {name} is missing" for name in ("runs_cleanly", "in_range")
                if name not in params["rules"]]
    for name, key in RULE_PARAMS.items():
        if (name in params["rules"]) != (key in params):
            problems.append(f"the rule {name} and the parameter {key} go together")
    problems += [f"the rule {name} needs the variable {variable}"
                 for name, variables in RULE_NAMES.items() for variable in variables
                 if name in (*params["rules"], *params.get("often", []))
                 and variable not in run["names"]]
    problems += [f"stored names {name}, which is no number of the program"
                 for name in params.get("stored", {})
                 if not isinstance(run["names"].get(name), int)]
    problems += [f"often names {name}, which is no further rule" for name in params.get("often", [])
                 if name not in RULES or name in params["rules"] or name in RULE_PARAMS]
    if len(params.get("passes", [])) > len(run["passes"]):
        problems.append("passes has more limits than the program has loops")
    if run["unread"]:
        problems.append("the program does not read all of its input")
    return problems


def check_targets(example, params):
    """Problems with `weights` and `branches`: bad numbers, and targets that no valid draw has."""
    if "weights" not in params and "branches" not in params:
        return []
    if "weights" in params and "branches" in params:
        return ["weights and branches do not go together"]
    if "branches" in params:
        statement = outer_if(example, params)
        if not isinstance(params["branches"], list) or statement is None or (
                len(bodies_of(statement)) != len(params["branches"])):
            return ["branches needs a list, with a number for each branch of the one outer IF"]
        weights = branch_weights(params)
    else:
        weights = params["weights"]
        if not isinstance(weights, dict) or not all(isinstance(line, str) for line in weights):
            return ["weights must have the printed lines, as strings"]
    if not weights or not all(type(one) is int and one > 0 for one in weights.values()):
        return ["weights and branches must hold positive whole numbers"]
    steady = Steady()
    made = ((draw_values(steady, params) for _ in range(5000)) if "strings" in params
            else scan(params))
    left = list(weights)
    for values in made:
        reached = [target for target in left if hits(target, values, params)]
        if reached and holds(output, values, params):
            left = [target for target in left if target not in reached]
        if not left:
            break
    return [f"no valid draw reaches {target!r}" for target in left]


class output:
    """The line that the program prints."""

    INVARIANTS = RULES

    def sample(draw, params):
        """Values for every slot that pass the item's rules and reach the target that was picked,
        and two times out of three those of `often` too, which the authored question need not
        pass."""
        aimed = "weights" in params or "branches" in params
        if aimed:
            target = pick_weighted(draw, params.get("weights") or branch_weights(params))

        def valid(values):
            return (not aimed or hits(target, values, params)) and holds(output, values, params)

        def telling(values):
            return valid(values) and all(RULES[name](values, params) for name in params["often"])

        def make():
            return draw_values(draw, params)

        found = retry(make, telling, 500) if "often" in params and draw.below(3) else make()
        return found if valid(found) else retry(make, valid, 5000 if aimed else 500)

    def answer(values, params):
        """The printed values, with one space between them."""
        run = run_of(values, params)
        return None if run is None else run["line"]

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        slots = slots_of([params.get("program", ""), params.get("input", ""),
                          params.get("given", "")])
        problems = check_shape(output, example, params, slots, ("program", "language"),
                               ("input", "given", "ranges", "choices", "authored", "strings",
                                "intro", "note", "short_question", "try_it", "key", "key_counts",
                                "tie_fixture", "negative_fixture", "often", "weights", "branches",
                                "both_parities", "solve", *RULE_PARAMS.values()))
        problems = problems or check_domains(example, params, slots) + check_words(params)
        if problems:
            return problems
        try:
            run = run_with_rest(example, params)
        except ProgramError as error:
            return [f"the program cannot be read: {error}"]
        if run is None:
            return ["the example has no answer"]
        problems = check_rules(params, run)
        expected = fill(statement_template(params), example)
        shown = statement_md.removesuffix("\n")
        if shown != expected:
            at = next((at for at, (one, other) in enumerate(zip(shown, expected)) if one != other),
                      min(len(shown), len(expected)))
            problems.append(f"the statement has {shown[at:at + 40]!r} for {expected[at:at + 40]!r}")
        return problems or check_targets(example, params)

    def boundaries(params):
        """The first valid values from the low end and from the high end, and a tie or a last
        number below 0 if asked."""
        def valid(values):
            return holds(output, values, params)

        found = first_valid(scan(params), valid) + first_valid(scan(params, -1), valid)
        if params.get("tie_fixture"):
            found += first_valid(scan(params), lambda values: has_tie(values) and valid(values))
        if params.get("negative_fixture"):
            found += first_valid(scan(params), lambda values: valid(values)
                                 and run_of(values, params)["printed"][-1] < 0)
        return unique(found)

    def key(values, params):
        """The values that make the question, as the params say."""
        key = " ".join(f"{name}={values[name]}" for name in params.get("key", sorted(values)))
        run = run_of(values, params) if params.get("key_counts") else None
        return key if run is None else f"{key} counts {run['counts'][0]}"
