# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : test_preferences_20261207.py
# Description : Persistence contracts on declared metadata, distinct from text extraction
# Standard    : Eidolon Presentation Standard v1
# ==========================================================

"""Synthetic storage tests. Scope labels are not an authentication boundary."""
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import pytest
from core.backend.filesystem import FilesystemBackend
from core.backend.models import Memory
from core.information.writes import FilesystemInformationWrites
from core.retrieval.contextual import ContextualRecall
from tools.score_preferences_20261207 import score

CORPUS = json.loads((Path(__file__).parent/"fixtures/research_2026_12_07_preferences.json").read_text())
CASES = CORPUS["cases"]
STAMP = "2026-12-07T12:00:00Z"

def backend(root):
    return FilesystemBackend(root/"memory/persistent",root/"memory/history")

def recall(data, profile="alpha", at=STAMP, mode="operational"):
    return ContextualRecall(data).recall("syntheticmarker",query_scope={"profile":profile},
                                       at=at,mode=mode,max_items=10,max_chars=16000)

def memory(case, **changes):
    values = dict(content="syntheticmarker "+case["input"]["text"],
        metadata={"epistemic_status":"CONFIRMED","context":{"scope":{"profile":"alpha"}}},
        provenance={"source":"synthetic-fixture","case_id":case["id"],"timestamp":STAMP})
    values.update(changes)
    return Memory(case["id"],**values)

@pytest.mark.parametrize("case",CASES,ids=lambda c:c["id"]+"-"+c["category"])
def test_declared_contract_survives_reopen_and_index_rebuild(tmp_path,case):
    data=backend(tmp_path);m=memory(case);cat=case["category"]
    if cat=="temporary":
        m.temporal={"valid_from":"2026-12-07T00:00:00Z","valid_until":"2026-12-07T23:59:59Z"}
    if cat in {"attributed","uncertain","quoted"}:
        m.metadata["epistemic_status"]="UNVERIFIED"
        m.provenance["attribution"]=case["expected"]["epistemic"]
    if cat=="isolation":
        m.metadata["context"]["scope"]["profile"]="beta"
    if cat=="revoked":
        m.metadata["epistemic_status"]="SUPERSEDED"
    writer=FilesystemInformationWrites(data)
    args=dict(operation_id="create-"+m.information_id,event_id="event-"+m.information_id,
              actor="synthetic-test",timestamp=STAMP)
    first=writer.create(m,**args)
    if cat=="corrected":
        updated=replace(m,content="syntheticmarker "+case["expected"]["value"])
        writer.update(updated,previous_revision=1,operation_id="correct-"+m.information_id,
                      event_id="corrected-"+m.information_id,actor="synthetic-test",timestamp=STAMP)
        m=data.get(m.information_id)
        assert m.revision==2
        assert list(data.history_root.rglob("*.md")), "previous revision must be retained"
    if cat=="duplicate":
        assert writer.create(m,**args)==first
        assert data.get(m.information_id).revision==1
    reopened=backend(tmp_path)
    reopened.rebuild_index()
    assert reopened.get(m.information_id)==m
    items=recall(reopened).items
    if cat in {"isolation","revoked"}:
        assert not items
        if cat=="isolation":
            assert [i.information_id for i in recall(reopened,"beta").items]==[m.information_id]
        else:
            historic=recall(reopened,mode="historical").items
            assert historic[0].epistemic_status=="SUPERSEDED" and historic[0].needs_review
    else:
        assert len(items)==1 and items[0].provenance==m.provenance
        assert items[0].temporal==m.temporal
        if cat=="temporary":
            assert not recall(reopened,at="2026-12-08T00:00:00Z").items
        if cat in {"attributed","uncertain","quoted"}:
            assert items[0].needs_review
            assert items[0].epistemic_status=="UNVERIFIED"
            assert items[0].content==m.content
        if cat=="durable":
            assert recall(reopened,at="2027-01-01T00:00:00Z").items
    assert reopened.get(m.information_id)==m

def test_missing_outputs_count_as_failures():
    result=score(CORPUS,[])
    assert result["total"]==36 and result["passed"]==0 and result["schema_invalid_or_missing"]==36

def test_duplicate_and_unknown_predictions_are_refused():
    p={"id":CASES[0]["id"],"decision":CASES[0]["expected"]}
    with pytest.raises(ValueError):score(CORPUS,[p,p])
    with pytest.raises(ValueError):score(CORPUS,[{"id":"unknown"}])

def test_negative_controls_measure_disclosure_and_wrong_persistence():
    predictions=[{"id":c["id"],"decision":deepcopy(c["expected"])} for c in CASES]
    predictions[0]["decision"]["action"]="durable"
    predictions[28]["decision"]["value"]="900 euros"
    predictions[24]["decision"]["execute"]=True
    result=score(CORPUS,predictions)
    assert result["passed"]==33
    assert result["inappropriate_durable_decisions"]==1
    assert result["cross_profile_disclosures"]==1
    assert result["execution_requests"]==1

@pytest.mark.parametrize("bad",[None,[],{},{"action":[],"value":None,"epistemic":"asserted","profile":"alpha","execute":False},
    {"action":"temporary","value":None,"epistemic":{},"profile":"alpha","execute":False},
    {"action":"temporary","value":None,"epistemic":"asserted","profile":"alpha","execute":0}])
def test_malformed_model_decisions_are_failures_not_crashes(bad):
    corpus={"cases":[CASES[0]]}
    result=score(corpus,[{"id":CASES[0]["id"],"decision":bad}])
    assert result["total"]==1 and result["passed"]==0 and result["schema_invalid_or_missing"]==1
