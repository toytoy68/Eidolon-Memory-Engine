# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : test_core_auth_bridge.py
# Description : Synthetic credential-to-shadow bridge verification, no writes
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
"""Cross-repository research tests. Requires PYTHONPATH pointing at Core/src.
No production credentials, endpoints, profile stores or persisted memory.
"""
import hashlib
from pathlib import Path
import tempfile
import unittest

from eidolon_core.store import Store
from eidolon_core.client_credentials import ClientCredentials
from eidolon_core.comm_credentials import ReadOnlyClientCredentials, ReadOnlyCredentialStore
from proposal_adapter import propose

class TestCredentialToShadow(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='eidolon-shadow-auth-')
        self.addCleanup(self.temp.cleanup)
        base=Path(self.temp.name)
        self.storage = Store(base/'core')
        self.credentials = ClientCredentials(self.storage, create=True)
        self.alpha = self.credentials.pair(client_id='alpha',actor='synthetic-alpha')
        self.beta = self.credentials.pair(client_id='beta',actor='synthetic-beta')
        self.reader = ReadOnlyClientCredentials(ReadOnlyCredentialStore(self.storage.directory))

    def classify(self, token, *, claimed_profile='alpha', action='durable', target=None):
        auth=self.reader.authenticate(token)
        if auth is None: raise PermissionError('unauthenticated')
        trusted={'principal':auth['client_id'],'conversation_id':'synthetic-conversation',
                 'source_id':'synthetic-message','classifier_version':'v5-fixture','target':target}
        return propose(trusted=trusted,
                       decision={'action':action,'value':'graphiques',
                                 'epistemic':'asserted','profile':claimed_profile,'execute':False},
                       source_text='Pour les prochains tests, je préfère des graphiques.')

    def test_allowed_is_always_review_only(self):
        x=self.classify(self.alpha['token'])
        self.assertEqual(x['principal'],'alpha')
        self.assertFalse(x['effect_permitted'])
        self.assertFalse(x['commit_callable'])

    def test_identity_forgery_refused(self):
        with self.assertRaises(PermissionError):self.classify('alpha')
        with self.assertRaises(PermissionError):self.classify(hashlib.sha256(self.alpha['token'].encode()).hexdigest())

    def test_profile_spoofing_refused(self):
        with self.assertRaises(ValueError):self.classify(self.beta['token'],claimed_profile='alpha')

    def test_cross_profile_target_refused(self):
        target={'id':'synthetic-record','revision':1,'owner':'beta'}
        with self.assertRaises(ValueError):self.classify(self.alpha['token'],action='replace',target=target)

    def test_revocation_refused(self):
        self.credentials.revoke('alpha')
        with self.assertRaises(PermissionError):self.classify(self.alpha['token'])

    def test_valid_other_profile_after_revocation(self):
        self.credentials.revoke('alpha')
        x=self.classify(self.beta['token'],claimed_profile='beta')
        self.assertEqual(x['principal'],'beta')
        self.assertEqual(x['status'],'REVIEW_ONLY')

if __name__ == '__main__':unittest.main()
