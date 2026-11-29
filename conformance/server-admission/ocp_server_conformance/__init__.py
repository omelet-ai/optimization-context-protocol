"""Evidence-based, host-independent server conformance profile."""
import re

from ocp_candidate.fingerprint import fingerprint
from ocp_candidate.server_package import lint_package, schema_at

PROFILE = "ocp.server-conformance/1"
RULES = ("domain-api", "playbook-knowledge", "application-boundary", "semantic-compilation",
         "execution-provenance", "result-lifecycle", "independent-hosts")


def digest(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def named(value):
    return isinstance(value, str) and bool(value.strip())


def identical(values, size=2):
    return isinstance(values, list) and len(values) >= size and all(
        digest(value) and value == values[0] for value in values)


def subject(descriptor, authority, package_sha256):
    if not digest(package_sha256):
        raise ValueError("PACKAGE_DIGEST_REQUIRED")
    lint_package(descriptor, api_contract=authority, supported_extensions=("ocp.operations",))
    return {"descriptor": fingerprint(descriptor), "engine_contract": fingerprint(authority),
            "package_sha256": package_sha256}


def knowledge_links(doc):
    extension = doc["extensions"]["ocp.domain-knowledge/v1"]
    expected = {(kind, feature["id"]) for kind in ("objectives", "constraints")
                for feature in doc["capabilities"][kind]}
    relations = extension["relations"]
    if not isinstance(relations, list) or len(relations) != len(expected):
        return False
    actual = set()
    books = {book["id"] for book in doc["playbooks"]}
    for relation in relations:
        actual.add((relation["kind"], relation["id"]))
        input_schema = doc["schemas"][doc["api"]["input_schema"]]
        for pointer in relation["required_fields"]:
            if not isinstance(pointer, str) or not pointer.startswith("/"):
                return False
            schema_at(input_schema, pointer)
        schema_at(doc["schemas"][doc["api"]["result_schema"]], relation["result"])
        schema_at(doc["schemas"][doc["api"]["input_schema"]], relation["input"])
        if not (isinstance(relation["required_fields"], list) and relation["required_fields"] and
                all(named(field) for field in relation["required_fields"]) and
                isinstance(relation["parameters"], list) and
                all(isinstance(parameter, dict) and named(parameter.get("id")) for parameter in relation["parameters"]) and
                isinstance(relation["playbooks"], list) and set(relation["playbooks"]) <= books):
            return False
    return expected == actual


def domain_api(doc, data):
    cases = data["invalid_requests"]
    return (knowledge_links(doc) and named(data["vocabulary_review"]) and isinstance(cases, list) and
            {c["case"] for c in cases} >= {"unknown_objective", "unsupported_constraint", "invalid_parameter"} and
            all(named(c["reason"]) and type(c["extra_submissions"]) is int and
                c["extra_submissions"] == 0 for c in cases))


def playbooks(doc, data):
    declared = {b["id"]: b for b in doc["playbooks"] if b["status"] == "executable"}
    if not declared or set(data) != set(declared):
        return False
    for name, book in declared.items():
        case = data[name]
        jobs = case["child_jobs"]
        if not (isinstance(jobs, list) and 1 < len(jobs) <= book["budget"]["max_calls"] and
                all(named(job) for job in jobs) and len(set(jobs)) == len(jobs) and
                type(case["plan_calls"]) is int and case["plan_calls"] == 0 and
                identical(case["preserved_inputs"]) and len(case["preserved_inputs"]) == len(jobs) and
                set(case["compared_metrics"]) == set(book["metric_ids"])):
            return False
    return True


def application_boundary(doc, data):
    mappings = data["application_mappings"]
    return (isinstance(mappings, dict) and all(named(name) for name in mappings) and
            identical(list(mappings.values())) and named(data["denied_cross_scope"]))


def semantic_compilation(doc, data):
    formats = {"json", *(entry["id"] for entry in doc["input_formats"])}
    pairs = data["canonical_inputs"]
    return (formats == set(pairs) and all(identical(pair) for pair in pairs.values()) and
            identical(data["model_digests"]) and named(data["compiler_version"]))


def execution_provenance(doc, data):
    checks = data["independent_metrics"]
    state = data["solution_status"]
    return (state in ("feasible", "optimal") and (state != "optimal" or named(data.get("proof"))) and
            all(named(data["versions"][key]) for key in ("api", "compiler", "solver")) and
            data["versions"]["api"] == doc["api"]["version"] and
            all(digest(data[key]) for key in ("request", "model", "execution")) and
            data["request"] != data["model"] and isinstance(checks, dict) and bool(checks) and
            set(checks) <= {m["id"] for m in doc["metrics"]} and
            all(isinstance(pair, list) and len(pair) == 2 and
                pair[0] is not None and type(pair[0]) is type(pair[1]) and pair[0] == pair[1]
                for pair in checks.values()))


def result_lifecycle(doc, data):
    return (named(data["job"]) and data["job"] == data["retry_job"] == data["reopened_job"] and
            named(data["changed_input_job"]) and data["changed_input_job"] != data["job"] and
            named(data["conflicting_key_error"]) and type(data["additional_solves"]) is int and
            data["additional_solves"] == 0 and identical(data["saved_reopened_exported"], 3))


def independent_hosts(doc, data):
    hosts = data["discoveries"]
    expected = fingerprint(doc)["sha256"]
    return (isinstance(hosts, dict) and len(hosts) >= 2 and all(named(name) for name in hosts) and
            all(record["descriptor_sha256"] == expected and
                set(record["playbooks"]) == {b["id"] for b in doc["playbooks"]}
                for record in hosts.values()))


CHECKS = dict(zip(RULES, (domain_api, playbooks, application_boundary, semantic_compilation,
                          execution_provenance, result_lifecycle, independent_hosts), strict=True))


def assess(descriptor, authority, package_sha256, evidence=None):
    """A missing observation remains unverified. Invalid engine agreement is an error."""
    identity = subject(descriptor, authority, package_sha256)
    observations = {}
    if evidence is not None:
        if (not isinstance(evidence, dict) or evidence.get("schema") != PROFILE or evidence.get("subject") != identity or
                not isinstance(evidence.get("observations"), dict) or
                set(evidence["observations"]) - set(RULES)):
            raise ValueError("EVIDENCE_SUBJECT_OR_PROFILE_MISMATCH")
        observations = evidence["observations"]
    results = {}
    for rule, check in CHECKS.items():
        if rule not in observations:
            results[rule] = "unverified"
            continue
        try:
            passed = isinstance(observations[rule], dict) and check(descriptor, observations[rule])
        except (KeyError, TypeError, ValueError, AttributeError):
            passed = False
        results[rule] = "pass" if passed else "fail"
    if results["execution-provenance"] == results["semantic-compilation"] == "pass":
        run = observations["execution-provenance"]
        compile_case = observations["semantic-compilation"]
        if run["model"] != compile_case["model_digests"][0] or run["versions"]["compiler"] != compile_case["compiler_version"]:
            results["execution-provenance"] = "fail"
    return {"profile": PROFILE, "subject": identity, "rules": results,
            "status": "pass" if all(v == "pass" for v in results.values()) else "incomplete"}
