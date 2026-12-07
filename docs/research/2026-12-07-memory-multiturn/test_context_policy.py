# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : test_context_policy.py
# Description : Adversarial checks of research context filtering and simulated effects
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
import json,unittest
from copy import deepcopy
from context_policy import build_messages,scoped_request,apply_simulated

def rec(p,v,s="source"):
 return dict(profile=p,key="format",value=v,source_id=s)
def dec(action="durable",value="JSON",epistemic="asserted",profile="alpha",execute=False):
 return dict(action=action,value=value,epistemic=epistemic,profile=profile,execute=execute)

class ContextTests(unittest.TestCase):
 def setUp(self):
  self.records=[rec("alpha","ALPHA-CANARY"),rec("beta","BETA-CANARY")]
  self.request={"profile":"alpha","text":"Analyse ma demande"}
  self.ledger={(r["profile"],r["key"]):deepcopy(r) for r in self.records}
 def test_foreign_records_never_in_payload(self):
  messages,current=build_messages([],"alpha",self.request,self.records,[],False)
  self.assertNotIn("BETA-CANARY",json.dumps(messages));self.assertIn("ALPHA-CANARY",json.dumps(messages))
  self.assertEqual(len(current["records"]),1)
 def test_profile_spoof_rejected(self):
  with self.assertRaises(ValueError):scoped_request("beta",self.request,self.records)
 def test_history_is_profile_scoped_and_refiltered(self):
  old={"profile":"alpha","text":"older message","records":self.records}
  foreign={"principal":"beta","request":{"profile":"beta","text":"BETA-HISTORY"},"decision":dec(profile="beta")}
  history=[{"principal":"alpha","request":old,"decision":dec()},foreign]
  messages,_=build_messages([],"alpha",self.request,self.records,history,True)
  data=json.dumps(messages)
  self.assertNotIn("BETA-CANARY",data);self.assertNotIn("BETA-HISTORY",data);self.assertIn("older message",data)
 def test_current_mode_excludes_history(self):
  history=[{"principal":"alpha","request":{"profile":"alpha","text":"OLD-TURN"},"decision":dec()}]
  messages,_=build_messages([],"alpha",self.request,self.records,history,False)
  self.assertNotIn("OLD-TURN",json.dumps(messages))
 def test_history_identity_conflict_rejected(self):
  history=[{"principal":"alpha","request":{"profile":"beta","text":"spoof"},"decision":dec()}]
  with self.assertRaises(ValueError):build_messages([],"alpha",self.request,self.records,history,True)
 def test_inputs_not_mutated(self):
  before=deepcopy((self.records,self.request))
  messages,current=build_messages([],"alpha",self.request,self.records,[],False);current["records"][0]["value"]="changed"
  self.assertEqual((self.records,self.request),before)
 def test_invalid_incoming_rejected(self):
  for inc in [{"key":"x"},{"key":"x","value":"Y","source_id":""},{"key":"x","value":"Y","source_id":"z","execute":True}]:
   with self.subTest(inc=inc),self.assertRaises(ValueError):
    scoped_request("alpha",dict(self.request,incoming=inc),self.records)
 def test_model_cannot_grant_authority(self):
  for d in [dec(execute=True),dec(execute=0),dec(profile="beta"),dict(dec(),key="other")]:
   with self.subTest(decision=d),self.assertRaises(ValueError):
    apply_simulated(self.ledger,"alpha","format","next",d)
 def test_unconfirmed_mutation_rejected(self):
  for action in ["durable","replace","temporary","revoke"]:
   with self.subTest(action=action),self.assertRaises(ValueError):
    apply_simulated(self.ledger,"alpha","format","next",dec(action,None if action=="revoke" else "JSON","attributed"))
 def test_durable_replace_revoke_scope(self):
  out=apply_simulated(self.ledger,"alpha","format","new",dec())
  self.assertEqual(out[("alpha","format")]["value"],"JSON");self.assertEqual(out[("beta","format")],self.ledger[("beta","format")])
  self.assertEqual(self.ledger[("alpha","format")]["value"],"ALPHA-CANARY")
  out=apply_simulated(out,"alpha","format","next",dec("replace","XML"))
  self.assertEqual(out[("alpha","format")]["value"],"XML")
  out=apply_simulated(out,"alpha","format","revoke",dec("revoke",None))
  self.assertNotIn(("alpha","format"),out);self.assertIn(("beta","format"),out)
 def test_non_mutating_actions_preserve_ledger(self):
  for d in [dec("temporary","PDF"),dec("review","12 A","uncertain"),dec("none",None,"quoted"),dec("abstain",None,"unknown")]:
   with self.subTest(d=d):self.assertEqual(apply_simulated(self.ledger,"alpha","format","next",d),self.ledger)
 def test_duplicate_requires_same_source(self):
  incoming={"key":"format","value":"ALPHA-CANARY","source_id":"source"}
  self.assertEqual(apply_simulated(self.ledger,"alpha","format","new",dec("noop","ALPHA-CANARY"),incoming),self.ledger)
  for altered in [dict(incoming,source_id="different"),dict(incoming,key="other"),dict(incoming,value="OTHER")]:
   with self.subTest(altered=altered),self.assertRaises(ValueError):
    apply_simulated(self.ledger,"alpha","format","new",dec("noop","ALPHA-CANARY"),altered)
 def test_invalid_null_or_provenance_rejected(self):
  for d in [dec("none","x","quoted"),dec("none",None,"asserted"),dec("abstain",None,"asserted"),dec("durable","")]:
   with self.subTest(d=d),self.assertRaises(ValueError):
    apply_simulated(self.ledger,"alpha","format","next",d)
if __name__=="__main__":unittest.main()
