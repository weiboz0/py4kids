"""Questions about small graphs. Each family is one kind of question.

`params["edges"]` lists the edges in the order shown: a fixed edge such as "AB", or a slot such as
"{e1}". `params["directed"]` and `params["vertices"]` give the rest of the graph. A graph shown as a
matrix has `params["cells"]` instead. With `weights`, `sample` picks the answer first.
"""

import itertools
import re
from fractions import Fraction

from expressions import (check_shape, draw_distinct, fill, first_valid, holds, in_range, retry, slots_of,
                         unique, valid_fixtures, whole_number)

FREE_TRIES, AIMED_TRIES = 300, 4000
GRAPH = ("directed", "vertices", "edges")


# ---- reading the graph

def shown_edges(values, params):
    """The edges as written in the question."""
    if "cells" in params:
        names = params["vertices"]
        return [names[i] + names[j] for i, row in enumerate(params["cells"])
                for j, cell in enumerate(row) if fill(cell, values) == "1"]
    return [fill(edge, values) for edge in params["edges"]]


def fixed_edges(params):
    """The edges that never change."""
    return [edge for edge in params["edges"] if not slots_of(edge)]


def well_formed(values, params):
    """Each edge joins two vertices of the graph, in alphabetical order when undirected; no new loops."""
    names, fixed = params["vertices"], fixed_edges(params)
    for edge in shown_edges(values, params):
        if len(edge) != 2 or edge[0] not in names or edge[1] not in names:
            return False
        if edge not in fixed and (edge[0] == edge[1] or (not params["directed"] and edge[0] > edge[1])):
            return False
    return True


def distinct(values, params):
    """No edge is written twice."""
    edges = shown_edges(values, params)
    return len(dict.fromkeys(edges)) == len(edges)


def readable(values, params):
    """The graph can be read without doubt."""
    return "cells" in params or (well_formed(values, params) and distinct(values, params))


def next_vertices(edges, vertices, directed):
    """For each vertex, where one edge can lead, in alphabetical order."""
    leads = {vertex: [] for vertex in vertices}
    for start, end in edges:
        leads[start].append(end)
        if not directed and start != end:
            leads[end].append(start)
    return {vertex: sorted(ends) for vertex, ends in leads.items()}


def graph_of(values, params):
    """The adjacency lists of the question's graph."""
    return next_vertices(shown_edges(values, params), params["vertices"], params["directed"])


def reached(leads, start):
    """The vertices that can be reached from a start, itself included, in the order found."""
    found = [start]
    for vertex in found:
        found += [end for end in dict.fromkeys(leads[vertex]) if end not in found]
    return found


def pieces(leads):
    """The connected pieces of an undirected graph, as lists of vertices."""
    parts, seen = [], []
    for vertex in leads:
        if vertex not in seen:
            parts.append(reached(leads, vertex))
            seen += parts[-1]
    return parts


def cycles_from(leads, start, allowed):
    """The cycles from a start through allowed vertices, written out, once for each direction."""
    found = []

    def extend(path):
        for end in leads[path[-1]]:
            if end == start and len(path) >= 2:
                found.append(path + start)
            elif end in allowed and end not in path:
                extend(path + end)

    extend(start)
    return found


def all_cycles(values, params):
    """Every cycle from its first vertex in the alphabet; an undirected one in both directions."""
    leads = graph_of(values, params)
    names = sorted(params["vertices"])
    found = [cycle for at, start in enumerate(names)
             for cycle in cycles_from(leads, start, names[at + 1:])]
    # Going along one undirected edge and straight back is not a cycle.
    return [cycle for cycle in found if params["directed"] or len(cycle) > 3]


def simple_paths(leads, start):
    """Every simple path from a start with at least one edge."""
    found, open_paths = [], [start]
    for path in open_paths:
        longer = [path + end for end in leads[path[-1]] if end not in path]
        found += longer
        open_paths += longer
    return found


def walk_counts(edges, params, length):
    """The number of walks of a length between the asked ends, from the powers of the matrix."""
    names = params["vertices"]
    leads = next_vertices(edges, names, params["directed"])
    counts = {name: int(name == params["start"]) for name in names}
    for _ in range(length):
        step = {name: 0 for name in names}
        for name in names:
            for end in leads[name]:
                step[end] += counts[name]
        counts = step
    return counts[params["end"]] if "end" in params else sum(counts.values())


# ---- drawing

def edge_pool(params):
    """Every edge a slot may hold, in alphabetical order."""
    taken = fixed_edges(params) + params.get("added", [])
    return [a + b for a in params["vertices"] for b in params["vertices"]
            if a != b and (params["directed"] or a < b) and a + b not in taken]


def place(params, edges):
    """The slot values for a choice of edges, listed in alphabetical order."""
    return dict(zip(slots_of(params["edges"]), sorted(edges)))


def draw_edges(draw, params):
    """A random choice of edges for the slots."""
    return place(params, draw_distinct(draw, edge_pool(params), len(slots_of(params["edges"]))))


def edge_choices(params, backward=False):
    """Every choice of edges, in a fixed order."""
    pool = edge_pool(params)
    if backward:
        pool.reverse()
    for edges in itertools.combinations(pool, len(slots_of(params["edges"]))):
        yield place(params, edges)


def aim(family, draw, params, make):
    """A valid draw; with weights, the answer is picked first and the draw must have it.

    When no draw has the picked answer, every slot is empty, which no graph can be read from.
    """
    if "weights" not in params:
        return retry(make, lambda values: holds(family, values, params), FREE_TRIES)
    weights = sorted((str(answer), weight) for answer, weight in params["weights"].items())
    left = draw.below(sum(weight for _, weight in weights))
    for target, weight in weights:
        if left < weight:
            break
        left -= weight

    def on_target(values):
        return family.answer(values, params) == target and holds(family, values, params)
    values = retry(make, on_target, AIMED_TRIES)
    return values if on_target(values) else {name: "" for name in values}


def check_weights(family, params, choices):
    """Problems with the weights: a bad number, or an answer the family cannot reach."""
    if "weights" not in params:
        return []
    weights = params["weights"]
    if not weights or any(type(weight) is not int or weight < 1 for weight in weights.values()):
        return ["weights must be positive whole numbers"]
    if any(isinstance(answer, bool) for answer in weights):
        return ["an answer in weights was read as true or false: write it in quotes"]
    missing = [str(answer) for answer in weights]
    for values in choices:
        found = family.answer(values, params)
        if found in missing and holds(family, values, params):
            missing.remove(found)
            if not missing:
                return []
    return [f"weights: the answer {answer} cannot be reached" for answer in missing]


def edge_fixtures(family, params):
    """The first valid choice of edges from each end of the alphabet."""
    accept = lambda values: holds(family, values, params)
    return unique(first_valid(edge_choices(params), accept)
                  + first_valid(edge_choices(params, backward=True), accept))


# ---- comparing params and statement

INTRO = re.compile(r"An? \*{0,2}(undirected|directed)( weighted)?\*{0,2} graph has vertices "
                   r"`\{([A-Z, ]+)\}` and edges `\{([A-Z0-9, ]+)\}`\.")


def check_edges(params, loops):
    """Problems with the edges themselves: a loop where none may be, or too many slots."""
    size, problems = len(params["vertices"]), []
    fixed = fixed_edges(params) + params.get("added", [])
    if not loops and any(edge[0] == edge[1] for edge in fixed):
        problems.append("a fixed edge is a loop, which only walks may use")
    room = size * (size - 1) // (1 if params["directed"] else 2)
    if len(slots_of(params["edges"])) > room - sum(edge[0] != edge[1] for edge in fixed):
        problems.append("there are more slots than edges to fill them")
    return problems


def check_graph(example, params, statement_md, loops=False):
    """Problems between the params' graph and the graph in the statement."""
    problems = check_edges(params, loops)
    found = INTRO.findall(statement_md)
    if len(found) != 1:
        return ["the statement does not describe exactly one graph"]
    direction, weighted, vertices, edges = found[0]
    if type(params["directed"]) is not bool or (direction == "directed") != params["directed"]:
        problems.append("directed or undirected does not match the statement")
    if vertices.split(", ") != params["vertices"]:
        problems.append("the vertices do not match the statement")
    if edges.split(", ") != [fill(edge, example) for edge in params["edges"]]:
        problems.append("the edges do not match the statement")
    if bool(weighted) != (params.get("edge_weights") is not None):
        problems.append("weighted or not does not match the statement")
    return problems


def check_wording(statement_md, sentences):
    """A problem for each sentence the params call for that the statement does not have."""
    return [f"the statement does not say: {sentence}" for sentence in sentences
            if statement_md.count(sentence) != 1]


def check_edge_family(family, example, params, statement_md, required, optional, wording):
    """The checks of a family that draws edges: names, graph, wording, then weights."""
    problems = check_shape(family, example, params, slots_of(params.get("edges", [])),
                           (*GRAPH, *required), optional)
    problems = problems or check_graph(example, params, statement_md)
    if problems:
        return problems
    for key in ("start", "end", "through", "of"):
        if key in params and params[key] not in params["vertices"]:
            problems.append(f"{key} is not a vertex")
    problems += check_wording(statement_md, wording())
    choices = getattr(family, "choices", edge_choices)
    return problems or check_weights(family, params, choices(params))


EDGE_RULES = {"well_formed": well_formed, "distinct_edges": distinct}


def short_list(family):
    """A rule: the answer is a list of one to eight entries."""
    def rule(values, params):
        found = family().answer(values, params)
        return found is not None and 1 <= len(found.split(", ")) <= 8
    return rule


# ---- families

class paths:
    """Simple paths: a list from one vertex, or a count over the whole graph."""

    INVARIANTS = {**EDGE_RULES, "list_of_1_to_8": short_list(lambda: paths)}

    def sample(draw, params):
        """Edges for the slots."""
        return aim(paths, draw, params, lambda: draw_edges(draw, params))

    def answer(values, params):
        """The paths in alphabetical order, or how many there are, a reverse counted apart."""
        if not readable(values, params):
            return None
        leads = graph_of(values, params)
        starts = [params["start"]] if "start" in params else params["vertices"]
        found = [path for start in starts for path in simple_paths(leads, start)
                 if ("length" not in params or len(path) == params["length"] + 1)
                 and ("end" not in params or path[-1] == params["end"])]
        if params["report"] == "count":
            return str(len(found))
        return ", ".join(sorted(found)) or None

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        def wording():
            length = f" of length {params['length']}" if "length" in params else ""
            if params["report"] == "count" and length and "start" not in params and "end" not in params:
                return [f"How many **simple paths{length}** does the graph contain in all?",
                        "A path and its reverse are different paths"]
            if params["report"] == "list" and length and "start" in params and "end" not in params:
                return [f"List all **simple paths{length}** that start at vertex `{params['start']}`."]
            if params["report"] == "list" and not length and "start" in params and "end" in params:
                return [f"List all **simple paths** from vertex `{params['start']}` to vertex "
                        f"`{params['end']}`, of any length."]
            return ["(a question with this report, start, end and length)"]
        optional = ("start", "end", "length", *(["weights"] if params.get("report") == "count" else []))
        return check_edge_family(paths, example, params, statement_md, ("report",), optional, wording)

    def boundaries(params):
        """The first valid edges from each end of the alphabet."""
        return edge_fixtures(paths, params)


def cited_pair(values, params):
    """The two cycles the text names are one triangle's directions, in order, and on the list."""
    first, second = (fill(cycle, values) for cycle in params["cited"])
    listed = (cycles.answer(values, params) or "").split(", ")
    return (len(first) == 4 and first < second and second == first[::-1]
            and first in listed and second in listed)


class cycles:
    """Simple cycles: how many, or a list of those through one vertex."""

    INVARIANTS = {**EDGE_RULES, "list_of_1_to_8": short_list(lambda: cycles), "cited_pair": cited_pair}

    def sample(draw, params):
        """Edges for the slots, then a triangle on the list when the text names one."""
        def make():
            values = draw_edges(draw, params)
            if "cited" not in params:
                return values
            named = cycles.named_triangles(values, params)
            first = draw.pick(named) if named else "???"
            return {**values, **dict(zip(slots_of(params["cited"]), (first, first[::-1])))}
        return aim(cycles, draw, params, make)

    def named_triangles(values, params):
        """The triangles through the asked vertex, each in its first direction."""
        listed = cycles_from(graph_of(values, params), params["through"], params["vertices"])
        return sorted(cycle for cycle in listed if len(cycle) == 4 and cycle < cycle[::-1])

    def answer(values, params):
        """The list in alphabetical order, or the count by the question's convention."""
        if not readable(values, params):
            return None
        if params["report"] == "list":
            found = cycles_from(graph_of(values, params), params["through"], params["vertices"])
            found = [cycle for cycle in found if params["directed"] or len(cycle) > 3]
            return ", ".join(sorted(found)) or None
        found = len(all_cycles(values, params))
        return str(found if params["directed"] or params["each_direction"] else found // 2)

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        slots = slots_of([params.get("edges", []), params.get("cited", [])])
        problems = check_shape(cycles, example, params, slots, (*GRAPH, "report", "each_direction"),
                               ("through", "cited", "weights"))
        problems = problems or check_graph(example, params, statement_md)
        if problems:
            return problems
        listing, directed, both = params["report"] == "list", params["directed"], params["each_direction"]
        if listing != ("through" in params) or listing and both == directed:
            return ["a list needs through; it holds both directions exactly when undirected"]
        if ("cited" in params) != (listing and not directed):
            return ["an undirected list, and nothing else, names two cycles"]
        if directed and both:
            return ["a directed cycle has one direction"]
        problems += check_wording(statement_md, cycles.wording(example, params))
        return problems or check_weights(cycles, params, cycles.choices(params))

    def wording(example, params):
        """The sentences that fix what is counted or listed."""
        if params["report"] == "list":
            vertex = params["through"]
            if params["directed"]:
                return [f"List every cycle that passes through vertex `{vertex}`, each written from "
                        f"`{vertex}` back to `{vertex}`.",
                        "A cycle must follow the direction of the edges."]
            first, second = (fill(cycle, example) for cycle in params["cited"])
            return [f"List all the cycles that start and end at vertex `{vertex}`.",
                    f"Write each one from `{vertex}` back to `{vertex}`, and list a cycle once for each "
                    f"direction it can be travelled (so both `{first}` and `{second}` are on the list)."]
        if params["report"] != "count":
            return ["(a question with this report)"]
        if params["directed"]:
            return ["How many different cycles does the graph contain?",
                    "A cycle must follow the direction of the edges, and each cycle is counted **once**"]
        if params["each_direction"]:
            return ["How many cycles does the graph contain?",
                    "a cycle travelled in each of its two directions counts as **two** cycles"]
        return ["How many different cycles does the graph contain?", "Count each cycle **once**"]

    def choices(params, backward=False):
        """Every choice of edges, with each triangle the text could name."""
        for values in edge_choices(params, backward):
            if "cited" not in params:
                yield values
                continue
            for first in cycles.named_triangles(values, params):
                yield {**values, **dict(zip(slots_of(params["cited"]), (first, first[::-1])))}

    def boundaries(params):
        """The first valid edges from each end of the alphabet."""
        accept = lambda values: holds(cycles, values, params)
        return unique(first_valid(cycles.choices(params), accept)
                      + first_valid(cycles.choices(params, backward=True), accept))


def cells_are_bits(values, params):
    """Every cell of the matrix is 0 or 1."""
    return all(fill(cell, values) in ("0", "1") for row in params["cells"] for cell in row)


def no_loops(values, params):
    """The diagonal of the matrix is 0."""
    return all(fill(row[at], values) == "0" for at, row in enumerate(params["cells"]))


def edge_count(values, params):
    """The matrix has a number of edges inside the question's limits."""
    low, high = params["edge_count"]
    return low <= len(shown_edges(values, params)) <= high


def drawn_ones(params):
    """How few and how many of the matrix's slots may be 1, the fixed 1s being counted too."""
    fixed = sum(cell == "1" for row in params["cells"] for cell in row)
    low, high = params["edge_count"]
    return max(low - fixed, 0), min(high - fixed, len(slots_of(params["cells"])))


def added_not_drawn(values, params):
    """The edges added later are not in the graph yet."""
    return not any(edge in params["added"] for edge in shown_edges(values, params))


class walks:
    """Paths that may repeat vertices and edges, as the entries of a power of the matrix count them."""

    INVARIANTS = {**EDGE_RULES, "cells_are_bits": cells_are_bits, "no_loops": no_loops,
                  "edge_count": edge_count, "added_not_drawn": added_not_drawn}

    def sample(draw, params):
        """Edges for the slots, or the cells of the matrix."""
        if "cells" not in params:
            return aim(walks, draw, params, lambda: draw_edges(draw, params))
        names = slots_of(params["cells"])
        low, high = drawn_ones(params)

        def make():
            ones = draw_distinct(draw, names, low + draw.below(high - low + 1))
            return {name: "1" if name in ones else "0" for name in names}
        return aim(walks, draw, params, make)

    def answer(values, params):
        """The number of walks; with added edges, how many more there are than before."""
        if "cells" in params and not cells_are_bits(values, params):
            return None
        if not readable(values, params):
            return None
        edges = shown_edges(values, params)
        total = sum(walk_counts(edges, params, length) for length in params["lengths"])
        if "added" not in params:
            return str(total)
        if not added_not_drawn(values, params):
            return None
        after = edges + params["added"]
        return str(sum(walk_counts(after, params, length) for length in params["lengths"]) - total)

    def choices(params, backward=False):
        """Every choice of edges, or of matrix cells."""
        if "cells" not in params:
            yield from edge_choices(params, backward)
            return
        names = slots_of(params["cells"])
        low, high = drawn_ones(params)
        sizes = range(high, low - 1, -1) if backward else range(low, high + 1)
        for size in sizes:
            for ones in itertools.combinations(names[::-1] if backward else names, size):
                yield {name: "1" if name in ones else "0" for name in names}

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        source = "cells" if "cells" in params else "edges"
        problems = check_shape(walks, example, params, slots_of(params.get(source, [])),
                               ("directed", "vertices", source, "start", "lengths"),
                               ("end", "added", "weights", "edge_count"))
        if problems:
            return problems
        if source == "cells":
            problems = walks.check_matrix(example, params, statement_md)
            used = [name for row in params["cells"] for cell in row for name in slots_of(cell)]
            if len(dict.fromkeys(used)) < len(used):
                problems.append("each slot fills one cell of the matrix")
        else:
            problems = check_graph(example, params, statement_md, loops=True)
            if "edge_count" in params:
                problems.append("edge_count belongs to a matrix")
        ends = [params[key] for key in ("start", "end") if key in params]
        if any(end not in params["vertices"] for end in ends):
            problems.append("start or end is not a vertex")
        if "added" in params and len(params["added"]) != 2:
            problems.append("the question adds two edges")
        if problems:
            return problems
        problems += check_wording(statement_md, walks.wording(params))
        for loop in [edge for edge in shown_edges(example, params) if edge[0] == edge[1]]:
            problems += check_wording(statement_md, [
                f"The edge `{loop}` is a loop from `{loop[0]}` back to `{loop[0]}`, and a path may use it."])
        return problems or check_weights(walks, params, walks.choices(params))

    def check_matrix(example, params, statement_md):
        """Problems between the params' matrix and the table in the statement."""
        names = params["vertices"]
        if len(params["cells"]) != len(names) or any(len(row) != len(names) for row in params["cells"]):
            return ["the matrix is not square"]
        if any(row[at] != "0" for at, row in enumerate(params["cells"])):
            return ["the diagonal must be a fixed 0"]
        if any(not slots_of(cell) and cell not in ("0", "1") for row in params["cells"] for cell in row):
            return ["a fixed cell must be 0 or 1"]
        rows = [f"| M | {' | '.join(names)} |", "|" + "---|" * (len(names) + 1)]
        rows += [f"| **{name}** | {' | '.join(fill(cell, example) for cell in row)} |"
                 for name, row in zip(names, params["cells"])]
        shown = [line for line in statement_md.split("\n") if line.startswith("|")]
        problems = [] if rows == shown else ["the matrix does not match the statement"]
        if "edge_count" not in params:
            problems.append("a matrix needs edge_count")
        elif drawn_ones(params)[0] > drawn_ones(params)[1]:
            problems.append("no choice of cells has a number of edges inside edge_count")
        if params["directed"] is not True or "A **directed** graph has this adjacency matrix" \
                not in statement_md:
            problems.append("directed or undirected does not match the statement")
        return problems

    def wording(params):
        """The sentences that fix the ends, the lengths and what may repeat."""
        start, end, lengths = params["start"], params.get("end"), params["lengths"]
        length = " or ".join(filter(None, [", ".join(map(str, lengths[:-1])), str(lengths[-1])]))
        said = []
        if "added" in params:
            said.append(f"Then two edges, `{params['added'][0]}` and `{params['added'][1]}`, are added.")
            said.append(f"How many **more** paths of length {length} start at vertex `{start}` after the "
                        "two edges are added than before?" if end is None else "(added edges and an end)")
        elif end is None:
            said.append(f"How many paths of length {length} **start** at vertex `{start}`?")
        elif len(lengths) > 1:
            said += [f"How many paths from `{start}` to `{end}` have length {length}?",
                     "Give the total of all three lengths."]
        else:
            back = "back " if start == end else ""
            said.append(f"How many paths of length {length} go from `{start}` {back}to `{end}`?")
        power = "M^p" if len(lengths) > 1 else "M" + {2: "²", 3: "³", 4: "⁴"}.get(lengths[0], "?")
        said.append(f"as the entries of `{power}` count them")
        if params["directed"]:
            said.append("follows the direction of the edges")
        return said

    def boundaries(params):
        """The first valid graph from each end."""
        accept = lambda values: holds(walks, values, params)
        return unique(first_valid(walks.choices(params), accept)
                      + first_valid(walks.choices(params, backward=True), accept))


def degrees(values, params):
    """The degree of each vertex of an undirected graph."""
    return {vertex: len(ends) for vertex, ends in graph_of(values, params).items()}


def sole_highest(values, params):
    """The vertex asked about is the only one of highest degree."""
    if not readable(values, params):
        return False
    found = degrees(values, params)
    return all(found[params["of"]] > count for vertex, count in found.items() if vertex != params["of"])


class degree:
    """The degree of one vertex, or how many vertices have an odd degree."""

    INVARIANTS = {**EDGE_RULES, "sole_highest": sole_highest}

    def sample(draw, params):
        """Edges for the slots."""
        return aim(degree, draw, params, lambda: draw_edges(draw, params))

    def answer(values, params):
        """The degree, or the number of odd vertices."""
        if not readable(values, params):
            return None
        found = degrees(values, params)
        if params["count"] == "odd_vertices":
            return str(sum(count % 2 for count in found.values()))
        return str(found[params["of"]])

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        def wording():
            if params["directed"]:
                return ["(degrees are asked of undirected graphs only)"]
            if params["count"] == "odd_vertices" and "of" not in params:
                return ["How many vertices have an **odd** degree?"]
            if params["count"] == "degree" and "of" in params:
                return [f"What is the degree of vertex `{params['of']}`?"]
            return ["(a question with this count)"]
        return check_edge_family(degree, example, params, statement_md, ("count",), ("of", "weights"),
                                 wording)

    def boundaries(params):
        """The first valid edges from each end of the alphabet."""
        return edge_fixtures(degree, params)


def two_triangles(values, params):
    """The graph has exactly two cycles, and both are triangles."""
    if not readable(values, params):
        return False
    found = all_cycles(values, params)
    return len(found) == 4 and all(len(cycle) == 4 for cycle in found)


class traversable:
    """Whether every edge can be travelled exactly once in one stroke."""

    INVARIANTS = {**EDGE_RULES, "two_triangles": two_triangles}

    def triangle_pair(params, first, second):
        """The slot values for the edges of two triangles."""
        return place(params, [a + b for three in (first, second)
                              for a, b in itertools.combinations(sorted(three), 2)])

    def choices(params):
        """Every graph the sampler can draw."""
        if "two_triangles" not in params["rules"]:
            yield from edge_choices(params)
            return
        triangles = itertools.combinations(params["vertices"], 3)
        for first, second in itertools.combinations(triangles, 2):
            yield traversable.triangle_pair(params, first, second)

    def sample(draw, params):
        """Edges for the slots; two triangles with at most one common vertex when the title says so."""
        def make():
            if "two_triangles" not in params["rules"]:
                return draw_edges(draw, params)
            first = draw_distinct(draw, params["vertices"], 3)
            second = draw_distinct(draw, params["vertices"], 3)
            return traversable.triangle_pair(params, first, second)
        return aim(traversable, draw, params, make)

    def answer(values, params):
        """`YES` when the edges are in one piece and 0 or 2 vertices are odd, else `NO`."""
        if not readable(values, params):
            return None
        leads = graph_of(values, params)
        with_edges = [part for part in pieces(leads) if leads[part[0]]]
        odd = sum(len(ends) % 2 for ends in leads.values())
        return "YES" if len(with_edges) == 1 and odd in (0, 2) else "NO"

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        if "two_triangles" in params.get("rules", []) and (
                len(slots_of(params.get("edges", []))) != 6 or fixed_edges(params)
                or len(params.get("vertices", [])) < 5):
            return ["two_triangles needs six edge slots, no fixed edge and at least five vertices"]
        return check_edge_family(
            traversable, example, params, statement_md, (), ("weights",),
            lambda: ["(an undirected graph)"] if params["directed"] else
            ["Is the graph traversable, that is, can you travel along every edge exactly once without "
             "lifting your pencil?", "Answer `YES` or `NO`."])

    def boundaries(params):
        """The first valid edges from each end of the alphabet."""
        return edge_fixtures(traversable, params)


class components:
    """The number of connected components; a vertex with no edges is one."""

    INVARIANTS = EDGE_RULES

    def sample(draw, params):
        """Edges for the slots."""
        return aim(components, draw, params, lambda: draw_edges(draw, params))

    def answer(values, params):
        """The number of connected pieces."""
        return str(len(pieces(graph_of(values, params)))) if readable(values, params) else None

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        return check_edge_family(
            components, example, params, statement_md, (), ("weights",),
            lambda: ["(an undirected graph)"] if params["directed"] else
            ["How many connected components does the graph have?"])

    def boundaries(params):
        """The first valid edges from each end of the alphabet."""
        return edge_fixtures(components, params)


def weighted_edges(values, params):
    """The edges as (name, weight), or None when one is malformed or repeated."""
    found = [re.fullmatch(r"([A-Z]{2})([1-9][0-9]{0,2})", edge) for edge in shown_edges(values, params)]
    if None in found:
        return None
    edges = [(match.group(1), int(match.group(2))) for match in found]
    names = [name for name, _ in edges]
    ordered = all(a < b and a in params["vertices"] and b in params["vertices"] for a, b in names)
    return edges if ordered and len(dict.fromkeys(names)) == len(names) else None


def routes(values, params):
    """Every simple path between the asked ends, as (total weight, number of edges)."""
    edges = weighted_edges(values, params)
    if edges is None:
        return []
    cost = {**dict(edges), **{name[::-1]: weight for name, weight in edges}}
    leads = next_vertices([name for name, _ in edges], params["vertices"], False)
    return [(sum(cost[a + b] for a, b in zip(path, path[1:])), len(path) - 1)
            for path in simple_paths(leads, params["start"]) if path[-1] == params["end"]]


def cheapest_is_longer(values, params):
    """Every cheapest path has more edges than some other path."""
    found = routes(values, params)
    if not found:
        return False
    lowest = min(total for total, _ in found)
    fewest = min(size for _, size in found)
    return all(size > fewest for total, size in found if total == lowest)


def weights_in_range(values, params):
    """Every weight is a whole number inside the question's limits."""
    edges = weighted_edges(values, params)
    low, high = params["edge_weights"]
    return edges is not None and all(low <= weight <= high for _, weight in edges)


class cheapest:
    """The smallest total weight of a path between two vertices."""

    INVARIANTS = {
        "well_formed": lambda values, params: weighted_edges(values, params) is not None,
        "weights_in_range": weights_in_range,
        "end_reached": lambda values, params: bool(routes(values, params)),
        "cheapest_is_longer": cheapest_is_longer,
    }

    def pool(params):
        """Every edge a slot may hold, without its weight."""
        taken = [edge[:2] for edge in fixed_edges(params)]
        return [a + b for a, b in itertools.combinations(params["vertices"], 2) if a + b not in taken]

    def sample(draw, params):
        """Edges and weights for the slots."""
        names = slots_of(params["edges"])
        low, high = params["edge_weights"]

        def make():
            edges = sorted(draw_distinct(draw, cheapest.pool(params), len(names)))
            return {name: f"{edge}{low + draw.below(high - low + 1)}" for name, edge in zip(names, edges)}
        return retry(make, lambda values: holds(cheapest, values, params), FREE_TRIES)

    def answer(values, params):
        """The lowest total, or None when the end cannot be reached."""
        return str(min(found)[0]) if (found := routes(values, params)) else None

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        def wording():
            first = params["edges"][0]
            return [f"where the number after an edge is its weight (`{first}` joins `{first[0]}` and "
                    f"`{first[1]}` with weight {first[2:]}).",
                    f"What is the smallest total weight of a path from `{params['start']}` to "
                    f"`{params['end']}`?"]
        # The introduction runs on after the edge set, so end it there before reading the graph.
        intro = statement_md.replace("}`, where the number", "}`.\nwhere the number")
        problems = check_edge_family(cheapest, example, params, intro, ("start", "end", "edge_weights"),
                                     (), wording)
        if not problems and params["directed"]:
            problems.append("the family reads undirected graphs only")
        return problems

    def boundaries(params):
        """From each end of the alphabet, the edges of the shortest path at the top weight, others at 1."""
        names = slots_of(params["edges"])
        low, high = params["edge_weights"]

        def candidates(pool):
            for edges in itertools.combinations(pool, len(names)):
                edges = sorted(edges)
                everything = edges + [edge[:2] for edge in fixed_edges(params)]
                leads = next_vertices(everything, params["vertices"], False)
                ends = [path for path in simple_paths(leads, params["start"]) if path[-1] == params["end"]]
                short = ends[0] if ends else ""
                yield {name: f"{edge}{high if edge in short or edge[::-1] in short else low}"
                       for name, edge in zip(names, edges)}

        accept = lambda values: holds(cheapest, values, params)
        pool = cheapest.pool(params)
        return unique(first_valid(candidates(pool), accept) + first_valid(candidates(pool[::-1]), accept))


def determinant(matrix):
    """An exact determinant, by elimination."""
    rows = [[Fraction(cell) for cell in row] for row in matrix]
    result = Fraction(1)
    for at in range(len(rows)):
        pivot = next((row for row in range(at, len(rows)) if rows[row][at] != 0), None)
        if pivot is None:
            return 0
        if pivot != at:
            rows[at], rows[pivot] = rows[pivot], rows[at]
            result = -result
        result *= rows[at][at]
        for row in range(at + 1, len(rows)):
            factor = rows[row][at] / rows[at][at]
            rows[row] = [cell - factor * above for cell, above in zip(rows[row], rows[at])]
    return int(result)


def connected(values, params):
    """The graph is in one piece."""
    return readable(values, params) and len(pieces(graph_of(values, params))) == 1


class spanning:
    """The number of spanning trees of a connected graph."""

    INVARIANTS = {**EDGE_RULES, "connected": connected}

    def sample(draw, params):
        """Edges for the slots."""
        return aim(spanning, draw, params, lambda: draw_edges(draw, params))

    def answer(values, params):
        """The number of trees, by the matrix-tree theorem; None when the graph is not connected."""
        if not connected(values, params):
            return None
        leads = graph_of(values, params)
        names = params["vertices"][1:]
        return str(determinant([[len(leads[a]) if a == b else -leads[a].count(b) for b in names]
                                for a in names]))

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        return check_edge_family(
            spanning, example, params, statement_md, (), ("weights",),
            lambda: ["(an undirected graph)"] if params["directed"] else
            ["How many different spanning trees does it have?",
             "Two spanning trees are different when they do not use exactly the same edges."])

    def boundaries(params):
        """The first valid edges from each end of the alphabet."""
        return edge_fixtures(spanning, params)


def option_edges(values, params):
    """The edges of each option, by label."""
    return {label: [fill(edge, values) for edge in edges] for label, edges in params["options"].items()}


def options_formed(values, params):
    """In each option the edges are different and join two different vertices."""
    names = params["vertices"]
    return all(len(edge) == 2 and edge[0] != edge[1] and edge[0] in names and edge[1] in names
               for edges in option_edges(values, params).values() for edge in edges) \
        and all(len(dict.fromkeys(edges)) == len(edges) for edges in option_edges(values, params).values())


def options_differ(values, params):
    """No two options have the same edges."""
    shown = [tuple(sorted(edges)) for edges in option_edges(values, params).values()]
    return len(dict.fromkeys(shown)) == len(shown)


def has_cycle(edges, vertices):
    """True when the directed edges contain a cycle."""
    names = sorted(vertices)
    leads = next_vertices(edges, names, True)
    return any(cycles_from(leads, name, names) for name in names)


def acyclic_labels(values, params):
    """The labels of the options without a directed cycle."""
    return [label for label, edges in option_edges(values, params).items()
            if not has_cycle(edges, params["vertices"])]


class acyclic:
    """Which of several directed graphs have no cycle."""

    INVARIANTS = {
        "options_formed": options_formed,
        "options_differ": options_differ,
        "two_correct": lambda values, params:
            options_formed(values, params) and len(acyclic_labels(values, params)) >= 2,
    }

    def pool(params):
        """Every directed edge without loops."""
        return [a + b for a, b in itertools.permutations(params["vertices"], 2)]

    def sample(draw, params):
        """For each option, first whether it has a cycle, with equal chance; then edges that agree."""
        pool = acyclic.pool(params)

        def make():
            values = {}
            for edges in params["options"].values():
                cyclic = draw.below(2) == 1
                chosen = retry(lambda: draw_distinct(draw, pool, len(edges)),
                               lambda found: has_cycle(found, params["vertices"]) == cyclic, FREE_TRIES)
                values.update(zip(slots_of(edges), sorted(chosen)))
            return values
        return retry(make, lambda values: holds(acyclic, values, params), FREE_TRIES)

    def answer(values, params):
        """The labels in order, or `NONE`."""
        if not options_formed(values, params):
            return None
        return ", ".join(acyclic_labels(values, params)) or "NONE"

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        slots = slots_of(list(params.get("options", {}).values()))
        problems = check_shape(acyclic, example, params, slots, ("directed", "vertices", "options"))
        if problems:
            return problems
        shown = re.findall(r"^- \*\*\(([A-Z])\)\*\* `\{([A-Z, ]+)\}`$", statement_md, re.MULTILINE)
        if shown != [(label, ", ".join(edges)) for label, edges in option_edges(example, params).items()]:
            problems.append("the options do not match the statement")
        if any(len(slots_of(edges)) != len(edges) for edges in params["options"].values()):
            problems.append("every edge of an option must be a slot")
        if any(len(edges) > len(acyclic.pool(params)) for edges in params["options"].values()):
            problems.append("an option has more slots than there are edges")
        used = sorted(dict.fromkeys("".join(example.values())))
        if params["directed"] is not True or used != params["vertices"]:
            problems.append("the options must be directed graphs on the vertices they use")
        return problems + check_wording(statement_md, [
            "Each option is a **directed** graph, given by its edge set.",
            "Which options are DAGs (directed graphs with no cycles)?"])

    def boundaries(params):
        """All options without cycles; and only the first two, the rest with a cycle of two edges."""
        names = params["vertices"]
        forward = [a + b for a, b in itertools.combinations(names, 2)]
        there_and_back = [names[0] + names[1], names[1] + names[0]]
        others = [edge for edge in acyclic.pool(params) if edge not in there_and_back]
        every, two = {}, {}
        for at, edges in enumerate(params["options"].values()):
            safe = next(itertools.islice(itertools.combinations(forward, len(edges)), at, None), ())
            looped = there_and_back + others[at:at + max(len(edges) - 2, 0)]
            every.update(zip(slots_of(edges), safe))
            two.update(zip(slots_of(edges), safe if at < 2 else sorted(looped)))
        slots = slots_of(list(params["options"].values()))
        return valid_fixtures(acyclic, params, slots, [every, two])


def forest_sizes(values):
    """The vertices and edges of a forest."""
    return whole_number(values["vertices"]), whole_number(values["edges"])


def fewer_edges(values, params):
    """The forest has fewer edges than vertices."""
    vertices, edges = forest_sizes(values)
    return vertices is not None and edges is not None and edges < vertices


def half_as_many_edges(values, params):
    """The edges number at least half the vertices, so no tree has to be a single vertex."""
    vertices, edges = forest_sizes(values)
    return vertices is not None and edges is not None and 2 * edges >= vertices


def not_taught(values, params):
    """The number of vertices is not one the lesson has worked out."""
    return whole_number(values["vertices"]) not in params.get("taught", [])


def check_taught(params):
    """Problems with `taught`: its form, its question, its rule, or a range it leaves empty."""
    if "taught" not in params:
        return ["the rule not_taught needs taught"] if "not_taught" in params["rules"] else []
    taught, problems = params["taught"], []
    if not isinstance(taught, list) or not taught or any(type(n) is not int or n < 1 for n in taught):
        return ["taught must be a list of positive whole numbers"]
    if params["ask"] != "complete_edges":
        problems.append("taught belongs to the complete graph")
    if "not_taught" not in params["rules"]:
        problems.append("taught needs the rule not_taught")
    low, high = params["ranges"]["vertices"]
    if all(number in taught for number in range(low, high + 1)):
        problems.append("every number of vertices is taught")
    return problems


class formula:
    """The edges of a complete graph, or the trees of a forest."""

    INVARIANTS = {
        "in_range": in_range,
        "fewer_edges": fewer_edges,
        "not_taught": not_taught,
        "half_as_many_edges": half_as_many_edges,
        "two_trees": lambda values, params:
            fewer_edges(values, params) and forest_sizes(values)[0] - forest_sizes(values)[1] >= 2,
    }

    def sample(draw, params):
        """Numbers from their ranges."""
        def make():
            return {name: str(low + draw.below(high - low + 1))
                    for name, (low, high) in params["ranges"].items()}
        return retry(make, lambda values: holds(formula, values, params), FREE_TRIES)

    def answer(values, params):
        """n(n - 1)/2 edges, or V - E trees."""
        if params["ask"] == "complete_edges":
            vertices = whole_number(values["vertices"])
            return None if not vertices else str(vertices * (vertices - 1) // 2)
        if not fewer_edges(values, params):
            return None
        vertices, edges = forest_sizes(values)
        return str(vertices - edges)

    def check_params(example, params, statement_md):
        """Problems between the params and the statement."""
        slots = {"complete_edges": ["vertices"], "forest_trees": ["vertices", "edges"]}
        if params.get("ask") not in slots:
            return ["ask must be complete_edges or forest_trees"]
        problems = check_shape(formula, example, params, slots[params["ask"]], ("ask", "ranges"),
                               ("taught",))
        if problems or sorted(params["ranges"]) != sorted(example):
            return problems or ["each slot needs a range"]
        if problems := check_taught(params):
            return problems
        if params["ask"] == "complete_edges":
            expected = (f"A complete graph has {example['vertices']} vertices.\n"
                        "How many edges does it have?")
        else:
            expected = (f"A forest is made of separate trees.\nIt has {example['vertices']} vertices and "
                        f"{example['edges']} edges in all.\n\nHow many trees is it made of?")
        return [] if statement_md.strip() == expected else ["the statement asks something else"]

    def boundaries(params):
        """The smallest and the largest valid numbers."""
        found = []
        for downward in (False, True):
            choices = [range(high, low - 1, -1) if downward else range(low, high + 1)
                       for low, high in params["ranges"].values()]
            space = (dict(zip(params["ranges"], map(str, numbers)))
                     for numbers in itertools.product(*choices))
            found += first_valid(space, lambda values: holds(formula, values, params))
        return unique(found)
