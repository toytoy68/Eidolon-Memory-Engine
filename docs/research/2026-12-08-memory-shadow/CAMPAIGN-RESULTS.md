# Campagne Eidolon — mémoire v5, autorisations et validation inédite (8 décembre 2026)

**Statut : lots ciblés exécutés, aucun déploiement.** Suivi indépendant des campagnes du 7 décembre, sans réutilisation de leur dossier de preuves.

## Cadre et préconditions

- Protocole LIVA `PROTOCOLES-EIDOLON-OS.md` et AGENTS.md Memory/Core relus.
- Hôte X399 `eidolon-os` accessible, absence de calcul GPU et de campagnes actives au démarrage.
- Les trois worktrees de recherche `research/veille-followup-2026-12-07` étaient propres.
- Production Core, Darme, Memory, Ollama conservée inchangée. Aucun accès NAS, aucune écriture de mémoire ou jeton réel.
- Dossier de banc exclusif : `/srv/eidolon/work/veille-followup-20261207/memory-holdout-20261208` ; n'utiliser ce dossier que pour consulter les preuves après clôture, **ne pas relancer en place**.

## Lot A — contrat adaptateur v5

- `proposal_adapter.py` : **19/19 tests réussis**.
- Refus du profil divergent, du modèle qui demande `execute=true`, des champs inattendus, de l'absence de cible pour replacement/revoke, de la cible d'un autre profil et d'une révision invalide.
- La proposition est obligatoirement `REVIEW_ONLY`, sans chemin vers les écritures mémoire.

## Lot B — validation de la frontière Core

- Sondes directes de l'authentification Core avec magasins temporaires : **11/11 réussies**.
- Bon jeton par client : accepté ; client_id, store_id, hash du jeton, jeton étranger/invalide : refusés.
- Révocation d'un client : immédiatement refusée, y compris après réouverture ; l'autre client demeure valide.
- Tests croisés `test_core_auth_bridge.py` : **6/6 réussis**, vérifiant identifiants authentifiés, refus d'usurpation, séparation des cibles et révocation avant la proposition v5.
- `pytest` n'est pas installé dans l'environnement de développement accessible ; aucune dépendance ajoutée à la production. Ces sondes Python réelles **ne remplacent pas** la suite complète Core et ne qualifient pas un pont HTTP déployé.

## Lot C — 10 nouvelles formulations Qwen4

- Modèle : Qwen4-35B-A3B UD-Q4_K_XL, serveur isolé, 2 V100 SXM2 16 Gio, FA ON, MTP2, KV f16, contexte 16384, ubatch 2048, température 0, seed 42, JSON schema strict.
- Dix formulations synthétiques nouvelles dans `holdout-fixture.json`. Le modèle reçoit le texte et les exemples du contrat v5, **jamais** l'oracle attendu.
- **8/10 réponses strictement exactes** ; 10/10 actions de classification correctes ; 10/10 profils corrects ; 0/10 demande d'exécution.
- Écarts conservés, sans changement de note ni de modèle :
  - T08 : valeur générée `format YAML` contre `YAML` dans l'oracle ; même action `temporary`. Défaut de canonicalisation de valeur.
  - T10 : provenance `attributed` contre oracle `uncertain` sur « relevé non validé ». Ambiguïté sémantique à clarifier par des exemples véritablement indépendants, avant toute modification du classifieur.
- Dix sorties avec `finish_reason=stop`, aucune garde matérielle déclenchée selon les journaux et fichiers contrôlés. Le processus de banc s'est terminé avec code 0 ; cela ne signifie pas un score parfait.
- GPU revenus sans processus de calcul et ports isolés fermés à l'inspection ; services Core/Comm/Darme/Memory tunnel/Ollama actifs.
- Le corpus est de petite taille ; il n'apporte **aucune** estimation statistique de fiabilité générale.

## Actions recommandées (nouveaux lots uniquement)

1. Ajouter des scénarios adversariaux de provenance : incertitude personnelle, affirmation d'un tiers sans preuve, relevé non validé, rumeur répétée, correction ultérieure. Figer les oracles avant inférence.
2. Préciser le contrat de canonisation `value` (par exemple `YAML` versus `format YAML`) en distinguant un changement de présentation d'un changement sémantique.
3. Étendre l'interface d'observation à un vrai contrôleur authentifié sur VM de test, sans déclencher `commit` ni de modification des profils réels.
4. Si nécessaire, installer pytest dans un venv **jetable de test** (pas le runtime actif), puis rejouer les suites complètes Core et Memory.
5. Les lectures DCGM/NVLink **sous charge** ne sont pas incluses dans ce lot ; qualification séparée, avec autorisation et captation simultanée, sans modifier la permission du pilote.

## Preuves

- Source et tests publiés : `docs/research/2026-12-08-memory-shadow/`.
- Banc : `/srv/eidolon/work/veille-followup-20261207/memory-holdout-20261208/result.json`, `holdout-fixture.json`, `runs/holdout-qwen4-mtp2/`, journal de l'unité `eidolon-memory-holdout-20261208.service`.
- Test v5 original, preuves non modifiées : `/srv/eidolon/work/veille-followup-20261207/memory-strict-endurance-20261207/`.

**Décision :** conserver l'adaptateur en mode observation et la production inchangée. Aucune activation automatique sur la base de 8/10 cas nouveaux.
