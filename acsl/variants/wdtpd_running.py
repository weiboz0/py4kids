"""Working out the programs that `wdtpd_reading.py` has read, for `wdtpd.py`.

A whole number is an `int`, a quotient a `Fraction`, a root a `float`, a text a `str`.
"""

import math
import re
from fractions import Fraction
from functools import lru_cache

from expressions import decimal_text, places
from wdtpd_reading import LETTER, LINES, NUMBER, ProgramError, parse_program

BIGGEST = 99_999
LONGEST = 30
MOST_PLACES = 3
MOST_PASSES = 400
MOST_CALLS = 50
DEEPEST = 20
NUMBERS = (int, Fraction, float)
READ_AS = {"strict": {">=": ">", "<=": "<"}, "loose": {">": ">=", "<": "<="}}  # misreadings


class Fault(Exception):
    """The values of the draw make the program stop, leave the rules, or work too long."""


def checked(value):
    """The value, unless it is too big or too long."""
    if isinstance(value, str) and len(value) > LONGEST:
        raise Fault("a text is too long")
    if isinstance(value, NUMBERS) and abs(value) > BIGGEST:
        raise Fault("a value is too big")
    return value


def compare(sign, left, right):
    """The truth value of a comparison of two numbers or two texts."""
    if isinstance(left, str) != isinstance(right, str):
        raise ProgramError(f"{left!r} and {right!r} are compared")
    if sign == "in":
        return left in right
    if (isinstance(left, str) and sign not in ("==", "!=")
            and not (LETTER.fullmatch(left) and LETTER.fullmatch(right))):
        raise ProgramError(f"{left!r} and {right!r} have no order")
    return {"<=": left <= right, ">=": left >= right, "==": left == right, "!=": left != right,
            "<": left < right, ">": left > right}[sign]


def of_kind(kind, value):
    """The value, when it is of this kind; anything else is a defect of the program."""
    if not isinstance(value, kind):
        raise ProgramError(f"{value!r} is of the wrong kind")
    return value


def written(value):
    """The value as the program prints it."""
    if isinstance(value, Fraction):
        if value.denominator == 1 or (places(value) or MOST_PLACES + 1) > MOST_PLACES:
            raise Fault("a printed quotient is whole, or has too many decimals")
        return decimal_text(value)
    if isinstance(value, float) and not value.is_integer():
        raise Fault("a printed root is not whole")
    return str(of_kind((*NUMBERS, str), value))


def only_if(body):
    """True when a body is one `if` and nothing else, as after `ELSE IF`."""
    return len(body) == 1 and body[0][0] == "if"


def joined(statements):
    """The statements with the second of two neighbouring `if`s as the `ELSE IF` of the first."""
    for at, (one, other) in enumerate(zip(statements, statements[1:])):
        if one[0] == other[0] == "if" and not one[3]:
            return *statements[:at], (*one[:3], (other,)), *statements[at + 2:]
    return statements


class Runner:
    """Works out a parsed program. A `reading` other than "" is a misreading, for the rules:

    - "other end": `TO` stops before its end, and `range` includes it;
    - "toward zero": `int( )` and `//` chop;
    - "strict": `>=` is read as `>`, and `<=` as `<`;
    - "loose": `>` is read as `>=`, and `<` as `<=`;
    - "downward": a loop whose start is past its end counts down;
    - "old boxes": inside a loop, every box is read as it was before the loop;
    - "full sort": the lists and the arrays are sorted before the last line prints;
    - "else if": the second of two neighbouring `IF`s is read as `ELSE IF`;
    - "last true": of `IF … ELSE IF …`, the last true branch runs, not the first;
    - "other tail": `S[n:]` is read by the rule of the other language;
    - "other middle": `S[a:b]` is read by the rule of the other language;
    - "fixed boxes": a `WHILE` changes no box.
    """

    def __init__(self, program, inputs, reading=""):
        self.statements, self.functions, loops = program
        self.inputs, self.reading = list(inputs), reading
        self.names, self.boxes, self.old_boxes, self.printed = {}, {}, None, []
        self.passes, self.ends_hit, self.sizes = [0] * loops, {}, []
        self.counts, self.truths = [[] for _ in range(loops)], []
        self.calls = self.depth = self.whiles = 0

    def run(self):
        """The result: a dict with

        `printed` (the values of the line), `line` (as it is printed), `names` (name -> last value),
        `passes` (of each loop), `counts` (what each counted loop counted), `truths` (whether each
        `if` was true, in turn), `ends_hit` (loop -> whether it reached its end exactly), `sizes`
        (what `abs` was given) and `unread` (the input that is left).
        """
        self.execute(joined(self.statements) if self.reading == "else if" else self.statements)
        line = " ".join(map(written, self.printed))
        if not line or line != " ".join(line.split()):
            raise Fault("the line is empty, or its spaces cannot be seen")
        return {"printed": self.printed, "line": line, "names": self.names, "passes": self.passes,
                "counts": self.counts, "truths": self.truths, "ends_hit": self.ends_hit,
                "sizes": self.sizes, "unread": self.inputs}

    def next_input(self):
        if not self.inputs:
            raise Fault("there is no more input")
        return self.inputs.pop(0)

    def one_pass(self, number):
        self.passes[number] += 1
        if sum(self.passes) > MOST_PASSES:
            raise Fault("too many passes")

    def execute(self, statements):
        for kind, *parts in statements:
            getattr(self, f"do_{kind}")(*parts)

    def do_output(self, trees):
        if self.reading == "full sort":
            self.sort_all()
        self.printed = [of_kind((*NUMBERS, str), self.value(tree, self.names)) for tree in trees]

    def sort_all(self):
        """Sort every list, and every array with one position."""
        for items in self.names.values():
            if isinstance(items, list):
                items.sort()
        for name in dict.fromkeys(place[0] for place in self.boxes if len(place) == 2):
            places_of_name = sorted(place for place in self.boxes if place[0] == name)
            numbers = sorted(self.boxes[place] for place in places_of_name)
            self.boxes.update(zip(places_of_name, numbers))

    def do_set(self, target, tree):
        value, kind = self.value(tree, self.names), target[0]
        if kind == "name":
            self.names[target[1]] = value
        elif kind == "box":
            position = self.position(target, self.names)
            if not (self.whiles and self.reading == "fixed boxes"):
                self.boxes[position] = value
        else:
            items, at = self.place(target, self.names)
            of_kind(list, items)[at] = value

    def do_double(self, names, trees):
        values = [self.value(tree, self.names) for tree in trees]
        self.names.update((name, value) for (_, name), value in zip(names, values))

    def do_append(self, name, tree):
        of_kind(list, self.value(name, self.names)).append(self.value(tree, self.names))

    def do_if(self, test, body, other):
        true = self.test(test, self.names)
        self.truths.append(true)
        while true and self.reading == "last true" and only_if(other):
            _, test, later, other = other[0]
            body = later if self.test(test, self.names) else body
        self.execute(body if true else other)

    def do_while(self, number, test, body):
        self.whiles += 1
        while self.test(test, self.names):
            self.one_pass(number)
            self.execute(body)
        self.whiles -= 1

    def do_each(self, number, name, tree, body):
        items = of_kind((list, str), self.value(tree, self.names))
        size = len(items)
        for at in range(size):
            self.one_pass(number)
            self.names[name] = items[at]
            self.execute(body)
            if len(items) != size:
                raise ProgramError("a list grows inside the loop that goes through it")

    def do_count(self, number, name, bounds, included, body):
        start, end, step = (self.whole(tree, self.names) for tree in bounds)
        if step == 0:
            raise Fault("a step of 0")
        if self.reading == "downward" and start > end:
            step = -abs(step)
        if self.reading == "other end":
            included = not included
        self.ends_hit[number] = (end - start) % step == 0 and (end - start) // step >= 0
        outermost = self.reading == "old boxes" and self.old_boxes is None
        if outermost:
            self.old_boxes = dict(self.boxes)
        for count in range(start, end + (included if step > 0 else -included), step):
            self.one_pass(number)
            self.counts[number].append(count)
            self.names[name] = count
            self.execute(body)
        if outermost:
            self.old_boxes = None

    def test(self, tree, names):
        sign, *sides = tree
        if sign == "not":
            return not self.test(sides[0], names)
        if sign in ("and", "or"):
            return (all if sign == "and" else any)(self.test(side, names) for side in sides)
        with_zero = sign in ("==", "!=") and ("number", 0) in sides
        left, right = (self.compared(side, names, with_zero) for side in sides)
        return compare(READ_AS.get(self.reading, {}).get(sign, sign), left, right)

    def compared(self, tree, names, with_zero):
        """The value of a side of a comparison. Only next to `== 0` or `!= 0`, where all rules for
        remainders agree, may it be the remainder of a number below 0."""
        if with_zero and tree[0] == "%":
            left, right = (self.number(part, names) for part in tree[1:])
            return self.remainder(abs(left), right)
        return of_kind((*NUMBERS, str), self.value(tree, names))

    def number(self, tree, names):
        """The value of a tree that has to be a number."""
        return of_kind(NUMBERS, self.value(tree, names))

    def whole(self, tree, names):
        """The value of a tree that has to be a whole number: a bound or a position."""
        number = self.number(tree, names)
        if not isinstance(number, int):
            raise Fault("a fraction stands for a whole number")
        return number

    def position(self, tree, names):
        """Which box a tree names: the array and the positions."""
        return tree[1], *(self.whole(part, names) for part in tree[2])

    def place(self, tree, names):
        """The list, pair or text and the position in it that a tree names."""
        items = of_kind((list, tuple, str), self.value(tree[1], names))
        at = self.whole(tree[2], names)
        if not 0 <= at < len(items):
            raise Fault("a position outside the list or the text")
        return items, at

    def value(self, tree, names):
        """The value of a tree: a number, a text, a list or a pair."""
        kind = tree[0]
        if kind in ("number", "text"):
            return checked(tree[1])
        if kind == "name":
            if tree[1] not in names:
                raise Fault(f"{tree[1]} has no value yet")
            return names[tree[1]]
        if kind == "box":
            position = self.position(tree, names)
            boxes = self.boxes if self.old_boxes is None else self.old_boxes
            if position not in boxes:
                raise Fault(f"the box {position} has no value yet")
            return boxes[position]
        if kind == "item":
            items, at = self.place(tree, names)
            return items[at]
        if kind == "piece":
            return self.piece(tree, names)
        if kind == "list":
            return [self.value(part, names) for part in tree[1]]
        if kind == "pair":
            return tuple(self.value(part, names) for part in tree[1:])
        if kind == "len":
            return len(of_kind((list, str), self.value(tree[1], names)))
        if kind == "call":
            return self.call(tree[1], [self.value(part, names) for part in tree[2]])
        if kind in ("line", "word", "split", "given", "read"):
            return self.read(tree, names)
        values = [self.value(part, names) for part in tree[1:]]
        if kind in ("upper", "lower", "replace") or kind == "+" and isinstance(values[0], str):
            return checked(self.text(kind, [of_kind(str, value) for value in values]))
        return checked(self.arithmetic(kind, [of_kind(NUMBERS, value) for value in values]))

    def piece(self, tree, names):
        """A piece of a text, by the rules of the language: the pseudocode includes the end of
        `S[a:b]`, reads `S[n:]` as the last n characters, and has no piece outside the text."""
        _, language, text, *ends = tree
        text = of_kind(str, self.value(text, names))
        start, end = (end and self.whole(end, names) for end in ends)
        if self.reading == ("other tail" if end is None else "other middle") and start is not None:
            language = {"wdtpd": "python", "python": "wdtpd"}[language]
        if language == "python":
            return text[start:end]
        last = len(text) - (start is not None and end is not None)
        if any(side is not None and not 0 <= side <= last for side in (start, end)):
            raise Fault("a piece outside the text")
        if start is None:
            return text[:end]
        if end is None:
            return text[len(text) - start:]
        if end < start:
            raise Fault("a piece that ends before it starts")
        return text[start:end + 1]

    def read(self, tree, names):
        """What the program takes from the input."""
        kind = tree[0]
        if kind in ("line", "word"):
            return self.next_input()
        if kind == "split":
            return of_kind(str, self.value(tree[1], names)).split()
        if kind == "given":
            name, _, text = self.next_input().partition(" = ")
            if name != tree[1]:
                raise ProgramError(f"the question gives {name}, the program takes {tree[1]}")
            if LETTER.fullmatch(name):
                return self.word(text, r'"[A-Z]{1,15}"').strip('"')
        else:
            text = of_kind(str, self.value(tree[1], names))
        if not NUMBER.fullmatch(text):
            raise ProgramError(f"the input {text!r} is not a whole number")
        return checked(int(text))

    def word(self, text, pattern):
        """The text of the input, when it is one word."""
        if not re.fullmatch(pattern, text):
            raise ProgramError(f"the input {text!r} is not a word")
        return text

    def text(self, kind, texts):
        """The text that `+` or a method makes."""
        if kind == "+":
            return "".join(texts)
        return getattr(texts[0], kind)(*texts[1:])

    def arithmetic(self, kind, numbers):
        """The number that `abs`, `int`, a root or an operator makes."""
        if kind == "abs":
            self.sizes.append(numbers[0])
            return abs(numbers[0])
        if kind in ("int", "floor"):
            return (math.trunc if self.reading == "toward zero" else math.floor)(numbers[0])
        if kind == "sqrt":
            if numbers[0] < 0:
                raise Fault("the root of a number below 0")
            return math.sqrt(numbers[0])
        left, right = numbers
        if kind == "%":
            return self.remainder(left, right)
        if kind == "/":
            if right == 0 or float in map(type, numbers):
                raise Fault("division by 0, or of a root")
            return Fraction(left) / right
        if kind == "^":
            if not isinstance(left, int):
                raise Fault("the power of a fraction")
            return left ** right
        return {"+": left + right, "-": left - right, "*": left * right}[kind]

    def remainder(self, left, right):
        if right == 0:
            raise Fault("division by 0")
        if left < 0 or right < 0 or not isinstance(left, int) or not isinstance(right, int):
            raise Fault("% with a fraction or a number below 0")
        return left % right

    def call(self, name, arguments):
        """The value of a call of the defined function; it has its own names."""
        self.calls += 1
        self.depth += 1
        if self.calls > MOST_CALLS or self.depth > DEEPEST:
            raise Fault("too many calls")
        own, body = self.functions[name]
        value = self.returned(body, dict(zip(own, arguments)))
        self.depth -= 1
        if value is None:
            raise ProgramError(f"{name} ends without a value")
        return value

    def returned(self, body, names):
        """The value that a part of a function returns, or None when it does not return."""
        for kind, *parts in body:
            if kind == "return":
                return self.value(parts[0], names)
            value = self.returned(parts[1] if self.test(parts[0], names) else parts[2], names)
            if value is not None:
                return value
        return None


@lru_cache(maxsize=256)
def run_text(text, language, given, reading=""):
    """The run of a program, or None when it is not clean. It is kept, for each rule to read."""
    program, form = parse_program(text, language)
    inputs = given.split("\n" if language == "python" else ", ") if given else []
    if form and not all(map(LINES[form].fullmatch, inputs)):
        raise ProgramError(f"the input {given!r} has another form than the program reads")
    try:
        return Runner(program, inputs, reading).run()
    except Fault:
        return None
