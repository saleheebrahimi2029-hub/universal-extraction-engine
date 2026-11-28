# UIEE asset construction profiles

## Common requirements (all categories)

- **purpose_and_scope** — Define the problem, observable outcomes, asset boundary and what the asset actually delivers; distinguish source scope from derivative scope.
- **intended_users** — Specify intended operators, prerequisites, target environments and competency requirements.
- **non_goals** — List exclusions and situations where the asset must abstain; do not silently extend source authority.
- **identity_and_version** — Separate observed names and versions from proposed canonical identity; define compatibility, version ownership and unresolved identity decisions.
- **source_lineage** — Trace each material source-derived assertion to supplied evidence IDs, preserve uncertainty, source versions and conflicts; never invent provenance.
- **configuration_and_runtime** — Specify entry point or host binding, configuration, environment, resource limits, installation and readiness checks; identify unbound adapters.
- **dependencies** — Identify direct and transitive dependency expectations, interfaces, versions, integrity and license review; no imaginary dependencies or claims of verification.
- **security_and_privacy** — Specify trust boundaries, least privilege, sensitive data, consent, prompt injection and isolation controls, threat scenarios, logging and fail-closed behavior.
- **usage_rights** — Distinguish source rights from derivative distribution rights, attribution, restrictions, license decisions and required approvals; unknown rights block release.
- **limitations_and_risks** — State known failure modes, assumptions, unsupported cases, impact and mitigations; do not conceal missing evidence.
- **verification_strategy** — Specify reproducible acceptance criteria, independent oracle, positive, negative and boundary tests; do not invent successful runs.
- **maintenance_and_compatibility** — Define ownership, change control, migration and deprecation policy, regression triggers, update cadence and rollback.

## SKILL

Required files:

- `SKILL.md` — Portable procedure, trigger, inputs, outputs, boundaries and failure handling
- `examples.json` — Synthetic usage examples and expected behavior
- `acceptance.json` — Positive, negative and boundary acceptance cases
- `asset-spec.json` — Evidence-linked required sections
- `verification-plan.json` — Required verification axes and independent oracle plan

Required category sections:

- **activation** — Describe trigger situations and representative user language; include specific discovery terms and intent.
- **non_activation** — Describe confusing adjacent tasks, prohibited uses, abstention and when not to load the skill.
- **procedure** — Provide ordered operational steps, prerequisites, decision points and completion checks; keep main instructions concise.
- **decision_rules** — Express branching rules, required evidence, ambiguities, precedence and escalation behavior.
- **input_contract** — Specify required and optional input, formats, validation and missing data behavior.
- **output_contract** — Specify outputs, format, evidence and acceptance criteria.
- **tool_permissions** — Identify minimum required tools, permissions, side effects and approval boundaries; no implicit tool authority.
- **examples** — Include realistic successful use, non-activation and failure examples using synthetic data.
- **failure_recovery** — State retry policy, remediation, stopping and safe escalation.
- **host_compatibility** — State supported host capabilities, runtime assumptions, installation and untested environments.
- **progressive_disclosure** — Keep SKILL.md focused; identify supporting references, scripts or assets only if supplied and justified.
- **activation_evaluation** — Define trigger and non-trigger cases plus task quality evaluation; separate activation from successful execution.

Verification axes: activation, non_activation, procedure_completion, tool_denial, failure_recovery, host_compatibility.


## AGENT

Required files:

- `agent.json` — Goal, tools, input/output, authority, termination, escalation and memory contract
- `policy.md` — Deny-first permissions, human approval and failure handling
- `acceptance.json` — Tool denial, limits, escalation and task completion cases
- `asset-spec.json` — Evidence-linked required sections
- `verification-plan.json` — Required verification axes and independent oracle plan

Required category sections:

- **goal** — Specify measurable objective, success, failure and non-goals.
- **instructions** — Define role, reasoning boundaries, task procedure, tool-selection rules, output discipline and stop conditions.
- **runtime_binding** — Name actual executable host interface or clearly mark missing implementation; no fictitious deployment.
- **model_configuration** — Specify model capability requirements, version/pin policy, settings, limits and portability; avoid mandatory paid providers.
- **tool_registry** — List each callable tool, schema, purpose, permission, side effects and required approval.
- **authority_boundary** — Define actor, scope, delegated permissions, denied operations and escalation; least privilege and default deny.
- **input_contract** — Define required input schema, validation, context and trust labels.
- **output_contract** — Define structured result, status, evidence, errors and completion criteria.
- **memory_policy** — Specify state types, scope, purpose, consent, retention, deletion, isolation and recovery.
- **handoffs** — Define allowed delegate targets, input/output handoff contracts, authority propagation and cycle prevention.
- **termination_budget** — Define finite steps, time, tokens, tool calls, cost and stop conditions.
- **guardrails** — Define input/output/tool checks, untrusted data handling, policy denial and safety stops.
- **human_approval** — Specify actions requiring approval, exact scope, review record and denial behavior.
- **retry_recovery** — Define idempotency, retries, timeouts, rollback and recovery from interrupted runs.
- **observability** — Specify structured run IDs, trace events, metrics, errors, redaction and audit boundaries.
- **agent_evaluation** — Define task success, tool accuracy, policy compliance, injection resistance, termination and human review.

Verification axes: goal_completion, tool_authorization, injection_resistance, handoff_scope, termination_budget, human_approval, memory_isolation, recovery.


## ENGINE

Required files:

- `implementation.py` — Standalone implementation, explicit interfaces and errors
- `contract.json` — Input/output, version, dependency and failure contract
- `test_implementation.py` — Independent positive, negative and boundary test code
- `asset-spec.json` — Evidence-linked required sections
- `verification-plan.json` — Required verification axes and independent oracle plan

Required category sections:

- **purpose** — Define the independently useful capability, exact problem and measurable outputs.
- **architecture** — Specify modules, boundaries, ports, adapters, data flow and component responsibilities.
- **algorithm** — Describe actual algorithm with preconditions, steps, complexity, invariants and unsupported cases; distinguish new implementation.
- **input_contract** — Specify typed input schema, limits, validation, versions and invalid data handling.
- **output_contract** — Specify typed output schema, status, evidence, deterministic behavior and errors.
- **runtime_entrypoint** — Define installable entry point, invocation, configuration and executable interface; no claim of successful installation.
- **dependency_isolation** — Specify dependency direction, external adapters, isolation boundaries, allowed imports and portability.
- **configuration** — Define typed settings, defaults, validation, secret handling and environment overrides.
- **state_lifecycle** — Define state ownership, persistence, migration, retention, cleanup and recovery.
- **concurrency_idempotency** — Define concurrency model, atomicity, race handling, replay, idempotency and conflict semantics.
- **error_taxonomy** — Define actionable error codes, retryable/nonretryable cases and redacted diagnostics.
- **recovery** — Define crash behavior, restart, checkpoints, rollback and data integrity verification.
- **observability** — Specify structured logs, metrics, traces, alert thresholds and sensitive data redaction.
- **performance_slo** — Define workload, latency, throughput, memory and resource budgets, benchmark method and limits; unknown measured results stay unknown.
- **portability** — Specify supported OS/runtime versions and architecture, installation, optional adapters and verification matrix.
- **functional_tests** — Define unit, contract, integration, failure, security and performance cases with independent expected results.

Verification axes: input_output_contract, algorithm_correctness, invalid_input, concurrency_idempotency, failure_recovery, dependency_isolation, performance_slo, portability.


## TOOL

Required files:

- `implementation.py` — Standalone callable tool implementation
- `contract.json` — Invocation schema, outputs, side effects and failure modes
- `test_implementation.py` — Tool contract and failure-path test code
- `asset-spec.json` — Evidence-linked required sections
- `verification-plan.json` — Required verification axes and independent oracle plan

Required category sections:

- **operation** — Define one callable operation, semantic behavior, prerequisites and result.
- **input_schema** — Define precise JSON Schema inputs with required properties, types, constraints and examples.
- **output_schema** — Define structured output schema, result status, error shape and evidence.
- **invocation_interface** — Define function signature or protocol adapter, operation name, version and invocation semantics.
- **side_effects** — Explicitly enumerate reads, writes, external calls, irreversibility and user-visible effects.
- **authorization** — Specify actor, least privilege, scope, approval and deny behavior before execution.
- **idempotency** — Define read-only or mutation semantics, replay keys, conflicts and duplicate prevention.
- **timeouts** — Define deadline, cancellation, retry and resource limits.
- **error_contract** — Define validation, permission, timeout and provider errors with retry policy.
- **runtime_adapter** — Identify actual callable implementation and optional MCP or HTTP adapter; state missing bindings.
- **examples** — Supply synthetic valid calls, expected results and invalid calls.
- **negative_tests** — Cover malformed data, denied scope, unexpected output, repeated requests and timeout.

Verification axes: valid_invocation, invalid_input, output_schema, side_effect_authorization, timeout, idempotency.


## WORKFLOW

Required files:

- `workflow.json` — Trigger, ordered steps, transitions, guards, retries and stop conditions
- `acceptance.json` — Success, denied transition, retry and terminal cases
- `runbook.md` — Portable execution and recovery instructions
- `asset-spec.json` — Evidence-linked required sections
- `verification-plan.json` — Required verification axes and independent oracle plan

Required category sections:

- **trigger** — Define entry event, eligibility, prerequisites and deduplication.
- **entry** — Identify starting state, required context, initial guard and initialization.
- **steps** — Define ordered or graph-connected actions, responsible actors, inputs, outputs and step IDs.
- **transition_guards** — Define explicit transition predicates, authorization, data dependencies and denied routes.
- **input_contract** — Define workflow payload, version, correlation and scope.
- **output_contract** — Define terminal result, outputs, provenance and errors.
- **terminal_conditions** — Define success, failure, cancellation and escalation; avoid dead ends or unbounded loops.
- **state_persistence** — Define state owner, allowed retention, checkpoint format, atomic updates and resume semantics.
- **idempotency** — Define per-run and per-step replay keys, exact effects and conflict behavior.
- **retry_timeout** — Define bounded retry schedule, deadlines and retryable errors.
- **compensation** — Define compensating actions, irreversibility, failure handling and manual intervention.
- **human_approval** — Define review checkpoints, required roles, exact approval scope and decline behavior.
- **observability** — Define run and step correlation, transition audit, metrics and redaction.
- **recovery_tests** — Verify interrupted runs, denied transitions, retries, terminal paths and recovery integrity.

Verification axes: happy_path, denied_transition, unreachable_state, terminal_conditions, retry_idempotency, compensation, checkpoint_recovery.


## CONTRACT

Required files:

- `contract.schema.json` — JSON Schema 2020-12; explicit required properties and constraints
- `examples.json` — Valid and invalid synthetic payloads
- `acceptance.json` — Compatibility, invalid data and constraint cases
- `asset-spec.json` — Evidence-linked required sections
- `verification-plan.json` — Required verification axes and independent oracle plan

Required category sections:

- **interface** — Define producer/consumer boundary, direction, operations and protocol.
- **schema_dialect** — Declare exact schema dialect and version; use JSON Schema 2020-12 for local data contracts.
- **constraints** — Define types, ranges, patterns, required/optional fields, semantic constraints and limits.
- **required_optional_fields** — Enumerate field names, types, nullability, defaults and handling of unknown fields.
- **invariants** — Define cross-field, security, lifecycle and state invariants; identify those beyond schema validation.
- **error_semantics** — Define error envelope, status codes, conflict, validation and retry semantics.
- **compatibility** — Define compatible and breaking changes, old/new consumer support and version negotiation.
- **migration** — Define migration steps, data conversion, rollback and evidence requirements.
- **valid_invalid_examples** — Provide schema-checked valid/invalid examples including boundary cases.
- **reference_resolution** — Define local reference resolution and pinned external dependencies; no untrusted remote fetch.
- **consumer_provider_tests** — Specify independent producer and consumer contract tests and negative compatibility cases.

Verification axes: valid_payload, invalid_payload, boundary_constraints, compatibility, reference_resolution, provider_consumer_agreement.


## KNOWLEDGE

Required files:

- `knowledge.md` — Statement, context, limitations, applicability and counterexamples
- `acceptance.json` — Evidence, applicability and contradiction checks
- `asset-spec.json` — Evidence-linked required sections
- `verification-plan.json` — Required verification axes and independent oracle plan

Required category sections:

- **statement** — State precise reusable proposition or engineering principle and its epistemic status.
- **context** — Describe original domain, problem, source setting and relevant conditions.
- **scope** — Define what the proposition covers and excludes.
- **evidence_basis** — Connect each source-derived claim to evidence; distinguish observation, interpretation and external reference.
- **assumptions** — Enumerate preconditions and assumptions necessary for validity.
- **counterexamples** — Identify counterexamples and cases where the principle fails.
- **uncertainty** — Express unresolved uncertainty, disagreements and confidence basis without invented probabilities.
- **limitations** — State transfer limitations, unsupported claims and known gaps.
- **applicability** — Explain where the knowledge can be reused, necessary adaptations and decision criteria.
- **contradictions** — Preserve conflicting claims and version changes without silently choosing a winner.
- **review_expiry** — Define review triggers, time-sensitive assumptions and owner of update decision.
- **practical_examples** — Provide concrete application and non-application examples with clearly identified synthetic examples.

Verification axes: source_correspondence, applicability, counterexample, contradiction, uncertainty.


## EVALUATION

Required files:

- `evaluator.py` — Deterministic standalone evaluator or clearly identified executable adapter
- `protocol.json` — Method, metric, criterion, corpus policy and limitations
- `test_evaluator.py` — Known positive, negative and boundary metric tests
- `asset-spec.json` — Evidence-linked required sections
- `verification-plan.json` — Required verification axes and independent oracle plan

Required category sections:

- **objective** — Specify evaluated capability, target decision and unit of analysis.
- **method** — Define test procedure, execution environment, controls and independent evaluator.
- **metric_definition** — Define exact metric formula, units, aggregation, undefined values and interpretation.
- **thresholds** — Define precommitted acceptance thresholds, rationale, per-slice gates and failure policy.
- **gold_label_protocol** — Define labeling guidelines, reviewer independence, adjudication and frozen gold version.
- **corpus_provenance** — Identify dataset sources, rights, versions, population and traceability.
- **sampling** — Define selection strategy, sample size, representativeness and exclusions.
- **stratification** — Define per-category, language, difficulty and risk slices; avoid averages hiding failures.
- **data_leakage_controls** — Define disjoint train/dev/test, duplicates and contamination checks.
- **baseline** — Define comparison baseline, exact versions, settings and fair comparison conditions.
- **grader_calibration** — Define oracle, reviewer agreement, calibration, disagreement and adjudication.
- **negative_boundary_cases** — Include adversarial, invalid, ambiguous and boundary cases with expected behavior.
- **reproducibility** — Define pinned runtime, input digest, seed, config, output receipt and rerun procedure.
- **uncertainty_analysis** — Define confidence intervals or uncertainty method where appropriate; report limitations.
- **failure_analysis** — Define error taxonomy, slices, regression record and remediation priority.
- **report_schema** — Specify machine-readable counts, metrics, support, missing data, evidence and acceptance decision.

Verification axes: known_score, boundary_threshold, negative_case, grader_agreement, data_leakage, stratified_reporting, reproducibility.


## TEMPLATE

Required files:

- `template.md` — Reusable parameterized artifact template
- `parameters.json` — Parameter definitions, types, constraints and required values
- `acceptance.json` — Valid, missing and invalid parameter cases
- `asset-spec.json` — Evidence-linked required sections
- `verification-plan.json` — Required verification axes and independent oracle plan

Required category sections:

- **purpose** — Define output artifact, intended operator and when to use it.
- **structure** — Define fixed sections and parameterized slots, ordering, required parts and output format.
- **parameters** — List parameter names, types, semantics, required/optional and examples.
- **parameter_constraints** — Define range, regex, allowed values, length, cross-field and injection constraints.
- **defaults** — Identify safe explicit defaults and fields without defaults; do not fabricate unknown values.
- **rendering_rules** — Define substitution mechanism, rendering order, conditional sections and determinism.
- **escaping** — Specify escaping and sanitization per output format, prevent execution of untrusted parameters.
- **missing_value_policy** — Define validation errors, null handling and optional section behavior.
- **validation** — Specify input validation and rendered output validation rules and acceptance criteria.
- **valid_invalid_examples** — Include synthetic valid inputs, missing inputs and invalid type/escaping cases.
- **compatibility** — Define template version, renderer compatibility and migration.
- **customization_boundaries** — Identify locked elements, extension points and approved changes.

Verification axes: valid_parameters, missing_required, invalid_type, escaping, rendered_validation, compatibility.


## DATASET

Required files:

- `dataset.schema.json` — Dataset record JSON Schema 2020-12
- `datasheet.md` — Provenance, collection, rights, privacy, intended uses and limitations
- `acceptance.json` — Schema, provenance, leakage and quality checks
- `asset-spec.json` — Evidence-linked required sections
- `verification-plan.json` — Required verification axes and independent oracle plan

Required category sections:

- **purpose** — Define intended ML/evaluation use, non-goals and population.
- **record_schema** — Define record fields, types, units, keys, nullability, labels and validation.
- **data_provenance** — Specify original source, lineage, transformations, collection versions and evidence; no invented records.
- **collection_method** — Define sampling/collection procedure, inclusion/exclusion, dates and instruments if known.
- **population_coverage** — Describe represented population, distribution, coverage gaps and sampling limitations.
- **annotation_method** — Define labeling taxonomy, annotator instructions, quality review and disagreements.
- **splits** — Define split policy, group/time constraints, overlap checks and exact split versions.
- **quality_statistics** — Define required quality measures, missingness, duplicates, errors and reporting; unknown actual counts remain unknown.
- **bias_limitations** — Describe representational and measurement biases, risks, subgroup limitations and mitigations.
- **privacy_classification** — Identify personal/sensitive data, de-identification, access controls and leakage risk.
- **consent_and_license** — Document legal/permission basis, source and derivative rights, attribution and consent restrictions; unknown blocks release.
- **usage_restrictions** — Specify allowed/prohibited uses, redistribution, access and misuse constraints.
- **data_integrity** — Define file/record checksums, validation, deduplication, corruption checks and lineage.
- **versioning** — Define immutable snapshots, change history, compatibility and citation/version policy.
- **access_and_retention** — Define storage, access, retention, deletion and revocation; no unauthorized persistence.
- **datasheet** — Provide human-readable datasheet plus machine-readable metadata plan compatible with Croissant concepts; do not claim conformance without validation.
- **leakage_checks** — Define personal data, training contamination, overlap and secret leakage checks.

Verification axes: record_schema, lineage, license_consent, privacy_leakage, split_leakage, quality_statistics, integrity, representativeness.

## Final output

Provide coverage ledger, evidence-linked passports, draft files and verification plan, missing sections, dependency and rights review, actual execution receipts if available, and GO/NO-GO. Never promote a draft merely because it has all file names. No independent reviewer impersonation.
