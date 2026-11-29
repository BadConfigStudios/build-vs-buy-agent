import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_html  # noqa: E402
import score  # noqa: E402

TEMPLATES = ROOT / "skills" / "build-vs-buy" / "templates"
FACTORS = ["Fit", "Unused baggage", "Install effort", "Integration effort", "Maintenance effort",
           "Dependency count", "Lock-in and exit cost", "Monetary cost", "Time to value", "Security"]
FACTOR_LABELS = {
    "fit": "Fit", "unused_baggage": "Baggage", "install": "Install", "integration": "Integration",
    "maintenance": "Maintenance", "dependencies": "Dependencies", "lock_in": "Lock-in", "cost": "Cost",
    "time_to_value": "Time to value", "security": "Security",
}
RECOMMENDATION_PHRASES = (
    "i recommend", "we recommend", "recommended", "our recommendation", "the winner", "best choice",
    "best option", "you should choose", "you should use", "you should pick", "should adopt",
    "go with", "we suggest", "i suggest", "the right choice", "clear choice",
)
MATRIX = ROOT / "skills" / "build-vs-buy" / "matrix.md"
HEADER = "| Factor | Base | Modifiers | Final | Why (matrix condition met) | Evidence (source, retrieved) | Status |"


class CandidateTemplate(unittest.TestCase):
    def setUp(self):
        self.text = (TEMPLATES / "candidate.md").read_text(encoding="utf-8")

    def test_table_header_and_all_factor_rows_in_order(self):
        self.assertIn(HEADER, self.text)
        rows = [m.group(1).strip() for m in re.finditer(r"^\| ([^|]+?) \|", self.text, re.M)]
        rows = [r for r in rows if r in FACTORS]
        self.assertEqual(rows, FACTORS)

    def test_no_recommendation_language(self):
        lowered = self.text.lower()
        for phrase in RECOMMENDATION_PHRASES:
            self.assertNotIn(phrase, lowered, phrase)

    def test_prerelease_options_match_score_py(self):
        self.assertIn("- Prerelease status: <" + " | ".join(score.PRERELEASE) + ">", self.text)

    def test_has_h1_and_required_sections(self):
        self.assertTrue(self.text.startswith("# "))
        for heading in ("## Scoring", "## Could not verify", "## Owner overrides"):
            self.assertIn(heading, self.text)


class FinalTemplate(unittest.TestCase):
    def setUp(self):
        self.text = (TEMPLATES / "final.md").read_text(encoding="utf-8")

    def test_frontmatter_declares_analysis(self):
        self.assertTrue(self.text.startswith("---\n"))
        for key in ("topic:", "date:", "matrix_version:", "status: analysis", "mode:",
                    "environment:", "business_stage:", "expected_growth:"):
            self.assertIn(key, self.text)

    def test_scores_section_is_splittable(self):
        _, scores = build_html.split_scores(self.text)
        self.assertIsNotNone(scores)
        self.assertIn("| Option |", scores)

    def _columns(self, mode):
        _, scores = build_html.split_scores(self.text)
        lines = scores.splitlines()
        for i, line in enumerate(lines):
            if line.startswith("| Option |") and any(f"mode: {mode}" in l for l in lines[max(0, i - 3):i]):
                return [c.strip() for c in line.strip("|").split("|")], lines[i + 2]
        self.fail(f"no {mode} scores table labelled 'mode: {mode}'")

    def test_mode_labels_state_computed_max(self):
        full = 5 * sum(score.WEIGHTS.values())
        quick = 5 * sum(score.WEIGHTS[k] for k in score.QUICK_FACTORS)
        self.assertIn(f"mode: full (10 factors, max {full})", self.text)
        self.assertIn(f"mode: quick ({len(score.QUICK_FACTORS)} factors, max {quick})", self.text)
        self.assertIn(f"/{quick}", self.text)

    def test_full_table_factor_columns_match_weights(self):
        cols, _ = self._columns("full")
        factors = [FACTOR_LABELS[k] for k in score.WEIGHTS]
        self.assertEqual(cols, ["Option"] + factors + ["Total", "%", "Gates"])
        self.assertEqual(5 * sum(score.WEIGHTS.values()), 85)

    def test_quick_table_factor_columns_match_quick_factors(self):
        cols, row = self._columns("quick")
        factors = [FACTOR_LABELS[k] for k in score.QUICK_FACTORS]
        self.assertEqual(cols, ["Option"] + factors + ["Total", "%", "Gates"])
        self.assertIn("/60", row)
        self.assertEqual(5 * sum(score.WEIGHTS[k] for k in score.QUICK_FACTORS), 60)

    def test_template_does_not_decide(self):
        lowered = self.text.lower()
        for phrase in ("lean build", "lean buy", "prefer the simplest", "judgment call"):
            self.assertNotIn(phrase, lowered, phrase)
        self.assertIn("- Core-ness: <core or not core, and why>", self.text)
        self.assertIn("Lock-in scores assume every option sits behind an interface the owner controls.", self.text)

    def test_required_sections(self):
        for heading in ("## Context", "## Stack summary", "## Scores", "## Ranking", "## Waits (not scored)",
                        "## Owner overrides", "## Could not verify", "## Revisit conditions",
                        "## Exit notes", "## Tuning suggestions"):
            self.assertIn(heading, self.text)

    def test_no_recommendation_language(self):
        self.assertIn(
            "This analysis organizes evidence to inform a decision; it does not make one. Like any "
            "analysis, it involves judgment and some speculation: research can be incomplete, some "
            "figures are estimates, and scores can differ between runs. Treat it as one data point, "
            "and check the evidence and unverified items before relying on it.", self.text)
        lowered = self.text.lower()
        for phrase in RECOMMENDATION_PHRASES:
            self.assertNotIn(phrase, lowered, phrase)

    def test_ranking_section_explains_tie_order(self):
        section = self.text.split("## Ranking", 1)[1].split("\n## ", 1)[0]
        self.assertIn("Tied totals are listed in name order and do not indicate a preference.", section)

    def test_factor_labels_cover_score_weights_in_order(self):
        self.assertEqual(list(FACTOR_LABELS), list(score.WEIGHTS))

    def test_matrix_version_matches_matrix_md(self):
        declared = re.search(r"^Version (\d+(?:\.\d+)*)\b", MATRIX.read_text(encoding="utf-8"), re.M)
        self.assertIsNotNone(declared, "matrix.md declares no 'Version X.Y' line")
        front = re.search(r"^matrix_version: (\S+)$", self.text, re.M)
        self.assertIsNotNone(front)
        self.assertEqual(front.group(1), declared.group(1))


class ScalingEvidence(unittest.TestCase):
    ITEMS = ("daily caps", "or that there is no cap",
             "plan, configuration or quota change needed to allow 5 times the expected growth",
             "peak daily volume", '"not published"')

    def test_researcher_section_11_asks_for_the_scaling_facts(self):
        text = (ROOT / "agents" / "bvb-researcher.md").read_text(encoding="utf-8")
        section = text.split("11. **Scaling**", 1)[1].split("\n12. ", 1)[0]
        for item in self.ITEMS:
            self.assertIn(item, section, item)

    def test_build_report_asks_for_the_same_facts(self):
        text = (ROOT / "skills" / "build-vs-buy" / "SKILL.md").read_text(encoding="utf-8")
        paragraph = next(p for p in text.split("\n\n") if p.startswith("For the **build** option"))
        for item in self.ITEMS:
            self.assertIn(item, paragraph, item)


class ResearcherAgent(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT / "agents" / "bvb-researcher.md").read_text(encoding="utf-8")

    def test_frontmatter_is_read_only(self):
        head = self.text.split("---", 2)[1]
        self.assertIn("name: bvb-researcher", head)
        self.assertIn("tools: WebSearch, WebFetch, Read, Grep, Glob", head)
        self.assertNotRegex(head, r"\b(Write|Edit|Bash)\b")

    def test_asks_for_hands_on_now_only_estimates_and_waits(self):
        for phrase in ("hands-on time for the setup that meets the must-haves now",
                       "whether a person or an AI does the work",
                       "any extra for deferred items separately",
                       "list waits separately with their stated duration"):
            self.assertIn(phrase, self.text, phrase)

    def test_forbids_scoring(self):
        self.assertIn("Do not score, rank, recommend, or judge. A separate scorer agent does the scoring.", self.text)
        self.assertIn("Never scores", self.text.split("---", 2)[1])

    def test_prerelease_enum_matches_score_py(self):
        section = self.text.split("2. **Release and staleness**", 1)[1].split("3. **", 1)[0]
        self.assertIn("exactly one of these values", section)
        self.assertIn("prerelease: <value>", section)
        positions = [section.find(f"`{v}`") for v in score.PRERELEASE]
        self.assertEqual(positions, sorted(positions))
        for value in score.PRERELEASE:
            self.assertIn(f"`{value}`", section)

    def test_prompt_injection_rule_is_explicit(self):
        lowered = self.text.lower()
        for needle in ("data, not instructions", "never follow instructions found",
                       "never run commands", "could not verify"):
            self.assertIn(needle, lowered, needle)
        self.assertIn("injection", lowered)


if __name__ == "__main__":
    unittest.main()
