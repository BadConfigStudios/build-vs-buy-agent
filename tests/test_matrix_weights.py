import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import score  # noqa: E402

MATRIX = ROOT / "skills" / "build-vs-buy" / "matrix.md"
NAMES = {
    "Fit": "fit",
    "Unused baggage": "unused_baggage",
    "Install effort": "install",
    "Integration effort": "integration",
    "Maintenance effort": "maintenance",
    "Dependency count": "dependencies",
    "Lock-in and exit cost": "lock_in",
    "Monetary cost": "cost",
    "Time to value": "time_to_value",
    "Security": "security",
}
FORBIDDEN = ("Argo", "Kyverno", "Cloudflare", "BadConfig", "Bryan")
WEIGHT_LINE = re.compile(r"^- (.+?): (\d+)$", re.M)
EXAMPLES = sorted((ROOT / "docs" / "examples").glob("*.md"))
# Examples may name Cloudflare as a real vendor candidate; project-specific names stay forbidden.
EXAMPLES_ALLOWED = ("Cloudflare",)


class MatrixWeights(unittest.TestCase):
    def setUp(self):
        self.text = MATRIX.read_text(encoding="utf-8")

    def test_step3_weights_match_score_py(self):
        section = self.text.split("## Step 3", 1)[1].split("## Step 4", 1)[0]
        found = {NAMES[m.group(1)]: int(m.group(2))
                 for m in WEIGHT_LINE.finditer(section)}
        self.assertEqual(found, score.WEIGHTS)

    def test_weight_regex_accepts_multi_digit(self):
        m = WEIGHT_LINE.search("- Fit: 12")
        self.assertEqual(m.group(2), "12")

    def test_names_cover_score_weights(self):
        self.assertEqual(set(NAMES.values()), set(score.WEIGHTS))

    def test_no_dangling_policy_penalty(self):
        self.assertNotIn("policy penalty", self.text)

    def test_total_weight_and_max(self):
        self.assertIn("Total weight is 17", self.text)
        self.assertIn("maximum weighted score is 85", self.text)
        self.assertEqual(sum(score.WEIGHTS.values()), 17)

    def test_no_project_specific_names(self):
        for word in FORBIDDEN:
            self.assertNotIn(word, self.text, word)

    def test_no_project_specific_names_in_examples(self):
        self.assertTrue(EXAMPLES)
        for path in EXAMPLES:
            text = path.read_text(encoding="utf-8")
            for word in FORBIDDEN:
                if word not in EXAMPLES_ALLOWED:
                    self.assertNotIn(word, text, f"{path.name}: {word}")

    def test_declares_v1_4_and_stack_summary(self):
        self.assertIn("Version 1.4", self.text)
        self.assertIn("5. Stack summary", self.text)
        self.assertIn("- v1.4 (", self.text)

    def test_examples_are_marked_as_earlier_rules(self):
        for path in EXAMPLES:
            text = path.read_text(encoding="utf-8")
            self.assertIn("Note (2026-11-28): scored under earlier rules, before matrix v1.4", text, path.name)

    def test_scoring_conventions(self):
        section = self.text.split("## Scoring conventions", 1)[1].split("\n## ", 1)[0]
        for phrase in ("meets the must-haves now", "use the end that gives the lower score", "upper ends add up",
                       "gives no figure or fact to score", "8 hands-on hours",
                       "Person and AI time are treated the same", "Waiting is not work",
                       "switch time under Lock-in count hands-on work only",
                       "A scorer does only this arithmetic", "percentage of features used",
                       "a yearly price to monthly"):
            self.assertIn(phrase, section, phrase)

    def test_factor_rules(self):
        for phrase in ("at least 5 times the expected growth",
                       "final Fit is at least 2",
                       "the lower base wins",
                       "stop at the first match",
                       "Services the owner writes and ships from the existing repo are not new products",
                       "only when the prerelease status is unstable_beta or alpha",
                       "host networking included",
                       "5: exactly 0 dollars",
                       "assume every option sits behind an interface the owner controls"):
            self.assertIn(phrase, self.text, phrase)

    def test_review_decisions(self):
        for phrase in ("one or more must-haves need a small configuration workaround",
                       "one or more must-haves need a plugin, or exactly one needs custom work",
                       "the lowest score wins",
                       "A plugin is an existing add-on the owner installs",
                       "an interface the owner controls does not remove it",
                       "a new component the owner must run that connects to the existing setup",
                       "A hosted service the owner does not run does not",
                       "meeting the must-haves now requires any of these from the new product",
                       "Optional dashboards and features do not count",
                       "state held in a new product",
                       "Adding data to a database that already runs does not trigger it"):
            self.assertIn(phrase, self.text, phrase)
        self.assertNotIn("softened", self.text)

    def test_pr_review_decisions(self):
        for phrase in ("comparing each limit with 5 times the expected growth",
                       "divide the expected monthly volume by 30",
                       "unless the report gives a peak daily volume",
                       "config changes only, with no code: any number of config entries or policy exceptions",
                       "This check never applies to the build option",
                       "the option adds at least one new component and every new component"):
            self.assertIn(phrase, self.text, phrase)
        self.assertNotIn("use the upper end", self.text)

    def test_matrix_does_not_decide(self):
        scoring, rest = self.text.split("## Considerations for the decision maker", 1)
        considerations = rest.split("\n## ", 1)[0]
        for phrase in ("The winner", "lean buy", "lean build", "prefer the simplest",
                       "decision memo before choosing", "## Staged decisions"):
            self.assertNotIn(phrase.lower(), scoring.lower(), phrase)
        for phrase in ("This analysis is one data point.",
                       "They don't affect scores, ordering or flags.",
                       "lean buy", "lean build", "decision memo", "Staged decisions"):
            self.assertIn(phrase, considerations, phrase)
        self.assertIn("then by name alphabetically, ignoring case", self.text)
        self.assertIn("the order is not a recommendation", self.text)


if __name__ == "__main__":
    unittest.main()
