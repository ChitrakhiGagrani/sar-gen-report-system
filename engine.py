"""CaseDelta: synthetic evidence report drafting and deterministic verification."""

CLAIMS = ("transaction_count", "total_amount_cents", "largest_amount_cents", "identity_status")
NOTICE = "Synthetic research draft for human review only. Not a SAR filing or determination of wrongdoing."
MAX_ROWS = 200

def validate_case(case: dict) -> None:
    if not isinstance(case, dict) or case.get("synthetic") is not True:
        raise ValueError("Only explicitly synthetic research cases are supported.")
    if not isinstance(case.get("case_id"), str) or not case["case_id"]:
        raise ValueError("case_id must be a nonempty string")
    for key in ("transactions", "identity"):
        if not isinstance(case.get(key), list) or not case[key] or len(case[key]) > MAX_ROWS:
            raise ValueError(f"{key} must contain 1–{MAX_ROWS} records")
    seen=set()
    for row in case["transactions"]:
        if not isinstance(row, dict) or not isinstance(row.get("id"),str) or not row["id"] or not isinstance(row.get("version"),int) or type(row["version"]) is bool or row["version"]<1:
            raise ValueError("Each transaction needs an id and positive integer version")
        if row["id"] in seen: raise ValueError("Only one active snapshot record per transaction id")
        seen.add(row["id"])
        if type(row.get("amount_cents")) is not int or not 0<=row["amount_cents"]<=10**12:
            raise ValueError("amount_cents must be an integer between 0 and 10^12")
        if row.get("state") not in {"posted","void"}: raise ValueError("Unknown transaction state")
    seen=set()
    for row in case["identity"]:
        if not isinstance(row,dict) or not isinstance(row.get("id"),str) or not row["id"] or type(row.get("version")) is not int or row["version"]<1:
            raise ValueError("Each identity record needs id and positive integer version")
        if row["id"] in seen: raise ValueError("Duplicate identity record id")
        seen.add(row["id"])
        if row.get("status") not in {"verified","unverified"}: raise ValueError("Invalid identity status")

def ref(row: dict) -> str: return f'{row["id"]}@v{row["version"]}'
def make_claim(value, refs): return {"value":value,"citations":sorted(refs)}

def summarize(case: dict) -> dict:
    validate_case(case)
    posted=[r for r in case["transactions"] if r["state"]=="posted"]
    # All current ledger records are necessary to verify snapshot completeness, including voids.
    ledger_refs=[ref(r) for r in case["transactions"]]
    identity_refs=[ref(r) for r in case["identity"]]
    statuses={r["status"] for r in case["identity"]}
    status=next(iter(statuses)) if len(statuses)==1 else "unresolved_conflict"
    claims={
      "transaction_count":make_claim(len(posted),ledger_refs),
      "total_amount_cents":make_claim(sum(r["amount_cents"] for r in posted),ledger_refs),
      "largest_amount_cents":make_claim(max((r["amount_cents"] for r in posted),default=0),ledger_refs),
      "identity_status":make_claim(status,identity_refs)
    }
    return {"case_id":case["case_id"],"claims":claims,"notice":NOTICE,"narrative":render(claims)}

def render(c):
    def currency(n): return f"${n//100:,}.{n%100:02d}"
    def source(k): return "["+", ".join(c[k]["citations"])+"]"
    conflict = c["identity_status"]["value"]=="unresolved_conflict"
    return f'Current synthetic ledger contains {c["transaction_count"]["value"]} posted transactions {source("transaction_count")}. Total: {currency(c["total_amount_cents"]["value"])} {source("total_amount_cents")}; largest: {currency(c["largest_amount_cents"]["value"])} {source("largest_amount_cents")}. Identity-record status: {c["identity_status"]["value"]} {source("identity_status")}.'+(" Conflicting identity records require human review; do not infer a verified identity." if conflict else "")+" "+NOTICE

def normalized_claim(c):
    if not isinstance(c,dict) or "value" not in c or not isinstance(c.get("citations"),list) or not all(isinstance(x,str) for x in c["citations"]): return None
    return c["value"],tuple(sorted(c["citations"]))

def grade(initial_gold:dict,current_gold:dict,predicted:dict) -> dict:
    """Gold is supplied separately from the report; no LLM judge is needed for structured claims."""
    score={"exact":0,"value_correct":0,"citation_correct":0,"n_claims":0,"changed_correct":0,"changed_total":0,"unchanged_correct":0,"unchanged_total":0,"stale_citations":0}
    for k in CLAIMS:
        before=normalized_claim(initial_gold[k]); after=normalized_claim(current_gold[k])
        pred=normalized_claim(predicted.get(k))
        correct=pred==after
        score["n_claims"]+=1; score["exact"]+=correct
        score["value_correct"]+=bool(pred and pred[0]==after[0])
        score["citation_correct"]+=bool(pred and pred[1]==after[1])
        group="changed" if before!=after else "unchanged"
        score[group+"_total"]+=1;score[group+"_correct"]+=correct
        # "Stale" means a citation referring to an earlier snapshot, not merely missing.
        superseded=set(before[1])-set(after[1])
        score["stale_citations"]+=bool(pred and superseded.intersection(pred[1]))
    return score
