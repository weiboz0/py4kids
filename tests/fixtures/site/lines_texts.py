"""Program outputs for the comparison of the `lines` mode with the judge (plan sep-020).

`texts()` makes them from a fixed seed, in the shapes that the 919 `.out` files of the ACSL book have:
one token, many tokens on a line, a grid of rows, a column of up to 400 lines, tuples and LISP lists,
double spaces. It adds the shapes that the book has not: a blank line in the middle, an indented line,
spaces at the end of a line, no newline at the end, and an output that is empty or blank.
"""

from __future__ import annotations

import random

SEED = 20
WORDS = ("YES", "NO", "ACCEPT", "REJECT", "NIL", "NONE", "Ada Cy", "x = -4", "0 0 1 : 1", "A->B",
         "(0,0,1), (0,1,0)", "(Q (R S) T)", "3.25", "#", "^", "1E", "total: 7")


def texts() -> list[str]:
    draw = random.Random(SEED)

    def number() -> str:
        return str(draw.choice((draw.randint(-20, 20), draw.randint(0, 1048576))))

    def token() -> str:
        return draw.choice((number(), number(), draw.choice(WORDS)))

    out = [f"{token()}\n" for _ in range(25)]
    out += [" ".join(number() for _ in range(draw.randint(2, 60))) + "\n" for _ in range(20)]
    for _ in range(20):
        columns = draw.randint(2, 6)
        out.append("".join(" ".join(str(draw.randint(0, 9)) for _ in range(columns)) + "\n"
                           for _ in range(draw.randint(2, 8))))
    out += ["".join(f"{token()}\n" for _ in range(draw.randint(2, 12))) for _ in range(20)]
    out += ["".join(f"{number()}\n" for _ in range(400))]
    for _ in range(6):
        first, second, third = token(), token(), token()
        out += [f"{first}  {second}\n", f"{first}\n\n{second} {third}\n",
                f"{first}\n  {second}\n", f"{first} \n{second}\n", f"{first}\n{second} {third}"]
    return [*out, "", "\n", "  \n"]
