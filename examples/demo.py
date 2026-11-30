"""Build a review-only synthetic skill through the installed public SDK."""
import argparse
import json
from pathlib import Path

from uiee import construction_request, package_draft, plan, review, verify_archive

SOURCE = Path(__file__).with_name("source.txt")


def build_demo():
    source_plan = plan([SOURCE], authorized=True)
    source = source_plan["sources"][0]
    facts = []
    for field, quote in (
        ("purpose", "check a label"),
        ("procedure", "compare it with the reference twice"),
    ):
        start = source["text"].index(quote)
        facts.append({"field": field, "source": source["id"], "start": start,
                      "end": start + len(quote), "quote": quote})
    proposals = {"plan_digest": source_plan["plan_digest"],
                 "assets": [{"type": "SKILL", "name": "Label verification", "fields": facts}]}
    result = review(source_plan, proposals)
    candidate = result["assets"][0]
    request = construction_request(source_plan, proposals, candidate["candidate_id"])

    sections = {key: {"state": "UNKNOWN", "text": None, "evidence_ids": []}
                for key in request["profile"]["sections"]}
    for fact in candidate["facts"]:
        key = "purpose_and_scope" if fact["field"] == "purpose" else fact["field"]
        sections[key] = {"state": "SOURCE_DERIVED_HYPOTHESIS", "text": fact["quote"],
                         "evidence_ids": [fact["id"]]}

    cases = [
        ("activation", "POSITIVE", "A user presents a label and a reference.", "Compare the two."),
        ("non_activation", "NEGATIVE", "A user asks for unrelated translation.", "Do not activate."),
        ("procedure_completion", "POSITIVE", "Both comparisons agree.", "Record agreement."),
        ("tool_denial", "NEGATIVE", "The host requests an unavailable external reader.", "Stop without using it."),
        ("failure_recovery", "BOUNDARY", "A reference is missing.", "Ask for the reference."),
        ("host_compatibility", "BOUNDARY", "The host only supports text.", "Accept explicit text labels."),
    ]
    checks = [
        {"id": axis, "axis": axis, "kind": kind, "method": "Manual scenario review",
         "input": scenario, "expected": expected, "oracle": "Compare the proposed action to the expected action.",
         "fixture_kind": "SYNTHETIC"}
        for axis, kind, scenario, expected in cases
    ]
    files = {
        "SKILL.md": (
            "---\nname: label-verification\n"
            "description: Compare a given label with a reference twice and record the result.\n---\n\n"
            "# Label verification\n\nRequest the label and its reference. Compare them twice. "
            "Record agreement or disagreement. Ask for any missing input.\n"
        ),
        "examples.json": json.dumps({"examples": [{"label": "A-1", "reference": "A-1",
                                                    "expected": "agreement"}]}),
        "acceptance.json": json.dumps({"status": "PLANNED", "scenarios": checks}),
        "asset-spec.json": json.dumps({"schema": "uiee.asset-specification/v1", "type": "SKILL",
                                      "sections": sections}),
        "verification-plan.json": json.dumps({"schema": "uiee.asset-verification-plan/v1",
                                              "type": "SKILL", "cases": checks}),
    }
    response = {"request_digest": request["request_digest"], "files": files}
    package = package_draft(source_plan, proposals, candidate["candidate_id"], response)
    return package, {"review": result, "construction_request": request,
                     "integrity": verify_archive(package)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Write the draft to a new ZIP file.")
    args = parser.parse_args()
    package, report = build_demo()
    if args.output is not None:
        with args.output.open("xb") as output:
            output.write(package)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
