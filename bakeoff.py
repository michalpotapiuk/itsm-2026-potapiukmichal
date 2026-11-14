# ai-generated: 100% - Codex implemented CI-SPEC.md P-14 to P-28 and checked the published practice matrix.
"""Compute defect-level scanner metrics from SARIF using the Lab 5 rules."""

import argparse
import json
import re
import sys
from urllib.parse import unquote


CWE = {
    "secret": {259, 260, 321, 798},
    "injection": {74, 77, 78, 79, 80, 88, 89, 90, 91, 94, 95, 96, 611, 776, 917, 943, 1336},
    "deserialization": {502},
    "weak-crypto": {261, 326, 327, 328, 330, 331, 338, 759, 760, 916},
    "insecure-transport": {295, 297, 319, 322, 757},
    "path-traversal": {22, 23, 35, 36, 73},
    "ssrf": {918},
    "vulnerable-dependency": {937, 1035, 1104, 1395},
    "misconfiguration": {16, 215, 250, 489, 668, 732, 1188},
    "access-control": {284, 285, 639, 862, 863},
}


def obj(value):
    return value if isinstance(value, dict) else {}


def array(value):
    return value if isinstance(value, list) else []


def tool_id(driver):
    name = driver.get("name")
    if not isinstance(name, str):
        return "unknown"
    name = name.strip().lower()
    if name in {"semgrep", "semgrep oss", "semgrep ce", "semgrep community edition", "semgrep pro"}:
        return "semgrep"
    return re.sub(r"[^a-z0-9]+", "-", name).strip("-") or "unknown"


def tags(value):
    return [tag for tag in array(obj(value.get("properties")).get("tags")) if isinstance(tag, str)]


def classes(result, rule, tool):
    explicit = obj(result.get("properties")).get("class")
    if isinstance(explicit, str) and explicit in CWE:
        return {explicit}
    if tool == "gitleaks":
        return {"secret"}
    if tool in {"grype", "osv-scanner"}:
        return {"vulnerable-dependency"}
    if tool == "trivy":
        mapping = {"vulnerability": "vulnerable-dependency", "secret": "secret", "misconfiguration": "misconfiguration"}
        found = {mapping[tag.lower()] for tag in tags(rule) if tag.lower() in mapping}
        if found:
            return found
    numbers = {
        int(match)
        for tag in tags(result) + tags(rule)
        for match in re.findall(r"(?<![A-Za-z0-9])[Cc][Ww][Ee]-([0-9]+)", tag)
    }
    return {name for name, values in CWE.items() if numbers & values} or {"other"}


def location(result, root):
    locations = array(result.get("locations"))
    physical = obj(obj(locations[0]).get("physicalLocation")) if locations else {}
    uri = obj(physical.get("artifactLocation")).get("uri")
    if not isinstance(uri, str) or not uri:
        return None
    path = unquote(uri)
    if path[:7].lower() == "file://":
        path = path[7:]
    if path.startswith("./"):
        path = path[2:]
    parts = path.split("/")
    indices = [i for i, part in enumerate(parts) if part == root]
    if not indices:
        return None
    file = "/".join(parts[indices[-1]:])
    region = obj(physical.get("region"))
    start = region.get("startLine")
    if type(start) is not int or start < 1:
        return file, None, None
    end = region.get("endLine")
    return file, start, max(start, end) if type(end) is int else start


def package_name(value):
    return re.sub(r"[-_.]+", "-", value.lower())


def confusion_matrix(labels, sarif_documents):
    defects = labels["defects"]
    tools = {}
    for document in sarif_documents:
        for run in array(obj(document).get("runs")):
            if not isinstance(run, dict):
                continue
            driver = obj(obj(run.get("tool")).get("driver"))
            tool = tool_id(driver)
            matched, unmatched = tools.setdefault(tool, (set(), set()))
            rules = array(driver.get("rules"))
            for result in array(run.get("results")):
                if not isinstance(result, dict) or result.get("kind") not in (None, "fail") or result.get("suppressions"):
                    continue
                loc = location(result, labels["set"])
                if loc is None:
                    continue
                file, start, end = loc
                rule = next((r for r in rules if isinstance(r, dict) and r.get("id") == result.get("ruleId")), {})
                result_classes = classes(result, rule, tool)
                message = obj(result.get("message")).get("text")
                packages = {
                    package_name(token.strip("._-"))
                    for token in re.findall(r"[A-Za-z0-9._-]+", message)
                } if isinstance(message, str) else set()
                found = set()
                for i, defect in enumerate(defects):
                    if defect["file"] != file or defect["class"] not in result_classes:
                        continue
                    if defect["class"] == "vulnerable-dependency":
                        matches = package_name(defect["package"]) in packages
                    else:
                        matches = start is not None and start <= defect["end_line"] and defect["start_line"] <= end
                    if matches:
                        found.add(i)
                if found:
                    matched.update(found)
                else:
                    rule_id = result.get("ruleId")
                    unmatched.add((rule_id if isinstance(rule_id, str) else None, file, start, end))
    scores = {}
    for tool, (matched, unmatched) in tools.items():
        tp, fp, fn = len(matched), len(unmatched), len(defects) - len(matched)
        scores[tool] = {
            "tp": tp, "fp": fp, "fn": fn,
            "precision": round(tp / (tp + fp), 4) if tp + fp else None,
            "recall": round(tp / (tp + fn), 4) if tp + fn else None,
            "f1": round(2 * tp / (2 * tp + fp + fn), 4) if 2 * tp + fp + fn else None,
        }
    return {"set": labels["set"], "defects": len(defects), "tools": scores}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", required=True)
    parser.add_argument("sarif", nargs="+")
    args = parser.parse_args()
    with open(args.labels, encoding="utf-8") as stream:
        labels = json.load(stream)
    documents = []
    for path in args.sarif:
        with open(path, encoding="utf-8") as stream:
            documents.append(json.load(stream))
    json.dump(confusion_matrix(labels, documents), sys.stdout, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
