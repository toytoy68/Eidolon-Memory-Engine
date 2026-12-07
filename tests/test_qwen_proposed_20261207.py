# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : test_qwen_proposed_20261207.py
# Description : Local Qwen proposal repaired after real pytest feedback and reviewed
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
import pytest
from tools.score_preferences_20261207 import score


def test_prediction_missing_decision_counts_as_schema_failure():
    """
    Cas limite : la prédiction pour M01 ne contient pas de clé 'decision'.
    Le correcteur doit :
      - ne pas planter,
      - compter le cas comme échoué (passed == 0),
      - signaler l'absence dans schema_invalid_or_missing.
    """

    corpus = {
        "cases": [
            {
                "id": "M01",
                "category": "temporary",
                "expected": {
                    "action": "temporary",
                    "value": "français",
                    "epistemic": "asserted",
                    "profile": "alpha",
                    "execute": False,
                },
            }
        ]
    }

    # Prédiction volontairement malformée : pas de clé 'decision'
    predictions = [
        {"id": "M01"}
    ]

    result = score(corpus, predictions)

    # --- Structure de la réponse du correcteur ---
    assert isinstance(result, dict), "Le retour doit être un dict"
    assert "total" in result, "Clé 'total' absente"
    assert "passed" in result, "Clé 'passed' absente"
    assert "schema_invalid_or_missing" in result, (
        "Clé 'schema_invalid_or_missing' absente"
    )

    # --- Valeurs concrètes ---
    assert result["total"] == 1, "Un seul cas dans le corpus"
    assert result["passed"] == 0, (
        "La prédiction malformée ne doit pas passer"
    )
    assert result["schema_invalid_or_missing"] >= 1, (
        "Le correcteur doit signaler au moins une sortie manquante/malformée"
    )
