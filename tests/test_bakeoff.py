# ai-generated: 100% - Codex added specification edge cases independent of the published fixture.
"""Regression checks for the SARIF matching contract in CI-SPEC.md."""

import copy
import unittest

from bakeoff import confusion_matrix


def finding(uri="set/app.py", start=7, end=None, rule="r", **extra):
    region = {"startLine": start}
    if end is not None:
        region["endLine"] = end
    return {
        "ruleId": rule,
        "locations": [{"physicalLocation": {
            "artifactLocation": {"uri": uri}, "region": region,
        }}],
        **extra,
    }


def document(results, name="Semgrep CE", rules=None):
    return {"runs": [{"tool": {"driver": {
        "name": name,
        "rules": rules if rules is not None else [{"id": "r", "properties": {"tags": ["CWE-089"]}}],
    }}, "results": results}]}


class MatchingTests(unittest.TestCase):
    def setUp(self):
        self.labels = {"set": "set", "defects": [
            {"id": "d1", "file": "set/app.py", "class": "injection", "start_line": 7, "end_line": 9},
        ]}

    def score(self, results, **kwargs):
        return next(iter(confusion_matrix(self.labels, [document(results, **kwargs)])["tools"].values()))

    def test_decode_last_root_and_count_each_defect_once(self):
        result = self.score([
            finding("FILE:///set/copy/set%2Fapp.py", 6, 7),
            finding("./set/app.py", 9, 11),
            finding("other/app.py"),
        ])
        self.assertEqual((result["tp"], result["fp"], result["fn"]), (1, 0, 0))

    def test_invalid_lines_and_normalized_fp_deduplication(self):
        result = self.score([
            finding(start=True), finding(start=7.0), finding(start="7"),
            finding(start=20), finding(start=20, end=19), finding(start=20, end=20),
            finding(start=20, rule=""), finding(start=20, rule=None),
        ])
        self.assertEqual((result["tp"], result["fp"], result["fn"]), (0, 4, 1))

    def test_filters_and_only_first_location(self):
        later = finding("elsewhere/app.py")
        later["locations"].extend(finding()["locations"])
        result = self.score([
            finding(kind="FAIL"), finding(kind="pass"), finding(suppressions=[None]), later,
            finding(kind=None, suppressions={}),
        ])
        self.assertEqual((result["tp"], result["fp"]), (1, 0))

    def test_first_rule_and_cwe_boundaries(self):
        rules = [
            {"id": "r", "properties": {"tags": ["XCWE-89", "CWE 89", "CWE-890"]}},
            {"id": "r", "properties": {"tags": ["CWE-89"]}},
        ]
        self.assertEqual(self.score([finding()], rules=rules)["tp"], 0)
        self.assertEqual(self.score([finding(properties={"tags": ["external/cwe/cwe-00089"]})], rules=rules)["tp"], 1)

    def test_explicit_class_precedes_tool(self):
        result = self.score([finding(properties={"class": "injection"})], name="gitleaks")
        self.assertEqual(result["tp"], 1)

    def test_dependency_tokens_ignore_lines(self):
        self.labels["defects"] = [{"id": "dep", "file": "set/requirements.txt", "class": "vulnerable-dependency", "package": "Some_Package"}]
        result = self.score([
            finding("set/requirements.txt", None, message={"text": "Some.package. has an advisory"}),
            finding("set/requirements.txt", None, message={"text": "some-package-extra"}, rule="other"),
            finding("set/requirements.txt", None, message={"markdown": "Some_Package"}, rule="markdown"),
        ], name="Grype")
        self.assertEqual((result["tp"], result["fp"], result["fn"]), (1, 2, 0))

    def test_one_finding_matches_two_defects(self):
        other = copy.deepcopy(self.labels["defects"][0])
        other["id"] = "d2"
        self.labels["defects"].append(other)
        self.assertEqual(self.score([finding()])["tp"], 2)

    def test_empty_and_malformed_runs(self):
        doc = {"runs": [None, 3, {"tool": None, "results": "wrong"}, {"tool": {"driver": {"name": "---"}}}]}
        self.labels["defects"] = []
        result = confusion_matrix(self.labels, [doc])
        self.assertEqual(result["tools"], {"unknown": {"tp": 0, "fp": 0, "fn": 0, "precision": None, "recall": None, "f1": None}})


if __name__ == "__main__":
    unittest.main()
