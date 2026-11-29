# Server conformance profile 1

A server author can qualify an optimization API using a descriptor, the contract supplied by the actual engine, an installable package and recorded observations. This optional profile has no product, transport, hosted service or account requirement. Existing Core and descriptor versions retain their meanings.

Install the public runtime wheel and this package in an isolated environment. Save the engine's own API, schemas and capabilities as a JSON document. Then run:

```sh
python -m ocp_server_conformance descriptor.json engine-contract.json server.whl --evidence observations.json
```

Without evidence the command reports unverified rules. Exit codes are 0 for all seven checks passing, 2 for incomplete or failed observations, and 1 for invalid inputs or incompatible engine declarations. The command reads files and does not submit a job. Applications accepting a server need an independent trusted issuer for the evidence, an approved package digest and a current authorization decision. A server author can run the same checks locally.

| Rule ID | Evidence to record |
| --- | --- |
| domain-api | Compare the actual API contract. Review domain vocabulary. Submit an unknown objective, an unsupported constraint and an invalid parameter and count additional engine submissions. |
| playbook-knowledge | Run every advertised executable playbook. Record its distinct child jobs, planning call count, fingerprints of preserved fields and comparable metrics. Keep partial failures and rankings in the underlying report. |
| application-boundary | Map two separate customer vocabularies into the same validated domain request. Verify that another customer cannot read its saved job. |
| semantic-compilation | Compare each advertised official input format with its direct domain JSON. Compile the same problem twice and record the actual lowered model digests and compiler version. |
| execution-provenance | Record request, model and execution digests, API/compiler/solver versions and a feasible result with independently checked metrics. Retain solver termination and proof details. |
| result-lifecycle | Save a job, retry the same request and reopen it. Reject a changed request under the old key. Compute a separate revision. Compare the saved, reopened and exported values and count extra solves. |
| independent-hosts | Use two distinct host implementations to discover the installed package and its advertised playbook IDs. Record the complete descriptor fingerprints. |

For this profile, each advertised objective and constraint has one row in the optional descriptor extension `extensions["ocp.domain-knowledge/v1"].relations`. A row contains `kind` (objectives or constraints), the engine's `id`, an `input` pointer into the domain input, `required_fields` as JSON pointers into the input schema, a `result` pointer for observing the effect, `parameters` (each has an ID) and related `playbooks`. Each referenced recipe supplies its own metrics, units, allowed bindings and comparison rules. The engine owns the field meanings and executable policies. Customer identities, aliases, saved defaults and approvals belong to the consuming application.

The evidence envelope has `schema: "ocp.server-conformance/1"`, a `subject` returned by `ocp_server_conformance.subject(descriptor, authority, package_sha256)`, and `observations` keyed by rule ID. The [executable examples](tests/test_profile.py) show the exact observation shapes and failure cases. An omitted observation stays unverified. A mismatch in a submitted observation fails that rule. Record rule-level evidence and distinguish synthetic acceptance from field performance. A matching digest binds bytes to the report. Mathematical claims require independent checks, and vocabulary and customer boundaries also require domain review.

To customize the routing template, merge the [routing knowledge example](examples/routing-knowledge.json) under the descriptor extension, then rebuild the server package. The example connects six capabilities to their domain data, parameters, results and applicable playbooks. The test suite validates these references against the routing example shipped with this source.
