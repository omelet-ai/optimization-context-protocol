"""Portable profile examples use synthetic observations solely to test the verifier."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from ocp_candidate.fingerprint import fingerprint
from ocp_candidate.server_package import PackageError
from ocp_server_conformance import assess, PROFILE, RULES, subject

ROOT = Path(__file__).resolve().parents[3]
A, B, C = (x * 64 for x in "abc")


def example():
    doc = json.loads((ROOT / "examples/routing-ocp-server/content/manifest.json").read_bytes())
    extension = Path(__file__).resolve().parents[1] / "examples/routing-knowledge.json"
    doc["extensions"]["ocp.domain-knowledge/v1"] = json.loads(extension.read_bytes())
    authority = {k: deepcopy(doc[k]) for k in ("api", "schemas", "capabilities")}
    discovery = {"descriptor_sha256": fingerprint(doc)["sha256"], "playbooks": [book["id"] for book in doc["playbooks"]]}
    observations = {
        "domain-api": {"vocabulary_review": "Test fixture", "invalid_requests": [{"case": case, "reason": "unknown", "extra_submissions": 0} for case in ("unknown_objective","unsupported_constraint","invalid_parameter")]},
        "playbook-knowledge": {b["id"]: {"child_jobs": ["job-1", "job-2"], "plan_calls": 0,
                              "preserved_inputs": [A, A], "compared_metrics": b["metric_ids"]} for b in doc["playbooks"]},
        "application-boundary": {"application_mappings": {"first": A, "second": A}, "denied_cross_scope": "denied"},
        "semantic-compilation": {"canonical_inputs": {k: [A, A] for k in ["json", *[f["id"] for f in doc["input_formats"]]]},
                                 "compiler_version": "1", "model_digests": [B, B]},
        "execution-provenance": {"request": A, "model": B, "execution": C, "versions": {"api": doc["api"]["version"],
                                 "compiler": "1", "solver": "1"}, "solution_status": "feasible",
                                 "independent_metrics": {doc["metrics"][0]["id"]: [18, 18]}},
        "result-lifecycle": {"job": "first", "retry_job": "first", "reopened_job": "first", "changed_input_job": "second",
                             "conflicting_key_error": "conflict", "additional_solves": 0, "saved_reopened_exported": [A, A, A]},
        "independent-hosts": {"discoveries": {"stdio": discovery, "web": discovery}}}
    return doc, authority, {"schema": PROFILE, "subject": subject(doc, authority, A), "observations": observations}


class ProfileTests(unittest.TestCase):
    def test_complete_fixture_and_missing_evidence(self):
        doc, authority, evidence = example()
        self.assertEqual(assess(doc, authority, A, evidence)["status"], "pass")
        self.assertEqual(set(assess(doc, authority, A)["rules"].values()), {"unverified"})
        for rule in RULES:
            with self.subTest(rule=rule):
                changed = deepcopy(evidence)
                changed["observations"][rule] = {"pass": True}
                self.assertEqual(assess(doc, authority, A, changed)["rules"][rule], "fail")

    def test_wrong_engine_package_and_model(self):
        doc, authority, evidence = example()
        with self.assertRaisesRegex(ValueError, "EVIDENCE_SUBJECT"):
            assess(doc, authority, B, evidence)
        evidence["observations"]["execution-provenance"]["model"] = C
        self.assertEqual(assess(doc, authority, A, evidence)["rules"]["execution-provenance"], "fail")
        authority["api"]["version"] = "other"
        with self.assertRaises(PackageError):
            assess(doc, authority, A, evidence)

    def test_incomplete_knowledge_or_side_effects(self):
        doc, authority, evidence = example()
        observations = evidence["observations"]
        observations["domain-api"]["invalid_requests"][0]["extra_submissions"] = 1
        observations["result-lifecycle"]["saved_reopened_exported"][2] = B
        self.assertEqual({r for r, v in assess(doc, authority, A, evidence)["rules"].items() if v == "fail"},
                         {"domain-api", "result-lifecycle"})
        doc["extensions"]["ocp.domain-knowledge/v1"]["relations"].pop()
        evidence["subject"] = subject(doc, authority, A)
        self.assertEqual(assess(doc, authority, A, evidence)["rules"]["domain-api"], "fail")


if __name__ == "__main__":
    result = unittest.main(exit=False).result
    print(json.dumps({"status": "PASS" if result.wasSuccessful() and not result.skipped else "FAIL",
                      "tests_run": result.testsRun, "errors": len(result.errors),
                      "failures": len(result.failures), "skipped": len(result.skipped)}))
    raise SystemExit(0 if result.wasSuccessful() and not result.skipped else 1)
