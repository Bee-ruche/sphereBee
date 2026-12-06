"""sphereBee's plug-in for the hive's common judge (docs/common-judge.md of Bee-ruche/hive).

A candidate is one file of data, codes/d<d>/n<N>.txt: a spherical code, N points of R^d. Nothing of it runs. The
common judge copies that file (SOURCES, set from the task's option « code ») into its build container, where the
base's build script (bee/judge/build.sh) embeds its bytes, unread, into the base's harness (bee/judge/code.S, an
.incbin; bee/judge/execution.c): the harness writes those bytes back as its output, in every mode. This plug-in,
read from the base and run by the judge on the host, reads them from the frozen outputs and figures the code with
bee/judge/sphere.py: exact whole-number arithmetic, no float in the verdict.

The figure, excess_e12 (lower is better): the code's figure (sphere.py: its largest cosine plus 10^-14, rounded up to
twelve decimals, in units of 10^-12) less the record's figure minus one. 0 or less: the code beats the record that
bee/judge/records.tsv holds for its case, as the table's upload rule asks (smaller after rounding up). The figure is
exact (EXACT, docs/common-judge.md, "Exact figures"): the same whole number at every repetition, or the judge stops;
the hive keeps the candidate's value (value_excess_e12) and the tip's (base_excess_e12). A task's goal is
value_excess_e12 <= 0 with sure_excess_e12 >= 1 (the candidate's excess below the tip's), and the project requires
value_excess_e12 <= 0 of every acceptance whatever the task says.

What the judge refuses: a file that is not a code of its case (sphere.Bad: wrong count of points or coordinates,
anything but plain decimals, a zero or far-from-unit point, two equal points, a file too large), with the reason in
the verifier's own words. What is a failure to judge (the tip's side): the tip's own file for the task is not a code.
"""

import hashlib
import importlib.util
import os

from inputs import Input, perturb
from reading import JudgeError, Refusal

HERE = os.path.dirname(os.path.abspath(__file__))


def _sphere():
    """sphere.py, beside this file in the base (the judge reads the plug-in from the base, never from a candidate)."""
    spec = importlib.util.spec_from_file_location("sphere_bee_verifier", os.path.join(HERE, "sphere.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sphere = _sphere()
OUTPUT = "c"   # the harness's folder: c/<input>, the code's bytes, for every input, in every mode


class Project:
    NAME = "sphere"
    PACKAGES = []
    TOOLING = ["bee/judge"]
    BASE_HEADERS = []
    BUILD = "bee/judge/build.sh"
    PREFIXES = ("sb_",)
    ALLOWED = ()
    SIDES = ("f",)
    SCENARIOS = {"echo": "f"}
    INSTRUCTIONS = ()
    METRICS = [("excess_e12", "lower", "1e-12 of cosine above the record less one (0 or less beats it)")]
    EXACT = ("excess_e12",)   # a whole number computed from the code's bytes alone: the same at every run
    METHOD = {"excess_e12": ("bee/judge/sphere.py on the code's bytes as the harness gives them back: the largest cosine "
                             "between two distinct normalised points, computed with whole numbers, plus 1e-14, rounded up to "
                             "12 decimals, less (the record of bee/judge/records.tsv - 1e-12)")}

    def __init__(self, options):
        code = options.pop("code", None)
        if options:
            raise JudgeError("unknown options: " + ", ".join(sorted(options)))
        self.figures, self.verified = {}, {}
        # The plug-in always loads: the hive also loads it to make the judge's image (with the options of one task, or
        # none), and a task whose code is wrong, or has no record, must not stop the image for every task. What makes a
        # task unusable is said when it is judged (need_code, from corpus(): a failure to judge, code 2, never an
        # acceptance), never here.
        self.d = self.n = self.path = self.record = None
        self.SOURCES, self.REQUIRED_SOURCES, self.VERIFICATION = [], [], {}
        self.unusable = "the task names no code (its option code, d<dimension>/n<points>)"
        if code is None:
            return
        try:
            self.d, self.n, self.path = sphere.code_path(code)
        except sphere.Bad as why:
            self.unusable = f"the task's option code: {why}"
            return
        self.SOURCES, self.REQUIRED_SOURCES = [self.path], [self.path]
        try:
            table = sphere.records(os.path.join(HERE, "records.tsv"))
        except (OSError, ValueError) as why:
            self.unusable = f"bee/judge/records.tsv: {why}"
            return
        if (self.d, self.n) not in table:
            self.unusable = f"bee/judge/records.tsv holds no record for dimension {self.d}, {self.n} points"
            return
        self.record, self.unusable = table[(self.d, self.n)], None
        self.VERIFICATION = {"code": f"d{self.d}/n{self.n}", "record_e12": self.record}
        # self.figures: sha256 of a code's bytes -> its excess (or the Bad it raised);
        # self.verified: "A", "B" -> sha256 of the bytes each gave in verification.

    def need_code(self):
        if self.unusable is not None:
            raise JudgeError(self.unusable)

    # -------------------------------------------------------------- inputs (the harness ignores what they hold)

    def corpus(self, tooling):
        self.need_code()
        return [("k000", b"sphere")]

    def verification(self, rng, corpus):
        return [Input("f", name, data, len(data)) for name, data in corpus + [("k001", rng.randbytes(8))]]

    def repetition(self, rng, corpus):
        return [Input("f", name, data, len(data)) for name, data in perturb(rng, corpus)]

    def instructions(self, rng, corpus, prefix):
        return []

    # -------------------------------------------------------------- the figure

    def excess(self, data):
        """The excess of a code's bytes, computed once per distinct bytes; sphere.Bad if they are not a code."""
        key = hashlib.sha256(data).hexdigest()
        if key not in self.figures:
            try:
                self.figures[key] = sphere.excess(sphere.figure(sphere.parse(data, self.d, self.n)), self.record)
            except sphere.Bad as why:
                self.figures[key] = why
        value = self.figures[key]
        if isinstance(value, sphere.Bad):
            raise value
        return value

    def code_of(self, outputs, root, inputs):
        """The one code a variant's harness gave back in a mode: the same bytes for every input."""
        found = {outputs.require("f", f"{root}{OUTPUT}/{e.name}") for e in inputs if e.side == "f"}
        if len(found) != 1:
            raise Refusal("the harness gave back different bytes for two inputs of one mode")
        return found.pop()

    def verify(self, a, b, inputs):
        data_a, data_b = self.code_of(a, "", inputs), self.code_of(b, "", inputs)
        try:
            self.excess(data_a)
        except sphere.Bad as why:
            raise JudgeError(f"the tip's own {self.path} is not a code of its case: {why}") from None
        try:
            self.excess(data_b)
        except sphere.Bad as why:
            raise Refusal(f"{self.path} is not a code of its case: {why}") from None
        self.verified = {"A": hashlib.sha256(data_a).hexdigest(), "B": hashlib.sha256(data_b).hexdigest()}
        return sum(1 for e in inputs if e.side == "f")

    def fixed(self, outputs, corpus):
        return {"excess_e12": self.excess(self.code_of(outputs, "", [Input("f", name, d, len(d)) for name, d in corpus]))}

    def scenario(self, s, a, b, inputs, measurement):
        """Each output of the timed run is the code's bytes, the very bytes its variant gave in verification."""
        data = self.code_of(b, f"{s}/", inputs)
        key = hashlib.sha256(data).hexdigest()
        if key not in self.verified.values():
            if key == hashlib.sha256(self.code_of(a, f"{s}/", inputs)).hexdigest():
                raise JudgeError("the tip's harness gave back other bytes in a timed run than in verification")
            raise Refusal("the harness gave back other bytes in a timed run than in verification")
        return {"excess_e12": self.excess(data)}, sum(1 for e in inputs if e.side == "f")
