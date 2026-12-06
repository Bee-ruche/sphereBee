"""The hive's own common judge on sphereBee, end to end: the question it asks of the tip itself, and three made
candidates, each judged as a run of the hive judges it (hive.py's common_judge, then its goal_met).

  python3 -I -B bee/judge/judge_check.py <hive clone> <tip, written out without .git> <empty work folder>

Run by .github/workflows/judge-check.yml after the judge's image is made (judge.py --image-only). Needs Docker, and
root or sudo for mount, as the judge does. For one case (CASE), in a copy of the tip whose records.tsv holds a TEST
record set between two made codes:
  - the tip against itself: judged correct, and its goal not met (not better than the tip);
  - a code better than the test record: correct, sure, and its goal and the project's requirements met (excess 0);
  - a code worse than the test record but better than the tip: correct, its goal not met;
  - a file that is not a code (a point missing): refused (code 1);
  - under a record a case already beat (its tip's excess below 0): a code that beats the record but not the tip,
    refused by sure_excess_e12 alone; a code that beats both, accepted.
The made codes are random codes drawn here (seeded), never a code of the table. Exit 0 when every answer is the one
expected."""

import importlib.util
import json
import math
import os
import random
import shutil
import sys

CASE = "d13/n33"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def random_code(rng, d, n):
    lines = []
    for _ in range(n):
        v = [rng.gauss(0, 1) for _ in range(d)]
        r = math.sqrt(sum(x * x for x in v))
        lines.append(",".join(f"{x / r:.17f}" for x in v))
    return ("\n".join(lines) + "\n").encode()


def main(hive_root, tip, work):
    sphere = load("sphere_check", os.path.join(tip, "bee", "judge", "sphere.py"))
    hive = load("hive_check", os.path.join(hive_root, "tools", "hive", "hive.py"))
    d, n, path = sphere.code_path(CASE)
    with open(os.path.join(tip, "hive", "project.json"), encoding="utf-8") as f:
        settings = json.load(f)["judge"]
    with open(os.path.join(tip, "hive", "tasks.jsonl"), encoding="utf-8") as f:
        task = next(t for t in map(json.loads, f) if (t.get("options") or {}).get("code") == CASE)
    with open(os.path.join(tip, path), "rb") as f:
        tip_figure = sphere.figure(sphere.parse(f.read(), d, n))

    # Two random codes better than the tip's placeholder, the better one under the test record, the other above it.
    rng, found = random.Random("sphereBee judge check"), []
    while len(found) < 2:
        data = random_code(rng, d, n)
        fig = sphere.figure(sphere.parse(data, d, n))
        if fig < tip_figure and all(fig != g for g, _ in found):
            found.append((fig, data))
    (good_fig, good), (worse_fig, worse) = sorted(found)
    record = good_fig + 1   # good's excess is 0: it beats the record; worse's is above 0
    # And a code worse than the tip by 10^-11 or more, judged under a record set just above it (a case solved): the
    # tip's excess A is -10 or less and that code's 0, so it beats the record and only sure_excess_e12 (B below A)
    # refuses it; the better code, under the same record, beats both the tip and the record, and is accepted.
    while True:
        data = random_code(rng, d, n)
        bad_fig = sphere.figure(sphere.parse(data, d, n))
        if bad_fig >= tip_figure + 10:
            break
    behind = data

    def base_with(name, value):
        tree = os.path.join(work, name)
        shutil.copytree(tip, tree, symlinks=True)
        records = os.path.join(tree, "bee", "judge", "records.tsv")
        with open(records, encoding="ascii") as f:
            lines = [line for line in f if not line.startswith(f"{d}\t{n}\t")]
        lines.append(f"{d}\t{n}\t{value}\t{sphere.text_e12(value)}\ttest record of judge_check.py\n")
        with open(records, "w", encoding="ascii") as f:
            f.writelines(lines)
        return tree

    base, solved = base_with("base", record), base_with("solved", bad_fig + 1)   # solved: the tip's excess below -9

    def candidate(name, data, under=None):
        tree = os.path.join(work, name)
        shutil.copytree(under or base, tree, symlinks=True)
        with open(os.path.join(tree, path), "wb") as f:
            f.write(data)
        return tree

    cases = [("the tip itself", base, base, 0, False), ("a better code", base, candidate("good", good), 0, True),
             ("a worse code", base, candidate("worse", worse), 0, False),
             ("not a code", base, candidate("short", b"\n".join(good.split(b"\n")[:n - 1]) + b"\n"), 1, None),
             ("behind a tip that beats its record", solved, candidate("behind", behind, solved), 0, False),
             ("ahead of a tip that beats its record", solved, candidate("ahead", good, solved), 0, True)]
    judge = hive.common_judge(hive_root, options=(settings.get("options") or {}).items(),
                              repetitions=settings.get("repetitions", 10), workdir=None,
                              timeout=settings.get("timeout_seconds", 3600))
    failed = []
    for label, under, tree, code, met in cases:
        answer = judge(under, tree, task, "0" * 40, "1" * 40)
        report = answer.get("report") or {}
        # As the run accepts: the task's goal and every requirement of the project (judge.require).
        goal = (hive.goal_met(task, report) and all(hive.requirement_met(c, report) for c in settings.get("require") or ())) \
            if answer.get("code") == 0 else None
        print(f"{label}: code {answer.get('code')}, figures {json.dumps(report, sort_keys=True)}, goal met: {goal}", flush=True)
        if answer.get("code") != code or goal is not met:
            failed.append(label)
    print(f"tip {sphere.text_e12(tip_figure)}, test record {sphere.text_e12(record)}, better {sphere.text_e12(good_fig)}, "
          f"worse {sphere.text_e12(worse_fig)}")
    if failed:
        sys.exit("the judge check failed: " + "; ".join(failed))
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:]))
