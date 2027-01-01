from copy import deepcopy
from fixtures import cases
from engine import summarize, grade
from collections import Counter
import json

def evaluate():
    totals={mode:Counter() for mode in ("freeze_old_draft","update_values_only","recompute_from_current_snapshot")}
    for task in cases():
        old=summarize(task["initial"])["claims"]
        new=summarize(task["final"])["claims"]
        valonly=deepcopy(old)
        for k,v in new.items(): valonly[k]["value"]=v["value"]
        for mode,pred in zip(totals,(old,valonly,new)):
            totals[mode].update(grade(task["initial_gold"],task["final_gold"],pred))
    return {"scope":"24 templated synthetic cases, 4 structured claims per case; deterministic sanity check, not LLM results",
        "results":{name:dict(v) for name,v in totals.items()}}
if __name__=="__main__": print(json.dumps(evaluate(),indent=2))
