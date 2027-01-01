"""A second method for every short answer of ACSL Units 04, 09 and 12 that has variants (plan
sav-002 Part 3).

`solve(statement)` reads the question from the statement's own text and works the answer out, so a
wrong binding disagrees as surely as a wrong generator. Nothing here is taken from
`acsl/variants/`: an expression is reduced in place, a search tree is split by its first key, a heap
insertion slides a sorted path, and a graph question is settled by trying vertex sequences or edge
subsets.
"""

from __future__ import annotations

import re
from bisect import bisect_right
from collections import deque
from decimal import Decimal
from fractions import Fraction
from itertools import combinations, pairwise, permutations, product

SOLVERS: list[tuple[re.Pattern, object]] = []


def question(pattern: str):
    """Register a solver for the statements that hold `pattern`; it gets the match."""
    def register(function):
        SOLVERS.append((re.compile(pattern, re.DOTALL), function))
        return function
    return register


def solve(statement: str) -> str:
    found = [(function, match) for pattern, function in SOLVERS
             if (match := pattern.search(statement))]
    assert len(found) == 1, f"{len(found)} solvers read {statement!r}"
    function, match = found[0]
    return function(match)


# --- Unit 04: expressions -------------------------------------------------------------------------

LEVELS = (("↑",), ("*", "/"), ("+", "-"))
OPERATORS = "↑*/+-"


def reduce_expression(notation: str, tokens: list, combine):
    """The expression with `combine(operator, left, right)` applied until one value is left. An
    operator is a plain string of OPERATORS, and an operand is anything else."""
    items = list(tokens)

    def is_operator(at: int) -> bool:
        return isinstance(items[at], str) and items[at] in OPERATORS

    if notation == "infix":
        while "(" in items:  # an innermost bracket first
            close = items.index(")")
            start = close - 1
            while items[start] != "(":
                start -= 1
            items[start:close + 1] = [reduce_expression("infix", items[start + 1:close], combine)]
        for level in LEVELS:
            at = 1
            while at < len(items):
                if items[at] in level:
                    items[at - 1:at + 2] = [combine(items[at], items[at - 1], items[at + 1])]
                else:
                    at += 2
    else:
        shift = {"prefix": 0, "postfix": 2}[notation]  # where a triple has its operator
        while len(items) > 1:
            at = next(i for i in range(len(items) - 2)
                      if [is_operator(i + k) for k in range(3)] == [k == shift for k in range(3)])
            triple = items[at:at + 3]
            items[at:at + 3] = [combine(triple.pop(shift), *triple)]
    value, = items
    return value


def expression_tokens(text: str) -> list[str]:
    return text.replace("(", "( ").replace(")", " )").split()


def expression_steps(notation: str, tokens: list[str]) -> list[tuple]:
    """`(operator, left, right, value)` of each step, exactly. Raises ZeroDivisionError."""
    steps = []

    def work(operator, left, right):
        value = {"+": lambda: left + right, "-": lambda: left - right, "*": lambda: left * right,
                 "/": lambda: left / right, "↑": lambda: left ** int(right)}[operator]()
        steps.append((operator, left, right, value))
        return value

    operands = [token if token in OPERATORS or token in "()" else Fraction(token)
                for token in tokens]
    reduce_expression(notation, operands, work)
    return steps


def decimal_places(value: Fraction) -> int | None:
    """How many decimal places write the value exactly, or None when none do."""
    return next((n for n in range(40) if (value * 10 ** n).denominator == 1), None)


def as_answer(value: Fraction) -> str:
    if value.denominator == 1:
        return str(value.numerator)
    places = decimal_places(value)
    assert places is not None, value
    return format(Decimal(int(value * 10 ** places)).scaleb(-places), "f")


def shown_expression(statement: str) -> tuple[str, list[str]]:
    """The notation and the tokens a statement shows, its letters replaced by the values it gives."""
    notation, text = re.search(r"the (infix|prefix|postfix) expression `([^`]+)`", statement).groups()
    given = dict(re.findall(r"([A-Z]) = (\d+)", statement))
    tokens = expression_tokens(text)
    return notation, [given.get(token, token) for token in tokens] if given else tokens


@question(r"^Evaluate the .*")
def evaluate(match) -> str:
    notation, tokens = shown_expression(match[0])
    keyboard = re.search(r"this is written `([^`]+)`", match[0])
    if keyboard:
        assert keyboard[1].replace("^", "↑").split() == tokens
    return as_answer(expression_steps(notation, tokens)[-1][3])


@question(r"^Write the \w+ expression `[^`]+` in (prefix|postfix)\.")
def convert(match) -> str:
    notation, tokens = shown_expression(match.string)

    def write(operator, left, right):
        # A tuple, so a written part is never taken for an operator.
        parts = {"prefix": (operator, *left, *right), "postfix": (*left, *right, operator)}
        return parts[match[1]]

    operands = [token if token in OPERATORS or token in "()" else (token,) for token in tokens]
    return " ".join(reduce_expression(notation, operands, write))


# --- Unit 09: stacks and queues -------------------------------------------------------------------


def run_commands(statement: str) -> tuple[dict, list]:
    """The value of each name after the commands, and every pushed value."""
    structure = re.search(r"empty \*\*(stack|queue)\*\*", statement)[1]
    held, names, pushed = deque(), {}, []

    def value(text: str):
        return int(text) if text.isdigit() else names.get(text, text)

    for line in re.search(r"```text\n(.*?)\n```", statement, re.DOTALL)[1].split("\n"):
        if line.startswith("PUSH"):
            first, *rest = line[len("PUSH("):-1].split(" ")
            item = value(first)
            if rest:
                other = value(rest[1])
                item = {"+": item + other, "-": item - other, "*": item * other}[rest[0]]
            held.append(item)
            pushed.append(item)
        else:
            name = line.removesuffix(" = POP()")
            assert re.fullmatch("[A-Z]", name), line
            names[name] = "NIL" if not held else held.pop() if structure == "stack" else held.popleft()
    return names, pushed


@question(r"carried out on an empty.*What is the value of `([A-Z])`\?")
def popped(match) -> str:
    return str(run_commands(match.string)[0][match[1]])


# --- Unit 09: binary search trees -----------------------------------------------------------------


def search_tree(keys: list[tuple[str, int]]):
    """`(key, left, right)`: the first key is the root, and the later ones that are not greater make
    the left subtree. A key is `(letter, how many keys came before it)`."""
    if not keys:
        return None
    root, *later = keys
    return (root, search_tree([key for key in later if key[0] <= root[0]]),
            search_tree([key for key in later if key[0] > root[0]]))


def word_tree(word: str):
    return search_tree([(letter, at) for at, letter in enumerate(word)])


def places(tree, depth: int = 0):
    """`(depth, node or None)` of every node and of every empty place."""
    yield depth, tree
    if tree is not None:
        yield from places(tree[1], depth + 1)
        yield from places(tree[2], depth + 1)


def joined(left, right):
    """What takes a deleted node's place: its left child, with its right subtree hung from that
    one's right-most node; or its only child."""
    if left is None or right is None:
        return left or right
    return (left[0], left[1], joined(left[2], right))


def without(tree, letter: str):
    if tree is None:
        return None
    key, left, right = tree
    if key[0] == letter:
        return joined(left, right)
    return (key, without(left, letter), without(right, letter))


def traversal(tree, order: str) -> str:
    if tree is None:
        return ""
    left, right = traversal(tree[1], order), traversal(tree[2], order)
    return tree[0][0] + left + right if order == "preorder" else left + right + tree[0][0]


@question(r"^Build a binary search tree .*")
def search_tree_question(match) -> str:
    text = match[0]
    word = re.search(r"the letters of `([A-Z]+)`", text)[1]
    tree = word_tree(word)
    deleted = re.search(r"Then delete `([A-Z])`", text)
    if deleted:
        assert word.count(deleted[1]) == 1, "which copy goes?"
        tree = without(tree, deleted[1])
    third = re.search(r"depth of the \*\*third\*\* `([A-Z])`", text)
    order = re.search(r"\*\*(preorder|postorder)\*\* traversal", text)
    nodes = [(depth, node) for depth, node in places(tree) if node is not None]
    if third:
        at = [i for i, letter in enumerate(word) if letter == third[1]][2]
        return str(next(depth for depth, node in nodes if node[0][1] == at))
    if order:
        return traversal(tree, order[1])
    if "How many leaves" in text:
        return str(sum(node[1] is None and node[2] is None for _depth, node in nodes))
    if "external path length" in text:
        return str(sum(depth for depth, node in places(tree) if node is None))
    assert "internal path length" in text
    return str(sum(depth for depth, _node in nodes))


# --- Unit 09: heaps -------------------------------------------------------------------------------


class Heap:
    """A min-heap in rows, position 1 at the top; a max-heap holds the numbers negated."""

    def __init__(self, items):
        self.items: list = []
        self.swaps = 0
        self.tied = False  # whether a removal had to choose between equal children
        for item in items:
            self._insert(item)

    def _insert(self, item) -> None:
        """The items from the root to the new place are in order; the new one slides in after its
        equals."""
        self.items.append(item)
        path = []
        position = len(self.items)
        while position:
            path.insert(0, position)
            position //= 2
        above = [self.items[p - 1] for p in path[:-1]]
        at = bisect_right(above, item)
        self.swaps += len(above) - at
        for p, value in zip(path, [*above[:at], item, *above[at:]], strict=True):
            self.items[p - 1] = value

    def remove_root(self) -> None:
        last = self.items.pop()
        hole = 1
        while True:
            children = [(self.items[p - 1], p) for p in (2 * hole, 2 * hole + 1)
                        if p <= len(self.items)]
            if not children or min(children)[0] >= last:
                break
            self.tied |= len(children) == 2 and children[0][0] == children[1][0]
            value, child = min(children)
            self.items[hole - 1] = value
            hole = child
        self.items[hole - 1] = last

    def bottom_row(self) -> list:
        first = 1
        while 2 * first <= len(self.items):
            first *= 2
        return self.items[first - 1:]


def letter_heap(statement: str) -> Heap:
    heap = Heap(re.search(r"The letters of `([A-Z]+)`", statement)[1])
    if "the root is removed" in statement:
        heap.remove_root()
    return heap


@question(r"into an empty min-heap.*\*\*bottom row\*\*")
def bottom_row(match) -> str:
    return "".join(letter_heap(match.string).bottom_row())


@question(r"^The numbers (.*?) are inserted.*empty \*\*max-heap\*\*.*At what position is `(\d+)`\?")
def heap_position(match) -> str:
    numbers = [-int(number) for number in re.findall(r"`(\d+)`", match[1])]
    return str(Heap(numbers).items.index(-int(match[2])) + 1)


# --- Unit 12: graphs ------------------------------------------------------------------------------


class Graph:
    """A graph as its statement shows it. `edges` are vertex pairs with a weight, 1 when none is
    shown; `joins` has both directions of an undirected edge."""

    def __init__(self, vertices: list[str], edges: list[str], directed: bool):
        self.vertices, self.directed = vertices, directed
        self.edges = [(edge[0], edge[1], int(edge[2:] or 1)) for edge in edges]
        self.joins = {(a, b): weight for a, b, weight in self.edges}
        if not directed:
            self.joins |= {(b, a): weight for a, b, weight in self.edges}

    def follows(self, route) -> bool:
        return all(step in self.joins for step in pairwise(route))

    def simple_paths(self, edges: int) -> list[str]:
        return ["".join(route) for route in permutations(self.vertices, edges + 1)
                if self.follows(route)]

    def cycles(self) -> list[str]:
        """Every cycle, from each of its vertices and in each direction it can be travelled."""
        shortest = 2 if self.directed else 3
        return ["".join(route) + route[0] for size in range(shortest, len(self.vertices) + 1)
                for route in permutations(self.vertices, size) if self.follows((*route, route[0]))]

    def walks(self, length: int, start: str, end: str | None = None) -> int:
        return sum(self.follows((start, *rest)) for rest in product(self.vertices, repeat=length)
                   if end in (None, rest[-1]))

    def pieces(self) -> int:
        """Connected components: each edge gives its two ends one label."""
        label = {vertex: vertex for vertex in self.vertices}
        for a, b, _weight in self.edges:
            old, new = label[a], label[b]
            label = {vertex: new if name == old else name for vertex, name in label.items()}
        return len(set(label.values()))

    def degree(self, vertex: str) -> int:
        return sum((a, b).count(vertex) for a, b, _weight in self.edges)

    def one_stroke(self) -> bool:
        """Whether some walk uses every edge once: all of them are tried."""
        def travels(at: str, left: frozenset) -> bool:
            return not left or any(
                travels(b if a == at else a, left - {(a, b)}) for a, b in left if at in (a, b))
        edges = frozenset((a, b) for a, b, _weight in self.edges)
        return any(travels(vertex, edges) for vertex in self.vertices)

    def spanning_trees(self) -> int:
        size = len(self.vertices) - 1
        return sum(Graph(self.vertices, [a + b for a, b, _weight in chosen], False).pieces() == 1
                   for chosen in combinations(self.edges, size))

    def routes(self, start: str, end: str) -> list[tuple[int, int]]:
        """`(total weight, number of edges)` of every simple path from start to end."""
        between = [vertex for vertex in self.vertices if vertex not in (start, end)]
        routes = [(start, *middle, end) for size in range(len(between) + 1)
                  for middle in permutations(between, size)]
        return [(sum(self.joins[step] for step in pairwise(route)),
                 len(route) - 1) for route in routes if self.follows(route)]


def names(text: str) -> list[str]:
    return text.split(", ")


def shown_graph(statement: str, *added: str) -> Graph:
    directed = re.match(r"An? \*\*directed\*\*", statement) is not None
    if "adjacency matrix" in statement:
        head, _rule, *rows = [[cell.strip(" *") for cell in line.strip("|").split("|")]
                              for line in statement.split("\n") if line.startswith("|")]
        assert [row[0] for row in rows] == head[1:]
        edges = [row[0] + to for row in rows for to, cell in zip(head[1:], row[1:], strict=True)
                 if cell == "1"]
        return Graph(head[1:], edges, directed)
    vertices, edges = re.search(r"has vertices `{(.*?)}` and edges `{(.*?)}`", statement).groups()
    return Graph(names(vertices), [*names(edges), *added], directed)


@question(r"\*\*simple paths of length (\d)\*\* that start at vertex `([A-Z])`")
def paths_from(match) -> str:
    paths = shown_graph(match.string).simple_paths(int(match[1]))
    return ", ".join(sorted(path for path in paths if path[0] == match[2]))


@question(r"\*\*simple paths\*\* from vertex `([A-Z])` to vertex `([A-Z])`, of any length")
def paths_between(match) -> str:
    graph = shown_graph(match.string)
    paths = [path for length in range(1, len(graph.vertices)) for path in graph.simple_paths(length)]
    return ", ".join(sorted(path for path in paths if path[0] + path[-1] == match[1] + match[2]))


@question(r"How many \*\*simple paths of length (\d)\*\* does the graph contain")
def path_count(match) -> str:
    return str(len(shown_graph(match.string).simple_paths(int(match[1]))))


@question(r"How many (?:different )?cycles does the graph contain\?(.*)")
def cycle_count(match) -> str:
    graph = shown_graph(match.string)
    found = [cycle for cycle in graph.cycles() if cycle[0] == min(cycle)]
    if "counts as **two** cycles" in match[1]:
        return str(len(found))
    assert "counted **once**" in match[1] or "Count each cycle **once**" in match[1]
    return str(len(found) if graph.directed else len({min(c, c[::-1]) for c in found}))


@question(r"(?:start and end at|passes through) vertex `([A-Z])`")
def cycle_list(match) -> str:
    found = sorted(cycle for cycle in shown_graph(match.string).cycles() if cycle[0] == match[1])
    named = re.search(r"so both `(\w+)` and `(\w+)` are on the list", match.string)
    assert named is None or set(named.groups()) <= set(found)
    return ", ".join(found)


@question(r"What is the degree of vertex `([A-Z])`\?")
def vertex_degree(match) -> str:
    return str(shown_graph(match.string).degree(match[1]))


@question(r"How many vertices have an \*\*odd\*\* degree\?")
def odd_vertices(match) -> str:
    graph = shown_graph(match.string)
    return str(sum(graph.degree(vertex) % 2 for vertex in graph.vertices))


@question(r"Is the graph traversable")
def traversable(match) -> str:
    return "YES" if shown_graph(match.string).one_stroke() else "NO"


@question(r"^A complete graph has (\d+) vertices\.\nHow many edges")
def complete_edges(match) -> str:
    return str(sum(1 for _pair in combinations(range(int(match[1])), 2)))


@question(r"^A forest .*It has (\d+) vertices and (\d+) edges in all\..*How many trees")
def forest_trees(match) -> str:
    """One such forest, built: a path with every edge, and single vertices."""
    vertices = [chr(0x4E00 + n) for n in range(int(match[1]))]
    edges = [vertices[n] + vertices[n + 1] for n in range(int(match[2]))]
    return str(Graph(vertices, edges, False).pieces())


@question(r"How many paths of length (\d) go from `([A-Z])` (?:back )?to `([A-Z])`\?")
def walks_between(match) -> str:
    return str(shown_graph(match.string).walks(int(match[1]), match[2], match[3]))


@question(r"How many paths of length (\d) \*\*start\*\* at vertex `([A-Z])`\?")
def walks_from(match) -> str:
    return str(shown_graph(match.string).walks(int(match[1]), match[2]))


@question(r"How many paths from `([A-Z])` to `([A-Z])` have length 2, 3 or 4\?")
def walks_of_three_lengths(match) -> str:
    graph = shown_graph(match.string)
    return str(sum(graph.walks(length, match[1], match[2]) for length in (2, 3, 4)))


@question(r"two edges, `(\w\w)` and `(\w\w)`, are added\..*"
          r"How many \*\*more\*\* paths of length (\d) start at vertex `([A-Z])`")
def more_walks(match) -> str:
    before, after = shown_graph(match.string), shown_graph(match.string, match[1], match[2])
    return str(after.walks(int(match[3]), match[4]) - before.walks(int(match[3]), match[4]))


@question(r"How many connected components does the graph have\?")
def component_count(match) -> str:
    return str(shown_graph(match.string).pieces())


@question(r"What is the smallest total weight of a path from `([A-Z])` to `([A-Z])`\?")
def smallest_weight(match) -> str:
    return str(min(shown_graph(match.string).routes(match[1], match[2]))[0])


@question(r"How many different spanning trees does it have\?")
def spanning_tree_count(match) -> str:
    return str(shown_graph(match.string).spanning_trees())


def shown_options(statement: str) -> dict[str, list[str]]:
    return {label: names(edges)
            for label, edges in re.findall(r"- \*\*\(([A-Z])\)\*\* `{(.*?)}`", statement)}


def is_dag(edges: list[str]) -> bool:
    """Whether some order of the vertices has every edge going forward."""
    return any(all(order.index(a) < order.index(b) for a, b in edges)
               for order in permutations(sorted(set("".join(edges)))))


@question(r"Which options are DAGs")
def dag_options(match) -> str:
    options = shown_options(match.string)
    return ", ".join(label for label, edges in options.items() if is_dag(edges)) or "NONE"
