"""Read opt-in, strictly delimited declarations into evidence proposals.

Never treats an unmarked passage, instruction, or exact quote as semantic truth.
"""
import re

from . import engine as e

_START = re.compile(r":::uiee ([A-Z]+) ([^\n\r]+)")
_ROW = re.compile(r"([a-z_]+): ([^\r\n]+)")
_END = ":::"
_FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
_MAX_FIELDS = 16


def discover(plan, *, authorized=False):
    """Extract only the source author's explicit machine-readable declarations.

    Malformed or ambiguous blocks are rejected, not repaired or accepted.
    Evidence offsets point to original Unicode code points.
    """
    e.require(authorized is True, "DECLARATION_AUTHORIZATION_REQUIRED")
    sources = e.check_plan(plan)
    assets, declared = [], set()
    for sid,source in sources.items():
        pending = None
        fence = None
        offset = 0
        for raw in source["text"].splitlines(keepends=True):
            line = raw.rstrip("\r\n")
            marker=_FENCE.fullmatch(line)
            if pending is None and fence is not None:
                if (marker and marker[1][0]==fence[0] and len(marker[1])>=len(fence)
                    and not marker[2].strip()):
                    fence=None
                offset+=len(raw)
                continue
            if pending is None and marker:
                fence=marker[1]
                offset+=len(raw)
                continue
            start = _START.fullmatch(line)
            if pending is None and line.startswith(":::uiee"):
                e.require(start is not None and start[1] in e.PROFILES, "DECLARATION_HEADER")
                name=e.safe_text(start[2],300)
                e.require(name==name.strip(), "DECLARATION_NAME")
                key=(start[1],e._quote_key(name))
                e.require(key not in declared and len(declared)<100, "DECLARATION_DUPLICATE_OR_BOUND")
                declared.add(key)
                pending={"type":start[1],"name":name,"fields":[]}
            elif pending is not None:
                if line == _END:
                    e.require(bool(pending["fields"]), "DECLARATION_EMPTY")
                    assets.append(pending)
                    pending=None
                else:
                    m=_ROW.fullmatch(line)
                    e.require(m is not None and len(pending["fields"])<_MAX_FIELDS,
                              "DECLARATION_FIELD_SYNTAX_OR_BOUND")
                    field,quote=m.groups()
                    e.require(field in e.profile(pending["type"])["fields"]
                              and field not in {x["field"] for x in pending["fields"]},
                              "DECLARATION_FIELD_SCOPE_OR_DUPLICATE")
                    e.safe_text(quote,8192)
                    e.require(quote==quote.strip(), "DECLARATION_EVIDENCE")
                    pending["fields"].append({"field":field,"source":sid,
                        "start":offset+m.start(2),"end":offset+m.end(2),"quote":quote})
            offset += len(raw)
        e.require(pending is None, "DECLARATION_UNCLOSED")
    result={"plan_digest":plan["plan_digest"],"assets":assets}
    review=e.review(plan,result)
    return {"schema":"uiee.explicit-declaration-result/v1",
            "proposals":result,"review":review,
            "declaration_count":len(assets),
            "semantic_truth_verified":False,"release_authorized":False}
