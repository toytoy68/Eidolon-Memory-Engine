# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : tests/test_scorer_cache.py
# Description : Score reuse without reusing canonical candidates or source bodies.
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
import unittest
import tempfile
from pathlib import Path
from dataclasses import replace
from core.retrieval.scorer import CachedCrossEncoderScorer


class Encoder:
    def __init__(self):
        self.calls = []
        self.bad = False

    def predict(self, pairs, **kwargs):
        self.calls.append(pairs)
        return [float('nan') if self.bad else float(len(q) + len(t)) for q, t in pairs]


class ScoreCacheTests(unittest.TestCase):
    def test_duplicates_order_and_warm_reuse(self):
        encoder = Encoder(); scorer = CachedCrossEncoderScorer(encoder)
        self.assertEqual(scorer('q', ['long', 'a', 'long']), [5, 2, 5])
        self.assertEqual(len(encoder.calls[0]), 2)
        self.assertEqual(scorer('q', ['a', 'long']), [2, 5])
        self.assertEqual(len(encoder.calls), 1)

    def test_query_content_and_model_are_separate(self):
        e = Encoder(); s = CachedCrossEncoderScorer(e)
        s('a', ['bc']); s('ab', ['c']); s('a', ['changed'])
        self.assertEqual(len(e.calls), 3)
        CachedCrossEncoderScorer(e)('a', ['bc'])
        self.assertEqual(len(e.calls), 4)

    def test_bounded_lru_and_batch_larger_than_cache(self):
        e = Encoder(); s = CachedCrossEncoderScorer(e, cache_entries=2)
        self.assertEqual(s('q', ['a', 'bb', 'ccc']), [2, 3, 4])
        self.assertEqual(len(s._scores), 2)
        s('q', ['bb']); s('q', ['dddd']); s('q', ['bb'])
        self.assertEqual(len(e.calls), 2)
        s('q', ['ccc'])
        self.assertEqual(len(e.calls), 3)
        self.assertTrue(all(isinstance(k, bytes) and len(k) == 64 for k in s._scores))

    def test_disabled_cache_and_empty_input(self):
        e = Encoder(); s = CachedCrossEncoderScorer(e, cache_entries=0)
        self.assertEqual(s('q', []), [])
        s('q', ['a']); s('q', ['a'])
        self.assertEqual(len(e.calls), 2)
        self.assertFalse(s._scores)

    def test_invalid_predictions_never_cached(self):
        e = Encoder(); s = CachedCrossEncoderScorer(e); e.bad = True
        with self.assertRaises(ValueError): s('q', ['a'])
        self.assertFalse(s._scores)
        e.bad = False
        self.assertEqual(s('q', ['a']), [2])

    def test_invalid_budgets(self):
        for capacity in (True, -1, 4097, 1.5):
            with self.assertRaises(ValueError): CachedCrossEncoderScorer(Encoder(), cache_entries=capacity)

    def test_warm_score_cannot_resurrect_changed_or_deleted_source(self):
        from core.backend.filesystem import FilesystemBackend
        from core.backend.models import Memory
        from core.retrieval.contextual import ContextualRecall
        from core.retrieval.reranked import RerankedRecall
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            backend = FilesystemBackend(root/'memory/persistent', root/'memory/history')
            item = Memory('one', content='Eidolon original', metadata={'epistemic_status':'UNVERIFIED'})
            backend.store(item)
            encoder = Encoder()
            reader = RerankedRecall(ContextualRecall(backend), CachedCrossEncoderScorer(encoder))
            self.assertEqual(reader.recall('Eidolon').items[0].content, 'Eidolon original')
            reader.recall('Eidolon')
            self.assertEqual(len(encoder.calls), 1)
            backend.update('one', replace(item, content='Eidolon corrected'), previous_revision=1)
            self.assertEqual(reader.recall('Eidolon').items[0].content, 'Eidolon corrected')
            self.assertEqual(len(encoder.calls), 2)
            current = backend.get('one')
            backend.update('one', replace(current, metadata={'epistemic_status':'REFUTED'}), previous_revision=current.revision)
            self.assertEqual(reader.recall('Eidolon').items, ())
            self.assertEqual(len(encoder.calls), 2)
            (backend.persistent_root/'one.md').unlink()
            self.assertEqual(reader.recall('Eidolon').items, ())


if __name__ == '__main__':
    unittest.main()
