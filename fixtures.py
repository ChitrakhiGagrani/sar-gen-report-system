"""Independently specified toy-case gold values and versioned evidence citations."""
from copy import deepcopy

def cases():
    for i in range(24):
        j=i//4
        a=10_000+j*1_000; b=30_000+j*2_000
        kind=("amount_correction","void_transaction","identity_conflict","no_change")[i%4]
        initial={"synthetic":True,"case_id":f"DEMO-{i+1:02}","transactions":[{"id":"tx-a","version":1,"amount_cents":a,"state":"posted"},{"id":"tx-b","version":1,"amount_cents":b,"state":"posted"}],"identity":[{"id":"kyc-a","version":1,"status":"verified"}]}
        final=deepcopy(initial)
        def gold(count,total,largest,ledger,identity="verified",identity_refs=("kyc-a@v1",)):
            return {"transaction_count":{"value":count,"citations":list(ledger)},"total_amount_cents":{"value":total,"citations":list(ledger)},"largest_amount_cents":{"value":largest,"citations":list(ledger)},"identity_status":{"value":identity,"citations":list(identity_refs)}}
        old=gold(2,a+b,b,("tx-a@v1","tx-b@v1"))
        if kind=="amount_correction":
            delta=7_000
            final["transactions"][1].update(version=2,amount_cents=b+delta)
            new=gold(2,a+b+delta,b+delta,("tx-a@v1","tx-b@v2"))
        elif kind=="void_transaction":
            final["transactions"][1].update(version=2,state="void")
            new=gold(1,a,a,("tx-a@v1","tx-b@v2"))
        elif kind=="identity_conflict":
            final["identity"].append({"id":"kyc-b","version":1,"status":"unverified"})
            new=gold(2,a+b,b,("tx-a@v1","tx-b@v1"),"unresolved_conflict",("kyc-a@v1","kyc-b@v1"))
        else:
            new=deepcopy(old)
        yield {"kind":kind,"initial":initial,"final":final,"initial_gold":old,"final_gold":new}
