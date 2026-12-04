"""Exercise local recovery on bounded synthetic inputs; emits metadata only."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from uiee import corpus, engine as e


def run(n):
    started=perf_counter()
    with TemporaryDirectory(prefix="uiee-synthetic-scale-") as directory:
        d=Path(directory)
        scope={"host":"synthetic","project":"scale","authorized":True}
        corpus.create(d,**scope,now=100)
        byte_count=0
        for base in range(0,n,20):
            specs,records=[],[]
            for i in range(base,min(base+20,n)):
                text=f"Fictional conversation {i:05d}; گفتگوی آزمایشی {i:05d}."
                byte_count+=len(text.encode())
                ident={"id":f"record-{i:05d}","revision":"r1","kind":"conversation"}
                specs.append({**ident,"text_sha256":hashlib.sha256(text.encode()).hexdigest()})
                records.append({**ident,"text":text,"status":"AVAILABLE"})
            allow={"schema":"uiee.host-allowlist/v1","host":"synthetic","project":"scale",
                   "not_before":90,"expires":150,"sources":specs}
            bundle={"schema":"uiee.host-bundle/v1","host":"synthetic","project":"scale",
                    "allowlist_digest":e.digest(allow),
                    "pages":[{"sequence":1,"final":True,"records":records}]}
            result=corpus.ingest(d,allow,bundle,authorized=True,now=101)
            assert result["inserted"]==len(specs)
        ingestion=perf_counter()-started
        assert result["retained_record_count"]==n
        assert corpus.ingest(d,allow,bundle,authorized=True,now=101)["exact_batch_replay"]
        target=f"record-{n-1:05d}"
        lookup=perf_counter()
        marks=[]
        for query in (f"Fictional conversation {n-1:05d}",f"گفتگوی آزمایشی {n-1:05d}"):
            hit=corpus.find(d,query,**scope,now=102)["matches"]
            assert len(hit)==1 and hit[0]["source"]==target and hit[0]["quote"]==query
            marks.append({"start":hit[0]["start"],"end":hit[0]["end"]})
        search=perf_counter()-lookup
        restored=corpus.restore(d,[target],**scope,now=102)
        assert e.search(restored["plan"],"آزمایشی")["matches"]
        corpus.forget(d,[target],**scope,now=103)
        assert not corpus.find(d,query,**scope,now=103)["matches"]
        assert corpus.ingest(d,allow,bundle,authorized=True,now=103)["exact_batch_replay"]
        assert not corpus.find(d,query,**scope,now=103)["matches"]
        return {"synthetic_conversation_rows":n,"synthetic_utf8_bytes":byte_count,
                "batches":(n+19)//20,"persisted_retrieval_fa_en":True,
                "exact_spans":marks,"restored_for_review":True,"replay_after_forget_inert":True,
                "ingestion_seconds":round(ingestion,4),"two_lookups_seconds":round(search,4),
                "sqlite_bytes":(d/corpus._NAME).stat().st_size}


if __name__=="__main__":
    print(json.dumps({"scope":"SYNTHETIC_ROWS_ONLY",
                      "measurements":[run(i) for i in (100,1000,10000)],
                      "semantics_verified":False,"host_coverage_verified":False,
                      "release_authorized":False},indent=2,sort_keys=True))
