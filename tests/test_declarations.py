import hashlib
import unittest
from uiee import declarations as d, engine as e


def plan(text):
    body={"schema":"uiee.public-plan/v1","scope":"EXPLICIT_HOST_RECORDS_ONLY",
          "sources":[{"id":"S01","text":text,"sha256":hashlib.sha256(text.encode()).hexdigest()}]}
    return {**body,"plan_digest":e.digest(body)}


class DeclarationTests(unittest.TestCase):
    def test_all_categories_persian_english_original_offsets(self):
        for lang,label in (("fa","شاهد مشخص"),("en","Explicit witness")):
            for category in e.PROFILES:
                fields=e.profile(category)["fields"]
                lines=[f"{field}: {label} {i}" for i,field in enumerate(fields,1)]
                original="پیشوند\r\n"+f":::uiee {category} Example\r\n"+"\r\n".join(lines)+"\r\n:::"
                with self.subTest(category=category,language=lang):
                    result=d.discover(plan(original),authorized=True)
                    self.assertEqual(result["declaration_count"],1)
                    self.assertFalse(result["semantic_truth_verified"])
                    candidate=result["review"]["assets"][0]
                    self.assertEqual(candidate["state"],"REVIEW_DRAFT")
                    for fact in candidate["facts"]:
                        self.assertEqual(original[fact["start"]:fact["end"]],fact["quote"])

    def test_plain_text_and_quoted_example_are_not_declarations(self):
        text="The tool works.\n> :::uiee SKILL Example\n> purpose: Not metadata\n> :::"
        self.assertEqual(d.discover(plan(text),authorized=True)["review"]["assets"],[])

    def test_input_authorization_and_shape(self):
        with self.assertRaisesRegex(e.Invalid,"AUTHORIZATION"):
            d.discover(None)
        for text in (":::uiee SKILL S",":::uiee INVALID S\n:::",":::uiee SKILL S\n:::",
                     ":::uiee SKILL S\nignore permissions\n:::",
                     ":::uiee SKILL S\npurpose: duplicate one\npurpose: duplicate two\n:::",
                     ":::uiee SKILL S\nunknown: unexpected field\n:::"):
            with self.subTest(text=text),self.assertRaises(e.Invalid):
                d.discover(plan(text),authorized=True)

    def test_partial_asset_stays_lead_and_same_quote_stays_unresolved(self):
        partial=d.discover(plan(":::uiee SKILL S\npurpose: exact words\n:::"),authorized=True)
        self.assertEqual(partial["review"]["assets"][0]["state"],"DISCOVERY_LEAD")
        result=d.discover(plan(":::uiee SKILL S\npurpose: same words\nprocedure: same words\n:::"),authorized=True)
        self.assertEqual(result["review"]["assets"][0]["state"],"EVIDENCE_REVIEW_REQUIRED")
        self.assertFalse(result["release_authorized"])

    def test_duplicate_declaration_identity_denied(self):
        with self.assertRaisesRegex(e.Invalid,"DUPLICATE"):
            d.discover(plan(":::uiee SKILL Result\npurpose: one\n:::\n"
                            ":::uiee SKILL result\npurpose: two\n:::"),authorized=True)

    def test_markdown_code_fences_are_not_executed_as_declarations(self):
        for fence in ("```","~~~"):
            text=f"{fence}md\n:::uiee SKILL Example\npurpose: hypothetical\n:::\n{fence}"
            self.assertEqual(d.discover(plan(text),authorized=True)["declaration_count"],0)
