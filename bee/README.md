# The tooling of sphereBee

## A code, and its figure

A code is the file `codes/d<d>/n<N>.txt` of its case: N points of R^d.

- ASCII text, lines ended by a line feed (no carriage return), one final line feed allowed, no blank line;
- exactly N lines, each exactly d coordinates separated by single commas, with no space, bracket or other text;
- each coordinate a plain decimal: an optional minus sign, an integer part with no leading zero (`0` alone allowed),
  an optional point followed by one digit or more; no exponent, no plus sign; 40 characters at most;
- each point of norm between 0.9 and 1.1; no two points equal, nor on one ray from the origin; 2 MiB at most.

That is a stricter subset of the table's upload format (https://spherical-codes.org/upload-code): a file accepted
here uploads as it is.

The figure (`judge/sphere.py`): the largest cosine between two distinct points, each normalised, plus 10^-14, rounded
up to twelve decimals; a whole number of 10^-12. Every point is read as whole numbers, and each pair that may hold the
largest cosine (a float pass keeps every pair within 10^-9 of its largest, far beyond its own error) is computed with
whole numbers only, so the figure is exact. A code beats a record R (`judge/records.tsv`, a whole number of 10^-12 as
the table prints it) when its figure is R - 1 or less. The table's own rule is the cosine rounded up to twelve
decimals, strictly below the current value; the 10^-14 more makes this one stricter, so that the table's storage of a
code (unit vectors in double precision) cannot turn a code accepted here into one it refuses.

## The files

- `check_table.py`: run by hand, outside the judge and every workflow: `python3 -I -B bee/check_table.py` lists the rows
  of `records.tsv` that the table has moved past, reading only the site's front page (or a saved copy, as its argument).
- `judge/sphere.py`: the verifier (Python's standard library alone). `python3 -I -B bee/judge/sphere.py` is the
  project's check: every code of `codes/` that `records.tsv` lists, its figure, and whether it beats its record.
- `judge/records.tsv`: the record of each case of a task, from Henry Cohn's table on the date of its group of rows
  (2026-12-04 for seven of the first twenty, 2026-12-22 for the other thirteen and the ten added later; numbers only, with
  the case whose entry gives it: values derived from a code of more points or fewer dimensions count, as the table's
  upload rule says).
- `judge/project.py`: the plug-in of the hive's common judge (`docs/common-judge.md` of Bee-ruche/hive). The task's
  option `code` names the case; the judge copies that one file into its build container, where `judge/build.sh`
  embeds its bytes, unread, into the harness (`judge/code.S`, an `.incbin`; `judge/execution.c`), which writes them
  back unchanged in every mode. The plug-in, run by the judge on the host from the tip, reads them from the frozen
  outputs and figures them with `sphere.py`. Nothing of a candidate runs: it is data at every step.
  When the hive judges no task (the judge's image, `hive measure`, the judge check), it gives the plug-in the options
  of the task `judge.options_task` names in `hive/project.json` (sphere-0001, code d9/n103). Its figure is `excess_e12`, the figure less (the record less one),
  exact (`EXACT`): the hive keeps `value_excess_e12` and `base_excess_e12`, and a task's goal is `value_excess_e12`
  at most 0 with `sure_excess_e12` at least 1. Refused: a file that is not a code of its case, with the verifier's
  reason. A tip whose own file is not a code is a failure to judge, not a refusal.
- `judge/test_sphere.py`: the tests (each refusal, the figure against decimal arithmetic, the rounding edge, the
  plug-in with the hive's judge modules when `HIVE_JUDGE` names them).
- `sandbox/`: where the project's own files run on your machine, and nowhere else.
- `judge/known-failure/` and `judge/known-failure.reason`: a candidate the judge must refuse (the code of d9/n103,
  its line 2 a copy of line 1) and the words of the verifier's reason for refusing it.
- `../.github/workflows/judge-check.yml`: the hive's reference judge check as it stood on 6 December 2026 (its header
  names the commit), on each pull request and each push to `main` and `hive`: the tip judged against itself and the
  known failure refused for its own reason, with the options the hive's image uses; then the tests, the check over
  `codes/`, and the hive's common judge end to end on five made candidates (one that beats a test record, one that
  does not, a file that is not a code and, under a tip that already beats its record, a code worse than that tip and
  one better).

## Sandbox

Two forms, the same as for every project of the hive:

- **The image** (`sandbox/Dockerfile`): Ubuntu, Python 3 and gcc. `AGENTS.md` gives the two commands: build the image (with
  network; it holds nothing of the project), then run the check in it without network, the clone mounted read-only.
- **Without Docker** (`sandbox/sans-docker.sh <command>`, Linux): no network, none of your environment, an empty home;
  the work tree is the one writable place, but for its guarded paths, read-only there: `.git` (its history only),
  `.github`, `.claude`, `.mcp.json`, `AGENTS.md`, `CLAUDE.md`, what the project's settings protect (`bee/`,
  `README.md`, `LICENSE`, `.gitignore`), the settings (`hive/`) and `.gitattributes`. A code, `codes/d<d>/n<N>.txt`,
  is the command's to write. After a run, treat what stays writable as untrusted: the rest of the tree, and any new
  path (an instructions file for an agent among them). `sandbox/test_sandbox.sh sandbox/sans-docker.sh <an empty
  folder>` checks each protection on a throwaway repository it makes there (read its first lines before running it as
  root; never for a worker, never on a machine that is not a throwaway). It shows the machine's own `/usr`: it serves
  this project where Python 3 lives there.
