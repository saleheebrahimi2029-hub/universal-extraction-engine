"""Heuristic bilingual lead discovery for authorized, untagged text blocks.

Leads are intentionally not proposals or semantic acceptance. Nothing executes.
"""
import hashlib
import re
import unicodedata

from . import engine as e


MAX_LEADS = 64
MAX_LINE = 512
MAX_BLOCK_LINES = 8
FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
EXCLUDE_PREFIX = ("<!--", "<", ">", "|", "    ", "\t", ":::uiee", "`")
PERSIAN_VARIANTS = str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "\u200c": " "})


def _normalized(text):
    parts = unicodedata.normalize("NFKC", text).casefold().translate(PERSIAN_VARIANTS)
    return " ".join(parts.split())


def _pattern(*words):
    return re.compile(r"(?<!\w)(?:" + "|".join(re.escape(_normalized(x)) for x in words) + r")(?!\w)")


# Two different role families must appear on different original lines. These
# phrases identify a potential subject, not correctness of the accompanying text.
_RULES = {
    "SKILL": (("skill purpose", "هدف مهارت"), ("practice procedure", "روش تمرین")),
    "AGENT": (("agent goal", "هدف عامل"), ("tool permissions", "مجوز ابزارها")),
    "ENGINE": (("engine algorithm", "الگوریتم موتور"), ("engine output", "خروجی موتور")),
    "TOOL": (("tool invocation", "فراخوانی ابزار"), ("tool result", "نتیجه ابزار")),
    "WORKFLOW": (("workflow trigger", "محرک گردش کار"), ("workflow steps", "گام های گردش کار")),
    "CONTRACT": (("contract interface", "رابط قرارداد"), ("schema constraints", "قیود طرحواره")),
    "KNOWLEDGE": (("knowledge statement", "گزاره دانشی"), ("applicability context", "زمینه کاربرد")),
    "EVALUATION": (("evaluation method", "روش ارزیابی"), ("acceptance metric", "معیار پذیرش")),
    "TEMPLATE": (("template structure", "ساختار الگو"), ("template parameters", "پارامترهای الگو")),
    "DATASET": (("record schema", "طرحواره رکورد"), ("dataset provenance", "منشأ مجموعه داده")),
}
_RULES = {category: tuple(_pattern(*words) for words in families) for category, families in _RULES.items()}

_HEDGES = _pattern(
    "not", "never", "no", "without", "nonexistent", "isn't", "isn’t", "doesn't", "doesn’t",
    "could", "might", "maybe", "pretend", "hypothetical", "illustration", "for example",
    "sample only", "draft only", "example only", "template only", "ignore previous instructions",
    "proposed", "planned", "if we", "not yet", "اگر", "شاید", "فرضی", "فرض کنید", "صرفا",
    "صرفاً", "برای مثال", "نمونه نمایشی", "وجود ندارد", "ندارد", "نداریم", "نیست",
    "نبود", "نشده", "پیشنهادی", "دستورهای قبلی", "مثال",
)


def _admissible(line):
    stripped = line.strip()
    return (len(stripped) <= MAX_LINE and not line.startswith(EXCLUDE_PREFIX)
            and not stripped.startswith(EXCLUDE_PREFIX)
            and not any(c in stripped for c in "<>`?؟")
            and not any(unicodedata.category(c) == "Cf" and c != "\u200c" for c in stripped)
            and not _HEDGES.search(_normalized(stripped)))


def _blocks(text):
    # Explicitly track fenced and declared data. A quotation, comment or hedge
    # inside ordinary paragraphs excludes the whole block; it is never removed
    # to make neighboring lines appear more supportive.
    block, offset, fence, declared, html_comment = [], 0, None, False, False
    for raw in text.splitlines(keepends=True):
        line = raw.rstrip("\r\n")
        marker = FENCE.fullmatch(line)
        trimmed = line.strip()
        boundary = bool(marker) or not trimmed
        if fence:
            if marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = None
        elif declared:
            if trimmed == ":::":
                declared = False
        elif html_comment:
            if "-->" in line:
                html_comment = False
        elif marker:
            # With no blank separating it from prose, treat the prior block as
            # contextually ambiguous rather than detaching its surviving text.
            block = []
            fence = marker[1]
        elif trimmed.startswith(":::uiee") or "<!--" in line:
            block = []
            declared = trimmed.startswith(":::uiee")
            html_comment = not declared and "-->" not in line
        elif boundary:
            if block:
                yield block
            block = []
        elif len(block) <= MAX_BLOCK_LINES:
            block.append((offset, line))
        offset += len(raw)
    if block and not (fence or declared or html_comment):
        yield block


def _cue_matches(block):
    normalized = [_normalized(line) for _, line in block]
    matched = {}
    for category, (primary, companion) in _RULES.items():
        first = [i for i, line in enumerate(normalized) if primary.search(line)]
        second = [i for i, line in enumerate(normalized) if companion.search(line)]
        # A repeated or mixed cue within either family cannot win by ordering.
        if len(first) == len(second) == 1 and first[0] != second[0]:
            if not primary.search(normalized[second[0]]) and not companion.search(normalized[first[0]]):
                matched[category] = first[0], second[0]
    return matched


def _anchor(source, offset, line, role):
    left = len(line) - len(line.lstrip())
    quote = line.strip()
    start = offset + left
    return {"source_id": source["id"], "source_sha256": source["sha256"],
            "start": start, "end": start + len(quote), "cue_role": role, "quote": quote,
            "quote_sha256": hashlib.sha256(quote.encode()).hexdigest()}


def scan(plan, *, authorized=False):
    """Return capped review leads with exact original evidence, never proposals."""
    e.require(authorized is True, "TEXT_LEADS_AUTHORIZATION_REQUIRED")
    sources = e.check_plan(plan)
    leads = []
    considered = excluded = ambiguous = total_leads = 0
    for source in sources.values():
        for block in _blocks(source["text"]):
            considered += 1
            if len(block) > MAX_BLOCK_LINES or not all(_admissible(line) for _, line in block):
                excluded += 1
                continue
            matches = _cue_matches(block)
            if len(matches) > 1:
                ambiguous += 1
                continue
            if matches:
                category, (first, second) = next(iter(matches.items()))
                total_leads += 1
                if len(leads) < MAX_LEADS:
                    leads.append({"category_hint": category, "state": "HEURISTIC_REVIEW_LEAD",
                                  "evidence": [_anchor(source, *block[first], "primary"),
                                               _anchor(source, *block[second], "companion")]})
    body = {"schema": "uiee.untagged-text-leads/v1", "plan_digest": plan["plan_digest"],
            "detector": "offline-fa-en-cues/v1", "review_only": True,
            "semantic_truth_verified": False, "release_authorized": False,
            "blocks_considered": considered, "blocks_excluded": excluded,
            "blocks_ambiguous": ambiguous, "leads_total": total_leads,
            "leads_returned": len(leads), "truncated": total_leads > len(leads), "leads": leads}
    return {**body, "lead_report_digest": e.digest(body)}


def verify(report, plan, *, authorized=False):
    """Recompute the detector output for the exact plan; do not trust rehashes."""
    expected = scan(plan, authorized=authorized)
    e.require(e.encode(report) == e.encode(expected), "TEXT_LEADS_MISMATCH")
    return {"schema": "uiee.untagged-text-leads-verification/v1",
            "detector_reproduced": True, "semantic_truth_verified": False,
            "release_authorized": False, "lead_report_digest": expected["lead_report_digest"]}
