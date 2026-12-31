"""Search trees, heaps, and stack or queue commands: `bst`, `heap` and `commands`.

A tree node is a list [key, left, right]; an empty place is None. A heap is a plain list, with the
root first.
"""

import re

from expressions import (check_shape, draw_distinct, fill, first_valid, holds, in_range, retry,
                         scan_numbers, slots_of, unique, valid_fixtures, whole_number)

ORDINALS = {1: "first", 2: "second", 3: "third", 4: "fourth"}


# ---- word lists: an entry is a word, or a pair [word, letter]

def entry_values(entry):
    """The slot values an entry of the word list stands for."""
    if isinstance(entry, str):
        return {"word": entry}
    return {"word": entry[0], "letter": entry[1]}


def well_shaped(entry, pairs):
    """True for a word in capitals or, when pairs are due, for [word, one capital letter]."""
    parts = entry if isinstance(entry, (list, tuple)) else [entry]
    return (isinstance(entry, str) != pairs and len(parts) == 1 + pairs
            and all(isinstance(part, str) for part in parts)
            and re.fullmatch(r"[A-Z]{1,20}", parts[0]) is not None
            and all(re.fullmatch(r"[A-Z]", part) for part in parts[1:]))


def check_words(family, params, pairs):
    """Problems with the word list: the shape of an entry, or no entry that can be used."""
    entries = params["words"]
    if not isinstance(entries, list) or not all(well_shaped(entry, pairs) for entry in entries):
        shape = "a pair of a word and a letter" if pairs else "a word"
        return [f"every entry of words must be {shape}, in capital letters"]
    if not any(holds(family, entry_values(entry), params) for entry in entries):
        return ["no entry of words keeps the rules and has an answer"]
    return []


def check_answer(family, example, params):
    """A problem when the example has no answer."""
    return [] if family.answer(example, params) is not None else ["the example has no answer"]


def word_in_list(values, params):
    """The word (with its letter, when both vary) is on the list, in capital letters only."""
    return (values in [entry_values(entry) for entry in params["words"]]
            and re.fullmatch(r"[A-Z]{1,20}", values["word"]) is not None)


def draw_entry(family, draw, params):
    """An entry of the word list that passes the item's rules."""
    return retry(lambda: entry_values(draw.pick(params["words"])),
                 lambda values: holds(family, values, params), 100)


def word_fixtures(family, params):
    """The shortest and the longest valid words."""
    entries = [entry_values(entry) for entry in params["words"]]
    entries.sort(key=lambda values: (len(values["word"]), sorted(values.items())))
    accept = lambda values: holds(family, values, params)
    return unique(first_valid(entries, accept) + first_valid(entries[::-1], accept))


# ---- search trees

def insert(root, key):
    """The tree with one more key; an equal key goes left."""
    node = [key, None, None]
    if root is None:
        return node
    at = root
    while True:
        side = 1 if key <= at[0] else 2
        if at[side] is None:
            at[side] = node
            return root
        at = at[side]


def build(keys):
    """The search tree of the keys, inserted in order."""
    root = None
    for key in keys:
        root = insert(root, key)
    return root


def delete(root, key):
    """The tree without the first node found that holds the key."""
    if root is None:
        return None
    if key != root[0]:
        side = 1 if key < root[0] else 2
        root[side] = delete(root[side], key)
        return root
    _, left, right = root
    if left is None:
        return right
    last = left
    while last[2] is not None:
        last = last[2]
    last[2] = right
    return left


def find(root, key):
    """The first node on the search path that holds the key, or None."""
    while root is not None and root[0] != key:
        root = root[1] if key < root[0] else root[2]
    return root


def nodes(root, depth=0):
    """Every node with its depth, in preorder."""
    if root is None:
        return []
    return [(root, depth), *nodes(root[1], depth + 1), *nodes(root[2], depth + 1)]


def external_depths(root, depth=0):
    """The depth of every empty place where a node could hang."""
    if root is None:
        return [depth]
    return external_depths(root[1], depth + 1) + external_depths(root[2], depth + 1)


def postorder(root):
    """The keys, left subtree first and node last."""
    return "" if root is None else postorder(root[1]) + postorder(root[2]) + root[0]


def nth_depth(word, letter, nth):
    """The depth at which the nth copy of a letter was inserted, or None."""
    places = [at for at, found in enumerate(word) if found == letter]
    if len(places) < nth:
        return None
    node, depth = build(word[:places[nth - 1]]), 0
    while node is not None:
        node = node[1] if letter <= node[0] else node[2]
        depth += 1
    return str(depth)


ASKED = {
    "internal_path": lambda tree: str(sum(depth for _, depth in nodes(tree))),
    "external_path": lambda tree: str(sum(external_depths(tree))),
    "leaves": lambda tree: str(sum(node[1] is node[2] is None for node, _ in nodes(tree))),
    "preorder": lambda tree: "".join(node[0] for node, _ in nodes(tree)),
    "postorder": postorder,
}

# How a statement may ask for each quantity: of the built tree, then of the tree after a deletion.
BST_WORDING = {
    "internal_path": (("What is its internal path length?",),
                      ("What is the internal path length of the new tree?",)),
    "external_path": (("What is its **external path length**?",),
                      ("What is the **external path length** of the new tree?",)),
    "leaves": (("How many leaves does it have?",), ("How many leaves does the new tree have?",)),
    "preorder": (("Write its **preorder** traversal.", "Give the **preorder** traversal of the tree."),
                 ("Write the **preorder** traversal of the new tree.",)),
    "postorder": (("Write its **postorder** traversal.", "Give the **postorder** traversal of the tree."),
                  ("Write the **postorder** traversal of the new tree.",)),
}


def deleted_letter(values, params):
    """The letter the question deletes."""
    return fill(params["delete"], values)


def deleted_once(values, params):
    """The deleted letter occurs once in the word."""
    return values["word"].count(deleted_letter(values, params)) == 1


def deleted_has_two_children(values, params):
    """The node of the deleted letter has a left and a right child."""
    node = find(build(values["word"]), deleted_letter(values, params))
    return node is not None and node[1] is not None and node[2] is not None


class bst:
    """A question about the search tree of a word, before or after one deletion."""

    INVARIANTS = {
        "word_in_list": word_in_list,
        "letter_three_times": lambda values, params: values["word"].count(values["letter"]) == 3,
        "deleted_once": deleted_once,
        "deleted_has_two_children": deleted_has_two_children,
        "answer_not_the_word": lambda values, params: bst.answer(values, params) != values["word"],
    }

    def sample(draw, params):
        """A word from the list, with its letter when both vary."""
        return draw_entry(bst, draw, params)

    def answer(values, params):
        """The quantity `params["ask"]` names."""
        word = values["word"]
        if params["ask"] == "letter_depth":
            return nth_depth(word, fill(params["letter"], values), params["nth"])
        tree = build(word)
        if "delete" in params:
            if not deleted_once(values, params):
                return None
            tree = delete(tree, deleted_letter(values, params))
        return ASKED[params["ask"]](tree)

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        slots = ["word", *slots_of([params.get("delete", ""), params.get("letter", "")])]
        problems = check_shape(bst, example, params, slots, ("words", "ask"), ("delete", "letter", "nth"))
        if problems:
            return problems
        word = example["word"]
        openings = (
            f"Build a binary search tree by inserting the letters of `{word}`, in order.",
            f"Build a binary search tree from the letters of `{word}`, inserted one at a time in that "
            "order, by ACSL's rules (a letter equal to one already in the tree goes to the **left**).")
        if params["ask"] == "letter_depth":
            if "delete" in params or "letter" not in params or params.get("nth") not in ORDINALS:
                return [*problems, "letter_depth needs letter and nth, and no delete"]
            letter = fill(params["letter"], example)
            questions = (f"What is the depth of the **{ORDINALS[params['nth']]}** `{letter}` "
                         "that was inserted?",)
        elif params["ask"] in BST_WORDING:
            if "letter" in params or "nth" in params:
                problems.append("letter and nth belong to letter_depth only")
            questions = BST_WORDING[params["ask"]]["delete" in params]
        else:
            return [*problems, f"unknown ask {params['ask']}"]
        middle = [f"Then delete `{deleted_letter(example, params)}` by ACSL's rule."] \
            if "delete" in params else []
        shown = [line for line in statement_md.strip().split("\n") if line]
        if shown not in [[opening, *middle, question] for opening in openings for question in questions]:
            problems.append("the statement does not ask what the params say")
        return (problems or check_words(bst, params, "letter" in slots)
                or check_answer(bst, example, params))

    def boundaries(params):
        """The shortest and the longest valid words."""
        return word_fixtures(bst, params)


# ---- heaps

def belongs_above(order, key, other):
    """True when the key must be nearer the root than the other."""
    return key < other if order == "min" else key > other


def heap_insert(heap, key, order):
    """Add a key in the next free place and move it up; the number of swaps."""
    heap.append(key)
    at, swaps = len(heap) - 1, 0
    while at > 0 and belongs_above(order, heap[at], heap[(at - 1) // 2]):
        parent = (at - 1) // 2
        heap[at], heap[parent] = heap[parent], heap[at]
        at, swaps = parent, swaps + 1
    return swaps


def heap_remove_root(heap):
    """Remove a min-heap's root; True when two equal children were ever a possible swap."""
    last = heap.pop()
    tied = False
    if not heap:
        return tied
    heap[0], at = last, 0
    while True:
        children = [child for child in (2 * at + 1, 2 * at + 2) if child < len(heap)]
        if not children:
            return tied
        child = min(children, key=lambda place: heap[place])
        if not heap[at] > heap[child]:
            return tied
        tied = tied or (len(children) == 2 and heap[children[0]] == heap[children[1]])
        heap[at], heap[child] = heap[child], heap[at]
        at = child


def heap_items(values, params):
    """The items in the order they are inserted: letters of the word, or numbers."""
    if "words" in params:
        return list(values["word"])
    return [whole_number(fill(item, values)) for item in params["items"]]


def run_heap(values, params):
    """The final heap, the number of swaps on insertion, and whether a removal met a tie."""
    heap, swaps, tied = [], 0, False
    for item in heap_items(values, params):
        swaps += heap_insert(heap, item, params["order"])
    if params["remove_root"]:
        tied = heap_remove_root(heap)
    return heap, swaps, tied


def bottom_row(heap):
    """The items of the last row, left to right."""
    start = 1
    while 2 * start <= len(heap):
        start *= 2
    return heap[start - 1:]


def distinct_numbers(values, params):
    """All numbers, fixed and drawn, are different and from 1 to 60."""
    items = heap_items(values, params)
    return (None not in items and len(dict.fromkeys(items)) == len(items)
            and all(1 <= item <= 60 for item in items))


class heap:
    """The bottom row of a heap, or the position of one item."""

    INVARIANTS = {
        "word_in_list": word_in_list,
        "some_swap": lambda values, params: run_heap(values, params)[1] > 0,
        "bottom_row_of_two": lambda values, params: len(bottom_row(run_heap(values, params)[0])) >= 2,
        "no_equal_children": lambda values, params: not run_heap(values, params)[2],
        "distinct_numbers": distinct_numbers,
    }

    def pool(params):
        """The numbers a slot may hold, from 1 to 60 without the fixed ones."""
        return [str(number) for number in range(1, 61) if str(number) not in params["items"]]

    def sample(draw, params):
        """A word from the list, or different numbers from 1 to 60."""
        if "words" in params:
            return draw_entry(heap, draw, params)
        names = slots_of(params["items"])
        return dict(zip(names, draw_distinct(draw, heap.pool(params), len(names))))

    def answer(values, params):
        """The bottom row run together, or the position of the item asked about."""
        items = heap_items(values, params)
        if not items or None in items:
            return None
        final, _, tied = run_heap(values, params)
        if params["ask"] == "bottom_row":
            return None if tied or not final else "".join(bottom_row(final))
        sought = whole_number(params["find"])
        return str(final.index(sought) + 1) if final.count(sought) == 1 else None

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        words = "words" in params
        slots = ["word"] if words else slots_of(params.get("items", []))
        problems = check_shape(heap, example, params, slots,
                               ("order", "remove_root", "ask", "words" if words else "items"), ("find",))
        if problems:
            return problems
        if params["order"] not in ("min", "max") or params["ask"] not in ("bottom_row", "position"):
            return ["order must be min or max, and ask must be bottom_row or position"]
        if params["remove_root"] and params["order"] != "min":
            problems.append("the removal rule is for a min-heap")
        if (params["ask"] == "position") != ("find" in params) or words == ("find" in params):
            return [*problems, "a position is asked of numbers, with find; a bottom row of a word"]
        if words:
            start = f"The letters of `{example['word']}` are inserted, in order, into an empty "
        else:
            shown = [f"`{fill(item, example)}`" for item in params["items"]]
            start = (f"The numbers {', '.join(shown[:-1])} and {shown[-1]} are inserted, in that order, "
                     "into an empty ")
        openings = [f"{start}{params['order']}-heap.", f"{start}**{params['order']}-heap**."]
        middle = ["Then the root is removed by ACSL's rule."] if params["remove_root"] else []
        if params["ask"] == "bottom_row":
            which = "new heap" if params["remove_root"] else "heap"
            asked = [f"Write the **bottom row** of the {which}, from left to right."]
        else:
            asked = ["Number the positions row by row, from left to right, with the root at position 1.",
                     f"At what position is `{params['find']}`?"]
        shown = [line for line in statement_md.strip().split("\n") if line]
        if shown not in [[opening, *middle, *asked] for opening in openings]:
            problems.append("the statement does not ask what the params say")
        if words:
            problems = problems or check_words(heap, params, False)
        elif len(slots) > len(heap.pool(params)):
            problems.append("there are more slots than numbers from 1 to 60")
        return problems or check_answer(heap, example, params)

    def boundaries(params):
        """The shortest and longest words; or numbers rising from 1, and falling from 60."""
        if "words" in params:
            return word_fixtures(heap, params)
        names, pool = slots_of(params["items"]), heap.pool(params)
        return valid_fixtures(heap, params, names,
                              [dict(zip(names, pool)), dict(zip(names, pool[::-1]))])


# ---- commands on a stack or a queue

PUSH = re.compile(r"PUSH\((.{1,20})\)")
POP = re.compile(r"([A-Z]) = POP\(\)")
NIL = "NIL"


def assigned_names(params):
    """The names the commands give to popped values."""
    return [match.group(1) for line in params["commands"] if (match := POP.fullmatch(line))]


def check_commands(params):
    """Problems with the lines: an unknown form, or a name used before it has a value."""
    names, known, problems = assigned_names(params), [], []
    for line in params["commands"]:
        if match := POP.fullmatch(line):
            if match.group(1) in known:
                problems.append(f"the name {match.group(1)} is assigned twice")
            known.append(match.group(1))
            continue
        match = PUSH.fullmatch(line)
        if match is None:
            problems.append(f"{line} is not a PUSH or a POP")
            continue
        used = re.findall(r"[A-Z]", match.group(1))
        # A letter alone that no command assigns is pushed as itself; any other letter is a name.
        if len(match.group(1)) == 1 and match.group(1) not in names:
            used = []
        problems += [f"{name} is used before it is assigned" for name in used if name not in known]
    if params["ask"] not in names:
        problems.append(f"no command assigns {params['ask']}")
    return problems


def letter_pool(params):
    """The letters a slot may hold: all but the names."""
    names = assigned_names(params)
    return [letter for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if letter not in names]


def pushed_value(text, known, names):
    """The value of the text inside PUSH( ), or None when it has none."""
    def term(part):
        if part in names:
            return known.get(part)
        if re.fullmatch(r"[A-Z]", part):
            return part
        return whole_number(part)

    parts = text.split(" ")
    if len(parts) == 1:
        return term(text)
    if len(parts) != 3 or parts[1] not in ("+", "-", "*"):
        return None
    left, right = term(parts[0]), term(parts[2])
    if not isinstance(left, int) or not isinstance(right, int):
        return None
    return {"+": left + right, "-": left - right, "*": left * right}[parts[1]]


def run_commands(values, params):
    """The final value of every name, and the list of pushed values; None when a line is undefined."""
    names = assigned_names(params)
    held, known, pushed = [], {}, []
    for line in params["commands"]:
        if match := POP.fullmatch(line):
            at = -1 if params["structure"] == "stack" else 0
            known[match.group(1)] = held.pop(at) if held else NIL
            continue
        match = PUSH.fullmatch(fill(line, values))
        value = pushed_value(match.group(1), known, names) if match else None
        if value is None:
            return None
        held.append(value)
        pushed.append(value)
    return known, pushed


def pushed_rule(test):
    """A rule: the commands are defined, and every pushed value passes the test."""
    def rule(values, params):
        result = run_commands(values, params)
        return result is not None and all(isinstance(value, int) and test(value) for value in result[1])
    return rule


def distinct_pushed(values, params):
    """The drawn values are all different."""
    return len(dict.fromkeys(values.values())) == len(values)


def letters_are_not_names(values, params):
    """Each drawn letter is one capital letter that no command assigns or uses as a name."""
    names = assigned_names(params)
    return all(re.fullmatch(r"[A-Z]", values[name]) and values[name] not in names
               for name in params["letters"])


class commands:
    """The value of a name after PUSH and POP commands."""

    INVARIANTS = {
        "in_range": in_range,
        "distinct_pushed": distinct_pushed,
        "letters_are_not_names": letters_are_not_names,
        "no_negative_pushed": pushed_rule(lambda value: value >= 0),
        "below_100": pushed_rule(lambda value: value < 100),
    }

    def sample(draw, params):
        """Numbers from their ranges, or different letters that are not names."""
        names, pool = params.get("letters", []), letter_pool(params)

        def make():
            numbers = {name: str(low + draw.below(high - low + 1))
                       for name, (low, high) in params.get("ranges", {}).items()}
            return {**numbers, **dict(zip(names, draw_distinct(draw, pool, len(names))))}

        return retry(make, lambda values: holds(commands, values, params), 500)

    def answer(values, params):
        """The value of the name asked about; `NIL` when its POP found nothing."""
        result = run_commands(values, params)
        if result is None or params["ask"] not in result[0]:
            return None
        return str(result[0][params["ask"]])

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        slots = slots_of(params.get("commands", []))
        problems = check_shape(commands, example, params, slots, ("structure", "commands", "ask"),
                               ("ranges", "letters"))
        if problems:
            return problems
        kinds = [*params.get("ranges", {}), *params.get("letters", [])]
        if sorted(kinds) != sorted(slots):
            problems.append("each slot must be in exactly one of ranges and letters")
        if params["structure"] not in ("stack", "queue"):
            problems.append("structure must be stack or queue")
        if len(params.get("letters", [])) > len(letter_pool(params)):
            problems.append("there are more letter slots than letters")
        problems += check_commands(params)
        block = "\n".join(fill(line, example) for line in params["commands"])
        expected = (f"The following commands are carried out on an empty **{params['structure']}**.\n\n"
                    f"```text\n{block}\n```\n\nWhat is the value of `{params['ask']}`?")
        if statement_md.strip() != expected:
            problems.append("the statement does not show the commands and the question of the params")
        return problems or check_answer(commands, example, params)

    def boundaries(params):
        """The first valid values from the low end and from the high end."""
        names, pool, found = params.get("letters", []), letter_pool(params), []
        if len(names) > len(pool):
            return []
        for downward, order in ((False, pool), (True, pool[::-1])):
            space = scan_numbers(params.get("ranges", {}), downward, dict(zip(names, order)))
            found += first_valid(space, lambda values: holds(commands, values, params))
        return unique(found)
