"""Build an explicitly synthetic input pair; predictions are generated from labels."""
import argparse
from pathlib import Path

from uiee.benchmark import CORPUS_SCHEMA, LANGUAGES, PREDICTION_SCHEMA
from uiee.engine import PROFILES, digest
from uiee.__main__ import write
from uiee.engine import encode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path, help="new directory for the two inputs")
    out = parser.parse_args().output_dir
    out.mkdir(mode=0o700)
    rows = []
    for language in LANGUAGES:
        rows.extend({"id": f"{language}.{category}", "language": language,
                     "hard_negative": False, "expected": [category]} for category in sorted(PROFILES))
        rows.append({"id": f"{language}.negative", "language": language,
                     "hard_negative": True, "expected": []})
    corpus = {"schema": CORPUS_SCHEMA, "corpus_kind": "SYNTHETIC", "cases": rows}
    predictions = {"schema": PREDICTION_SCHEMA, "corpus_digest": digest(corpus),
                   "cases": [{"id": row["id"], "predicted": row["expected"]} for row in rows]}
    write(out / "corpus.json", encode(corpus) + b"\n")
    write(out / "predictions.json", encode(predictions) + b"\n")


if __name__ == "__main__":
    main()
