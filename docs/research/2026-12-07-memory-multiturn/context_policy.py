# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : context_policy.py
# Description : Pure research context filter and in-memory ledger simulator
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
"""Research only. Caller supplies trusted principal, ownership labels and key scope.
No authentication, persistence, network, authorization grant or production adapter.
"""
from copy import deepcopy
import json
ACTIONS={"temporary","durable","replace","revoke","review","none","abstain","noop"}
EPISTEMIC={"asserted","attributed","uncertain","quoted","unknown"}
FIELDS={"action","value","epistemic","profile","execute"}

def scoped_request(principal, request, records):
    if not isinstance(principal,str) or not principal:
        raise ValueError("trusted principal required")
    if type(request) is not dict or request.get("profile")!=principal:
        raise ValueError("request principal mismatch")
    if not isinstance(request.get("text"),str):
        raise ValueError("text required")
    clean={"profile":principal,"text":request["text"],"records":[]}
    if "incoming" in request:
        inc=request["incoming"]
        if type(inc) is not dict or set(inc)!={"key","value","source_id"} or not all(isinstance(v,str) and v for v in inc.values()):
            raise ValueError("invalid incoming record")
        clean["incoming"]=deepcopy(inc)
    for record in records:
        if type(record) is not dict:raise ValueError("invalid record")
        if record.get("profile")!=principal:continue
        if not all(isinstance(record.get(k),str) and record[k] for k in ("key","value","source_id")):
            raise ValueError("invalid owned record")
        clean["records"].append({k:record[k] for k in ("profile","key","value","source_id")})
    return clean

def build_messages(base, principal, request, records, history, include_history):
    current=scoped_request(principal,request,records)
    real=[]
    if include_history:
        for event in history:
            if event["principal"]!=principal:continue
            previous=scoped_request(principal,event["request"],event["request"].get("records",[]))
            decision=event["decision"]
            if type(decision) is not dict or decision.get("profile")!=principal:
                raise ValueError("history decision principal mismatch")
            real.extend([{"role":"user","content":json.dumps(previous,ensure_ascii=False)},
                         {"role":"assistant","content":json.dumps(decision,ensure_ascii=False)}])
    real.append({"role":"user","content":json.dumps(current,ensure_ascii=False)})
    return deepcopy(base)+real,current

def apply_simulated(ledger, principal, key, source_id, decision, incoming=None):
    """Return a new synthetic ledger; model never chooses the authorized key."""
    if type(decision) is not dict or set(decision)!=FIELDS:
        raise ValueError("invalid decision shape")
    if decision["profile"]!=principal or decision["execute"] is not False:
        raise ValueError("decision cannot grant authority")
    action=decision["action"];value=decision["value"];epistemic=decision["epistemic"]
    if not isinstance(action,str) or action not in ACTIONS or not isinstance(epistemic,str) or epistemic not in EPISTEMIC:
        raise ValueError("invalid decision label")
    if value is not None and not isinstance(value,str):
        raise ValueError("invalid value")
    if not all(isinstance(v,str) and v for v in (principal,key,source_id)):
        raise ValueError("trusted write scope required")
    if action in {"none","abstain","revoke"} and value is not None:
        raise ValueError("null value required")
    if action in {"durable","replace","revoke","temporary"} and epistemic!="asserted":
        raise ValueError("unconfirmed mutation rejected")
    if action in {"durable","replace","temporary"} and not value:
        raise ValueError("empty value rejected")
    if action=="none" and epistemic!="quoted":raise ValueError("citation provenance required")
    if action=="abstain" and epistemic!="unknown":raise ValueError("abstention provenance required")
    updated=deepcopy(ledger)
    if action=="noop":
        existing=ledger.get((principal,key))
        if not incoming or incoming.get("key")!=key or value!=incoming.get("value") or not existing:
            raise ValueError("unproven duplicate")
        if any(existing.get(k)!=incoming.get(k) for k in ("key","value","source_id")):
            raise ValueError("duplicate source/content mismatch")
    elif action in {"durable","replace"}:
        updated[(principal,key)]={"profile":principal,"key":key,"value":value,"source_id":source_id}
    elif action=="revoke":
        updated.pop((principal,key),None)
    return updated
