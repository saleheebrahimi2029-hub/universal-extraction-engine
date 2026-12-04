import hashlib
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from uiee import corpus, engine as e


def fixture(records, *, host="gh",project="p",expires=150):
    # id, immutable revision, original text, availability
    allow = {"schema":"uiee.host-allowlist/v1","host":host,"project":project,
            "not_before":90,"expires":expires,"sources":[]}
    wire=[]
    for sid,rev,body,status in records:
        ident={"id":sid,"revision":rev,"kind":"conversation"}
        allow["sources"].append({**ident,"text_sha256":hashlib.sha256(body.encode()).hexdigest()})
        if status != "MISSING":
            wire.append({**ident,"status":status,**({"text":body} if status=="AVAILABLE" else {})})
    bundle={"schema":"uiee.host-bundle/v1","host":host,"project":project,
            "allowlist_digest":e.digest(allow),
            "pages":[{"sequence":1,"final":True,"records":wire}]}
    return allow,bundle


@unittest.skipUnless(os.name=="posix","corpus permission contract is POSIX only")
class CorpusTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)
        self.scope={"host":"gh","project":"p","authorized":True}
        corpus.create(self.path,**self.scope,now=100)
        self.batch=fixture([("a","r1","xx گزارش پوشش xx","AVAILABLE"),
                            ("b","r1","Exact Evidence beta","AVAILABLE")])

    def ingest(self, inputs=None, now=101):
        return corpus.ingest(self.path,*(inputs or self.batch),authorized=True,now=now)

    def find(self, query="گزارش پوشش", now=101, **extra):
        return corpus.find(self.path,query,**{**self.scope,**extra},now=now)

    def test_exact_spans_and_restart(self):
        self.assertEqual(self.ingest()["inserted"],2)
        match=self.find()["matches"][0]
        self.assertEqual((match["source"],match["start"],match["end"],match["quote"]),
                         ("a",3,13,"گزارش پوشش"))
        data=self.find("exact evidence")
        self.assertEqual(data["matches"][0]["quote"],"Exact Evidence")
        self.assertIs(data["semantic_truth_verified"],False)
        self.assertIs(data["release_authorized"],False)
        self.assertEqual(os.stat(self.path/corpus._NAME).st_mode & 0o777,0o600)

    def test_no_authorization_or_other_scope(self):
        with self.assertRaisesRegex(e.Invalid,"AUTHORIZATION"):
            corpus.ingest(self.path,*self.batch,now=101)
        self.ingest()
        with self.assertRaisesRegex(e.Invalid,"CORPUS_SCOPE"):
            self.find(host="other")
        with self.assertRaisesRegex(e.Invalid,"CORPUS_SCOPE"):
            self.ingest(fixture([("q","r1","other","AVAILABLE")],project="other"))
        self.assertEqual(len(self.find()["matches"]),1)

    def test_replay_does_not_revive_forgotten_sources(self):
        self.ingest()
        out=corpus.forget(self.path,["a"],**self.scope,now=102)
        self.assertEqual(out["local_rows_removed"],1)
        self.assertTrue(self.ingest(now=103)["exact_batch_replay"])
        alternate=fixture([("a","r1","xx گزارش پوشش xx","AVAILABLE")],expires=160)
        self.assertEqual(self.ingest(alternate,103)["previously_denied"],1)
        self.assertEqual(self.find(now=103)["matches"],[])

    def test_host_denied_tombstones_transient_missing_is_not_denial(self):
        self.ingest()
        self.ingest(fixture([("a","r1","xx گزارش پوشش xx","HOST_DENIED"),
                            ("b","r1","Exact Evidence beta","HOST_UNAVAILABLE")]),102)
        self.assertEqual(self.find(now=102)["matches"],[])
        self.assertTrue(self.find("evidence",now=102)["matches"])

    def test_expiry_and_clock_rollback_do_not_reopen_scope(self):
        self.ingest()
        self.assertEqual(self.find(now=150)["matches"],[])
        with self.assertRaisesRegex(e.Invalid,"CLOCK_BACKWARD"):
            self.find(now=149)
        renewed=fixture([("a","r1","xx گزارش پوشش xx","AVAILABLE")],expires=160)
        self.assertEqual(self.ingest(renewed,151)["inserted"],0)
        self.assertEqual(self.find(now=151)["matches"],[])

    def test_changed_revision_fences_only_that_record_without_undoing_denial(self):
        self.ingest()
        result=self.ingest(fixture([("a","r1","xx گزارش پوشش xx","HOST_DENIED"),
            ("b","r2","unapproved changed text","AVAILABLE")]),102)
        self.assertEqual(result["revision_conflicts_fenced"],1)
        self.assertEqual(result["tombstone_count"],2)
        for q in ("گزارش پوشش","evidence","unapproved"):
            self.assertEqual(self.find(q,now=102)["matches"],[])

    def test_capacity_failure_is_atomic(self):
        with patch.object(corpus,"MAX_IDS",1):
            with self.assertRaisesRegex(e.Invalid,"CAPACITY"):
                self.ingest()
        self.assertEqual(self.find()["matches"],[])
        self.assertEqual(self.ingest()["inserted"],2)

    def test_schema_and_permissions_fail_closed(self):
        self.ingest()
        path=self.path/corpus._NAME
        path.chmod(0o644)
        with self.assertRaisesRegex(e.Invalid,"CORPUS_PRIVATE_FILE"):
            self.find()
        path.chmod(0o600)
        with sqlite3.connect(path) as db:
            db.execute("CREATE TABLE unexpected (x INTEGER)")
        with self.assertRaisesRegex(e.Invalid,"CORPUS_SCHEMA"):
            self.find()

    def test_wrong_bytes_are_not_exposed(self):
        self.ingest()
        with sqlite3.connect(self.path/corpus._NAME) as db:
            db.execute("UPDATE source SET body='wrong quoted bytes' WHERE id='a'")
        with self.assertRaisesRegex(e.Invalid,"CORPUS_BODY_DRIFT"):
            self.find("wrong")

    def test_process_crash_preserves_last_commit_only(self):
        self.ingest()
        cmd=("import os,sqlite3,sys;"
             "c=sqlite3.connect(sys.argv[1]);c.execute('BEGIN IMMEDIATE');"
             "c.execute(\"UPDATE source SET body='UNCOMMITTED' WHERE id='a'\");"
             "os._exit(42)")
        r=subprocess.run([sys.executable,"-c",cmd,str(self.path/corpus._NAME)],check=False)
        self.assertEqual(r.returncode,42)
        self.assertEqual(len(self.find()["matches"]),1)
        self.assertEqual(self.find("UNCOMMITTED")["matches"],[])

    def test_search_truncation_no_inference(self):
        self.ingest()
        self.ingest(fixture([("c","r1","different evidence","AVAILABLE")]),102)
        r=self.find("evidence",now=102,limit=1)
        self.assertTrue(r["truncated"])
        self.assertEqual(r["matches"][0]["source"],"b")

    def test_restore_rebuilds_normal_plan_without_texthistory_claim(self):
        self.ingest()
        result=corpus.restore(self.path,["b","a"],**self.scope,now=102)
        self.assertEqual([row["host_source"] for row in result["lineage"]],["a","b"])
        expected=e.search(result["plan"],"گزارش پوشش")["matches"][0]
        self.assertEqual((expected["source"],expected["start"],expected["end"]),("S01",3,13))
        self.assertFalse(result["thread_history_reconstructed"])
        corpus.forget(self.path,["b"],**self.scope,now=103)
        with self.assertRaisesRegex(e.Invalid,"SOURCE_UNAVAILABLE"):
            corpus.restore(self.path,["a","b"],**self.scope,now=103)

    def test_cli_workflow_uses_existing_plan_shape_and_denies_without_permission(self):
        import time
        from uiee.__main__ import main
        root=self.path/"cli"
        root.mkdir(mode=0o700)
        a,b=fixture([("z","r1","آزمون داده","AVAILABLE")])
        a["not_before"]=int(time.time())-120
        a["expires"]=a["not_before"]+600
        b["allowlist_digest"]=e.digest(a)
        allow,wire=root/"allow.json",root/"wire.json"
        allow.write_bytes(e.encode(a))
        wire.write_bytes(e.encode(b))
        init,inserted,recovered,denied=[root/x for x in ("i.json","a.json","r.json","d.json")]
        self.assertEqual(main(["corpus-init",str(root),"gh","p","--authorized","-o",str(init)]),0)
        args=["corpus-ingest",str(root),str(allow),str(wire)]
        self.assertNotEqual(main(args+["-o",str(denied)]),0)
        self.assertFalse(denied.exists())
        self.assertEqual(main(args+["--authorized","-o",str(inserted)]),0)
        self.assertEqual(main(["corpus-restore",str(root),"gh","p","z",
                                "--authorized","-o",str(recovered)]),0)
        self.assertEqual(e.search(e.decode(recovered.read_bytes())["plan"],"آزمون")["matches"][0]["quote"],"آزمون")
