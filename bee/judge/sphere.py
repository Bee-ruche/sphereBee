"""sphereBee's verifier: reads a spherical code as text, and gives its figure with exact integer arithmetic.

The judge's plug-in (bee/judge/project.py) and the project's own check (bee/check.sh) both use this file, and nothing
of a candidate runs: a code is data, read here and never executed. Python's standard library alone.

A code is N points of R^d, one per line, d decimal coordinates separated by commas (the format of the upload page of
https://spherical-codes.org/, held to a stricter subset, so that a file accepted here can be uploaded as it is):

  - ASCII only; lines end with a line feed (no carriage return); one final line feed allowed, no blank line;
  - exactly N lines, each of exactly d coordinates, separated by single commas, with no space, bracket or other text;
  - each coordinate a plain decimal: an optional minus sign, an integer part with no leading zero (0 alone allowed),
    an optional fraction of one digit or more; no exponent, no plus sign; COORDINATE_CHARS characters at most;
  - each point of norm between 0.9 and 1.1 (exactly checked): a point is normalised before it is compared, but a
    code far from the sphere is refused, so that the float screen below holds its error bound;
  - no two points equal, nor on one ray from the origin.

The figure. The cosine of the code is the largest cosine between two distinct points, each normalised. The table's
rule rounds it UP to twelve decimal places; this verifier is stricter by SLACK: its figure is the least whole number m
with m >= 10^12 * cosine + SLACK_E12, i.e. the cosine plus 10^-14, rounded up to twelve decimals. A code is better than
a record R (a whole number of 10^-12, as the table prints it) when its figure is R - 1 or less. The slack covers
what the table's own storage changes (it keeps a code as unit vectors in double precision): reading each coordinate
as the nearest double and normalising it moves a cosine by less than 10^-15 for d <= 32.

How it is computed. Every point is read as whole numbers (its coordinates times 10^k, k its longest fraction): exact.
A first pass in floating point finds the largest cosine and every pair within SCREEN of it; the error of that pass is
below 10^-13 for points of norm 0.9 to 1.1 with d <= 32, far inside SCREEN, so the pair that holds the true largest
cosine is always among them. Each such pair's figure is then computed exactly, with whole numbers only (isqrt), and
the code's figure is the largest of them.
"""

import math
import operator
import re
import sys

MAX_BYTES = 2 * 1024 * 1024       # a code's file, whole
COORDINATE_CHARS = 40             # one coordinate, sign and point included (the table allows 128; stricter)
DIMENSIONS = (3, 32)              # the table's dimensions
MOST_POINTS = 1024                # the table's largest codes
SLACK_E12 = (1, 100)              # 10^-14 in units of 10^-12, as a fraction: the figure is stricter than the table's rule
SCREEN = 1e-9                     # pairs within this of the float pass's largest cosine are computed exactly
NUMBER = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.([0-9]+))?")
CODE = re.compile(r"d([1-9][0-9]?)/n([1-9][0-9]{0,3})")   # a task's code, as its option names it: d<d>/n<N>


class Bad(Exception):
    """The code is not one: why, in fixed words and numbers of the verifier's own (never the file's bytes)."""


def code_path(code):
    """(d, N, path) for a task's option « code » (d12/n150 → codes/d12/n150.txt), or Bad."""
    m = CODE.fullmatch(code) if isinstance(code, str) else None
    if not m:
        raise Bad("the option code is d<dimension>/n<points>, as d12/n150")
    d, n = int(m.group(1)), int(m.group(2))
    if not (DIMENSIONS[0] <= d <= DIMENSIONS[1] and 2 * d < n <= MOST_POINTS):
        raise Bad(f"no case of the table: dimension {d}, {n} points (3 to 32 dimensions, more than twice the dimension, 1024 points at most)")
    return d, n, f"codes/d{d}/n{n}.txt"


def parse(data, d, n):
    """The points of a code's bytes, as lists of whole numbers (each point scaled by its own power of ten), or Bad."""
    if not isinstance(data, (bytes, bytearray)):
        raise Bad("not bytes")
    if len(data) > MAX_BYTES:
        raise Bad(f"the file holds {len(data)} bytes, more than {MAX_BYTES}")
    if any(b > 0x7E or (b < 0x20 and b != 0x0A) for b in data):
        raise Bad("the file holds a byte that is neither printable ASCII nor a line feed")
    text = data.decode("ascii")
    if text.endswith("\n"):
        text = text[:-1]
    lines = text.split("\n") if text else []
    if len(lines) != n:
        raise Bad(f"{len(lines)} lines, where the case has {n} points (one point per line, no blank line)")
    points, seen = [], set()
    for number, line in enumerate(lines, 1):
        fields = line.split(",")
        if len(fields) != d:
            raise Bad(f"line {number}: {len(fields)} coordinates, where the case has {d} dimensions")
        scale, matches = 0, []
        for field in fields:
            m = NUMBER.fullmatch(field)
            if not m or len(field) > COORDINATE_CHARS:
                raise Bad(f"line {number}: a coordinate that is not a plain decimal of {COORDINATE_CHARS} characters at most "
                          "(an optional minus sign, digits, an optional point and digits; no exponent, space or other text)")
            matches.append(m)
            scale = max(scale, len(m.group(1) or ""))
        point = []
        for field, m in zip(fields, matches):
            whole, _, fraction = field.lstrip("-").partition(".")
            value = int(whole + fraction.ljust(scale, "0"))
            point.append(-value if field.startswith("-") else value)
        norm2, unit2 = sum(x * x for x in point), 10 ** (2 * scale)
        if norm2 == 0:
            raise Bad(f"line {number}: the zero vector")
        if not (81 * unit2 <= 100 * norm2 <= 121 * unit2):
            raise Bad(f"line {number}: a point whose norm is not between 0.9 and 1.1")
        if line in seen:
            raise Bad(f"line {number}: the same point as an earlier line")
        seen.add(line)
        points.append(point)
    return points


def ceil_sqrt(t):
    """The least whole number k with k * k >= t, for a whole number t >= 0."""
    return 0 if t <= 0 else math.isqrt(t - 1) + 1


def pair_figure(p, q):
    """The figure of one pair of points (whole numbers): the least whole m with m >= 10^12 cos(p, q) + SLACK_E12, for
    a pair at an acute or right angle; None for an obtuse one (it cannot hold the code's largest cosine, below)."""
    dot = sum(map(operator.mul, p, q))
    if dot < 0:
        return None
    norms = sum(x * x for x in p) * sum(x * x for x in q)
    if dot * dot >= norms:
        raise Bad("two points on one ray from the origin (a cosine of 1)")
    # m - a/b >= 10^12 * dot / sqrt(norms), slack a/b = 1/100: (b*m - a) * sqrt(norms) >= b * 10^12 * dot.
    a, b = SLACK_E12
    k = ceil_sqrt(-(-(b * 10 ** 12) ** 2 * dot * dot // norms))   # least k >= 0 with k^2 * norms >= (b 10^12 dot)^2
    return -(-(k + a) // b)                                       # least m with b*m - a >= k


def figure(points):
    """The code's figure (module docstring): a whole number of 10^-12, the largest cosine plus SLACK, rounded up."""
    figures = [f for f in (pair_figure(points[i], points[j]) for i, j in candidates(points)) if f is not None]
    if not figures:
        raise Bad("no two points at an acute angle, which no code of more than twice the dimension can be")
    return max(figures)


def candidates(points):
    """The pairs (i, j) whose float cosine is within SCREEN of the largest float cosine: among them, always, the pair
    that holds the code's largest cosine (module docstring)."""
    unit = []
    for p in points:   # (each coordinate below 10^COORDINATE_CHARS: float() rounds it correctly, never to infinity)
        f = [float(x) for x in p]
        r = math.sqrt(sum(x * x for x in f))
        unit.append([x / r for x in f])
    best, pairs = -2.0, []
    for i in range(len(unit)):
        ui = unit[i]
        for j in range(i + 1, len(unit)):
            c = sum(map(operator.mul, ui, unit[j]))
            if c >= best - SCREEN:
                if c > best:
                    best = c
                    pairs = [(c2, i2, j2) for c2, i2, j2 in pairs if c2 >= best - SCREEN]
                pairs.append((c, i, j))
    if best <= 0:
        raise Bad("no two points at an acute angle, which no code of more than twice the dimension can be")
    return [(i, j) for c, i, j in pairs if c >= best - SCREEN]


def records(path):
    """{(d, N): record, a whole number of 10^-12} from a records file (bee/judge/records.tsv): lines
    « d N record_e12 text » separated by tabs, # starting a comment."""
    table = {}
    with open(path, encoding="ascii") as f:
        for line in f:
            if not line.strip() or line.startswith("#"):
                continue
            d, n, value, text = line.rstrip("\n").split("\t")[:4]
            key = (int(d), int(n))
            if key in table or not 0 < int(value) <= 10 ** 12:
                raise ValueError(f"records: bad or repeated line for {d} {n}")
            table[key] = int(value)
    return table


def excess(fig, record):
    """How far a figure is from beating a record, in 10^-12: 0 or less beats it (the figure is record - 1 or less)."""
    return fig - (record - 1)


def text_e12(value):
    """A whole number of 10^-12 as the table prints a cosine: 0.xxxxxxxxxxxx."""
    sign = "-" if value < 0 else ""
    whole, frac = divmod(abs(value), 10 ** 12)
    return f"{sign}{whole}.{frac:012d}"


def main(argv):
    """The project's own check: every code under codes/ that bee/judge/records.tsv lists, read and figured.
    Usage: python3 -I bee/judge/sphere.py [<repository root>]   (exit 1 when a code is not one)."""
    import os
    root = argv[1] if len(argv) > 1 else "."
    table = records(os.path.join(root, "bee", "judge", "records.tsv"))
    bad = 0
    for (d, n), record in sorted(table.items()):
        path = os.path.join(root, "codes", f"d{d}", f"n{n}.txt")
        if not os.path.isfile(path):
            continue
        with open(path, "rb") as f:
            data = f.read(MAX_BYTES + 1)
        try:
            fig = figure(parse(data, d, n))
        except Bad as why:
            print(f"codes/d{d}/n{n}.txt: NOT A CODE: {why}")
            bad += 1
            continue
        e = excess(fig, record)
        verdict = "BEATS the record" if e <= 0 else f"short of the record by {e} x 10^-12"
        print(f"codes/d{d}/n{n}.txt: figure {text_e12(fig)}, record {text_e12(record)}: {verdict}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
