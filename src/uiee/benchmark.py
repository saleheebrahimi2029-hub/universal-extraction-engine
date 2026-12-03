"""Evaluate a labeled case matrix and exact case/category predictions offline."""
from .engine import PROFILES, digest, require

MAX_CASES = 20_000
LANGUAGES = ("en", "fa")
CORPUS_SCHEMA = "uiee.benchmark-corpus/v1"
PREDICTION_SCHEMA = "uiee.benchmark-predictions/v1"


def _object(value, keys, code):
    require(isinstance(value, dict) and set(value) == set(keys.split()), code)


def _id(value):
    require(
        isinstance(value, str) and 1 <= len(value) <= 128
        and all(c.isascii() and (c.isalnum() or c in "._-") for c in value),
        "BENCHMARK_CASE_ID",
    )
    return value


def _labels(value):
    require(isinstance(value, list) and len(value) <= len(PROFILES), "BENCHMARK_LABELS")
    require(all(isinstance(item, str) and item in PROFILES for item in value), "BENCHMARK_LABELS")
    require(len(set(value)) == len(value), "BENCHMARK_DUPLICATE_LABEL")
    return set(value)


def evaluate(corpus, predictions):
    """Return bounded, deterministic metrics; never authorize a release.

    Unit of classification is (case ID, category). Empty labels mean
    abstention. A hard negative globally expects abstention. Only case IDs
    and category labels are processed; the evaluator does not ingest sources.
    """
    _object(corpus, "schema corpus_kind cases", "BENCHMARK_CORPUS")
    require(corpus["schema"] == CORPUS_SCHEMA, "BENCHMARK_CORPUS_SCHEMA")
    kind = corpus["corpus_kind"]
    require(kind in ("SYNTHETIC", "REAL_AUTHORIZED_ASSERTED"), "BENCHMARK_CORPUS_KIND")
    require(isinstance(corpus["cases"], list) and 1 <= len(corpus["cases"]) <= MAX_CASES,
            "BENCHMARK_CASE_COUNT")
    gold = {}
    for row in corpus["cases"]:
        _object(row, "id language hard_negative expected", "BENCHMARK_CASE")
        cid = _id(row["id"])
        require(cid not in gold, "BENCHMARK_DUPLICATE_CASE")
        require(row["language"] in LANGUAGES, "BENCHMARK_LANGUAGE")
        hard = row["hard_negative"]
        labels = _labels(row["expected"])
        require(type(hard) is bool and (not hard or not labels), "BENCHMARK_NEGATIVE")
        gold[cid] = (row["language"], hard, labels)

    _object(predictions, "schema corpus_digest cases", "BENCHMARK_PREDICTIONS")
    require(predictions["schema"] == PREDICTION_SCHEMA, "BENCHMARK_PREDICTION_SCHEMA")
    corpus_digest = digest(corpus)
    require(predictions["corpus_digest"] == corpus_digest, "BENCHMARK_CORPUS_DIGEST")
    require(isinstance(predictions["cases"], list) and len(predictions["cases"]) == len(gold),
            "BENCHMARK_INCOMPLETE")
    found = {}
    for row in predictions["cases"]:
        _object(row, "id predicted", "BENCHMARK_PREDICTION")
        cid = _id(row["id"])
        require(cid in gold and cid not in found, "BENCHMARK_PREDICTION_ID")
        found[cid] = _labels(row["predicted"])

    raw = {lang: {cat: [0, 0, 0] for cat in PROFILES} for lang in LANGUAGES}
    hard_count = dict.fromkeys(LANGUAGES, 0)
    hard_failures = dict.fromkeys(LANGUAGES, 0)
    for cid, (lang, hard, expected) in gold.items():
        actual = found[cid]
        for cat in expected & actual:
            raw[lang][cat][0] += 1
        for cat in actual - expected:
            raw[lang][cat][1] += 1
        for cat in expected - actual:
            raw[lang][cat][2] += 1
        hard_count[lang] += int(hard)
        hard_failures[lang] += int(hard and bool(actual))

    overall = True
    languages = {}
    for lang in LANGUAGES:
        by_category = {}
        for cat, (tp, fp, fn) in sorted(raw[lang].items()):
            # Compare exact integers. Rounded display values never decide gates.
            precision_pass = tp + fp > 0 and 100 * tp >= 98 * (tp + fp)
            recall_pass = tp + fn > 0 and 100 * tp >= 95 * (tp + fn)
            by_category[cat] = {
                "tp": tp, "fp": fp, "fn": fn,
                "precision": round(tp / (tp + fp), 6) if tp + fp else None,
                "recall": round(tp / (tp + fn), 6) if tp + fn else None,
                "thresholds_met": precision_pass and recall_pass,
            }
        passed = (hard_count[lang] > 0 and hard_failures[lang] == 0
                  and all(item["thresholds_met"] for item in by_category.values()))
        overall = overall and passed
        languages[lang] = {
            "categories": by_category, "thresholds_met": passed,
            "hard_negative_cases": hard_count[lang],
            "hard_negative_false_positive_cases": hard_failures[lang],
        }
    return {
        "schema": "uiee.benchmark-report/v1",
        "classification_unit": "case_category",
        "corpus_kind": kind,
        "corpus_digest": corpus_digest,
        "predictions_digest": digest(predictions),
        "evaluation_kind": "SYNTHETIC_SMOKE_ONLY" if kind == "SYNTHETIC" else "UNVERIFIED_CORPUS_ASSERTION",
        "languages": languages,
        "numerical_thresholds_met": overall,
        "independent_acceptance_verified": False,
        "evidence_fabrication_checked": False,
        "release_authorized": False,
    }
