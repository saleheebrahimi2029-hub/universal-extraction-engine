"""Local CLI. Outputs can contain private text; create only new owner-only files."""
import argparse
import os
import sys
from pathlib import Path

from . import engine as e
from . import corpus
from .declarations import discover
from . import passport
from . import text_leads
from .benchmark import evaluate
from .host_import import import_bundle


def read(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(e.MAX_JSON + 1)
    e.require(len(raw) <= e.MAX_JSON, "INPUT_LIMIT")
    return raw


def write(path, raw):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
    except OSError:
        Path(path).unlink(missing_ok=True)
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    p = subs.add_parser("plan"); p.add_argument("sources", nargs="+"); p.add_argument("--authorized", action="store_true"); p.add_argument("-o", required=True)
    p = subs.add_parser("profile"); p.add_argument("category", choices=sorted(e.PROFILES)); p.add_argument("-o", required=True)
    p = subs.add_parser("search"); p.add_argument("plan"); p.add_argument("query"); p.add_argument("-o", required=True)
    p = subs.add_parser("review"); p.add_argument("plan"); p.add_argument("proposals"); p.add_argument("-o", required=True)
    for command in ("construct", "package"):
        p = subs.add_parser(command); p.add_argument("plan"); p.add_argument("proposals"); p.add_argument("candidate")
        if command == "package":
            p.add_argument("response")
        p.add_argument("-o", required=True)
    p = subs.add_parser("verify"); p.add_argument("archive"); p.add_argument("-o", required=True)
    p = subs.add_parser("benchmark", help="Score an offline labeled case matrix")
    p.add_argument("corpus"); p.add_argument("predictions"); p.add_argument("-o", required=True)
    p = subs.add_parser("host-import", help="Validate and import an operator-allowlisted offline host bundle")
    p.add_argument("allowlist"); p.add_argument("bundle"); p.add_argument("--authorized", action="store_true")
    p.add_argument("-o", required=True)
    p = subs.add_parser("corpus-init", help="Create a scoped private local corpus")
    p.add_argument("directory"); p.add_argument("host"); p.add_argument("project")
    p.add_argument("--authorized", action="store_true"); p.add_argument("-o", required=True)
    p = subs.add_parser("corpus-ingest", help="Commit one bounded allowlisted host snapshot")
    p.add_argument("directory"); p.add_argument("allowlist"); p.add_argument("bundle")
    p.add_argument("--authorized", action="store_true"); p.add_argument("-o", required=True)
    p = subs.add_parser("corpus-find", help="Find exact original spans in active scope")
    p.add_argument("directory"); p.add_argument("host"); p.add_argument("project"); p.add_argument("query")
    p.add_argument("--limit",type=int,default=100); p.add_argument("--authorized",action="store_true")
    p.add_argument("-o",required=True)
    for command,help_text in (("corpus-forget","Remove explicit local records and fence reimport"),
                              ("corpus-restore","Rebuild a bounded plan from explicitly selected records")):
        p = subs.add_parser(command,help=help_text)
        p.add_argument("directory"); p.add_argument("host"); p.add_argument("project")
        p.add_argument("source_ids",nargs="+"); p.add_argument("--authorized",action="store_true")
        p.add_argument("-o",required=True)
    p = subs.add_parser("discover-declared",help="Extract explicit source declarations as review evidence")
    p.add_argument("plan"); p.add_argument("--authorized",action="store_true"); p.add_argument("-o",required=True)
    for action in ("text-leads", "text-leads-verify"):
        p = subs.add_parser(action, help="Find or reproduce offline untagged-text review leads")
        p.add_argument("plan")
        if action == "text-leads-verify":
            p.add_argument("report")
        p.add_argument("--authorized", action="store_true")
        p.add_argument("-o", required=True)
    for action in ("passport","passport-verify"):
        p=subs.add_parser(action,help="Build or verify a source-bound review passport")
        p.add_argument("plan"); p.add_argument("proposals")
        p.add_argument("candidate" if action=="passport" else "passport")
        p.add_argument("--draft"); p.add_argument("--authorized",action="store_true")
        p.add_argument("-o",required=True)
    args = parser.parse_args(argv)
    try:
        command = args.command
        if command == "plan":
            result = e.plan(args.sources, authorized=args.authorized)
        elif command == "profile":
            result = e.profile(args.category)
        elif command == "verify":
            result = e.verify_archive(read(args.archive))
        elif command == "benchmark":
            result = evaluate(e.decode(read(args.corpus)), e.decode(read(args.predictions)))
        elif command in ("passport","passport-verify"):
            e.require(args.authorized, "PASSPORT_AUTHORIZATION_REQUIRED")
            plan_data, proposals=e.decode(read(args.plan)),e.decode(read(args.proposals))
            archive=read(args.draft) if args.draft else None
            if command=="passport":
                result=passport.build(plan_data,proposals,args.candidate,archive=archive,authorized=True)
            else:
                result=passport.verify(e.decode(read(args.passport)),plan_data,proposals,
                                       archive=archive,authorized=True)
        elif command in ("text-leads", "text-leads-verify"):
            e.require(args.authorized, "TEXT_LEADS_AUTHORIZATION_REQUIRED")
            plan_data = e.decode(read(args.plan))
            if command == "text-leads":
                result = text_leads.scan(plan_data, authorized=True)
            else:
                result = text_leads.verify(e.decode(read(args.report)), plan_data, authorized=True)
        elif command == "discover-declared":
            e.require(args.authorized, "DECLARATION_AUTHORIZATION_REQUIRED")
            result = discover(e.decode(read(args.plan)),authorized=args.authorized)
        elif command == "corpus-init":
            e.require(not os.path.lexists(args.o), "OUTPUT_EXISTS")
            result = corpus.create(args.directory,host=args.host,project=args.project,
                                   authorized=args.authorized)
        elif command == "corpus-ingest":
            e.require(args.authorized, "CORPUS_AUTHORIZATION_REQUIRED")
            e.require(not os.path.lexists(args.o), "OUTPUT_EXISTS")
            result = corpus.ingest(args.directory,e.decode(read(args.allowlist)),
                                   e.decode(read(args.bundle)),authorized=args.authorized)
        elif command == "corpus-restore":
            result = corpus.restore(args.directory,args.source_ids,host=args.host,project=args.project,
                                    authorized=args.authorized)
        elif command == "corpus-forget":
            e.require(not os.path.lexists(args.o), "OUTPUT_EXISTS")
            result = corpus.forget(args.directory,args.source_ids,host=args.host,project=args.project,
                                   authorized=args.authorized)
        elif command == "corpus-find":
            result = corpus.find(args.directory,args.query,host=args.host,project=args.project,
                                 authorized=args.authorized,limit=args.limit)
        elif command == "host-import":
            e.require(args.authorized, "HOST_AUTHORIZATION_REQUIRED")
            result = import_bundle(e.decode(read(args.allowlist)), e.decode(read(args.bundle)),
                                   authorized=args.authorized)
        else:
            plan = e.decode(read(args.plan))
            if command == "search":
                result = e.search(plan, args.query)
            else:
                proposals = e.decode(read(args.proposals))
                if command == "review":
                    result = e.review(plan, proposals)
                elif command == "construct":
                    result = e.construction_request(plan, proposals, args.candidate)
                else:
                    result = e.package_draft(plan, proposals, args.candidate, e.decode(read(args.response)))
        write(args.o, result if isinstance(result, bytes) else e.encode(result) + b"\n")
    except (e.Invalid, OSError):
        print("UIEE rejected input or output; verify scope, format, bounds and output path.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
