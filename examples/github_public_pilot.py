"""Reconcile two official GitHub Contents API responses with pinned Git objects."""
import argparse
import base64
import copy
import hashlib
import json
import subprocess
import time
from pathlib import Path

from uiee.engine import Invalid, digest, search
from uiee.host_import import ALLOWLIST_SCHEMA, BUNDLE_SCHEMA, import_bundle

REF = "78d1ed67662148db8dcbbe4c6d7eba0b3ac23a7c"
REPO = "saleheebrahimi2029-hub/universal-extraction-engine"
CASES = (
    ("RELEASE-STATUS.md", "en", "Automatic account-wide discovery"),
    ("QUICKSTART.fa.md", "fa", "گزارش پوشش"),
)


def verify_response(response, path, expected):
    """Compare metadata and exact bytes against a trusted local Git object."""
    if (response.get("type") != "file" or response.get("path") != path
            or response.get("encoding") != "base64"
            or response.get("html_url") != f"https://github.com/{REPO}/blob/{REF}/{path}"):
        raise ValueError("Unexpected GitHub file metadata")
    raw = base64.b64decode("".join(response["content"].split()), validate=True)
    blob = hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
    if raw != expected or response.get("sha") != blob or response.get("size") != len(raw):
        raise ValueError("GitHub bytes did not match the pinned Git object")
    return raw, blob


def run(response_dir, repo_dir, now):
    scope = {"schema": ALLOWLIST_SCHEMA, "host": "github-public", "project": "uiee-public",
             "not_before": now - 1, "expires": now + 600, "sources": []}
    records, proofs = [], []
    for path, language, query in CASES:
        envelope_path = response_dir / f"{path}.json"
        with envelope_path.open("rb") as stream:
            envelope = stream.read(400_001)
        if len(envelope) > 400_000:
            raise ValueError("Response envelope exceeds pilot input bound")
        data = json.loads(envelope)
        expected = subprocess.check_output(["git", "-C", str(repo_dir), "show", f"{REF}:{path}"])
        raw, blob = verify_response(data, path, expected)
        sha256 = hashlib.sha256(raw).hexdigest()
        common = {"id": path, "kind": "project_note", "revision": REF}
        scope["sources"].append({**common, "text_sha256": sha256})
        records.append({**common, "status": "AVAILABLE", "text": raw.decode("utf-8")})
        proofs.append({"path": path, "language": language, "quote": query,
                       "bytes": len(raw), "git_blob_sha1": blob, "sha256": sha256})
    bundle = {"schema": BUNDLE_SCHEMA, "host": scope["host"], "project": scope["project"],
              "allowlist_digest": digest(scope),
              "pages": [{"sequence": 1, "final": True, "records": records}]}
    result = import_bundle(scope, bundle, authorized=True, now=now)
    slots = {item["host_source"]: item["plan_source"] for item in result["receipt"]["lineage"]}
    for proof in proofs:
        matches = search(result["plan"], proof["quote"])["matches"]
        proof["hit"] = next(m for m in matches if m["source"] == slots[proof["path"]])
    bad = copy.deepcopy(bundle)
    # Synthetic out-of-scope candidate; no third GitHub request is made.
    bad["pages"][0]["records"].append({**records[0], "id": "off-scope-fixture"})
    try:
        import_bundle(scope, bad, authorized=True, now=now)
    except Invalid as exc:
        if str(exc) != "HOST_UNLISTED_OR_REPEATED":
            raise
        denial = str(exc)
    else:
        raise RuntimeError("Off-scope record unexpectedly admitted")
    return {"public_source_ref": REF, "files": proofs,
            "receipt": result["receipt"], "local_scope_denial": denial,
            "live_private_auth_tested": False, "account_enumeration_tested": False}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("response_dir", type=Path)
    p.add_argument("--repo-dir", type=Path, default=Path("."))
    args = p.parse_args()
    print(json.dumps(run(args.response_dir, args.repo_dir, int(time.time())),
                     ensure_ascii=False, sort_keys=True, indent=2))
