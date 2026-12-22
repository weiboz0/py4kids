"""Number-base families (unit-01).

Slot names are fixed per family: `n` (one numeral), `a`/`b`/`c` (several), `colour`, `f` (a fraction)
and `v` (a base-10 value). Subscripts, operators and the target base stay in the statement.
"""

from math import gcd

DIGITS = "0123456789ABCDEF"
SUBSCRIPT = {2: "₂", 8: "₈", 10: "₁₀", 16: "₁₆"}
CHANNELS = ("red", "green", "blue")


# ---------------------------------------------------------------- arithmetic helpers

def to_int(numeral, base):
    """Value of a numeral, one place at a time."""
    total = 0
    for char in numeral:
        total = total * base + DIGITS.index(char)
    return total


def to_base(number, base):
    """Numeral of a whole number >= 0 in a base from 2 to 16."""
    if number == 0:
        return "0"
    digits = ""
    while number:
        number, digit = divmod(number, base)
        digits = DIGITS[digit] + digits
    return digits


def count_carries(a, b, base):
    """How many places carry when a + b is worked out in columns."""
    carries = carry = 0
    while a or b or carry:
        carry = int(a % base + b % base + carry >= base)
        carries += carry
        a, b = a // base, b // base
    return carries


def count_borrows(a, b, base):
    """How many places borrow when a - b is worked out in columns (a >= b)."""
    borrows = borrow = 0
    while a or b:
        borrow = int(a % base - borrow < b % base)
        borrows += borrow
        a, b = a // base, b // base
    return borrows


def count_times_carries(a, digit, base):
    """How many places carry when a is multiplied by one digit."""
    carries = carry = 0
    while a:
        carry = (a % base * digit + carry) // base
        carries += carry > 0
        a //= base
    return carries


# ---------------------------------------------------------------- sampling and checking helpers

def draw_numeral(draw, base, length):
    """A numeral of exactly `length` digits with no leading zero."""
    first = DIGITS[1 + draw.below(base - 1)]
    return first + "".join(DIGITS[draw.below(base)] for _ in range(length - 1))


def well_formed(numeral, base, length):
    """Right length, only digits of the base, no leading zero."""
    return len(numeral) == length and numeral[0] != "0" and all(c in DIGITS[:base] for c in numeral)


def not_round(numeral):
    """At least two digits are not 0, so more than one place matters."""
    return len(numeral) - numeral.count("0") >= 2


def has_letter(numeral):
    return any(c in "ABCDEF" for c in numeral)


def lowest(base, length):
    return "1" + "0" * (length - 1)


def highest(base, length):
    return DIGITS[base - 1] * length


def missing(statement, *phrases):
    """One problem per phrase that the statement does not contain."""
    return [f"statement does not contain {p!r}" for p in phrases if p not in statement]


def bad_shape(name, numeral, base, length):
    if well_formed(numeral, base, length):
        return []
    return [f"{name}={numeral!r} is not a {length}-digit base-{base} numeral"]


def numerals(base, length, down=False):
    """Every numeral of this length without a leading zero, from the smallest or from the largest."""
    low, high = base ** (length - 1), base ** length - 1
    for number in range(high, low - 1, -1) if down else range(low, high + 1):
        yield to_base(number, base)


def first_good(family, params, cases):
    """[the first case that keeps every invariant of the family], or [].

    The letter invariants count only where the base has letters.
    """
    for values in cases:
        if all(check(values, params) for name, check in family.INVARIANTS.items()
               if not (name == "has_letter" and params["base"] <= 10
                       or name == "answer_has_letter" and params["to"] <= 10)):
            return [values]
    return []


def not_taught(values, params):
    """Not one of `params["taught"]`, the values the lesson works out in full."""
    return values not in params.get("taught", ())


def distinct(cases):
    """The cases without repeats, in the same order."""
    kept = []
    for values in cases:
        if values not in kept:
            kept.append(values)
    return kept


# ---------------------------------------------------------------- families

class to_decimal:
    """n in `base` -> base 10. params: base, digits."""

    INVARIANTS = {
        "well_formed": lambda v, p: well_formed(v["n"], p["base"], p["digits"]),
        "not_round": lambda v, p: not_round(v["n"]),
        "has_letter": lambda v, p: has_letter(v["n"]),
    }

    @staticmethod
    def sample(draw, params):
        return {"n": draw_numeral(draw, params["base"], params["digits"])}

    @staticmethod
    def answer(values, params):
        return str(to_int(values["n"], params["base"]))

    @staticmethod
    def check_params(example, params, statement_md):
        n, base = example["n"], params["base"]
        return bad_shape("n", n, base, params["digits"]) + missing(
            statement_md, f"What is {n}{SUBSCRIPT[base]} in base 10?")

    @staticmethod
    def boundaries(params):
        base, digits = params["base"], params["digits"]
        cases = [{"n": lowest(base, digits)}, {"n": highest(base, digits)}]
        for down in (False, True):
            cases += first_good(to_decimal, params, ({"n": n} for n in numerals(base, digits, down)))
        return distinct(cases)


class convert:
    """n in base `from` -> base `to`. params: from, to, digits, answer_digits."""

    INVARIANTS = {
        "well_formed": lambda v, p: well_formed(v["n"], p["from"], p["digits"]),
        "not_round": lambda v, p: not_round(v["n"]),
        "answer_length": lambda v, p: len(convert.answer(v, p)) == p["answer_digits"],
        "answer_not_round": lambda v, p: not_round(convert.answer(v, p)),
        "answer_has_letter": lambda v, p: has_letter(convert.answer(v, p)),
    }

    @staticmethod
    def sample(draw, params):
        return {"n": draw_numeral(draw, params["from"], params["digits"])}

    @staticmethod
    def answer(values, params):
        return to_base(to_int(values["n"], params["from"]), params["to"])

    @staticmethod
    def check_params(example, params, statement_md):
        n, base = example["n"], params["from"]
        return bad_shape("n", n, base, params["digits"]) + missing(
            statement_md, f"Write {n}{SUBSCRIPT[base]} in base {params['to']}.")

    @staticmethod
    def boundaries(params):
        base, digits = params["from"], params["digits"]
        cases = [{"n": lowest(base, digits)}, {"n": highest(base, digits)}]
        for down in (False, True):
            cases += first_good(convert, params, ({"n": n} for n in numerals(base, digits, down)))
        return distinct(cases)


class add:
    """a + b in `base`. params: base, digits [a, b], min_carries, and optionally taught."""

    INVARIANTS = {
        "well_formed": lambda v, p: all(
            well_formed(v[k], p["base"], d) for k, d in zip("ab", p["digits"])),
        "enough_carries": lambda v, p: count_carries(
            to_int(v["a"], p["base"]), to_int(v["b"], p["base"]), p["base"]) >= p["min_carries"],
        "not_taught": not_taught,
    }

    @staticmethod
    def sample(draw, params):
        return {k: draw_numeral(draw, params["base"], d) for k, d in zip("ab", params["digits"])}

    @staticmethod
    def answer(values, params):
        base = params["base"]
        return to_base(to_int(values["a"], base) + to_int(values["b"], base), base)

    @staticmethod
    def check_params(example, params, statement_md):
        base, sub = params["base"], SUBSCRIPT[params["base"]]
        problems = []
        for k, d in zip("ab", params["digits"]):
            problems += bad_shape(k, example[k], base, d)
        return problems + missing(statement_md, f"Find {example['a']}{sub} + {example['b']}{sub}.",
                                  f"Write the answer in base {base}.")

    @staticmethod
    def boundaries(params):
        base, (da, db) = params["base"], params["digits"]
        cases = [{"a": lowest(base, da), "b": lowest(base, db)},
                 {"a": highest(base, da), "b": highest(base, db)}]
        # The smallest and the largest first number that still carry enough.
        cases += first_good(add, params, (
            {"a": a, "b": b} for a in numerals(base, da) for b in numerals(base, db)))
        cases += first_good(add, params, (
            {"a": a, "b": b} for a in numerals(base, da, down=True) for b in numerals(base, db)))
        return distinct(cases)


class subtract:
    """a - b in `base`, a > b. params: base, digits (both), answer_digits, min_borrows."""

    INVARIANTS = {
        "well_formed": lambda v, p: all(well_formed(v[k], p["base"], p["digits"]) for k in "ab"),
        "positive_difference": lambda v, p: to_int(v["a"], p["base"]) > to_int(v["b"], p["base"]),
        "answer_length": lambda v, p: len(subtract.answer(v, p) or "") == p["answer_digits"],
        "enough_borrows": lambda v, p: count_borrows(
            to_int(v["a"], p["base"]), to_int(v["b"], p["base"]), p["base"]) >= p["min_borrows"],
        "has_letter": lambda v, p: has_letter(v["a"]) and has_letter(v["b"]),
    }

    @staticmethod
    def sample(draw, params):
        base, digits = params["base"], params["digits"]
        first, second = draw_numeral(draw, base, digits), draw_numeral(draw, base, digits)
        if to_int(first, base) < to_int(second, base):
            first, second = second, first
        return {"a": first, "b": second}

    @staticmethod
    def answer(values, params):
        base = params["base"]
        difference = to_int(values["a"], base) - to_int(values["b"], base)
        return to_base(difference, base) if difference > 0 else None

    @staticmethod
    def check_params(example, params, statement_md):
        base, sub = params["base"], SUBSCRIPT[params["base"]]
        problems = []
        for k in "ab":
            problems += bad_shape(k, example[k], base, params["digits"])
        return problems + missing(statement_md, f"Find {example['a']}{sub} − {example['b']}{sub}.",
                                  f"Write the answer in base {base}.")

    @staticmethod
    def boundaries(params):
        base, digits = params["base"], params["digits"]
        low, high = lowest(base, digits), highest(base, digits)
        above_low = to_base(to_int(low, base) + 1, base)
        cases = [{"a": high, "b": low}, {"a": above_low, "b": low}]
        # A small second number whose last digits are as large as possible, so that they borrow.
        tail = params["min_borrows"]
        b = (low[:digits - tail] or "") + highest(base, tail)
        largest_a = ({"a": a, "b": b} for a in numerals(base, digits, down=True))
        start = to_int(b, base) + base ** (params["answer_digits"] - 1)
        smallest_a = ({"a": to_base(a, base), "b": b} for a in range(start, base ** digits))
        cases += first_good(subtract, params, largest_a) + first_good(subtract, params, smallest_a)
        return distinct(cases)


class times_digit:
    """a x one digit b, in `base`. params: base, digits, answer_digits, min_carries."""

    INVARIANTS = {
        "well_formed": lambda v, p: well_formed(v["a"], p["base"], p["digits"]),
        "digit_at_least_two": lambda v, p: well_formed(v["b"], p["base"], 1) and v["b"] != "1",
        "answer_length": lambda v, p: len(times_digit.answer(v, p)) == p["answer_digits"],
        "enough_carries": lambda v, p: count_times_carries(
            to_int(v["a"], p["base"]), to_int(v["b"], p["base"]), p["base"]) >= p["min_carries"],
    }

    @staticmethod
    def sample(draw, params):
        base = params["base"]
        return {"a": draw_numeral(draw, base, params["digits"]),
                "b": DIGITS[2 + draw.below(base - 2)]}

    @staticmethod
    def answer(values, params):
        base = params["base"]
        return to_base(to_int(values["a"], base) * to_int(values["b"], base), base)

    @staticmethod
    def check_params(example, params, statement_md):
        base, sub = params["base"], SUBSCRIPT[params["base"]]
        return (bad_shape("a", example["a"], base, params["digits"])
                + bad_shape("b", example["b"], base, 1)
                + missing(statement_md, f"Find {example['a']}{sub} × {example['b']}{sub}.",
                          f"Write the answer in base {base}."))

    @staticmethod
    def boundaries(params):
        base, digits = params["base"], params["digits"]
        top = DIGITS[base - 1]
        cases = [{"a": lowest(base, digits), "b": "2"}, {"a": highest(base, digits), "b": top}]
        # The largest number times 2, and the smallest number that fits the largest digit.
        cases += first_good(times_digit, params, (
            {"a": a, "b": "2"} for a in numerals(base, digits, down=True)))
        cases += first_good(times_digit, params, (
            {"a": a, "b": top} for a in numerals(base, digits)))
        return distinct(cases)


class largest:
    """The largest of several numerals, in base 10.

    params: bases and digits (slot -> number), low and high (the values), max_spread.
    """

    @staticmethod
    def numbers(values, params):
        return [to_int(values[k], base) for k, base in params["bases"].items()]

    INVARIANTS = {
        "well_formed": lambda v, p: all(
            well_formed(v[k], base, p["digits"][k]) for k, base in p["bases"].items()),
        "no_ties": lambda v, p: len(set(largest.numbers(v, p))) == len(p["bases"]),
        # Close values: the winner cannot be seen without converting.
        "close_values": lambda v, p: (
            max(largest.numbers(v, p)) - min(largest.numbers(v, p)) <= p["max_spread"]),
    }

    @staticmethod
    def sample(draw, params):
        spread = params["max_spread"]
        start = params["low"] + draw.below(params["high"] - spread - params["low"] + 1)
        return {k: to_base(start + draw.below(spread + 1), base)
                for k, base in params["bases"].items()}

    @staticmethod
    def answer(values, params):
        numbers = largest.numbers(values, params)
        best = max(numbers)
        return str(best) if numbers.count(best) == 1 else None

    @staticmethod
    def check_params(example, params, statement_md):
        problems = missing(statement_md, "Which one is the largest?", "Write its value in base 10.")
        for k, base in params["bases"].items():
            problems += bad_shape(k, example[k], base, params["digits"][k])
            problems += missing(statement_md, f"- {example[k]}{SUBSCRIPT[base]}\n")
        for number in largest.numbers(example, params):
            if not params["low"] <= number <= params["high"]:
                problems.append(f"{number} is outside low..high")
        return problems

    @staticmethod
    def boundaries(params):
        """Each slot wins once, by 1, at the bottom and at the top of the range."""
        cases = []
        for start in (params["low"], params["high"] - len(params["bases"]) + 1):
            for turn in range(len(params["bases"])):
                cases.append({
                    k: to_base(start + (i + turn) % len(params["bases"]), base)
                    for i, (k, base) in enumerate(params["bases"].items())})
        return cases


def colour_parts(colour):
    """The red, green and blue amounts of a six-digit colour."""
    return [to_int(colour[i:i + 2], 16) for i in (0, 2, 4)]


def is_colour(text):
    return len(text) == 6 and all(c in DIGITS for c in text)


class colour_channel:
    """One amount of a #RRGGBB colour, in base 10. params: channel."""

    INVARIANTS = {
        "six_hex_digits": lambda v, p: is_colour(v["colour"]),
        "amounts_differ": lambda v, p: len(set(colour_parts(v["colour"]))) == 3,
        # Two real hex digits, neither 00 nor FF.
        "channel_not_extreme": lambda v, p: 16 <= int(colour_channel.answer(v, p)) <= 254,
    }

    @staticmethod
    def sample(draw, params):
        return {"colour": "".join(DIGITS[draw.below(16)] for _ in range(6))}

    @staticmethod
    def answer(values, params):
        return str(colour_parts(values["colour"])[CHANNELS.index(params["channel"])])

    @staticmethod
    def check_params(example, params, statement_md):
        problems = [] if is_colour(example["colour"]) else ["colour is not six hex digits"]
        return problems + missing(statement_md, f"`#{example['colour']}`",
                                  f"How much **{params['channel']}** is in it?", "in base 10")

    @staticmethod
    def boundaries(params):
        place = CHANNELS.index(params["channel"])
        cases = []
        for amount in ("10", "FE"):
            parts = ["2A", "3B", "4C"]
            parts[place] = amount
            cases.append({"colour": "".join(parts)})
        return cases


class colour_inverse:
    """Every amount replaced by `full` minus the amount. params: full (255)."""

    INVARIANTS = {
        "six_hex_digits": lambda v, p: is_colour(v["colour"]),
        "amounts_differ": lambda v, p: len(set(colour_parts(v["colour"]))) == 3,
        "no_leading_zero": lambda v, p: (
            v["colour"][0] != "0" and colour_inverse.answer(v, p)[0] != "0"),
        "has_letter": lambda v, p: has_letter(v["colour"]) and has_letter(colour_inverse.answer(v, p)),
    }

    @staticmethod
    def sample(draw, params):
        return {"colour": "".join(DIGITS[draw.below(16)] for _ in range(6))}

    @staticmethod
    def answer(values, params):
        inverse = ""
        for amount in colour_parts(values["colour"]):
            inverse += to_base(params["full"] - amount, 16).rjust(2, "0")
        return inverse

    @staticmethod
    def check_params(example, params, statement_md):
        problems = [] if is_colour(example["colour"]) else ["colour is not six hex digits"]
        if params["full"] != 255:
            problems.append("full must be 255")
        return problems + missing(statement_md, f"`#{example['colour']}`",
                                  f"by {params['full']} minus that amount")

    @staticmethod
    def boundaries(params):
        return [{"colour": "1000FF"}, {"colour": "EF0F10"}]


class count_ones:
    """How many 1s the binary form of n has. params: low, high, min_ones."""

    INVARIANTS = {
        "in_range": lambda v, p: (
            v["n"][0] != "0" and p["low"] <= to_int(v["n"], 10) <= p["high"]),
        "enough_ones": lambda v, p: int(count_ones.answer(v, p)) >= p["min_ones"],
        "some_zero": lambda v, p: "0" in to_base(to_int(v["n"], 10), 2),
    }

    @staticmethod
    def sample(draw, params):
        return {"n": str(params["low"] + draw.below(params["high"] - params["low"] + 1))}

    @staticmethod
    def answer(values, params):
        return str(to_base(to_int(values["n"], 10), 2).count("1"))

    @staticmethod
    def check_params(example, params, statement_md):
        problems = missing(statement_md, "How many 1s", f"binary form of {example['n']}₁₀")
        if not count_ones.INVARIANTS["in_range"](example, params):
            problems.append("n is outside low..high")
        return problems

    @staticmethod
    def boundaries(params):
        numbers = range(params["low"], params["high"] + 1)
        cases = [{"n": str(params["low"])}, {"n": str(params["high"])}]
        good = [v for v in ({"n": str(n)} for n in numbers) if first_good(count_ones, params, [v])]
        if good:
            # The smallest and the largest number, the fewest ones and the most ones.
            ones = [int(count_ones.answer(v, params)) for v in good]
            cases += [good[0], good[-1], good[ones.index(min(ones))], good[ones.index(max(ones))]]
        return distinct(cases)


class fraction_to_decimal:
    """0.xy in `base` -> a base-10 fraction in lowest terms.

    params: base, places, and optionally taught (`not_taught`)."""

    INVARIANTS = {
        "well_formed": lambda v, p: (
            v["n"][:2] == "0." and well_formed(v["n"][2:], p["base"], p["places"])),
        "no_trailing_zero": lambda v, p: v["n"][-1] != "0",
        # "In lowest terms" has to mean some work.
        "needs_reducing": lambda v, p: to_int(v["n"][-1], p["base"]) % 2 == 0,
        "not_taught": not_taught,
        "has_letter": lambda v, p: has_letter(v["n"]),
    }

    @staticmethod
    def sample(draw, params):
        return {"n": "0." + draw_numeral(draw, params["base"], params["places"])}

    @staticmethod
    def answer(values, params):
        places = values["n"][2:]
        top, bottom = to_int(places, params["base"]), params["base"] ** len(places)
        common = gcd(top, bottom)
        return f"{top // common}/{bottom // common}"

    @staticmethod
    def check_params(example, params, statement_md):
        n, base = example["n"], params["base"]
        problems = [] if n[:2] == "0." else ["n must start with '0.'"]
        return problems + bad_shape("places", n[2:], base, params["places"]) + missing(
            statement_md, f"Write {n}{SUBSCRIPT[base]} as a base-10 fraction in lowest terms.")

    @staticmethod
    def boundaries(params):
        base, places = params["base"], params["places"]
        cases = [{"n": "0." + "1" + "0" * (places - 2) + "2"},
                 {"n": "0." + highest(base, places - 1) + DIGITS[base - 2]}]
        for down in (False, True):
            cases += first_good(fraction_to_decimal, params, (
                {"n": "0." + n} for n in numerals(base, places, down)))
        return distinct(cases)


class fraction_to_binary:
    """A base-10 fraction -> a terminating base-2 number.

    params: denominators, low_top (the smallest numerator).
    """

    @staticmethod
    def parts(text):
        top, _, bottom = text.partition("/")
        return to_int(top, 10), to_int(bottom, 10)

    @staticmethod
    def is_proper(values):
        top, bottom = fraction_to_binary.parts(values["f"])
        return 0 < top < bottom and gcd(top, bottom) == 1

    INVARIANTS = {
        "proper_lowest_terms": lambda v, p: fraction_to_binary.is_proper(v),
        "terminates": lambda v, p: fraction_to_binary.answer(v, p) is not None,
        "size_kept": lambda v, p: (
            fraction_to_binary.parts(v["f"])[0] >= p["low_top"]
            and fraction_to_binary.parts(v["f"])[1] in p["denominators"]),
        "at_least_two_ones": lambda v, p: (fraction_to_binary.answer(v, p) or "").count("1") >= 2,
    }

    @staticmethod
    def sample(draw, params):
        bottom = draw.pick(params["denominators"])
        top = params["low_top"] + draw.below(bottom - params["low_top"])
        return {"f": f"{top}/{bottom}"}

    @staticmethod
    def answer(values, params):
        """Double again and again; None when it is not a proper fraction or does not end."""
        top, bottom = fraction_to_binary.parts(values["f"])
        if not 0 < top < bottom:
            return None
        places = ""
        while top and len(places) < bottom:
            top *= 2
            places += str(top // bottom)
            top %= bottom
        return None if top else "0." + places

    @staticmethod
    def check_params(example, params, statement_md):
        problems = missing(statement_md, f"Write {example['f']} in base 2, with no extra 0s at the end.")
        if not fraction_to_binary.INVARIANTS["size_kept"](example, params):
            problems.append("the fraction does not fit denominators / low_top")
        return problems

    @staticmethod
    def boundaries(params):
        cases = []
        for bottom in params["denominators"]:
            low = params["low_top"] + 1 - params["low_top"] % 2
            cases += [{"f": f"{low}/{bottom}"}, {"f": f"{bottom - 1}/{bottom}"}]
        return cases


class mystery_base:
    """n written in base b equals v in base 10; find b.

    params: digits, value_digits, low_base, high_base, high_first (the largest first digit).
    """

    @staticmethod
    def bases(values):
        """Every base above all the digits in which n has the value v."""
        n, value = values["n"], to_int(values["v"], 10)
        smallest = max(2, 1 + max(DIGITS.index(c) for c in n))
        return [b for b in range(smallest, value + 2) if to_int(n, b) == value]

    INVARIANTS = {
        "well_formed": lambda v, p: well_formed(v["n"], 10, p["digits"]),
        "not_round": lambda v, p: not_round(v["n"]),
        "value_length": lambda v, p: well_formed(v["v"], 10, p["value_digits"]),
        "unique_base": lambda v, p: len(mystery_base.bases(v)) == 1,
        "base_in_range": lambda v, p: all(
            p["low_base"] <= b <= p["high_base"] and b != 10 for b in mystery_base.bases(v)),
    }

    @staticmethod
    def sample(draw, params):
        base = params["low_base"] + draw.below(params["high_base"] - params["low_base"] + 1)
        first = DIGITS[1 + draw.below(params["high_first"])]
        rest = "".join(DIGITS[draw.below(min(base, 10))] for _ in range(params["digits"] - 1))
        return {"n": first + rest, "v": str(to_int(first + rest, base))}

    @staticmethod
    def answer(values, params):
        found = mystery_base.bases(values)
        return str(found[0]) if len(found) == 1 else None

    @staticmethod
    def check_params(example, params, statement_md):
        return bad_shape("n", example["n"], 10, params["digits"]) + missing(
            statement_md, f"the number {example['n']}, written in base b, is equal to {example['v']}₁₀.",
            "What is b?", "Write it in base 10.")

    @staticmethod
    def boundaries(params):
        cases = []
        for base in (params["low_base"], params["high_base"]):
            n = "1" * params["digits"]
            cases.append({"n": n, "v": str(to_int(n, base))})
        return cases
