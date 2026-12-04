"""Local bounded corpus recovery; never a host connector or semantic oracle."""
from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import re
import sqlite3
import stat
import time

from . import engine as e
from .host_import import import_bundle, _token


MAX_IDS = 10_000
MAX_TEXT_BYTES = 64_000_000
MAX_BATCHES = 20_000
_NAME = "uiee-corpus.sqlite3"
_APP_ID = 0x55494545
_VERSION = 1
_SCHEMA = (
    "CREATE TABLE scope (host TEXT NOT NULL, project TEXT NOT NULL, last_clock INTEGER NOT NULL)",
    "CREATE TABLE source (id TEXT PRIMARY KEY NOT NULL, kind TEXT NOT NULL, revision TEXT NOT NULL,"
    " sha TEXT NOT NULL, body TEXT NOT NULL, byte_count INTEGER NOT NULL, expires INTEGER NOT NULL)",
    "CREATE TABLE tombstone (id TEXT PRIMARY KEY NOT NULL)",
    "CREATE TABLE batch (digest TEXT PRIMARY KEY NOT NULL)",
    "CREATE INDEX source_expiry ON source(expires,id)",
)


def _auth(authorized):
    e.require(authorized is True, "CORPUS_AUTHORIZATION_REQUIRED")


def _clock(now):
    n = int(time.time()) if now is None else now
    e.require(type(n) is int and 0 <= n < 2**63, "CORPUS_CLOCK")
    return n


def _dir(directory):
    # On non-POSIX systems chmod does not establish equivalent ACLs.
    e.require(os.name == "posix", "CORPUS_LOCAL_PERMISSION_PLATFORM")
    path = Path(directory)
    e.require(path.absolute() == path.resolve(), "CORPUS_SYMLINK_PATH")
    s = path.lstat()
    e.require(stat.S_ISDIR(s.st_mode) and s.st_uid == os.getuid()
              and not (s.st_mode & 0o077), "CORPUS_PRIVATE_DIRECTORY")
    return path.resolve()


def _private_file(path):
    s = path.lstat()
    e.require(stat.S_ISREG(s.st_mode) and s.st_uid == os.getuid()
              and not (s.st_mode & 0o077) and s.st_nlink == 1, "CORPUS_PRIVATE_FILE")


def _db(path):
    con = sqlite3.connect(path.as_uri()+"?mode=rw", uri=True, timeout=5, isolation_level=None)
    try:
        con.execute("PRAGMA trusted_schema=OFF")
        con.execute("PRAGMA secure_delete=ON")
        con.execute("PRAGMA temp_store=MEMORY")
        return con
    except Exception:
        con.close()
        raise


def create(directory, *, host, project, authorized=False, now=None):
    _auth(authorized)
    host, project, n = _token(host), _token(project), _clock(now)
    path = _dir(directory)/_NAME
    # No replacement of pre-existing files, symlinks, or corpora.
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.close(fd)
    con = None
    try:
        con = _db(path)
        con.execute("BEGIN IMMEDIATE")
        con.execute(f"PRAGMA application_id={_APP_ID}")
        con.execute(f"PRAGMA user_version={_VERSION}")
        for stmt in _SCHEMA:
            con.execute(stmt)
        con.execute("INSERT INTO scope VALUES (?,?,?)", (host, project, n))
        con.commit()
    except (sqlite3.Error, OSError):
        # Preserve any failed store for inspection, never retry over it.
        raise e.Invalid("CORPUS_INIT_FAILED") from None
    finally:
        if con is not None:
            con.close()
    return {"schema": "uiee.corpus-init/v1", "store_created": True, "release_authorized": False}


@contextmanager
def _open(directory, host, project, now):
    path = _dir(directory)/_NAME
    _private_file(path)
    # A hot rollback journal may exist after a crash. SQLite recovers it; it
    # is data-bearing and must obey the same ownership and mode restrictions.
    journal = path.with_name(path.name+"-journal")
    if os.path.lexists(journal):
        try:
            _private_file(journal)
        except FileNotFoundError:
            pass  # another process finished its transaction
    for suffix in ("-wal","-shm"):
        e.require(not os.path.lexists(path.with_name(path.name+suffix)), "CORPUS_JOURNAL_MODE")
    con = None
    try:
        con = _db(path)
        con.execute("BEGIN IMMEDIATE")
        e.require(con.execute("PRAGMA application_id").fetchone()[0] == _APP_ID
                  and con.execute("PRAGMA user_version").fetchone()[0] == _VERSION
                  and con.execute("PRAGMA journal_mode").fetchone()[0] == "delete", "CORPUS_SCHEMA")
        sql = set(row[0] for row in con.execute("SELECT sql FROM sqlite_schema WHERE sql IS NOT NULL"))
        e.require(sql == set(_SCHEMA), "CORPUS_SCHEMA")
        scope = con.execute("SELECT host,project,last_clock FROM scope").fetchall()
        e.require(len(scope) == 1 and scope[0][:2] == (_token(host), _token(project)), "CORPUS_SCOPE")
        e.require(now >= scope[0][2], "CORPUS_CLOCK_BACKWARD")
        con.execute("UPDATE scope SET last_clock=?", (now,))
        yield con
        con.commit()
    except sqlite3.Error:
        raise e.Invalid("CORPUS_DATABASE_REJECTED") from None
    finally:
        if con is not None:
            con.close()


def ingest(directory, allowlist, bundle, *, authorized=False, now=None):
    """Atomically ingest one already-bounded host input. Exact replay is inert."""
    _auth(authorized)
    n = _clock(now)
    validated = import_bundle(allowlist, bundle, authorized=True, now=n)
    receipt, plan = validated["receipt"], validated["plan"]
    key = receipt["bundle_digest"]
    denied = sorted(k for k,v in receipt["reported_unavailable"].items() if v == "HOST_DENIED")
    staged = {v["id"]:v for v in plan["sources"]} if plan else {}
    inserted = blocked = conflicts = 0
    with _open(directory,allowlist["host"],allowlist["project"],n) as con:
        replay = con.execute("SELECT 1 FROM batch WHERE digest=?", (key,)).fetchone() is not None
        if not replay:
            for source_id in denied:
                con.execute("DELETE FROM source WHERE id=?", (source_id,))
                con.execute("INSERT OR IGNORE INTO tombstone VALUES (?)", (source_id,))
            for item in receipt["lineage"]:
                source_id = item["host_source"]
                if con.execute("SELECT 1 FROM tombstone WHERE id=?", (source_id,)).fetchone():
                    blocked += 1
                    continue
                body = staged[item["plan_source"]]["text"]
                identity = (item["kind"],item["revision"],item["text_sha256"])
                prior = con.execute("SELECT kind,revision,sha FROM source WHERE id=?", (source_id,)).fetchone()
                if prior is not None:
                    # The host manifest has no signed monotonic revision or
                    # renewal proof, so neither is advanced implicitly.
                    if prior != identity:
                        # An explicitly in-scope inconsistent revision closes
                        # this local source rather than serving stale text or
                        # rolling back a separate explicit denial in the batch.
                        con.execute("DELETE FROM source WHERE id=?", (source_id,))
                        con.execute("INSERT INTO tombstone VALUES (?)", (source_id,))
                        conflicts += 1
                    continue
                con.execute("INSERT INTO source VALUES (?,?,?,?,?,?,?)",
                    (source_id,*identity,body,len(body.encode("utf-8")),allowlist["expires"]))
                inserted += 1
            con.execute("INSERT INTO batch VALUES (?)", (key,))
        live,total = con.execute("SELECT count(*),coalesce(sum(byte_count),0) FROM source").fetchone()
        tombstones = con.execute("SELECT count(*) FROM tombstone").fetchone()[0]
        batches = con.execute("SELECT count(*) FROM batch").fetchone()[0]
        e.require(live+tombstones <= MAX_IDS and total <= MAX_TEXT_BYTES and batches <= MAX_BATCHES,
                  "CORPUS_CAPACITY")
    return {"schema":"uiee.corpus-ingest/v1","exact_batch_replay":replay,
            "inserted":inserted,"previously_denied":blocked,
            "revision_conflicts_fenced":conflicts,
            "missing_count":len(receipt["missing_ids"]),
            "reported_unavailable_count":len(receipt["reported_unavailable"]),
            "retained_record_count":live,"tombstone_count":tombstones,
            "release_authorized":False}


def find(directory, query, *, host, project, authorized=False, limit=100, now=None):
    """Return exact original Unicode spans, not a semantics or coverage claim."""
    _auth(authorized)
    n = _clock(now)
    e.safe_text(query,512)
    e.require(type(limit) is int and 1 <= limit <= 1000, "CORPUS_LIMIT")
    pattern = re.compile(re.escape(query),re.IGNORECASE)
    matches = []
    truncated = False
    with _open(directory,host,project,n) as con:
        for sid,rev,sha,body in con.execute(
                "SELECT id,revision,sha,body FROM source WHERE expires>? ORDER BY id", (n,)):
            verified = False
            for match in pattern.finditer(body):
                if len(matches) == limit:
                    truncated = True
                    break
                if not verified:
                    e.require(hashlib.sha256(body.encode("utf-8")).hexdigest() == sha, "CORPUS_BODY_DRIFT")
                    verified = True
                matches.append({"source":sid,"revision":rev,"text_sha256":sha,
                    "start":match.start(),"end":match.end(),"quote":match.group()})
            if truncated:
                break
    return {"schema":"uiee.corpus-search/v1","retrieval":"LOCAL_EXACT_UNICODE",
            "matches":matches,"truncated":truncated,"semantic_truth_verified":False,
            "account_coverage_verified":False,"release_authorized":False}


def forget(directory, source_ids, *, host, project, authorized=False, now=None):
    """Remove selected local text and permanently fence these IDs in this store.

    Does not delete host copies, backups, or previously exported reports.
    """
    _auth(authorized)
    e.require(isinstance(source_ids,list) and 1 <= len(source_ids) <= 20,"CORPUS_FORGET_LIMIT")
    ids=[_token(s) for s in source_ids]
    e.require(len(set(ids))==len(ids),"CORPUS_FORGET_DUPLICATE")
    n = _clock(now)
    deleted = 0
    with _open(directory,host,project,n) as con:
        for sid in ids:
            deleted+=con.execute("DELETE FROM source WHERE id=?", (sid,)).rowcount
            con.execute("INSERT OR IGNORE INTO tombstone VALUES (?)",(sid,))
        lives=con.execute("SELECT count(*) FROM source").fetchone()[0]
        tombstones=con.execute("SELECT count(*) FROM tombstone").fetchone()[0]
        e.require(lives+tombstones<=MAX_IDS, "CORPUS_CAPACITY")
    return {"schema":"uiee.corpus-forget/v1","local_rows_removed":deleted,
            "requested_ids_tombstoned":len(ids),"host_or_backup_deleted":False,
            "release_authorized":False}


def restore(directory, source_ids, *, host, project, authorized=False, now=None):
    """Reconstruct a bounded review plan from explicitly selected current records."""
    _auth(authorized)
    e.require(isinstance(source_ids,list) and 1 <= len(source_ids) <= 20,"CORPUS_RESTORE_LIMIT")
    ids=[_token(s) for s in source_ids]
    e.require(len(set(ids))==len(ids),"CORPUS_RESTORE_DUPLICATE")
    n = _clock(now)
    sources, lineage = [], []
    total = 0
    with _open(directory,host,project,n) as con:
        for sid in sorted(ids):
            row=con.execute("SELECT kind,revision,sha,body FROM source WHERE id=? AND expires>?",
                            (sid,n)).fetchone()
            e.require(row is not None,"CORPUS_RESTORE_SOURCE_UNAVAILABLE")
            kind,rev,sha,body=row
            raw=e.safe_text(body,e.MAX_SOURCE).encode("utf-8")
            e.require(hashlib.sha256(raw).hexdigest()==sha,"CORPUS_BODY_DRIFT")
            total+=len(raw)
            e.require(total<=e.MAX_TOTAL,"CORPUS_RESTORE_SIZE")
            slot=f"S{len(sources)+1:02d}"
            sources.append({"id":slot,"sha256":sha,"text":body})
            lineage.append({"plan_source":slot,"host_source":sid,"kind":kind,
                            "revision":rev,"text_sha256":sha})
    doc={"schema":"uiee.public-plan/v1","scope":"EXPLICIT_HOST_RECORDS_ONLY","sources":sources}
    plan={**doc,"plan_digest":e.digest(doc)}
    e.check_plan(plan)
    return {"schema":"uiee.corpus-restore/v1","plan":plan,"lineage":lineage,
            "thread_history_reconstructed":False,"release_authorized":False}
