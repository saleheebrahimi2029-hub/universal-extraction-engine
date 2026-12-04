"""Offline synthetic project recovery witness. Not a ChatGPT export parser."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile
import sys
import time
from zipfile import ZipFile, ZIP_STORED

PART_BYTES = 4_000_000  # Leave margin below the mobile document upload ceiling.
PROJECTS = ("fictional-fa", "fictional-en", "fictional-excluded")
SCHEMA = "uiee-fictional-project-fixture/v1"
EPOCH = 1_800_000_000
SAFE_ID = re.compile(r"[a-z0-9-]{1,60}")


def canonical(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def fixture(path, large_bytes):
    """Build an archive with synthetic graph metadata and actual stored byte volume."""
    with ZipFile(path, "x", compression=ZIP_STORED) as archive:
        for project in PROJECTS:
            root = f"projects/{project}/"
            text = "متن ساختگی" if project == PROJECTS[0] else f"Synthetic {project}"
            mapping = {
                "original": {"parent": None, "children": ["answer", "revision"],
                             "message": {"text": text, "created_at": EPOCH}},
                "answer": {"parent": "original", "children": [],
                           "message": {"text": "Alternate answer", "created_at": EPOCH + 3}},
                "revision": {"parent": "original", "children": [],
                             "message": {"text": "Edited prompt", "created_at": EPOCH + 1,
                                         "edited_at": EPOCH + 4, "revision_of": "original"}},
            }
            archive.writestr(root + "history.json", canonical({
                "format": SCHEMA, "project": project, "created_at": EPOCH - 1,
                "threads": [{"id": "thread-1", "current_node": "revision", "mapping": mapping}],
                "attachments": [
                    {"id": "present", "availability": "present", "node": "revision"},
                    {"id": "missing", "availability": "missing", "node": "original"},
                    {"id": "unavailable", "availability": "unavailable", "node": "answer"},
                ],
            }))
            with archive.open(root + "attachments/present", "w") as out:
                remaining = large_bytes if project == PROJECTS[0] else 29
                index = 0
                while remaining:
                    size = min(PART_BYTES, remaining)
                    out.write(hashlib.shake_128(f"{project}:{index}".encode()).digest(size))
                    remaining -= size
                    index += 1


def put(directory, filename, data):
    path = directory / filename
    digest = hashlib.sha256(data).hexdigest()
    reuse = (not path.is_symlink() and path.is_file() and path.stat().st_size == len(data)
             and hashlib.sha256(path.read_bytes()).hexdigest() == digest)
    if not reuse:
        fd, name = tempfile.mkstemp(dir=directory)
        tmp = Path(name)
        try:
            with open(fd, "wb") as temp:
                temp.write(data)
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
    return {"part": filename, "bytes": len(data), "sha256": digest}, reuse


def recover(path, output, selection):
    """Re-run from the same archive to refill missing parts; never trust old manifests."""
    if not selection or len(selection) > 8 or len(selection) != len(set(selection)):
        raise ValueError("Choose 1 to 8 distinct fixture projects.")
    if any(not SAFE_ID.fullmatch(project) for project in selection):
        raise ValueError("Invalid fixture project ID.")
    output.mkdir(exist_ok=True, mode=0o700)
    if not output.is_dir() or output.is_symlink():
        raise ValueError("Use a private local directory.")
    stats = {"written": 0, "reused": 0}
    result = {"format": SCHEMA, "projects": {}}
    manifest = output / "manifest.json"
    # Do not mix different scopes in one directory, even if a run was interrupted.
    scope = canonical(sorted(selection))
    scope_path = output / "scope.json"
    try:
        with scope_path.open("xb") as out:
            out.write(scope)
    except FileExistsError:
        if scope_path.is_symlink() or scope_path.stat().st_size != len(scope) or scope_path.read_bytes() != scope:
            raise ValueError("Resume requires the same project scope.")
    manifest.unlink(missing_ok=True)

    def write(payload):
        digest = hashlib.sha256(payload).hexdigest()
        receipt, reused = put(output, digest + ".part", payload)
        stats["reused" if reused else "written"] += 1
        return receipt

    with ZipFile(path) as archive:
        names = [x.filename for x in archive.infolist()]
        if len(names) > 100 or len(names) != len(set(names)):
            raise ValueError("Unexpected archive layout.")
        for project in sorted(selection):
            root = f"projects/{project}/"
            info = archive.getinfo(root + "history.json")
            if info.file_size > 250_000:
                raise ValueError("Fixture history too large.")
            with archive.open(info) as stream:
                history = stream.read(250_001)
            metadata = json.loads(history)
            if metadata.get("format") != SCHEMA or metadata.get("project") != project:
                raise ValueError("Not a scoped UIEE fictional fixture.")
            entry = {"history": write(history), "attachments": {}}
            for item in metadata["attachments"]:
                asset = item["id"]
                state = item["availability"]
                if not SAFE_ID.fullmatch(asset) or asset in entry["attachments"] or state not in {"present", "missing", "unavailable"}:
                    raise ValueError("Invalid attachment declaration.")
                receipt = {"availability": state, "parts": []}
                name = root + "attachments/" + asset
                if state == "present":
                    info = archive.getinfo(name)
                    if info.file_size > 750_000_000:
                        raise ValueError("Attachment outside rehearsal limit.")
                    digest = hashlib.sha256()
                    with archive.open(info) as stream:
                        while part := stream.read(PART_BYTES):
                            digest.update(part)
                            receipt["parts"].append(write(part))
                    receipt.update(bytes=info.file_size, sha256=digest.hexdigest())
                elif name in names:
                    raise ValueError("Undeclared attachment bytes.")
                entry["attachments"][asset] = receipt
            result["projects"][project] = entry
    put(output, "manifest.json", canonical(result))
    return result, stats


def verify(archive_path, output, result, selection):
    assert tuple(sorted(result["projects"])) == tuple(sorted(selection))
    for project, entry in result["projects"].items():
        root = f"projects/{project}/"
        with ZipFile(archive_path) as archive:
            history = read_part(output, entry["history"])
            assert history == archive.read(root + "history.json")
            graph = json.loads(history)["threads"][0]
            mapping = graph["mapping"]
            assert graph["current_node"] == "revision"
            assert mapping["original"]["children"] == ["answer", "revision"]
            assert mapping["answer"]["parent"] == mapping["revision"]["parent"] == "original"
            assert mapping["revision"]["message"]["revision_of"] == "original"
            assert mapping["revision"]["message"]["edited_at"] == EPOCH + 4
            assert mapping["original"]["message"]["created_at"] == EPOCH
            assert entry["attachments"]["missing"] == {"availability": "missing", "parts": []}
            assert entry["attachments"]["unavailable"] == {"availability": "unavailable", "parts": []}
            file = entry["attachments"]["present"]
            digest = hashlib.sha256()
            size = 0
            with archive.open(root + "attachments/present") as source:
                for part in file["parts"]:
                    payload = read_part(output, part)
                    assert payload == source.read(len(payload))
                    digest.update(payload)
                    size += len(payload)
                assert not source.read(1)
            assert digest.hexdigest() == file["sha256"]
            assert size == file["bytes"]


def read_part(directory, receipt):
    data = (directory / receipt["part"]).read_bytes()
    assert 0 < len(data) == receipt["bytes"] <= PART_BYTES
    assert hashlib.sha256(data).hexdigest() == receipt["sha256"]
    return data


def rehearsal(directory, size):
    archive_path = directory / "fictional.zip"
    output = directory / "parts"
    start = time.perf_counter()
    fixture(archive_path, size)
    created = time.perf_counter()
    result, first = recover(archive_path, output, PROJECTS[:2])
    recovered = time.perf_counter()
    verify(archive_path, output, result, PROJECTS[:2])
    verified = time.perf_counter()
    candidate = result["projects"][PROJECTS[0]]["attachments"]["present"]["parts"]
    # Remove one part, corrupt a different selected project's part.
    (output / candidate[-1]["part"]).unlink()
    other = result["projects"][PROJECTS[1]]["attachments"]["present"]["parts"][0]
    (output / other["part"]).write_bytes(b"damaged")
    repeat, resumed = recover(archive_path, output, PROJECTS[:2])
    assert result == repeat and first["reused"] == 0 and resumed["written"] == 2
    assert resumed["written"] + resumed["reused"] == first["written"]
    assert (output / "manifest.json").read_bytes() == canonical(result)
    verify(archive_path, output, repeat, PROJECTS[:2])
    finished = time.perf_counter()
    assert len(list(output.glob("*.part"))) == first["written"]
    rss = None
    if sys.platform.startswith("linux"):
        import resource
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return {
        "fixture_project_count": len(PROJECTS), "selected_projects": 2, "excluded_projects": 1,
        "zip_bytes": archive_path.stat().st_size, "large_attachment_bytes": size,
        "output_directory_file_bytes": sum(p.stat().st_size for p in output.iterdir()),
        "max_part_bytes": max(p.stat().st_size for p in output.glob("*.part")),
        "initial": first, "resumed": resumed,
        "fixture_seconds": round(created-start, 3), "recover_seconds": round(recovered-created, 3),
        "verify_seconds": round(verified-recovered, 3), "resume_and_verify_seconds": round(finished-verified, 3),
        "peak_rss_linux_kib": rss,
        "limits": "synthetic format only; Linux process measurement; no real source or mobile trial",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--attachment-bytes", type=int, default=8_000_033)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run the rehearsal without disabling assertions.")
    if not 1 <= args.attachment_bytes <= 750_000_000:
        parser.error("attachment size must be 1 through 750,000,000")
    if shutil.disk_usage(tempfile.gettempdir()).free < 2 * args.attachment_bytes + 30_000_000:
        parser.error("insufficient temporary disk for synthetic rehearsal")
    with tempfile.TemporaryDirectory(prefix="uiee-fixture-") as directory:
        print(json.dumps(rehearsal(Path(directory), args.attachment_bytes), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
