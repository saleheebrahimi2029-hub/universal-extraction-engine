"""UIEE public preview: bounded local host exchange and draft validation.

No model, network, account credentials, or generated-code execution is hidden
behind this interface. Only process sources you are entitled to use.
"""
from __future__ import annotations

import ast
import hashlib
import io
import json
import re
import unicodedata
import zipfile
from pathlib import Path

MAX_SOURCE = 128_000
MAX_TOTAL = 1_000_000
MAX_JSON = 4_000_000
MAX_FILE = 64_000
SECRET = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|github_pat_[A-Za-z0-9_]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{20,}")
COMMON = "purpose_and_scope intended_users non_goals identity_and_version source_lineage configuration_and_runtime dependencies security_and_privacy usage_rights limitations_and_risks verification_strategy maintenance_and_compatibility".split()
# Minimum discovery fields; construction profiles follow the public UIEE standard.
PROFILES = {
    "SKILL": ("purpose procedure", "activation non_activation procedure decision_rules input_contract output_contract tool_permissions examples failure_recovery host_compatibility progressive_disclosure activation_evaluation", "activation non_activation procedure_completion tool_denial failure_recovery host_compatibility", "SKILL.md examples.json acceptance.json"),
    "AGENT": ("goal tools authority", "goal instructions runtime_binding model_configuration tool_registry authority_boundary input_contract output_contract memory_policy handoffs termination_budget guardrails human_approval retry_recovery observability agent_evaluation", "goal_completion tool_authorization injection_resistance handoff_scope termination_budget human_approval memory_isolation recovery", "agent.json policy.md acceptance.json"),
    "ENGINE": ("purpose inputs outputs algorithm", "purpose architecture algorithm input_contract output_contract runtime_entrypoint dependency_isolation configuration state_lifecycle concurrency_idempotency error_taxonomy recovery observability performance_slo portability functional_tests", "input_output_contract algorithm_correctness invalid_input concurrency_idempotency failure_recovery dependency_isolation performance_slo portability", "implementation.py contract.json test_implementation.py"),
    "TOOL": ("inputs outputs interface", "operation input_schema output_schema invocation_interface side_effects authorization idempotency timeouts error_contract runtime_adapter examples negative_tests", "valid_invocation invalid_input output_schema side_effect_authorization timeout idempotency", "implementation.py contract.json test_implementation.py"),
    "WORKFLOW": ("steps trigger", "trigger entry steps transition_guards input_contract output_contract terminal_conditions state_persistence idempotency retry_timeout compensation human_approval observability recovery_tests", "happy_path denied_transition unreachable_state terminal_conditions retry_idempotency compensation checkpoint_recovery", "workflow.json acceptance.json runbook.md"),
    "CONTRACT": ("interface constraints", "interface schema_dialect constraints required_optional_fields invariants error_semantics compatibility migration valid_invalid_examples reference_resolution consumer_provider_tests", "valid_payload invalid_payload boundary_constraints compatibility reference_resolution provider_consumer_agreement", "contract.schema.json examples.json acceptance.json"),
    "KNOWLEDGE": ("statement context", "statement context scope evidence_basis assumptions counterexamples uncertainty limitations applicability contradictions review_expiry practical_examples", "source_correspondence applicability counterexample contradiction uncertainty", "knowledge.md acceptance.json"),
    "EVALUATION": ("method metric criterion", "objective method metric_definition thresholds gold_label_protocol corpus_provenance sampling stratification data_leakage_controls baseline grader_calibration negative_boundary_cases reproducibility uncertainty_analysis failure_analysis report_schema", "known_score boundary_threshold negative_case grader_agreement data_leakage stratified_reporting reproducibility", "evaluator.py protocol.json test_evaluator.py"),
    "TEMPLATE": ("structure parameters", "purpose structure parameters parameter_constraints defaults rendering_rules escaping missing_value_policy validation valid_invalid_examples compatibility customization_boundaries", "valid_parameters missing_required invalid_type escaping rendered_validation compatibility", "template.md parameters.json acceptance.json"),
    "DATASET": ("schema provenance", "purpose record_schema data_provenance collection_method population_coverage annotation_method splits quality_statistics bias_limitations privacy_classification consent_and_license usage_restrictions data_integrity versioning access_and_retention datasheet leakage_checks", "record_schema lineage license_consent privacy_leakage split_leakage quality_statistics integrity representativeness", "dataset.schema.json datasheet.md acceptance.json"),
}


class Invalid(ValueError):
    """An invalid or ungrounded input. Do not print source material in errors."""


def require(condition, code):
    if not condition:
        raise Invalid(code)


def encode(value):
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (TypeError, ValueError, UnicodeError, RecursionError):
        raise Invalid("INVALID_JSON") from None


def digest(value):
    return hashlib.sha256(encode(value)).hexdigest()


def decode(raw):
    require(len(raw) <= MAX_JSON, "JSON_LIMIT")
    def pairs(items):
        obj = dict(items)
        require(len(obj) == len(items), "DUPLICATE_KEY")
        return obj
    def constant(_):
        raise Invalid("NONFINITE_JSON")
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=constant)
    except (UnicodeError, ValueError, RecursionError):
        raise Invalid("INVALID_JSON") from None


def safe_text(value, limit=MAX_FILE):
    require(isinstance(value, str) and bool(value.strip()), "TEXT_REQUIRED")
    try:
        size = len(value.encode("utf-8"))
    except UnicodeError:
        raise Invalid("INVALID_TEXT") from None
    require(size <= limit and "\x00" not in value and not SECRET.search(value), "TEXT_LIMIT_OR_SECRET")
    return value


def profile(category):
    require(isinstance(category, str) and category in PROFILES, "UNKNOWN_CATEGORY")
    fields, sections, axes, files = PROFILES[category]
    return {"type": category, "fields": fields.split(), "sections": COMMON + sections.split(),
            "axes": axes.split(), "files": files.split() + ["asset-spec.json", "verification-plan.json"]}


def plan(paths, *, authorized=False):
    require(authorized is True, "SOURCE_AUTHORIZATION_REQUIRED")
    require(1 <= len(paths) <= 20, "SOURCE_COUNT")
    sources = []
    seen = set()
    for path in paths:
        path = Path(path)
        require(not path.is_symlink() and path.is_file(), "SOURCE_NOT_REGULAR_FILE")
        with path.open("rb") as stream:
            raw = stream.read(MAX_SOURCE + 1)
        require(len(raw) <= MAX_SOURCE, "SOURCE_LIMIT")
        try:
            content = safe_text(raw.decode("utf-8"), MAX_SOURCE)
        except UnicodeError:
            raise Invalid("SOURCE_NOT_UTF8") from None
        sha = hashlib.sha256(raw).hexdigest()
        require(sha not in seen, "DUPLICATE_SOURCE")
        seen.add(sha)
        sources.append({"id": f"S{len(sources)+1:02d}", "sha256": sha, "text": content})
    require(sum(len(s["text"].encode("utf-8")) for s in sources) <= MAX_TOTAL, "TOTAL_SOURCE_LIMIT")
    data = {"schema": "uiee.public-plan/v1", "sources": sources, "scope": "EXPLICIT_LOCAL_FILES_ONLY"}
    return {**data, "plan_digest": digest(data)}


def check_plan(plan_data):
    require(isinstance(plan_data, dict) and set(plan_data) == {"schema", "sources", "scope", "plan_digest"}, "PLAN_SCHEMA")
    body = {k: v for k, v in plan_data.items() if k != "plan_digest"}
    require(body["schema"] == "uiee.public-plan/v1" and body["scope"] in ("EXPLICIT_LOCAL_FILES_ONLY", "EXPLICIT_HOST_RECORDS_ONLY") and digest(body) == plan_data["plan_digest"], "PLAN_DIGEST")
    require(isinstance(body["sources"], list) and 1 <= len(body["sources"]) <= 20, "SOURCE_COUNT")
    index = {}
    seen = set()
    for number, source in enumerate(body["sources"], 1):
        require(isinstance(source, dict) and set(source) == {"id", "sha256", "text"}, "SOURCE_SCHEMA")
        require(source["id"] == f"S{number:02d}", "SOURCE_ID")
        raw = safe_text(source["text"], MAX_SOURCE).encode("utf-8")
        require(hashlib.sha256(raw).hexdigest() == source["sha256"] and source["sha256"] not in seen, "SOURCE_DIGEST")
        seen.add(source["sha256"])
        index[source["id"]] = source
    require(sum(len(s["text"].encode("utf-8")) for s in index.values()) <= MAX_TOTAL, "TOTAL_SOURCE_LIMIT")
    return index


def _quote_key(quote):
    """Normalize for repeat detection only, never for source offsets."""
    return " ".join(unicodedata.normalize("NFC", quote).casefold().split())


def _distinct_evidence(fields, facts):
    """Find one mutually disjoint, nonduplicate quotation per required field.

    This is a bounded anti-overclaim preflight, not a relevance classifier. A
    passage can be split into nonoverlapping exact clauses when it truly
    describes different fields. Candidate size and required fields are bounded.
    """
    group = {key: [] for key in fields}
    for fact in facts:
        group[fact["field"]].append((fact["source"], fact["start"], fact["end"],
                                     _quote_key(fact["quote"])))
    options = sorted(group.values(), key=len)

    def select(remaining, picked):
        if not remaining:
            return True
        for src, start, end, quote in remaining[0]:
            if any(quote == q or (src == s and start < b and a < end)
                   for s, a, b, q in picked):
                continue
            if select(remaining[1:], (*picked, (src, start, end, quote))):
                return True
        return False

    return select(options, ())


def review(plan_data, proposals):
    """Validate model-proposed evidence. A valid anchor is not semantic truth."""
    index = check_plan(plan_data)
    require(isinstance(proposals, dict) and set(proposals) == {"plan_digest", "assets"}, "PROPOSAL_SCHEMA")
    require(proposals["plan_digest"] == plan_data["plan_digest"], "PROPOSAL_SCOPE")
    require(isinstance(proposals["assets"], list) and len(proposals["assets"]) <= 100, "ASSET_LIMIT")
    assets = []
    ids = set()
    for asset in proposals["assets"]:
        require(isinstance(asset, dict) and set(asset) == {"type", "name", "fields"}, "ASSET_SCHEMA")
        p = profile(asset["type"])
        name = safe_text(asset["name"], 300)
        require(isinstance(asset["fields"], list) and 1 <= len(asset["fields"]) <= 64, "FIELD_LIMIT")
        facts = []
        seen = set()
        for field in asset["fields"]:
            require(isinstance(field, dict) and set(field) == {"field", "source", "start", "end", "quote"}, "FIELD_SCHEMA")
            require(isinstance(field["field"], str) and field["field"] in p["fields"] and isinstance(field["source"], str) and field["source"] in index, "FIELD_SCOPE")
            source = index[field["source"]]
            start, end = field["start"], field["end"]
            quote = safe_text(field["quote"], 8192)
            require(type(start) is int and type(end) is int and 0 <= start < end <= len(source["text"]) and source["text"][start:end] == quote, "EVIDENCE_MISMATCH")
            key = (field["field"], field["source"], start, end)
            require(key not in seen, "DUPLICATE_FIELD")
            seen.add(key)
            facts.append({**field, "source_sha256": source["sha256"], "id": digest(field)})
        missing = sorted(set(p["fields"]) - {f["field"] for f in facts})
        conflicts = sorted(k for k in p["fields"] if len({f["quote"] for f in facts if f["field"] == k}) > 1)
        sufficient_spans = not missing and _distinct_evidence(p["fields"], facts)
        candidate = {"type": p["type"], "name": name, "facts": facts, "missing": missing, "conflicts": conflicts,
                     "state": ("DISCOVERY_LEAD" if missing else
                               "REVIEW_DRAFT" if sufficient_spans else "EVIDENCE_REVIEW_REQUIRED")}
        if not missing and not sufficient_spans:
            candidate["evidence_issues"] = ["INSUFFICIENT_DISTINCT_FIELD_EVIDENCE"]
        cid = digest(candidate)
        require(cid not in ids, "DUPLICATE_ASSET")
        ids.add(cid)
        assets.append({**candidate, "candidate_id": cid})
    return {"schema": "uiee.public-review/v1", "plan_digest": plan_data["plan_digest"], "assets": assets,
            "semantic_truth_verified": False, "release_authorized": False}


def construction_request(plan_data, proposals, candidate_id):
    result = review(plan_data, proposals)
    selected = [a for a in result["assets"] if a["candidate_id"] == candidate_id]
    require(len(selected) == 1, "CANDIDATE_NOT_FOUND")
    asset = selected[0]
    require(asset["state"] == "REVIEW_DRAFT" and not asset["conflicts"], "UNRESOLVED_EVIDENCE")
    data = {"schema": "uiee.public-construction/v1", "plan_digest": result["plan_digest"], "candidate": asset, "profile": profile(asset["type"])}
    return {**data, "request_digest": digest(data)}


def package_draft(plan_data, proposals, candidate_id, response):
    request = construction_request(plan_data, proposals, candidate_id)
    require(isinstance(response, dict) and set(response) == {"request_digest", "files"} and response["request_digest"] == request["request_digest"], "CONSTRUCTION_SCOPE")
    p = request["profile"]
    files = response["files"]
    require(isinstance(files, dict) and set(files) == set(p["files"]), "ARTIFACT_PATHS")
    objects = {}
    for path, content in files.items():
        safe_text(content)
        if path.endswith(".json"):
            objects[path] = decode(content.encode("utf-8"))
            require(isinstance(objects[path], dict), "ARTIFACT_JSON_OBJECT")
        elif path.endswith(".py"):
            try:
                ast.parse(content)
            except (SyntaxError, ValueError, RecursionError):
                raise Invalid("PYTHON_SYNTAX") from None
    ids = {f["id"] for f in request["candidate"]["facts"]}
    spec = objects["asset-spec.json"]
    require(set(spec) == {"schema", "type", "sections"} and spec["schema"] == "uiee.asset-specification/v1" and spec["type"] == p["type"] and isinstance(spec["sections"], dict) and set(spec["sections"]) == set(p["sections"]), "SPEC_SCHEMA")
    unknown = []
    for key, section in spec["sections"].items():
        require(isinstance(section, dict) and set(section) == {"state", "text", "evidence_ids"}, "SECTION_SCHEMA")
        refs = section["evidence_ids"]
        require(isinstance(refs, list) and all(isinstance(r, str) and r in ids for r in refs) and len(set(refs)) == len(refs), "SECTION_EVIDENCE")
        if section["state"] == "UNKNOWN":
            require(section["text"] is None and not refs, "UNKNOWN_SECTION")
            unknown.append(key)
        else:
            require(section["state"] in ("NEW_DESIGN", "SOURCE_DERIVED_HYPOTHESIS"), "SECTION_STATE")
            safe_text(section["text"], 8192)
            require(bool(refs) == (section["state"] == "SOURCE_DERIVED_HYPOTHESIS"), "SECTION_EVIDENCE_STATE")
    tests = objects["verification-plan.json"]
    require(set(tests) == {"schema", "type", "cases"} and tests["schema"] == "uiee.asset-verification-plan/v1" and tests["type"] == p["type"] and isinstance(tests["cases"], list) and 1 <= len(tests["cases"]) <= 100, "VERIFICATION_SCHEMA")
    covered, kinds, cases = set(), set(), set()
    for case in tests["cases"]:
        require(isinstance(case, dict) and set(case) == {"id", "axis", "kind", "method", "input", "expected", "oracle", "fixture_kind"}, "CASE_SCHEMA")
        cid = safe_text(case["id"], 100)
        require(cid not in cases and case["axis"] in p["axes"] and case["kind"] in ("POSITIVE", "NEGATIVE", "BOUNDARY") and case["fixture_kind"] == "SYNTHETIC" and case["input"] is not None and case["expected"] is not None, "CASE_CONTRACT")
        safe_text(case["method"], 1000)
        safe_text(case["oracle"], 1000)
        cases.add(cid); covered.add(case["axis"]); kinds.add(case["kind"])
    require(covered == set(p["axes"]) and kinds == {"POSITIVE", "NEGATIVE", "BOUNDARY"}, "VERIFICATION_COVERAGE")
    manifest = {"schema": "uiee.public-draft/v1", "request_digest": request["request_digest"], "type": p["type"], "unknown_sections": sorted(unknown), "status": "REVIEW_ONLY", "execution_performed": False, "independent_acceptance": False, "release_authorized": False, "files": {k: hashlib.sha256(v.encode("utf-8")).hexdigest() for k, v in files.items()}}
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_STORED) as out:
        for path, raw in sorted({**{k: v.encode("utf-8") for k, v in files.items()}, "MANIFEST.json": encode(manifest)}.items()):
            info = zipfile.ZipInfo(path, (1980, 1, 1, 0, 0, 0)); info.create_system = 3; info.external_attr = 0o100600 << 16
            out.writestr(info, raw)
    return archive.getvalue()


def search(plan_data, query, *, limit=100):
    index = check_plan(plan_data)
    safe_text(query, 512)
    require(type(limit) is int and 1 <= limit <= 1000, "SEARCH_LIMIT")
    pattern = re.compile(re.escape(query), re.IGNORECASE)
    matches = []
    for source in index.values():
        for match in pattern.finditer(source["text"]):
            if len(matches) >= limit:
                return {"matches": matches, "truncated": True}
            matches.append({"source": source["id"], "start": match.start(), "end": match.end(), "quote": match.group()})
    return {"matches": matches, "truncated": False}


def verify_archive(raw):
    require(isinstance(raw, bytes) and len(raw) <= MAX_JSON, "ARCHIVE_LIMIT")
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            entries = archive.infolist()
            names = {e.filename for e in entries}
            require(len(names) == len(entries) and 2 <= len(entries) <= 6 and "MANIFEST.json" in names, "ARCHIVE_MEMBERS")
            require(all(not e.is_dir() and e.compress_type == zipfile.ZIP_STORED and e.file_size <= MAX_FILE and e.compress_size == e.file_size for e in entries), "ARCHIVE_ENTRY")
            manifest = decode(archive.read("MANIFEST.json"))
            require(isinstance(manifest, dict) and set(manifest) == {"schema", "request_digest", "type", "unknown_sections", "status", "execution_performed", "independent_acceptance", "release_authorized", "files"}, "ARCHIVE_MANIFEST")
            p = profile(manifest["type"])
            require(manifest["schema"] == "uiee.public-draft/v1" and manifest["status"] == "REVIEW_ONLY" and all(manifest[k] is False for k in ("execution_performed", "independent_acceptance", "release_authorized")), "ARCHIVE_STATUS")
            require(isinstance(manifest["files"], dict) and set(manifest["files"]) == set(p["files"]) and names == set(p["files"]) | {"MANIFEST.json"}, "ARCHIVE_FILE_SET")
            for path, expected in manifest["files"].items():
                require(hashlib.sha256(archive.read(path)).hexdigest() == expected, "ARCHIVE_FILE_DIGEST")
            return {"status": "DRAFT_INTEGRITY_CHECKED", "archive_sha256": hashlib.sha256(raw).hexdigest(), "files": len(p["files"]), "release_authorized": False}
    except (zipfile.BadZipFile, RuntimeError, OSError, NotImplementedError):
        raise Invalid("INVALID_ARCHIVE") from None
