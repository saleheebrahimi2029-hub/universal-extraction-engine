"""Synthetic offline demonstration; no host/model inference is claimed."""
from pathlib import Path
import json
from uiee import plan, review, construction_request

source = Path(__file__).with_name("source.txt")
p = plan([source], authorized=True)
text = p["sources"][0]["text"]
fields = []
for name, quote in [("purpose", "check a label"), ("procedure", "compare it with the reference twice")]:
    start = text.index(quote)
    fields.append({"field": name, "source": "S01", "start": start, "end": start + len(quote), "quote": quote})
proposals = {"plan_digest": p["plan_digest"], "assets": [{"type": "SKILL", "name": "Label verification", "fields": fields}]}
result = review(p, proposals)
request = construction_request(p, proposals, result["assets"][0]["candidate_id"])
print(json.dumps({"review": result, "construction_request": request}, ensure_ascii=False, indent=2))
