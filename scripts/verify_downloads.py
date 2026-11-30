"""Verify the committed downloads and match the public Wheel to its source."""
import hashlib
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DOWNLOADS = ROOT / "downloads"
WHEEL = "uiee_host_exchange-0.1.0a1-py3-none-any.whl"
EXPECTED = {WHEEL, "uiee_host_exchange-0.1.0a1.tar.gz", "uiee-host-native-0.1.0a1.zip"}


def main():
    verified = set()
    for line in (DOWNLOADS / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        if name not in EXPECTED or name in verified:
            raise SystemExit(f"Unexpected checksum entry: {name}")
        path = DOWNLOADS / name
        with path.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != digest:
            raise SystemExit(f"Checksum mismatch: {name}")
        verified.add(name)
    if verified != EXPECTED:
        raise SystemExit("Download manifest is incomplete")

    source = ROOT / "src/uiee"
    expected_modules = {f"uiee/{p.relative_to(source).as_posix()}": p
                        for p in source.rglob("*.py")}
    with ZipFile(DOWNLOADS / WHEEL) as archive:
        names = [entry for entry in archive.namelist() if entry.startswith("uiee/")]
        if len(names) != len(expected_modules) or set(names) != expected_modules.keys():
            raise SystemExit("Wheel runtime module list differs from src/uiee")
        for entry, file in expected_modules.items():
            if archive.read(entry) != file.read_bytes():
                raise SystemExit(f"Wheel runtime module differs from source: {entry}")
    print(f"Verified {len(verified)} downloads and {len(expected_modules)} Wheel runtime modules")


if __name__ == "__main__":
    main()
