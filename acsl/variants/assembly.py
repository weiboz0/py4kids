"""Programs for a one-accumulator machine: the interpreter, and the families `location` and `printed`.

The question's program is a template in `params["program"]`, with a slot such as "{x}" where a number
stands after `DC` or after `=`. The input numbers are templates in `params["inputs"]`, such as "-{a}".
What a slot may hold is given in one of three places:

- `params["ranges"]`: the lowest and the highest number;
- `params["sizes"]`: the lowest and the highest size of a number with either sign;
- `params["choices"]`: the numbers themselves, in order.

With `params["zero_share"]`, such as [1, 4], `printed` draws that share of its samples with 0 as the
last printed number, and the others with another last number.

`location` asks for the number in a named location at the end, `printed` for the printed line.
"""

import itertools
import re

from expressions import SLOT, check_shape, fill, first_valid, holds, retry, slots_of, unique

BIGGEST = 999_999
MOST_STEPS = 2000
ARITHMETIC = ("ADD", "SUB", "MULT", "DIV")
BRANCHES = ("BE", "BG", "BL", "BU")
OPCODES = ("DC", "LOAD", "STORE", *ARITHMETIC, *BRANCHES, "READ", "PRINT", "END")
NAME = re.compile(r"[A-Z][A-Z0-9]*")
NUMBER = re.compile(r"0|-?[1-9][0-9]*")


# ---- the interpreter

class ProgramError(ValueError):
    """The text is not a program of this language."""


class Fault(Exception):
    """The program does something that is not defined, or runs too long."""


def is_name(text):
    """True for a name that is not an opcode."""
    return NAME.fullmatch(text) is not None and text not in OPCODES


def is_number(text):
    """True for a whole number in plain digits, with `-` when it is negative."""
    return isinstance(text, str) and NUMBER.fullmatch(text) is not None


def parse_line(line):
    """One line as (label, opcode, operand); a missing part is an empty string."""
    label, opcode, operand = line[:6].rstrip(" "), line[6:12].rstrip(" "), line[12:]
    if line != f"{label:<6}{opcode:<6}{operand}".rstrip(" ") or len(label) > 5 or len(opcode) > 5:
        raise ProgramError(f"the columns are wrong: {line!r}")
    if label and not is_name(label):
        raise ProgramError(f"not a label: {label!r}")
    if opcode not in OPCODES:
        raise ProgramError(f"unknown opcode: {opcode!r}")
    if opcode == "END":
        good = operand == ""
    elif opcode == "DC":
        good = label != "" and is_number(operand)
    elif opcode == "LOAD" or opcode in ARITHMETIC:
        good = is_name(operand) or (operand[:1] == "=" and is_number(operand[1:]))
    else:
        good = is_name(operand)
    if not good:
        raise ProgramError(f"the operand or the label does not fit: {line!r}")
    return label, opcode, operand


def parse_program(text):
    """The lines of a program, after checking its labels, its branches and its `END`."""
    lines = [parse_line(line) for line in text.split("\n")]
    labels = {}
    for label, opcode, _ in lines:
        if label in labels:
            raise ProgramError(f"two lines have the label {label}")
        if label:
            labels[label] = opcode
    if [opcode for _, opcode, _ in lines].count("END") != 1 or lines[-1][1] != "END":
        raise ProgramError("END must be the last line, and only there")
    for _, opcode, operand in lines:
        if opcode in BRANCHES and labels.get(operand, "DC") == "DC":
            raise ProgramError(f"no instruction to jump to has the label {operand}")
        if opcode in ("STORE", "READ") and labels.get(operand, "DC") != "DC":
            raise ProgramError(f"{opcode} into the label of an instruction: {operand}")
    return lines


def toward_zero(left, right):
    """The quotient with its fraction dropped."""
    size = abs(left) // abs(right)
    return size if (left < 0) == (right < 0) else -size


def rounded_down(left, right):
    """The quotient rounded down: the usual mistake."""
    return left // right


def checked(number):
    """The number, unless it is too big."""
    if abs(number) > BIGGEST:
        raise Fault("a number is too big")
    return number


def calculate(opcode, acc, number, divide):
    """The new value of `ACC` after an arithmetic opcode."""
    if opcode == "ADD":
        return acc + number
    if opcode == "SUB":
        return acc - number
    if opcode == "MULT":
        return acc * number
    if number == 0:
        raise Fault("division by 0")
    return divide(acc, number)


def jumps(opcode, acc):
    """True when a branch is taken."""
    return {"BE": acc == 0, "BG": acc > 0, "BL": acc < 0, "BU": True}[opcode]


def execute(lines, inputs, divide=toward_zero):
    """Run a parsed program. The result is a dict:

    `memory` (name -> number at the end), `printed` (the numbers in order), `acc` (every value `ACC`
    had, from the 0 at the start), `runs` (label -> how often its line ran) and `divisions` (each as
    left, right, quotient). Every executed line is a step, `END` included.
    """
    for _, opcode, operand in lines:
        if opcode == "DC" or operand.startswith("="):
            checked(int(operand.lstrip("=")))
    waiting = [checked(number) for number in inputs]
    memory = {label: int(operand) for label, opcode, operand in lines if opcode == "DC"}
    place = {label: at for at, (label, _, _) in enumerate(lines) if label}
    runs = {label: 0 for label in place}
    printed, acc, divisions = [], [0], []

    def number_in(operand):
        if operand.startswith("="):
            return int(operand[1:])
        if operand not in memory:
            raise Fault(f"{operand} has no value")
        return memory[operand]

    at = 0
    for _ in range(MOST_STEPS):
        label, opcode, operand = lines[at]
        at += 1
        if label:
            runs[label] += 1
        if opcode == "END":
            return {"memory": memory, "printed": printed, "acc": acc, "runs": runs,
                    "divisions": divisions}
        if opcode == "LOAD":
            acc.append(number_in(operand))
        elif opcode in ARITHMETIC:
            before, number = acc[-1], number_in(operand)
            acc.append(checked(calculate(opcode, before, number, divide)))
            if opcode == "DIV":
                divisions.append((before, number, acc[-1]))
        elif opcode == "STORE":
            memory[operand] = acc[-1]
        elif opcode == "READ":
            if not waiting:
                raise Fault("no input is left")
            memory[operand] = waiting.pop(0)
        elif opcode == "PRINT":
            printed.append(number_in(operand))
        elif opcode in BRANCHES and jumps(opcode, acc[-1]):
            at = place[operand]
    raise Fault("too many steps")


# ---- reading an item

def program_text(values, params):
    """The program with its slots filled."""
    return fill(params["program"], values).rstrip("\n")


def input_texts(values, params):
    """The input numbers with their slots filled."""
    return [fill(text, values) for text in params.get("inputs", [])]


def run_of(values, params, divide=toward_zero):
    """The run of the filled program, or None when it is not clean."""
    if not all(is_number(values[name]) for name in slots_of([params["program"],
                                                             params.get("inputs", [])])):
        return None
    lines = parse_program(program_text(values, params))
    try:
        return execute(lines, [int(text) for text in input_texts(values, params)], divide)
    except Fault:
        return None


def pools(params):
    """Slot name -> the numbers it may hold, in order."""
    found = {name: list(range(low, high + 1))
             for name, (low, high) in params.get("ranges", {}).items()}
    for name, (low, high) in params.get("sizes", {}).items():
        found[name] = [*range(-high, -low + 1), *range(low, high + 1)]
    for name, numbers in params.get("choices", {}).items():
        found[name] = list(numbers)
    return found


# ---- the rules

def rule(test):
    """A rule from `test(run, values, params)`; it is False on a run that is not clean."""
    def passes(values, params):
        run = run_of(values, params)
        return run is not None and test(run, values, params)
    return passes


def in_range(run, values, params):
    """Each number is one its slot may hold."""
    return all(int(values[name]) in pool for name, pool in pools(params).items())


def rounding_matters(run, values, params):
    """With `DIV` rounding down, the final numbers asked for are different."""
    other = run_of(values, params, rounded_down)
    if other is None:
        return False
    if "location" in params:
        return other["memory"].get(params["location"]) != run["memory"].get(params["location"])
    return other["printed"] != run["printed"]


def within(number, limits):
    """True when a number is between two limits, both included."""
    return limits[0] <= number <= limits[1]


RULES = {
    "runs_cleanly": rule(lambda run, values, params: True),
    "in_range": rule(in_range),
    "small_acc": rule(lambda run, values, params:
                      all(abs(number) <= params["acc_limit"] for number in run["acc"])),
    "answer_not_zero": rule(lambda run, values, params:
                            run["memory"].get(params["location"], 0) != 0),
    "divisions_leave_remainder": rule(lambda run, values, params:
                                      all(left % right != 0 for left, right, _ in run["divisions"])),
    "negative_quotient": rule(lambda run, values, params:
                              any(quotient < 0 for _, _, quotient in run["divisions"])),
    "divisor_not_one": rule(lambda run, values, params:
                            all(abs(right) != 1 for _, right, _ in run["divisions"])),
    "quotient_not_zero": rule(lambda run, values, params:
                              all(quotient != 0 for _, _, quotient in run["divisions"])),
    "rounding_matters": rule(rounding_matters),
    "prints_all_different": rule(lambda run, values, params:
                                 len(dict.fromkeys(run["printed"])) == len(run["printed"])),
    "print_count": rule(lambda run, values, params: within(len(run["printed"]), params["prints"])),
    "prints_each_of": rule(lambda run, values, params:
                           all(number in run["printed"] for number in params["must_print"])),
    "line_runs": rule(lambda run, values, params:
                      all(within(run["runs"][label], limits)
                          for label, limits in params["line_limits"].items())),
    "line_reached": rule(lambda run, values, params:
                         all(run["runs"][label] > 0 for label in params["must_reach"])),
    "final_above": rule(lambda run, values, params:
                        all(name in run["memory"] and run["memory"][name] > low
                            for name, low in params["above"].items())),
}

# The parameter that a rule reads, for the rules that have one.
RULE_PARAMS = {"small_acc": "acc_limit", "print_count": "prints", "prints_each_of": "must_print",
               "line_runs": "line_limits", "line_reached": "must_reach", "final_above": "above"}


# ---- shared by the two families

def draw_values(draw, params):
    """One number for every slot."""
    return {name: str(draw.pick(pool)) for name, pool in pools(params).items()}


def sample_values(family, draw, params):
    """Numbers for every slot that pass the item's rules."""
    return retry(lambda: draw_values(draw, params),
                 lambda values: holds(family, values, params), 500)


def scan(params, step=1):
    """Every choice of numbers, from the low end (step 1) or from the high end (step -1)."""
    names, choices = zip(*((name, pool[::step]) for name, pool in pools(params).items()))
    for numbers in itertools.product(*choices):
        yield dict(zip(names, map(str, numbers)))


def edge_fixtures(family, params):
    """The first valid choice from the low end and from the high end."""
    found = []
    for step in (1, -1):
        found += first_valid(scan(params, step), lambda values: holds(family, values, params))
    return unique(found)


def ends_on_zero(values, params):
    """True when the last printed number is 0."""
    run = run_of(values, params)
    return run is not None and run["printed"][-1:] == [0]


def check_zero_share(family, params):
    """Problems with `zero_share`: its two numbers, and whether both kinds of draw exist."""
    share = params["zero_share"]
    if not (isinstance(share, list) and len(share) == 2 and all(type(part) is int for part in share)
            and 0 < share[0] < share[1]):
        return ["zero_share must be two whole numbers, such as [1, 4], for a share between 0 and 1"]
    return [f"no valid draw has a last printed number that is {'0' if wanted else 'not 0'}"
            for wanted in (True, False)
            if not first_valid(scan(params), lambda values: holds(family, values, params)
                               and ends_on_zero(values, params) == wanted)]


def key_of(family, values, params):
    """The answer when the params say so; otherwise the values themselves, in slot order."""
    if params.get("key") == "answer":
        return str(family.answer(values, params))
    return " ".join(f"{name}={values[name]}" for name in sorted(values))


def input_sentence(texts):
    """The sentence that lists the input numbers, with a true minus sign."""
    shown = [text.replace("-", "\u2212") for text in texts]
    if not shown:
        return ""
    if len(shown) == 1:
        return f"The input number is {shown[0]}. "
    return f"The input numbers are {', '.join(shown[:-1])} and {shown[-1]}, in that order. "


def check_domains(params, slots):
    """Problems with the kinds of the slots and with what they may hold."""
    kinds = [name for kind in ("ranges", "sizes", "choices") for name in params.get(kind, {})]
    if sorted(kinds) != sorted(slots):
        return ["each slot must be in exactly one of ranges, sizes and choices"]
    problems = [f"nothing fits in the slot {name}" for name, pool in pools(params).items() if not pool]
    problems += [f"the lowest size of {name} must be above 0"
                 for name, (low, _) in params.get("sizes", {}).items() if low < 1]
    return problems


def check_slot_places(params):
    """Problems with where the slots stand: a whole number after `DC` or `=`, or an input's digits."""
    problems = []
    for line in params["program"].rstrip("\n").split("\n"):
        number = line[12:] if line[6:12] == "DC    " else line[12:].removeprefix("=")
        placed = SLOT.fullmatch(number) and (line[6:12] == "DC    " or line[12:13] == "=")
        if "{" in line and ("{" in line[:12] or not placed):
            problems.append(f"a slot must be a whole number after DC or =: {line}")
    for text in params.get("inputs", []):
        slot = SLOT.fullmatch(text.removeprefix("-"))
        if not slot and not is_number(text):
            problems.append(f"an input must be a number or one slot, with or without a minus: {text}")
        if slot and min(pools(params)[slot.group(1)]) < 1:
            problems.append(f"the sign of an input stays in the prose, so its slot is above 0: {text}")
    return problems


def check_rules(params, lines):
    """Problems between the rules, their parameters and the labels of the program."""
    problems = [f"the rule {name} is missing" for name in ("runs_cleanly", "in_range")
                if name not in params["rules"]]
    for name, key in RULE_PARAMS.items():
        if (name in params["rules"]) != (key in params):
            problems.append(f"the rule {name} and the parameter {key} go together")
    if "answer_not_zero" in params["rules"] and "location" not in params:
        problems.append("the rule answer_not_zero needs a location")
    labels = [label for label, opcode, _ in lines if label and opcode != "DC"]
    problems += [f"no instruction has the label {label}"
                 for label in [*params.get("line_limits", {}), *params.get("must_reach", [])]
                 if label not in labels]
    if params.get("key", "answer") != "answer":
        problems.append("the key can only be the answer")
    return problems


def check_statement(example, params, statement_md, question):
    """Problems between the filled template and the statement: its fence, its inputs, its question."""
    parts = re.fullmatch(r"([^\n]*)\n\n```text\n([^`]*)\n```\n?", statement_md)
    if not parts:
        return ["the statement is not one paragraph and one text block"]
    prose, fence = parts.groups()
    problems = []
    if fence != program_text(example, params):
        problems.append("the program is not the one in the statement")
    listed = input_sentence(input_texts(example, params))
    if not prose.endswith(question):
        problems.append(f"the statement does not ask: {question}")
    elif prose.removesuffix(question) != listed:
        problems.append(f"the statement does not list the inputs like this: {listed!r}")
    return problems


def check_item(family, example, params, statement_md, required, question, extra=()):
    """The problems both families can have."""
    slots = slots_of([params.get("program", ""), params.get("inputs", [])])
    optional = ("inputs", "ranges", "sizes", "choices", "key", *RULE_PARAMS.values(), *extra)
    problems = check_shape(family, example, params, slots, ("program", *required), optional)
    problems = problems or check_domains(params, slots)
    problems = problems or check_slot_places(params)
    if problems:
        return problems
    if not all(is_number(value) for value in example.values()):
        return ["a slot of the example is not a whole number"]
    try:
        lines = parse_program(program_text(example, params))
    except ProgramError as error:
        return [f"the program cannot be read: {error}"]
    problems = check_rules(params, lines) + check_statement(example, params, statement_md, question)
    if family.answer(example, params) is None:
        problems.append("the example has no answer")
    return problems


class location:
    """The number in a named location when the program ends."""

    INVARIANTS = RULES

    def sample(draw, params):
        """Numbers for every slot that pass the item's rules."""
        return sample_values(location, draw, params)

    def answer(values, params):
        """The number, with `-` when it is negative."""
        run = run_of(values, params)
        if run is None or params["location"] not in run["memory"]:
            return None
        return str(run["memory"][params["location"]])

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        question = (f"After this program runs, what number is in the location "
                    f"`{params.get('location')}`?")
        return check_item(location, example, params, statement_md, ("location",), question)

    def boundaries(params):
        """The first valid numbers from the low end and from the high end."""
        return edge_fixtures(location, params)

    def key(values, params):
        """The answer or the values, as the params say."""
        return key_of(location, values, params)


class printed:
    """Every printed number in order, separated by single spaces."""

    INVARIANTS = RULES

    def sample(draw, params):
        """Numbers for every slot that pass the item's rules, with the item's share of zeros."""
        if "zero_share" not in params:
            return sample_values(printed, draw, params)
        part, whole = params["zero_share"]
        wanted = draw.below(whole) < part
        return retry(lambda: draw_values(draw, params),
                     lambda values: holds(printed, values, params)
                     and ends_on_zero(values, params) == wanted, 500)

    def answer(values, params):
        """The printed line; None when nothing is printed."""
        run = run_of(values, params)
        if run is None or not run["printed"]:
            return None
        return " ".join(map(str, run["printed"]))

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        problems = check_item(printed, example, params, statement_md, (),
                              "What does this program print?", ("zero_share",))
        if not problems and "zero_share" in params:
            problems = check_zero_share(printed, params)
        return problems

    def boundaries(params):
        """The first valid numbers from the low end and from the high end."""
        return edge_fixtures(printed, params)

    def key(values, params):
        """The answer or the values, as the params say."""
        return key_of(printed, values, params)
