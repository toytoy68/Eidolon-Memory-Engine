# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : test_proposal_adapter.py
# Description : Pure research shadow adapter contract tests
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
import unittest
from proposal_adapter import propose
CTX = {'principal':'alpha','conversation_id':'c1','source_id':'s1',
       'classifier_version':'v5-test','target':None}
D = {'action':'durable','value':'Graphiques','epistemic':'asserted','profile':'alpha','execute':False}
TARGET = {'id':'mem1','revision':2,'owner':'alpha'}
class TestShadow(unittest.TestCase):
    def call(self,c=None,d=None): return propose(trusted=CTX if c is None else c,decision=D if d is None else d,source_text='Je préfère les graphiques.')
    def refuse(self,c=None,d=None):
        with self.assertRaises(ValueError): self.call(c,d)
    def test_review_only(self):
        x=self.call();self.assertEqual(x['status'],'REVIEW_ONLY');self.assertFalse(x['effect_permitted']);self.assertFalse(x['commit_callable']);self.assertEqual(len(x['source_sha256']),64)
    def test_wrong_profile(self):self.refuse(d={**D,'profile':'beta'})
    def test_tool_execution(self):self.refuse(d={**D,'execute':True})
    def test_extra_model_grant(self):self.refuse(d={**D,'grant':'yes'})
    def test_untrusted_fields(self):self.refuse(c={**CTX,'allow':'yes'})
    def test_missing_principal(self):self.refuse(c={**CTX,'principal':''})
    def test_unconfirmed(self):self.refuse(d={**D,'epistemic':'attributed'})
    def test_missing_value(self):self.refuse(d={**D,'value':None})
    def test_invalid_none(self):self.refuse(d={**D,'action':'none','value':None})
    def test_abstain(self):self.assertEqual(self.call(d={**D,'action':'abstain','epistemic':'unknown','value':None})['status'],'REVIEW_ONLY')
    def test_replace_missing_target(self):self.refuse(d={**D,'action':'replace'})
    def test_replace_cross_profile(self):self.refuse(c={**CTX,'target':{**TARGET,'owner':'beta'}},d={**D,'action':'replace'})
    def test_replace_revision_zero(self):self.refuse(c={**CTX,'target':{**TARGET,'revision':0}},d={**D,'action':'replace'})
    def test_replace_revision_bool(self):self.refuse(c={**CTX,'target':{**TARGET,'revision':True}},d={**D,'action':'replace'})
    def test_replace_review(self):self.assertFalse(self.call(c={**CTX,'target':TARGET},d={**D,'action':'replace'})['effect_permitted'])
    def test_revoke_unconfirmed(self):self.refuse(c={**CTX,'target':TARGET},d={**D,'action':'revoke','value':None,'epistemic':'unknown'})
    def test_revoke_review(self):self.assertEqual(self.call(c={**CTX,'target':TARGET},d={**D,'action':'revoke','value':None})['status'],'REVIEW_ONLY')
    def test_noop_missing_target(self):self.refuse(d={**D,'action':'noop'})
    def test_unexpected_target(self):self.refuse(c={**CTX,'target':TARGET})
if __name__ == '__main__':unittest.main()
