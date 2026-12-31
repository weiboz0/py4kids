"""Machines and regular expressions: `accepts`, `run`, `count_accepted`, `matches`, `count_matching`.

A machine is in the params: `alphabet`, `states` in the order of the table, `start`, `final`, and
`moves`, one list a state with a cell for each symbol (`—` for a missing move). A regular expression
is in `params["regex"]`. The options of a question are in `params["options"]`, each a slot or `λ`.
The matcher here is a small one of our own: it follows the parsed expression with sets of positions.
"""

import itertools
from functools import lru_cache

from boolean import Walk, check_weights, retry, target_of
from expressions import check_shape, fill, holds, slots_of, valid_fixtures

LABELS = "ABCDEFGH"
MISSING = "—"
EMPTY = "λ"
RUDE = ("shit", "tit", "ass", "hoe", "anal", "sex")
TRIES = 400


# ---- machines

def travel(string, params):
    """The states of a run, the start first; it ends with None at a missing move."""
    path = [params["start"]]
    for symbol in string:
        cell = params["moves"][path[-1]][params["alphabet"].index(symbol)]
        if cell == MISSING:
            return [*path, None]
        path.append(cell)
    return path


def accepted(string, params):
    """True when the string is used up in a final state."""
    return travel(string, params)[-1] in params["final"]


def strings_of(alphabet, length):
    """Every string of one length, in the order of the alphabet."""
    return ["".join(symbols) for symbols in itertools.product(alphabet, repeat=length)]


def table_text(params):
    """The opening sentence and the table of a machine question."""
    alphabet = params["alphabet"]
    lines = [f"Consider this FSA over the alphabet {', '.join(f'`{symbol}`' for symbol in alphabet)}.",
             "", f"| state | {' | '.join(alphabet)} |", "|---" * (len(alphabet) + 1) + "|"]
    for state in params["states"]:
        name = ("→ " if state == params["start"] else "") + state
        name += " (final)" if state in params["final"] else ""
        lines.append(f"| {name} | {' | '.join(params['moves'][state])} |")
    return "\n".join(lines)


def check_machine(params):
    """Problems inside the machine itself."""
    states, alphabet = params["states"], params["alphabet"]
    problems = []
    if len(dict.fromkeys(states)) < len(states) or sorted(params["moves"]) != sorted(states):
        problems.append("moves must have one row for each state")
    if params["start"] not in states or any(state not in states for state in params["final"]):
        problems.append("the start and the final states must be in the table")
    if any(len(symbol) != 1 for symbol in alphabet) or len(dict.fromkeys(alphabet)) < len(alphabet):
        problems.append("the alphabet must be different single symbols")
    for state, cells in params["moves"].items():
        if len(cells) != len(alphabet) or any(cell not in (*states, MISSING) for cell in cells):
            problems.append(f"the row of {state} does not fit the table")
    return problems


# ---- regular expressions: ("one", characters or None, negated), ("join"/"either", parts),
#      ("repeat", part, least, most or None)

class Unreadable(Exception):
    """The text is not a regular expression of the kind the unit uses."""


@lru_cache(maxsize=256)
def parse_regex(text):
    """The tree of a regular expression: star, plus and question mark, then joining, then union."""
    position = 0

    def peek():
        return text[position] if position < len(text) else ""

    def take():
        nonlocal position
        if position >= len(text):
            raise Unreadable("the regular expression stops too early")
        position += 1
        return text[position - 1]

    def bracket_class():
        negated = peek() == "^"
        if negated:
            take()
        characters = ""
        while peek() != "]":
            first = take()
            last = first
            if peek() == "-":
                take()
                last = take()
            characters += "".join(chr(code) for code in range(ord(first), ord(last) + 1))
        take()
        if not characters:
            raise Unreadable("a class is empty")
        return ("one", characters, negated)

    def single():
        symbol = take()
        if symbol == "(":
            part = union()
            if take() != ")":
                raise Unreadable("a bracket is not closed")
            return part
        if symbol == "[":
            return bracket_class()
        if symbol == ".":
            return ("one", None, False)
        if not (symbol.isascii() and symbol.isalnum()):
            raise Unreadable(f"{symbol!r} is out of place")
        return ("one", symbol, False)

    def repeated():
        part = single()
        while peek() and peek() in "*+?":
            least, most = {"*": (0, None), "+": (1, None), "?": (0, 1)}[take()]
            part = ("repeat", part, least, most)
        return part

    def sequence():
        parts = [repeated()]
        while peek() and peek() not in "|U)":
            parts.append(repeated())
        return ("join", tuple(parts))

    def union():
        parts = [sequence()]
        while peek() and peek() in "|U":
            take()
            parts.append(sequence())
        return ("either", tuple(parts))

    tree = union()
    if position != len(text):
        raise Unreadable(f"{text[position]!r} is out of place")
    return tree


def fits(node, character):
    """True when a one-character node takes the character."""
    _, characters, negated = node
    return characters is None or (character in characters) != negated


def ends(node, string, starts):
    """Where a node can stop when it begins at any of the starts; bit i stands for position i."""
    kind = node[0]
    if kind == "one":
        found = 0
        for place, character in enumerate(string):
            if starts >> place & 1 and fits(node, character):
                found |= 1 << place + 1
        return found
    if kind == "join":
        for part in node[1]:
            starts = ends(part, string, starts)
        return starts
    if kind == "either":
        found = 0
        for part in node[1]:
            found |= ends(part, string, starts)
        return found
    _, part, least, most = node
    if most == 1:
        return starts | ends(part, string, starts)
    found = ends(part, string, starts) if least else starts
    while True:
        more = found | ends(part, string, found)
        if more == found:
            return found
        found = more


@lru_cache(maxsize=65536)
def matches_whole(regex, string):
    """True when the regular expression describes the whole string."""
    return bool(ends(parse_regex(regex), string, 1) >> len(string) & 1)


def grow(node, draw, characters):
    """A string that a node describes, with few repeats, from the given characters."""
    kind = node[0]
    if kind == "one":
        return draw.pick([character for character in characters if fits(node, character)])
    if kind == "join":
        return "".join(grow(part, draw, characters) for part in node[1])
    if kind == "either":
        return grow(draw.pick(node[1]), draw, characters)
    _, part, least, most = node
    times = least + draw.below(2 if most == 1 else 4)
    return "".join(grow(part, draw, characters) for _ in range(times))


def edits(string, characters):
    """Every string one edit away: a character removed, changed or added."""
    for place in range(len(string)):
        yield string[:place] + string[place + 1:]
    for place in range(len(string)):
        for character in characters:
            if character != string[place]:
                yield string[:place] + character + string[place + 1:]
    for place in range(len(string) + 1):
        for character in characters:
            yield string[:place] + character + string[place:]


def edit(string, draw, characters):
    """The string after one drawn edit; nothing is removed from a single character."""
    place = draw.below(len(string) + 1)
    kind = draw.pick(["add", "change", "remove"])
    if kind == "add" or place == len(string):
        return string[:place] + draw.pick(characters) + string[place:]
    if kind == "remove" and len(string) > 1:
        return string[:place] + string[place + 1:]
    return string[:place] + draw.pick(characters) + string[place + 1:]


# ---- questions with options

def shown_options(values, params):
    """The strings of the options in order, with "" for the empty string."""
    return [string.replace(EMPTY, "") for string in
            (fill(option, values) for option in params["options"])]


def is_right(string, params):
    """True when the string is accepted, or matched."""
    if "regex" in params:
        return matches_whole(params["regex"], string)
    return accepted(string, params)


def right_labels(values, params):
    """The labels of the options that qualify, in order."""
    return [label for label, string in zip(LABELS, shown_options(values, params))
            if is_right(string, params)]


def allowed_characters(params):
    """The characters a drawn string may use, as one string."""
    return params["characters"] if "regex" in params else "".join(params["alphabet"])


def plain_strings(values, params):
    """Each drawn string has an allowed length and only allowed characters."""
    low, high = params["lengths"]
    allowed = allowed_characters(params)
    return all(low <= len(values[name]) <= high
               and all(character in allowed for character in values[name])
               for name in slots_of(params["options"]))


def distinct_strings(values, params):
    """No two options are the same string."""
    strings = shown_options(values, params)
    return len(dict.fromkeys(strings)) == len(strings)


def right_and_wrong(values, params):
    """At least two options qualify and at least one does not."""
    return 2 <= len(right_labels(values, params)) < len(params["options"])


def fails_on_missing_move(values, params):
    """At least one option is rejected at a missing move."""
    return any(travel(string, params)[-1] is None for string in shown_options(values, params))


def near_miss(values, params):
    """At least one wrong option is one edit away from a string that matches."""
    return any(matches_whole(params["regex"], other)
               for string in shown_options(values, params) if not is_right(string, params)
               for other in edits(string, params["characters"]))


def one_dot(values, params):
    """The options hold at most one `.` between them."""
    return "".join(shown_options(values, params)).count(".") <= 1


def no_rude_words(values, params):
    """No option spells a rude word."""
    return not any(word in string.lower() for word in RUDE for string in shown_options(values, params))


def misreadings(params):
    """The misreadings of the expression as a list: the params give one, a list, or none."""
    found = params.get("misreading", [])
    return [found] if isinstance(found, str) else found


def tells_readings_apart(values, params):
    """For each misreading, some option is described by exactly one of it and the expression."""
    strings = shown_options(values, params)
    return all(any(matches_whole(params["regex"], string) != matches_whole(misread, string)
                   for string in strings) for misread in misreadings(params))


def middle_is_a_letter(values, params):
    """The second character of every option that matches is a letter."""
    return all(string[1:2].isalpha() for string in shown_options(values, params)
               if is_right(string, params))


OPTION_RULES = {
    "plain_strings": plain_strings,
    "distinct_strings": distinct_strings,
    "right_and_wrong": right_and_wrong,
}


def patterns_of_right(params, right_supply):
    """Each choice of right and wrong for the slots that keeps two right options and a wrong one."""
    fixed = [is_right(option.replace(EMPTY, ""), params)
             for option in params["options"] if not slots_of(option)]
    names = slots_of(params["options"])
    return [pattern for pattern in itertools.product((True, False), repeat=len(names))
            if 2 <= sum(pattern) + sum(fixed) < len(params["options"])
            and sum(pattern) <= right_supply]


def options_text(example, params):
    """The options as the statement lists them."""
    lines = []
    for label, option in zip(LABELS, params["options"]):
        note = " (the empty string)" if option == EMPTY else ""
        lines.append(f"- **{label}.** `{fill(option, example)}`{note}")
    return "\n".join(lines)


def options_key(values, params):
    """The options in alphabetical order: the same strings in another order are the same question."""
    return " ".join(sorted(fill(option, values) for option in params["options"]))


def by_total_length(values):
    """A measure: how many characters the options have together."""
    return sum(len(string) for string in values.values())


def drawn_extremes(family, params, measure):
    """The valid draws with the lowest and the highest measure among many."""
    plain = {name: value for name, value in params.items() if name != "weights"}
    walk = Walk(1)
    found = [family.sample(walk, plain) for _ in range(60)]
    found = [values for values in found if holds(family, values, plain)]
    if not found:
        return []
    return valid_fixtures(family, params, list(found[0]),
                          [min(found, key=measure), max(found, key=measure)])


MACHINE = ("alphabet", "states", "start", "final", "moves")


def check_item(family, example, params, statement_md, slots, required, sentence, optional=()):
    """Problems with the names, the machine or regular expression, and the statement."""
    problems = check_shape(family, example, params, slots, required, optional)
    if problems:
        return problems
    if "moves" in params:
        problems += check_machine(params)
    if "regex" in params:
        try:
            parse_regex(fill(params["regex"], example))
        except Unreadable as error:
            problems.append(f"the regular expression cannot be read: {error}")
    if "lengths" in params and not 1 <= params["lengths"][0] <= params["lengths"][1]:
        problems.append("lengths must be a lowest and a highest length")
    if any(option != EMPTY and slots_of(option) != [option[1:-1]] for option in params.get("options", [])):
        problems.append("each option must be one slot or the empty string")
    if problems:
        return problems
    expected = sentence()
    if statement_md.strip() != expected:
        problems.append(f"the statement is not: {expected}")
    return problems


def check_misreading(params):
    """Problems with the misreadings: they go with their rule, can be read, and all differ."""
    if ("misreading" in params) != ("tells_readings_apart" in params.get("rules", [])):
        return ["misreading and the rule tells_readings_apart go together"]
    if "misreading" not in params:
        return []
    if not misreadings(params):
        return ["the list of misreadings is empty"]
    problems, seen = [], [parse_regex(params["regex"])]
    for text in misreadings(params):
        try:
            tree = parse_regex(text)
        except Unreadable as error:
            problems.append(f"the misreading {text} cannot be read: {error}")
            continue
        if tree in seen:
            problems.append(f"the misreading {text} is the expression itself, or is given twice")
        seen.append(tree)
    return problems


class accepts:
    """The labels of the strings a machine accepts."""

    INVARIANTS = {**OPTION_RULES, "fails_on_missing_move": fails_on_missing_move}

    def sample(draw, params):
        """A pattern of right and wrong options, then a string for each, its length drawn first."""
        low, high = params["lengths"]
        strings = [string for length in range(low, high + 1)
                   for string in strings_of(params["alphabet"], length)]
        right = [string for string in strings if accepted(string, params)]
        wrong = [string for string in strings if not accepted(string, params)]
        patterns = patterns_of_right(params, len(right))

        def make():
            pools = {True: list(right), False: list(wrong)}
            values = {}
            for name, wanted in zip(slots_of(params["options"]), draw.pick(patterns)):
                lengths = list(dict.fromkeys(len(string) for string in pools[wanted]))
                length = draw.pick(lengths)
                values[name] = draw.pick([string for string in pools[wanted] if len(string) == length])
                pools[wanted].remove(values[name])
            return values

        return retry(make, lambda values: holds(accepts, values, params), TRIES)

    def answer(values, params):
        """The labels in alphabetical order."""
        return ", ".join(right_labels(values, params)) or "NONE"

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        return check_item(
            accepts, example, params, statement_md, slots_of(params.get("options", [])),
            (*MACHINE, "options", "lengths"),
            lambda: f"{table_text(params)}\n\nWhich of these strings does the FSA accept? "
                    f"Choose every one that it accepts.\n\n{options_text(example, params)}")

    def boundaries(params):
        """The shortest and the longest options."""
        return drawn_extremes(accepts, params, by_total_length)

    key = options_key


def plain_string(values, params):
    """The string has an allowed length and only symbols of the alphabet."""
    string = values[slots_of(params["string"])[0]]
    low, high = params["lengths"]
    return low <= len(string) <= high and all(symbol in params["alphabet"] for symbol in string)


def leaves_start(values, params):
    """The machine does not sit in its start state for the whole string."""
    return any(state != params["start"] for state in travel(fill(params["string"], values), params))


class run:
    """The state a machine stops in."""

    INVARIANTS = {"plain_string": plain_string, "leaves_start": leaves_start}

    def sample(draw, params):
        """A length, then a string of that length."""
        low, high = params["lengths"]
        name = slots_of(params["string"])[0]
        target = target_of(draw, params)

        def make():
            length = low + draw.below(high - low + 1)
            return {name: "".join(draw.pick(params["alphabet"]) for _ in range(length))}

        return retry(make, lambda values: holds(run, values, params)
                     and target in (None, run.answer(values, params)), TRIES)

    def answer(values, params):
        """The last state, or None when a move is missing."""
        return travel(fill(params["string"], values), params)[-1]

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        problems = check_item(
            run, example, params, statement_md, slots_of(params.get("string", "")),
            (*MACHINE, "string", "lengths"),
            lambda: f"{table_text(params)}\n\nThe FSA reads the string `{fill(params['string'], example)}`.\n"
                    "In which state is it after reading the last symbol?", ("weights",))
        return problems or check_weights(run, params)

    def boundaries(params):
        """The shortest and the longest string."""
        return drawn_extremes(run, params, by_total_length)


def length_in_range(values, params):
    """The length is a plain whole number in the item's range."""
    low, high = params["lengths"]
    return values[slots_of(params["length"])[0]] in [str(length) for length in range(low, high + 1)]


class count_accepted:
    """How many strings of one length a machine accepts."""

    INVARIANTS = {"length_in_range": length_in_range}

    def sample(draw, params):
        """A length in the range."""
        low, high = params["lengths"]
        return {slots_of(params["length"])[0]: str(low + draw.below(high - low + 1))}

    def answer(values, params):
        """The number of accepted strings, found by trying them all."""
        length = int(fill(params["length"], values))
        return str(sum(accepted(string, params) for string in strings_of(params["alphabet"], length)))

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        return check_item(
            count_accepted, example, params, statement_md, slots_of(params.get("length", "")),
            (*MACHINE, "length", "lengths"),
            lambda: f"{table_text(params)}\n\nHow many strings of **exactly "
                    f"{fill(params['length'], example)}** symbols does this FSA accept?")

    def boundaries(params):
        """The shortest and the longest length."""
        name = slots_of(params["length"])[0]
        return valid_fixtures(count_accepted, params, [name],
                              [{name: str(length)} for length in params["lengths"]])


class matches:
    """The labels of the strings a regular expression describes."""

    INVARIANTS = {**OPTION_RULES, "one_dot": one_dot, "no_rude_words": no_rude_words,
                  "near_miss": near_miss, "tells_readings_apart": tells_readings_apart,
                  "middle_is_a_letter": middle_is_a_letter}

    def sample(draw, params):
        """A pattern of right and wrong options, then strings grown from the expression or edited.

        With a misreading in the params, about half of the strings are grown from that instead.
        """
        low, high = params["lengths"]
        regex, characters = params["regex"], params["characters"]
        patterns = patterns_of_right(params, len(params["options"]))
        misread = misreadings(params)
        letter_second = "middle_is_a_letter" in params["rules"]

        def string_for(wanted):
            if misread and draw.below(2) == 0:
                chosen = draw.pick(misread) if len(misread) > 1 else misread[0]
                return grow(parse_regex(chosen), draw, characters)
            string = grow(parse_regex(regex), draw, characters)
            if not wanted:
                string = edit(string, draw, characters)
                if draw.below(3) == 0:
                    string = edit(string, draw, characters)
            return string

        def make():
            values = {}
            for name, wanted in zip(slots_of(params["options"]), draw.pick(patterns)):
                values[name] = retry(
                    lambda: string_for(wanted),
                    lambda string: low <= len(string) <= high and string not in values.values()
                    and matches_whole(regex, string) == wanted
                    and not (wanted and letter_second and not string[1:2].isalpha()), 100)
            return values

        return retry(make, lambda values: holds(matches, values, params), TRIES)

    def answer(values, params):
        """The labels in alphabetical order."""
        return ", ".join(right_labels(values, params)) or "NONE"

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        problems = check_item(
            matches, example, params, statement_md, slots_of(params.get("options", [])),
            ("regex", "options", "characters", "lengths", "verb"),
            lambda: f"Which of these strings {params['verb']} the regular expression "
                    f"`{params['regex']}`?\n\n{options_text(example, params)}", ("misreading",))
        problems = problems or check_misreading(params)
        if params.get("verb") not in ("match", "are described by"):
            problems.append("the verb must be: match, or: are described by")
        characters = params.get("characters", "")
        if any(not (character == "." or character.isascii() and character.isalnum())
               for character in characters):
            problems.append("the characters must be plain letters, digits or a dot")
        if "." in characters and "one_dot" not in params.get("rules", []):
            problems.append("an item with a dot needs the rule one_dot")
        return problems

    def boundaries(params):
        """The shortest and the longest options."""
        return drawn_extremes(matches, params, by_total_length)

    key = options_key


def pattern_shape(values, params):
    """The pattern has the item's length, over the alphabet."""
    pattern = values[slots_of(params["regex"])[0]]
    return (len(pattern) == params["pattern_length"]
            and all(symbol in params["alphabet"] for symbol in pattern))


class count_matching:
    """How many strings of one length a regular expression with a drawn part describes."""

    INVARIANTS = {"length_in_range": length_in_range, "pattern_shape": pattern_shape}

    def sample(draw, params):
        """A length and a pattern."""
        low, high = params["lengths"]
        return {slots_of(params["length"])[0]: str(low + draw.below(high - low + 1)),
                slots_of(params["regex"])[0]: "".join(
                    draw.pick(params["alphabet"]) for _ in range(params["pattern_length"]))}

    def answer(values, params):
        """The number of strings that match, found by trying them all."""
        regex, length = fill(params["regex"], values), int(fill(params["length"], values))
        return str(sum(matches_whole(regex, string)
                       for string in strings_of(params["alphabet"], length)))

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        def sentence():
            symbols = " or ".join(f"`{symbol}`" for symbol in params["alphabet"])
            return (f"How many strings of **exactly {fill(params['length'], example)}** symbols, "
                    f"each symbol {symbols}, are described by the regular expression "
                    f"`{fill(params['regex'], example)}`?")

        return check_item(count_matching, example, params, statement_md,
                          slots_of([params.get("length", ""), params.get("regex", "")]),
                          ("alphabet", "regex", "length", "lengths", "pattern_length"), sentence)

    def boundaries(params):
        """The shortest length with the first pattern, the longest with the last."""
        names = [slots_of(params["length"])[0], slots_of(params["regex"])[0]]
        ends_of = [params["alphabet"][0], params["alphabet"][-1]]
        return valid_fixtures(count_matching, params, names,
                              [{names[0]: str(length), names[1]: symbol * params["pattern_length"]}
                               for length, symbol in zip(params["lengths"], ends_of)])
