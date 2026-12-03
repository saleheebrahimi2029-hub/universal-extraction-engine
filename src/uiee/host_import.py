"""Bounded, offline import of explicitly allowed records supplied by a host."""
import hashlib
import time

from . import engine as e

ALLOWLIST_SCHEMA = "uiee.host-allowlist/v1"
BUNDLE_SCHEMA = "uiee.host-bundle/v1"
IMPORT_SCOPE = "EXPLICIT_HOST_RECORDS_ONLY"
MAX_RECORDS = 20
MAX_PAGES = 20
UNAVAILABLE = ("NOT_RETURNED", "HOST_DENIED", "HOST_UNAVAILABLE")
KINDS = ("conversation", "project_note")


def _object(value, keys, code):
    e.require(isinstance(value, dict) and set(value) == set(keys.split()), code)


def _token(value):
    e.require(isinstance(value, str) and 1 <= len(value) <= 128
              and all(c.isascii() and (c.isalnum() or c in "-_.") for c in value),
              "HOST_ID")
    return value


def _digest(value):
    e.require(isinstance(value, str) and len(value) == 64
              and all(c in "0123456789abcdef" for c in value), "HOST_DIGEST")
    return value


def import_bundle(allowlist, bundle, *, authorized=False, now=None):
    """Return a coverage receipt and a v1 plan, or reject the entire import.

    The caller, not an external host, owns the allowlist. The operator's
    assertion and SHA-256 binding are not signatures or consent verification.
    The clock override is for SDK callers and deterministic fixture tests.
    """
    e.require(authorized is True, "HOST_AUTHORIZATION_REQUIRED")
    _object(allowlist, "schema host project not_before expires sources", "HOST_ALLOWLIST")
    e.require(allowlist["schema"] == ALLOWLIST_SCHEMA, "HOST_ALLOWLIST_SCHEMA")
    host, project = _token(allowlist["host"]), _token(allowlist["project"])
    start, stop = allowlist["not_before"], allowlist["expires"]
    now = int(time.time()) if now is None else now
    e.require(all(type(x) is int for x in (start, stop, now))
              and 0 <= start <= now < stop and stop - start <= 86_400,
              "HOST_SCOPE_EXPIRED_OR_INVALID")
    scope_sources = allowlist["sources"]
    e.require(isinstance(scope_sources, list) and 1 <= len(scope_sources) <= MAX_RECORDS,
              "HOST_SOURCE_BOUND")
    allowed = {}
    for row in scope_sources:
        _object(row, "id kind revision text_sha256", "HOST_ALLOWLIST_SOURCE")
        record_id = _token(row["id"])
        e.require(record_id not in allowed and row["kind"] in KINDS, "HOST_ALLOWLIST_DUPLICATE_OR_KIND")
        allowed[record_id] = (row["kind"], _token(row["revision"]), _digest(row["text_sha256"]))
    scope_digest = e.digest(allowlist)

    _object(bundle, "schema host project allowlist_digest pages", "HOST_BUNDLE")
    e.require(bundle["schema"] == BUNDLE_SCHEMA, "HOST_BUNDLE_SCHEMA")
    e.require(bundle["host"] == host and bundle["project"] == project
              and bundle["allowlist_digest"] == scope_digest, "HOST_SCOPE_MISMATCH")
    pages = bundle["pages"]
    e.require(isinstance(pages, list) and 1 <= len(pages) <= MAX_PAGES, "HOST_PAGE_BOUND")

    available = {}
    unavailable = {}
    seen = set()
    seen_hashes = set()
    byte_count = 0
    for number, page in enumerate(pages, start=1):
        _object(page, "sequence final records", "HOST_PAGE")
        e.require(type(page["sequence"]) is int and page["sequence"] == number
                  and page["final"] is (number == len(pages)), "HOST_PAGE_SEQUENCE_OR_FINAL")
        records = page["records"]
        e.require(isinstance(records, list) and 1 <= len(records) <= MAX_RECORDS, "HOST_PAGE_RECORDS")
        for row in records:
            e.require(isinstance(row, dict), "HOST_RECORD")
            record_id = _token(row.get("id"))
            e.require(record_id in allowed and record_id not in seen, "HOST_UNLISTED_OR_REPEATED")
            seen.add(record_id)
            kind, revision, sha = allowed[record_id]
            e.require(row.get("kind") == kind and row.get("revision") == revision, "HOST_RECORD_SCOPE")
            if row.get("status") != "AVAILABLE":
                _object(row, "id kind revision status", "HOST_UNAVAILABLE_RECORD")
                e.require(row["status"] in UNAVAILABLE, "HOST_UNAVAILABLE_STATUS")
                unavailable[record_id] = row["status"]
                continue
            _object(row, "id kind revision status text", "HOST_AVAILABLE_RECORD")
            raw = e.safe_text(row["text"], e.MAX_SOURCE).encode("utf-8")
            e.require(hashlib.sha256(raw).hexdigest() == sha and sha not in seen_hashes,
                      "HOST_TEXT_CHANGED_OR_DUPLICATE")
            seen_hashes.add(sha)
            byte_count += len(raw)
            e.require(byte_count <= e.MAX_TOTAL, "HOST_TEXT_TOTAL")
            available[record_id] = row["text"]

    # Empty results still have a transparent receipt; there is no empty plan.
    sources, lineage = [], []
    for record_id in sorted(available):
        kind, revision, sha = allowed[record_id]
        slot = f"S{len(sources) + 1:02d}"
        sources.append({"id": slot, "sha256": sha, "text": available[record_id]})
        lineage.append({"plan_source": slot, "host_source": record_id,
                        "kind": kind, "revision": revision, "text_sha256": sha})
    body = {"schema": "uiee.public-plan/v1", "scope": IMPORT_SCOPE, "sources": sources}
    plan = {**body, "plan_digest": e.digest(body)} if sources else None
    receipt = {
        "schema": "uiee.host-import-receipt/v1",
        "allowlist_digest": scope_digest,
        "bundle_digest": e.digest(bundle),
        "plan_digest": plan["plan_digest"] if plan else None,
        "allowed_source_count": len(allowed),
        "imported_source_count": len(available),
        "missing_ids": sorted(set(allowed) - seen),
        "reported_unavailable": dict(sorted(unavailable.items())),
        "coverage": "ALLOWLIST_COMPLETE" if len(available) == len(allowed) else "ALLOWLIST_PARTIAL",
        "authorization": "OPERATOR_ASSERTED_UNSIGNED",
        "account_coverage_verified": False,
        "release_authorized": False,
        "lineage": lineage,
    }
    return {"schema": "uiee.host-import-result/v1", "plan": plan, "receipt": receipt}
