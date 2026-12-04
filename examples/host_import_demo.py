"""Create an offline fixture; this never connects to a provider or account."""
import argparse
import hashlib
import time
from pathlib import Path

from uiee.__main__ import write
from uiee.engine import digest, encode
from uiee.host_import import ALLOWLIST_SCHEMA, BUNDLE_SCHEMA


def fixture(now):
    text = "Synthetic checklist. روش نمونه: دو برچسب را مقایسه کن."
    items = [
        {"id": "c.001", "kind": "conversation", "revision": "v1",
         "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()},
        {"id": "n.001", "kind": "project_note", "revision": "v2", "text_sha256": "0" * 64},
        {"id": "n.002", "kind": "project_note", "revision": "v1", "text_sha256": "1" * 64},
    ]
    scope = {"schema": ALLOWLIST_SCHEMA, "host": "synthetic", "project": "demo",
             "not_before": now - 1, "expires": now + 1800, "sources": items}
    bundle = {"schema": BUNDLE_SCHEMA, "host": "synthetic", "project": "demo",
              "allowlist_digest": digest(scope), "pages": [
                  {"sequence": 1, "final": False, "records": [
                      {"id": "c.001", "kind": "conversation", "revision": "v1",
                       "status": "AVAILABLE", "text": text}]},
                  {"sequence": 2, "final": True, "records": [
                      {"id": "n.001", "kind": "project_note", "revision": "v2",
                       "status": "HOST_DENIED"}]},
              ]}
    return scope, bundle


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path, help="new output directory")
    out = p.parse_args().directory
    out.mkdir(mode=0o700)
    scope, bundle = fixture(int(time.time()))
    write(out / "allowlist.json", encode(scope) + b"\n")
    write(out / "bundle.json", encode(bundle) + b"\n")


if __name__ == "__main__":
    main()
