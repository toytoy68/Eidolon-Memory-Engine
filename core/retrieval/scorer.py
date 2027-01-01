# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : core/retrieval/scorer.py
# Description : Bounded reuse of deterministic query/excerpt relevance scores.
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
"""Process-local scores only; canonical retrieval and freshness always run first.

One instance owns one fixed, inference-only encoder. Never share its cache with
another model or change encoder weights/configuration while it is in use.
Only hashes and finite scalar scores survive a call, never source text or bundles.
"""
from collections import OrderedDict
from hashlib import sha256
import math
import threading


class CachedCrossEncoderScorer:
    def __init__(self, encoder, *, cache_entries=512, batch_size=8):
        if type(cache_entries) is not int or not 0 <= cache_entries <= 4096:
            raise ValueError("invalid score cache size")
        if type(batch_size) is not int or not 1 <= batch_size <= 64:
            raise ValueError("invalid scorer batch size")
        self.encoder, self.capacity, self.batch_size = encoder, cache_entries, batch_size
        self._scores = OrderedDict()
        self._lock = threading.Lock()

    def __call__(self, query, texts):
        if type(query) is not str or any(type(text) is not str for text in texts):
            raise ValueError("invalid scorer text")
        # Separate digests provide an unambiguous fixed-width pair identity.
        qkey = sha256(query.encode("utf-8")).digest()
        keys = [qkey + sha256(text.encode("utf-8")).digest() for text in texts]
        with self._lock:
            values = {key: self._scores[key] for key in keys if key in self._scores}
            missing = {}
            for key, text in zip(keys, texts):
                if key not in values:
                    missing.setdefault(key, (query, text))
            if missing:
                predicted = self.encoder.predict(list(missing.values()),
                    batch_size=self.batch_size, show_progress_bar=False)
                scores = predicted.tolist() if hasattr(predicted, "tolist") else list(predicted)
                if len(scores) != len(missing) or any(type(s) not in (int, float)
                        or not math.isfinite(s) for s in scores):
                    raise ValueError("invalid encoder scores")
                values.update(zip(missing, scores))
            # Publish only after validating the whole prediction. Retain all values
            # locally while evicting, including when a single batch exceeds capacity.
            if self.capacity:
                for key in keys:
                    self._scores[key] = values[key]
                    self._scores.move_to_end(key)
                    while len(self._scores) > self.capacity:
                        self._scores.popitem(last=False)
            return [values[key] for key in keys]
