import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

from uiee import declarations, engine as e, passport


def example(text):
    source={"id":"S01","sha256":hashlib.sha256(text.encode()).hexdigest(),"text":text}
    body={"schema":"uiee.public-plan/v1","scope":"EXPLICIT_HOST_RECORDS_ONLY","sources":[source]}
    plan={**body,"plan_digest":e.digest(body)}
    parsed=declarations.discover(plan,authorized=True)
    return plan,parsed["proposals"],parsed["review"]["assets"][0]["candidate_id"]


class PassportTests(unittest.TestCase):
    def setUp(self):
        self.plan,self.proposals,self.cid=example(
            ":::uiee SKILL Name\npurpose: عبارت خصوصی نمونه\nprocedure: Step to verify\n:::")

    def test_review_passport_omits_text_and_requires_source_revalidation(self):
        card=passport.build(self.plan,self.proposals,self.cid,authorized=True)
        self.assertNotIn("عبارت",json.dumps(card,ensure_ascii=False))
        self.assertNotIn("Step to verify",json.dumps(card))
        self.assertEqual(len(card["source_spans"]),2)
        self.assertEqual(card["claims"]["source_correspondence"],"EXACT_SPANS_VERIFIED")
        self.assertEqual(card["claims"]["meaning"],"UNVERIFIED")
        self.assertTrue(passport.verify(card,self.plan,self.proposals,authorized=True)["source_scope_revalidated"])
        self.assertFalse(card["release_authorized"])

    def test_even_a_rehashed_modified_passport_is_not_accepted(self):
        card=passport.build(self.plan,self.proposals,self.cid,authorized=True)
        body=copy.deepcopy(card)
        body.pop("passport_sha256")
        body["claims"]["meaning"]="VERIFIED"
        altered={**body,"passport_sha256":e.digest(body)}
        with self.assertRaisesRegex(e.Invalid,"PASSPORT_MISMATCH"):
            passport.verify(altered,self.plan,self.proposals,authorized=True)
        with self.assertRaisesRegex(e.Invalid,"AUTHORIZATION"):
            passport.verify(card,self.plan,self.proposals)

    def test_detached_demo_archive_cannot_be_attached_to_other_candidate(self):
        p=Path(__file__).resolve().parents[1]/"examples"/"demo.py"
        spec=importlib.util.spec_from_file_location("uiee_passport_demo",p)
        demo=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(demo)
        archive,report=demo.build_demo()
        with self.assertRaisesRegex(e.Invalid,"PASSPORT_DRAFT_SCOPE"):
            passport.build(self.plan,self.proposals,self.cid,archive=archive,authorized=True)
        plan=e.plan([demo.SOURCE],authorized=True)
        source=plan["sources"][0]
        fields=[]
        for field,quote in (("purpose","check a label"),("procedure","compare it with the reference twice")):
            offset=source["text"].index(quote)
            fields.append({"source":source["id"],"quote":quote,"field":field,
                           "start":offset,"end":offset+len(quote)})
        proposals={"plan_digest":plan["plan_digest"],
                   "assets":[{"type":"SKILL","name":"Label verification","fields":fields}]}
        cid=report["review"]["assets"][0]["candidate_id"]
        card=passport.build(plan,proposals,cid,archive=archive,authorized=True)
        self.assertTrue(card["draft"]["verified_member_digests"])
        self.assertTrue(passport.verify(card,plan,proposals,archive=archive,authorized=True)["draft_revalidated"])
        with self.assertRaisesRegex(e.Invalid,"PASSPORT_MISMATCH"):
            passport.verify(card,plan,proposals,authorized=True)
