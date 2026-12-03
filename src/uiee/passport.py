"""Build a review-only, source-bound portability passport without copying quotations."""
import io
import zipfile

from . import engine as e


def build(plan, proposals, candidate_id, *, archive=None, authorized=False):
    """Derive a scoped passport and optionally bind an existing review draft ZIP."""
    e.require(authorized is True,"PASSPORT_AUTHORIZATION_REQUIRED")
    report=e.review(plan,proposals)
    selected=[a for a in report["assets"] if a["candidate_id"]==candidate_id]
    e.require(len(selected)==1,"PASSPORT_CANDIDATE")
    asset=selected[0]
    proof=[]
    for f in asset["facts"]:
        proof.append({"field":f["field"],"source":f["source"],
                      "source_sha256":f["source_sha256"],"start":f["start"],"end":f["end"],
                      "exact_evidence_id":f["id"]})
    bound=None
    if archive is not None:
        integrity=e.verify_archive(archive)
        request=e.construction_request(plan,proposals,candidate_id)
        with zipfile.ZipFile(io.BytesIO(archive)) as package:
            manifest=e.decode(package.read("MANIFEST.json"))
        e.require(manifest["request_digest"]==request["request_digest"]
                  and manifest["type"]==asset["type"],"PASSPORT_DRAFT_SCOPE")
        bound={"archive_sha256":integrity["archive_sha256"],
               "construction_request_digest":request["request_digest"],
               "verified_member_digests":True}
    data={
        "schema":"uiee.review-passport/v1",
        "plan_digest":report["plan_digest"],
        "proposal_digest":e.digest(proposals),
        "candidate_id":candidate_id,
        "category":asset["type"],"review_state":asset["state"],
        "missing_fields":asset["missing"],"conflicting_fields":asset["conflicts"],
        "source_spans":proof,"draft":bound,
        "claims":{"source_correspondence":"EXACT_SPANS_VERIFIED",
                  "meaning":"UNVERIFIED","authorship":"UNVERIFIED",
                  "usage_rights":"UNVERIFIED","runtime_validation":"NOT_EXECUTED",
                  "independent_review":"NOT_ATTESTED"},
        "release_authorized":False,
    }
    return {**data,"passport_sha256":e.digest(data)}


def verify(passport, plan, proposals, *, archive=None, authorized=False):
    e.require(authorized is True,"PASSPORT_AUTHORIZATION_REQUIRED")
    e.require(isinstance(passport,dict),"PASSPORT_SCHEMA")
    expected=build(plan,proposals,passport.get("candidate_id"),archive=archive,
                   authorized=True)
    e.require(e.digest(passport)==e.digest(expected),"PASSPORT_MISMATCH")
    return {"schema":"uiee.passport-check/v1","passport_sha256":expected["passport_sha256"],
            "source_scope_revalidated":True,"draft_revalidated":archive is not None,
            "legal_or_semantic_acceptance_verified":False,"release_authorized":False}
