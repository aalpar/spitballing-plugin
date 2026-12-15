"""Contract tests: SKILL.md <-> kernel <-> committed run artifacts.

The unit tests cover the arithmetic. These cover the seams the arithmetic can't
see: whether the rules SKILL.md states in prose match the kernel that audits
runs, and whether the artifact shapes SKILL.md tells a conductor to write are
actually accepted by that kernel.

Every failure here is a bug the unit tests pass straight through, because each
one lives in the gap between two files that are individually correct.
"""
import json
import pathlib
import re
import subprocess
import sys
import unittest

from tools.eval.validate import validate_run
from tools.spitball.band import Candidate, _score, rank_band

ROOT = pathlib.Path(__file__).resolve().parents[3]
SKILL_DIR = ROOT / "plugin" / "skills" / "spitballing"
RUNS = ROOT / "docs" / "spitball"


class TestSkillShipsNoCode(unittest.TestCase):
    """The directory refuses scripts, and allowed-tools beyond Read, Grep, Glob
    and LS, from unverified organizations. The skill states the kernel's rules
    in prose instead of running it; the kernel stays the reference that
    `make check` audits runs against."""

    READ_ONLY = {"Read", "Grep", "Glob", "LS"}

    def _texts(self):
        return {p.name: p.read_text() for p in sorted(SKILL_DIR.glob("*.md"))}

    def test_no_kernel_invocations(self):
        for name, text in self._texts().items():
            with self.subTest(file=name):
                self.assertNotRegex(text, r"python3? -m|tools\.spitball|CLAUDE_PLUGIN_ROOT")

    def test_allowed_tools_is_read_only(self):
        front = re.match(r"\A---\n(.*?)\n---\n", (SKILL_DIR / "SKILL.md").read_text(),
                         re.DOTALL).group(1)
        m = re.search(r"^allowed-tools:(.*)$", front, re.MULTILINE)
        if m:
            entries = {e.strip() for e in m.group(1).split(",")}
            self.assertLessEqual(entries, self.READ_ONLY)

    def test_prose_ranking_weights_match_the_kernel(self):
        m = re.search(r"([\d.]+) × fringe_proximity \+ ([\d.]+) ×\s+value_score",
                      (SKILL_DIR / "SKILL.md").read_text())
        self.assertIsNotNone(m, "no ranking formula in SKILL.md")
        fringe_w, value_w = map(float, m.groups())
        self.assertAlmostEqual(_score(Candidate("f", 0.0, 1.0)), fringe_w)
        self.assertAlmostEqual(_score(Candidate("v", 1.0, 0.0)), value_w)


class TestCandidateRecordContract(unittest.TestCase):
    """SKILL.md tells the conductor to write `obvious`/`in_band` into
    candidates.jsonl; `make check` feeds the same records to `rank`."""

    def _records(self):
        paths = sorted(RUNS.glob("*/candidates.jsonl"))
        self.assertTrue(paths, "no committed run artifacts to check against")
        return [(p, [json.loads(line) for line in p.read_text().splitlines() if line])
                for p in paths]

    def test_committed_artifacts_are_accepted_by_rank(self):
        for path, recs in self._records():
            with self.subTest(run=path.parent.name):
                proc = subprocess.run(
                    [sys.executable, "-m", "tools.spitball", "rank", "--k", "5"],
                    input=json.dumps({"candidates": recs}),
                    capture_output=True, text=True, cwd=ROOT,
                )
                self.assertEqual(
                    proc.returncode, 0,
                    f"{path} cannot be fed to `rank`:\n"
                    f"{proc.stderr.strip()}")

    def test_committed_runs_pass_the_validator(self):
        """`obvious` and `in_band` are written by the conductor but *derived* by
        band.py. result.md is not checked: committed runs predate later kernel
        changes (1ec5be7 reweighting, a925ec6 label fix)."""
        for path, _ in self._records():
            with self.subTest(run=path.parent.name):
                problems = validate_run(path.parent, check_result=False)
                self.assertEqual(problems, [])


class TestRankingWeightIsPinned(unittest.TestCase):
    """band.py calls its weighting 'the one load-bearing creative choice'.

    test_band.py's crossing case does NOT discriminate it: its fixture returns
    the same order under 0.7/0.3, 0.6/0.4 and 0.4/0.6, which is why the retune
    in 1ec5be7 passed untouched. This fixture is chosen to sit *between* the old
    and current weights, so it fails if either is silently restored.
    """

    def test_current_weighting_prefers_the_clearly_stronger_fulfiller(self):
        # Crossing point of this pair is ~0.65 fringe-weight.
        #   0.6/0.4 (current) -> A first.  0.7/0.3 (old) -> B first.
        strong_value = Candidate("A", value_score=0.95, fringe_proximity=0.55)
        strong_fringe = Candidate("B", value_score=0.76, fringe_proximity=0.65)
        ranked = rank_band([strong_fringe, strong_value], k=2)
        self.assertEqual(
            [c.text for c in ranked], ["A", "B"],
            "0.6/0.4 is gentler than 0.7/0.3: a clearly-stronger fulfiller "
            "(+0.19 value) must not be leapfrogged for +0.10 fringe")


if __name__ == "__main__":
    unittest.main()
