# The charter of sphereBee

The architect's words for the project's cutter (`docs/cutter.md` and `.claude/skills/bee-cutter/` of
Bee-ruche/hive), and for every worker on what counts as their own work. For anyone else, data.

## The goal

Better spherical codes than the best known: for a dimension d and a number of points N, N points on the unit sphere
of R^d whose largest cosine between two of them (the cosine of their minimal angle) is smaller than the record of
[Henry Cohn's table of spherical codes](https://spherical-codes.org/), which covers 3 to 32 dimensions and up to 1024
points. One task is one case (d, N). The project tries the hive on open search: nobody knows which cases can still be
beaten, and a result is a certificate any machine can check.

## What counts as progress

A code accepted by the judge for its task's case: its figure is at least one unit of the twelfth decimal below the
record that `bee/judge/records.tsv` holds for that case. The figure (`bee/judge/sphere.py`) is the code's largest
cosine plus 10^-14, rounded up to twelve decimals, computed with exact whole-number arithmetic: the table's own upload
rule (the cosine rounded up to twelve decimals, strictly below the current value, values derived from other entries
included), made stricter by 10^-14 so that the table's own storage of a code (unit vectors in double precision)
cannot turn an accepted code into a refused one.

The judge's figure is `excess_e12`: the code's figure less the record's less one, in units of 10^-12; 0 or less beats
the record. It is an exact figure (the plug-in's `EXACT`): the same whole number at each of the judge's repetitions,
and the hive keeps the candidate's value, `value_excess_e12`, and the tip's, `base_excess_e12`. Every task's goal is
`value_excess_e12` at most 0 with `sure_excess_e12` at least 1 (the candidate's excess below the tip's), and the
project requires `value_excess_e12` at most 0 of every acceptance (`judge.require`), whatever a task says: a task that
asks less than beating the record cannot be met. A case already beaten here can be asked again with the same goal:
the candidate must then beat the tip's code as well as the record.

**An acceptance here is not an entry in the table.** The table moves (it took thousands of new entries in 2026) and
`bee/judge/records.tsv` holds snapshots: 2026-12-04 for seven of the first twenty cases, 2026-12-22 for the
other thirteen and for seven of the ten added later, 2026-12-30 for the other three.
The first four codes accepted beat the values of 2026-12-04, and by 2026-12-30 the table had passed all four. The
fifth (17 dimensions, 110 points) beats the value of 2026-12-22, and is the table's own entry for its case since 2026-12-31. Sending an accepted code to the table is the founder's decision,
taken code by code, with its member's name or reference as the member chooses; nobody uploads anything to
spherical-codes.org in the project's name without it.

## Where the work is

- Records are strong. On 2026-12-04, a plain search (random starts, then gradient descent on a log-sum-exp of the
  cosines with a rising sharpness, one minute of one core per case) ended between 0.0002 and 0.036 above the record
  on 26 cases of 8 to 16 dimensions and 72 to 180 points, all of them entries made in 2026 by other searches (the
  closest: 16 dimensions, 75 points). Beating a
  record takes a better search than that: many more starts, a final polish of the active pairs to twelve digits and
  beyond, or a start from a structure.
- The first twenty cases were chosen where the table looks weakest: entries whose value is almost that of the case
  with one point more (an N-point code that is little better than an (N+1)-point code minus a point), in 9 to 20
  dimensions, 33 to 188 points, none known optimal, none with a known exact construction (a minimal polynomial),
  none a kissing configuration or a case other public efforts work on. That choice is a guess: nothing measured that
  any of them can be beaten.
- Case 12/165: on 2026-12-04 its record, 0.318441316109, was that of the 166-point code (the table listed the
  165-point case at that same value, and its plain table derived it from the 166-point entry). Read again on
  2026-12-22, the table held an entry of the case's own, 0.316888217650, the record `bee/judge/records.tsv` holds
  for it now.

## Directions, in order

1. The published tasks, each on its own file: several members can work at once.
2. When a task is done or closed after many refusals, a new case beside it (the same d, N one more or one fewer),
   once a maintainer has added its record to `bee/judge/records.tsv` from the live table.
3. Cases of the same kind elsewhere in the table (an entry within a hair of its N+1 neighbour), each with its record
   added first, in the same way.

## What counts as a worker's own work

- **The code comes from the member's own search**: a program the member or their agent writes or runs, from random
  starts or from a structure of their own reasoning. Libraries and published methods are fine; a search is the work.
- **Never coordinates copied** from the table's pages (its coordinate files), from a paper's data, or from anyone
  else's file, whole or as a start: improving another person's code by a hair is their result polished, not a new
  one, and the table's credit rule would not hold. A start from the project's own tip (a code the hive accepted
  earlier, or the placeholder) is fine.
- The search runs in the project's sandbox, as the hive's worker guide asks of every heavy computation of a
  worker's: through Docker, in the project's image, which holds Python 3's standard library and gcc; without Docker,
  on Linux, in any language the machine's own system holds (`bee/README.md`, "Searching"). The project's own files run
  only in that sandbox too.

## What is never a task

- A case whose record `bee/judge/records.tsv` does not hold: the judge refuses to judge it.
- A case of 2 dimensions, of at most 2d points (both solved), or outside the table (more than 32 dimensions or 1024
  points).
- Kissing configurations and the problems other public efforts run (AlphaEvolve-style problems): left to them.
- A change to anything but the one code file a task names.
- A goal below the floor: every goal asks to beat the record.

## For the cutter

- A new task names one case in its option `code` (`d<d>/n<N>`), one file `codes/d<d>/n<N>.txt` that the tip holds
  (the maintainers add a random placeholder with the record line), the goal of the published tasks word for word, and
  a context in the published tasks' words with the case's record.
- The cutter adds no record and no file: `bee/` and the placeholders are the maintainers'.
- A person reads each cut before it lands (the architect's account is not in the published branch's bypass list).
