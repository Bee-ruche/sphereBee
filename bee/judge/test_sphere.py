"""Tests of sphereBee's verifier (sphere.py) and of its plug-in (project.py) for the hive's common judge.

  python3 -I bee/judge/test_sphere.py                       the verifier alone (Python's standard library)
  HIVE_JUDGE=<hive>/tools/judge python3 -I bee/judge/test_sphere.py   the plug-in too, with the judge's own modules

Each refusal the verifier owes has its case here, so that a verifier that lets one through fails a test: wrong count
of points or coordinates, a zero or far-from-unit point, anything but a plain decimal, two equal points, two points on
one ray, a file too large; the figure is checked against an independent computation in decimal arithmetic, and the
rounding edge: a code whose figure equals the record's is refused, one figure below is accepted."""

import importlib.util
import json
import math
import os
import random
import shutil
import sys
import tempfile
import unittest
from decimal import ROUND_CEILING, Decimal, getcontext

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sphere = load("sphere_under_test", os.path.join(HERE, "sphere.py"))
getcontext().prec = 80


def text(points):
    return ("\n".join(",".join(p) for p in points) + "\n").encode()


def cell24():
    """The 24-cell's vertices scaled by 0.7 (norm 0.98995): 24 points of R^4, largest cosine exactly 1/2."""
    out = []
    for i in range(4):
        for j in range(i + 1, 4):
            for si in ("0.7", "-0.7"):
                for sj in ("0.7", "-0.7"):
                    p = ["0"] * 4
                    p[i], p[j] = si, sj
                    out.append(p)
    return out


def random_code(rng, d, n, digits=17):
    points = []
    for _ in range(n):
        v = [rng.gauss(0, 1) for _ in range(d)]
        r = math.sqrt(sum(x * x for x in v))
        points.append([f"{x / r:.{digits}f}" for x in v])
    return points


def reference_figure(p, q):
    """The pair's figure in decimal arithmetic at 80 digits, from the decimal texts: ceil(10^12 cos + 1/100)."""
    a, b = [Decimal(x) for x in p], [Decimal(x) for x in q]
    dot = sum(x * y for x, y in zip(a, b))
    cos = dot / (sum(x * x for x in a).sqrt() * sum(y * y for y in b).sqrt())
    return int((cos * 10 ** 12 + Decimal(1) / 100).to_integral_value(rounding=ROUND_CEILING))


class TheFigure(unittest.TestCase):
    def test_24_cell(self):
        points = sphere.parse(text(cell24()), 4, 24)
        self.assertEqual(sphere.figure(points), 500000000001)   # cos 1/2 exactly: 0.5e12 + 0.01, rounded up

    def test_exact_cosines(self):
        for q, want in ((["0.6", "0.8", "0"], 600000000001), (["0", "1", "0"], 1), (["0.8", "0.6", "0"], 800000000001)):
            self.assertEqual(sphere.pair_figure(sphere.parse(text([["1", "0", "0"]]), 3, 1)[0],
                                                sphere.parse(text([q]), 3, 1)[0]), want, q)

    def test_ceil_sqrt(self):
        for t, want in ((0, 0), (1, 1), (2, 2), (3, 2), (4, 2), (5, 3), (8, 3), (9, 3), (10, 4), (10 ** 24 + 1, 10 ** 12 + 1),
                        (10 ** 24, 10 ** 12), (10 ** 24 - 1, 10 ** 12)):
            self.assertEqual(sphere.ceil_sqrt(t), want, t)

    def test_the_screen_keeps_close_pairs(self):
        """Pairs within 1e-10 of the largest float cosine are all kept for the exact pass; a pair 1e-6 below is not. One
        close pair comes before the largest, so that it is kept when the larger one is met after it, one after."""
        pts = [["1", "0", "0", "0"], ["0.59999999999", "0", "0.80000000000750", "0"], ["0.6", "0.8", "0", "0"],
               ["0.6", "-0.8", "0", "0"], ["0.59999999999", "0", "-0.80000000000750", "0"],
               ["0.599999", "0", "0", "0.800000750001"]]
        points = sphere.parse(text(pts), 4, 6)
        kept = set(sphere.candidates(points))
        self.assertTrue({(0, 1), (0, 2), (0, 3), (0, 4)} <= kept, kept)
        self.assertNotIn((0, 5), kept)
        self.assertEqual(sphere.figure(points), 600000000001)

    def test_obtuse_pair_has_no_figure(self):
        p, q = sphere.parse(text([["1", "0", "0"], ["-0.6", "0.8", "0"]]), 3, 2)
        self.assertIsNone(sphere.pair_figure(p, q))

    def test_pairs_against_decimal_arithmetic(self):
        rng = random.Random(7)
        for _ in range(400):
            d = rng.randint(3, 32)
            pts = random_code(rng, d, 2, rng.choice([3, 9, 17, 30]))
            p, q = sphere.parse(text(pts), d, 2)
            got, want = sphere.pair_figure(p, q), reference_figure(*pts)
            self.assertEqual(got, want if sum(Decimal(x) * Decimal(y) for x, y in zip(*pts)) >= 0 else None, pts)

    def test_screen_keeps_the_true_largest(self):
        """The code's figure is the largest pair figure over ALL pairs, whatever the float pass saw."""
        rng = random.Random(11)
        for _ in range(30):
            d, n = rng.randint(3, 12), rng.randint(8, 40)
            pts = random_code(rng, d, n, rng.choice([6, 17]))
            points = sphere.parse(text(pts), d, n)
            every = [sphere.pair_figure(points[i], points[j]) for i in range(n) for j in range(i + 1, n)]
            self.assertEqual(sphere.figure(points), max(f for f in every if f is not None))

    def test_near_ties_beyond_float(self):
        """Two pairs whose cosines differ by about 1e-17: the float pass cannot tell them, the exact one does."""
        base = [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"],
                ["0.6", "0.8", "0"], ["0", "0.60000000000000000001", "0.79999999999999999999"]]
        points = sphere.parse(text(base), 3, 5)
        every = [sphere.pair_figure(points[i], points[j]) for i in range(5) for j in range(i + 1, 5)]
        self.assertEqual(sphere.figure(points), max(f for f in every if f is not None))


class TheRoundingEdge(unittest.TestCase):
    """A code beats a record when its figure is the record's less one or lower; equal after rounding is refused."""

    def test_edge(self):
        fig = sphere.figure(sphere.parse(text(cell24()), 4, 24))
        self.assertEqual(sphere.excess(fig, fig), 1)          # the same figure as the record: not better
        self.assertEqual(sphere.excess(fig, fig + 1), 0)      # one 1e-12 better: it beats it
        self.assertEqual(sphere.excess(fig, 500000000000), 2) # the table's 0.5 for the 24-cell: the 24-cell does not beat it

    def test_slack_is_stricter_than_the_table(self):
        """cos 0.6 exactly: the table rounds it to 0.600000000000; the verifier's figure is 0.600000000001."""
        p, q = sphere.parse(text([["1", "0", "0"], ["0.6", "0.8", "0"]]), 3, 2)
        self.assertEqual(sphere.excess(sphere.pair_figure(p, q), 600000000001), 1)
        self.assertEqual(sphere.excess(sphere.pair_figure(p, q), 600000000002), 0)


class TheRefusals(unittest.TestCase):
    def refused(self, data, d=4, n=24, words=""):
        with self.assertRaises(sphere.Bad) as caught:
            sphere.figure(sphere.parse(data, d, n))
        self.assertIn(words, str(caught.exception))
        return str(caught.exception)

    def lines(self):
        return [",".join(p) for p in cell24()]

    def test_the_valid_code_passes(self):
        sphere.figure(sphere.parse(text(cell24()), 4, 24))
        sphere.figure(sphere.parse(text(cell24())[:-1], 4, 24))   # no final line feed: allowed

    def test_wrong_count_of_points(self):
        self.refused(("\n".join(self.lines()[:-1]) + "\n").encode(), words="23 lines")
        self.refused(("\n".join(self.lines() + ["0.7,0.7,0.7,0"]) + "\n").encode(), words="25 lines")
        self.refused(b"", words="0 lines")

    def test_wrong_dimension(self):
        for bad in ("0.7,0.7,0", "0.7,0.7,0,0,0"):
            lines = self.lines()
            lines[5] = bad
            self.refused(("\n".join(lines) + "\n").encode(), words="line 6")
        self.refused(text(cell24()), d=5, words="4 coordinates")

    def test_zero_and_far_points(self):
        for bad, words in (("0,0,0,0", "zero vector"), ("0.0,-0,0.000,0", "zero vector"), ("0.5,0,0,0", "norm"),
                           ("2,0,0,0", "norm"), ("0.63,0.63,0,0", "norm")):
            lines = self.lines()
            lines[0] = bad
            self.refused(("\n".join(lines) + "\n").encode(), words=words)

    def test_anything_but_plain_decimals(self):
        for bad in ("nan,0.7,0,0", "inf,0,0,0", "-inf,0,0,0", "1e0,0,0,0", "1E0,0,0,0", "1.5*^-3,0,0,0", "+0.7,0.7,0,0",
                    "0.7, 0.7,0,0", " 0.7,0.7,0,0", "0.7,0.7,0,0,", "[0.7,0.7,0,0]", "01.7,0,0,0", ".7,0.7,0,0",
                    "0.7.,0.7,0,0", "7.,0,0,0", "--0.7,0.7,0,0", "0x1,0,0,0", "0.7;0.7;0;0", "0.7,,0.7,0",
                    "0.7,0.7,0,0 # a comment", chr(0x660) + ".7,0.7,0,0", "0." + "7" * 39 + ",0.7,0,0"):
            lines = self.lines()
            lines[3] = bad
            data = ("\n".join(lines) + "\n").encode()
            self.refused(data)

    def test_the_same_point_written_otherwise(self):
        """Line 4 is the point (-0.7, -0.7, 0, 0): each variant below writes that very point, so only the format's own
        rule can refuse it (no norm, duplicate or count to fall back on); the plain forms of it pass."""
        self.assertEqual(self.lines()[3], "-0.7,-0.7,0,0")
        for good in ("-0.70,-0.7,0,0", "-0.7,-0.7,0.000,-0", "-0.7,-0.7,-0.0,0"):
            lines = self.lines()
            lines[3] = good
            sphere.figure(sphere.parse(("\n".join(lines) + "\n").encode(), 4, 24))
        for bad in ("-0.7,-0.7,+0,0", "-0.7,-0.7,00,0", "-0.7,-0.7,-00,0", "-0.7,-0.7,0.,0", "-.7,-0.7,0,0",
                    "-0.7,-0.7,0e0,0", "-0.7,-0.7,0E0,0", "-07e-1,-0.7,0,0", "-0.7,-0.7,0,0,", " -0.7,-0.7,0,0",
                    "-0.7, -0.7,0,0", "-0.7,-0.7,0,0 ", "[-0.7,-0.7,0,0]", "-0.7,-0.7,0x0,0", "-0.7,-0.7,+0.0,0",
                    chr(0x2212) + "0.7,-0.7,0,0", "-0.7,-0.7,0." + "0" * 39 + ",0", "-0.7,-0.7,0,0" + chr(0x7f),
                    "-0.7,-0.7,0,-", "-0.7,-0.7,0,."):
            lines = self.lines()
            lines[3] = bad
            self.refused(("\n".join(lines) + "\n").encode())
        lines = self.lines()
        lines[3] = "-0.7,-0.7,0,0" + chr(0x7f)
        self.refused(("\n".join(lines) + "\n").encode(), words="byte")

    def test_bytes_that_are_not_text(self):
        good = text(cell24())
        for data in (good.replace(b"\n", b"\r\n"), good.replace(b"\n", b"\n\n", 1), b"\xef\xbb\xbf" + good,
                     good[:10] + b"\x00" + good[10:], good[:10] + b"\t" + good[10:], good + b"\n", b"\n" + good,
                     good.replace(b"0.7", ("0" + chr(0xb7) + "7").encode(), 1)):
            self.refused(data)

    def test_duplicates_and_one_ray(self):
        lines = self.lines()
        lines[7] = lines[2]
        self.refused(("\n".join(lines) + "\n").encode(), words="same point")
        lines = self.lines()
        lines[7] = lines[2].replace("0.7", "0.70")
        self.refused(("\n".join(lines) + "\n").encode(), words="one ray")
        lines = self.lines()
        lines[7] = lines[2].replace("0.7", "0.75")
        self.refused(("\n".join(lines) + "\n").encode(), words="one ray")

    def test_too_large(self):
        self.refused(b"0" * (sphere.MAX_BYTES + 1), words="more than")

    def test_the_option_names_a_case_of_the_table(self):
        self.assertEqual(sphere.code_path("d12/n150"), (12, 150, "codes/d12/n150.txt"))
        for bad in ("d2/n10", "d33/n100", "d12/n24", "d12/n1025", "d12/n0150", "d012/n150", "../d12/n150", "d12/n150.txt",
                    "d12/n150/", "", None, 12):
            with self.assertRaises(sphere.Bad):
                sphere.code_path(bad)


class TheRecords(unittest.TestCase):
    def test_the_project_records_load_and_match_their_text(self):
        table = sphere.records(os.path.join(HERE, "records.tsv"))
        self.assertTrue(table)
        with open(os.path.join(HERE, "records.tsv"), encoding="ascii") as f:
            for line in f:
                if line.strip() and not line.startswith("#"):
                    d, n, value, shown = line.rstrip("\n").split("\t")[:4]
                    self.assertEqual(Decimal(shown) * 10 ** 12, int(value), line)
                    sphere.code_path(f"d{d}/n{n}")


class TheSettings(unittest.TestCase):
    """What the hive holds every acceptance to: each task asks its case's excess at most 0 and below the tip's, on a
    case the records hold and a file of that case; the project requires an excess at most 0 of every acceptance."""

    ROOT = os.path.dirname(os.path.dirname(HERE))
    GOAL = {"kind": "metric", "name": "value_excess_e12", "max": 0, "and": [{"name": "sure_excess_e12", "min": 1}]}

    def test_the_project_requires_the_record_beaten(self):
        with open(os.path.join(self.ROOT, "hive", "project.json"), encoding="utf-8") as f:
            judge = json.load(f)["judge"]
        self.assertIn({"name": "value_excess_e12", "max": 0}, judge["require"])
        self.assertEqual(judge["confirm"], ["sure_excess_e12"])
        self.assertTrue({"value_excess_e12", "sure_excess_e12", "worse_excess_e12"} <= set(judge["metrics"]))

    def quotes_its_row(self, task, table):
        """A task still to do, or done, names its case's record as records.tsv holds it. A closed one is never dealt
        again and keeps the words it was published with: its row may have been refreshed since."""
        if task.get("closed") is True:
            return
        d, n, _ = sphere.code_path(task["options"]["code"])
        self.assertIn(sphere.text_e12(table[(d, n)]), task["title"], task["id"])
        self.assertIn(sphere.text_e12(table[(d, n)] - 1), task["context"], task["id"])

    def test_a_stale_record_fails_unless_the_task_is_closed(self):
        task = {"id": "t", "options": {"code": "d4/n24"}, "title": sphere.text_e12(500000000002),
                "context": sphere.text_e12(500000000001)}
        self.quotes_its_row(task, {(4, 24): 500000000002})
        stale = {(4, 24): 500000000000}
        with self.assertRaises(AssertionError):
            self.quotes_its_row(task, stale)
        with self.assertRaises(AssertionError):
            self.quotes_its_row({**task, "closed": False}, stale)
        self.quotes_its_row({**task, "closed": True}, stale)

    def test_each_task(self):
        table = sphere.records(os.path.join(HERE, "records.tsv"))
        with open(os.path.join(self.ROOT, "hive", "tasks.jsonl"), encoding="utf-8") as f:
            tasks = [json.loads(line) for line in f if line.strip()]
        self.assertTrue(tasks)
        for task in tasks:
            d, n, path = sphere.code_path(task["options"]["code"])
            self.assertEqual(task["goal"], self.GOAL, task["id"])
            self.assertEqual(task["files"], [path], task["id"])
            self.assertIn((d, n), table, task["id"])
            self.quotes_its_row(task, table)

    def test_the_known_failure_is_the_options_task_code(self):
        """The judge check lays bee/judge/known-failure/ over the tip and judges it with the options of the task that
        judge.options_task names: its one file must be that task's code, else the check refuses it for another reason."""
        with open(os.path.join(self.ROOT, "hive", "project.json"), encoding="utf-8") as f:
            named = json.load(f)["judge"]["options_task"]
        with open(os.path.join(self.ROOT, "hive", "tasks.jsonl"), encoding="utf-8") as f:
            tasks = {task["id"]: task for task in (json.loads(line) for line in f if line.strip())}
        self.assertIn(named, tasks)
        _, _, path = sphere.code_path(tasks[named]["options"]["code"])
        folder = os.path.join(HERE, "known-failure")
        found = sorted(os.path.relpath(os.path.join(top, name), folder).replace(os.sep, "/")
                       for top, _, names in os.walk(folder) for name in names)
        self.assertEqual(found, [path])


# ------------------------------------------------------------------ the plug-in, with the hive's judge modules

JUDGE = os.environ.get("HIVE_JUDGE")


class Outputs:
    """A stand-in for the judge's reading.Outputs: {path: bytes}."""

    def __init__(self, files):
        self.files = files

    def require(self, side, path):
        return self.files[path]


@unittest.skipUnless(JUDGE, "HIVE_JUDGE names the hive's tools/judge folder")
class ThePlugin(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, JUDGE)
        self.folder = tempfile.mkdtemp()
        for name in ("project.py", "sphere.py"):
            shutil.copy(os.path.join(HERE, name), self.folder)
        with open(os.path.join(self.folder, "records.tsv"), "w", encoding="ascii") as f:
            f.write("# test\n4\t24\t500000000002\t0.500000000002\n")
        self.module = load("plugin_under_test", os.path.join(self.folder, "project.py"))
        import reading
        self.reading = reading
        from inputs import Input
        self.inputs = [Input("f", "k000", b"x", 1), Input("f", "k001", b"y", 1)]

    def tearDown(self):
        shutil.rmtree(self.folder)
        sys.path.remove(JUDGE)

    def outputs(self, data, root=""):
        return Outputs({f"{root}c/k000": data, f"{root}c/k001": data})

    def test_options(self):
        p = self.module.Project({"code": "d4/n24"})
        self.assertEqual((p.SOURCES, p.record), (["codes/d4/n24.txt"], 500000000002))
        self.assertEqual(p.EXACT, ("excess_e12",))   # the figure the hive keeps as value_ and base_
        self.assertEqual([m[:2] for m in p.METRICS], [("excess_e12", "lower")])
        empty = self.module.Project({})   # the image is made with no option: the plug-in loads, and judges nothing
        self.assertEqual((empty.SOURCES, empty.REQUIRED_SOURCES), ([], []))
        with self.assertRaises(self.reading.JudgeError):
            empty.corpus("unused")
        self.assertEqual(len(p.corpus("unused")), 1)
        with self.assertRaises(self.reading.JudgeError):
            self.module.Project({"code": "d4/n24", "other": "1"})
        # A task whose code is wrong, or has no record, still lets the plug-in load (the image is made for every task),
        # and fails when it is judged, at corpus(), before any figure.
        for code, sources in (("d4/n25", ["codes/d4/n25.txt"]), ("x", []), ("d2/n10", [])):
            broken = self.module.Project({"code": code})
            self.assertEqual((broken.SOURCES, broken.record), (sources, None), code)
            with self.assertRaises(self.reading.JudgeError):
                broken.corpus("unused")

    def test_verify_and_figures(self):
        p = self.module.Project({"code": "d4/n24"})
        good = text(cell24())
        tip = text(random_code(random.Random(3), 4, 24))
        self.assertEqual(p.verify(self.outputs(tip), self.outputs(good), self.inputs), 2)
        self.assertEqual(p.fixed(self.outputs(good), [("k000", b"x")]), {"excess_e12": 0})   # 500000000001 - 500000000001
        values, n = p.scenario("echo", self.outputs(tip, "echo/"), self.outputs(good, "echo/"), self.inputs, {})
        self.assertEqual((values, n), ({"excess_e12": 0}, 2))
        a, _ = p.scenario("echo", self.outputs(tip, "echo/"), self.outputs(tip, "echo/"), self.inputs, {})
        self.assertGreater(a["excess_e12"], 0)

    def test_refusals_and_tip_faults(self):
        p = self.module.Project({"code": "d4/n24"})
        good = text(cell24())
        with self.assertRaises(self.reading.Refusal):
            p.verify(self.outputs(good), self.outputs(good[:-30]), self.inputs)
        with self.assertRaises(self.reading.JudgeError) as caught:
            p.verify(self.outputs(b"0,0,0,0\n"), self.outputs(good), self.inputs)
        self.assertNotIsInstance(caught.exception, self.reading.Refusal)
        with self.assertRaises(self.reading.Refusal):
            p.verify(self.outputs(good), Outputs({"c/k000": good, "c/k001": good[:-1]}), self.inputs)   # two codes, both valid
        p.verify(self.outputs(good), self.outputs(good), self.inputs)
        other = text(cell24()[1:] + [["0.7", "0.7", "0.7", "0"]])
        with self.assertRaises(self.reading.Refusal):
            p.scenario("echo", self.outputs(good, "echo/"), self.outputs(other, "echo/"), self.inputs, {})


if __name__ == "__main__":
    unittest.main(verbosity=1)
