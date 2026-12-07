# Memory Engine v5 — validation et suite d'essais (7 décembre 2026)

**Recherche uniquement : aucun changement de production.** Autorisation utilisateur de poursuivre et d'intégrer les validations dans les branches de développement.

## Preuves d'origine réutilisées

- Campagne v5 : 128/128 décisions multi-tours correctes ; 36/36 non-régressions.
- Endurance mixte : 801/801 contenus corrects après extraction, mais seulement 646/801 JSON bruts conformes.
- Correctif de format exploratoire : 12/12 JSON stricts, sans endurance prolongée.
- DCGM : 10/10 lectures ponctuelles de profilage valides au repos avec privilèges temporaires ; aucune qualification en charge ni d'exporteur permanent.
- Source locale : `/srv/eidolon/apps/benchmarks/memory-multiturn-20261207/REPORT.md` et archive de preuves du 7 décembre.

## Adaptateur pur d'observation

`proposal_adapter.py` accepte seulement un contexte fourni par l'application de confiance et une classification au schéma strict :
- profil, conversation et source sont imposés par le contrôleur, non par le modèle ;
- aucune permission d'exécution ou écriture n'est transportée ;
- les demandes de correction / retrait exigent une cible déjà résolue, appartenant au profil et dotée d'une révision positive ;
- le résultat est obligatoirement `REVIEW_ONLY`, `effect_permitted=false`, `commit_callable=false`.

**Tests réels effectués :** 19/19 tests `test_proposal_adapter.py` réussis ; 13/13 tests du simulateur `test_context_policy.py` réussis sur l'hôte de banc. Analyse syntaxique réussie. Ces tests vérifient la logique pure, pas un raccordement réel à l'authentification, à la mémoire ou aux transactions.

## Campagne suivante réellement lancée

- Unité : `eidolon-memory-strict-endurance-20261207.service`.
- Dossier de travail : `/srv/eidolon/work/veille-followup-20261207/memory-strict-endurance-20261207`.
- Sources et jeux de tests copiés dans un nouvel espace, empreintes des 12 fichiers du gel v5 vérifiées.
- Durée cible : 30 min de charge, limite système `RuntimeMaxSec=2600` s, process sous utilisateur `toytoy`, gardes GPU de la campagne précédente.
- Modification expérimentale : `response_format=json_schema` pour image/document/liste et `json.loads` strict, sans assouplissement de l'oracle sémantique ; le schéma mémoire v5 reste inchangé.
- Au lancement : unité active, processus CUDA visible sur les deux V100. **Aucun score de cette nouvelle campagne n'est revendiqué à l'avance.**
- Vérifier `endurance-result.json` et les journaux `journalctl -u eidolon-memory-strict-endurance-20261207.service`. Le service peut se terminer plus tôt si l'une des gardes échoue.
- Ne pas réexécuter en place après échec : préserver traces et créer un nouveau lot avec nouvel identifiant.

## Etapes supplémentaires, séquentielles, après rapport

1. Vérifier `complete=true`, durée effectivement >= 1800 s, totalité des sorties strictes et exactes, raisons d'arrêt et absence d'erreur ECC/Xid/limite thermique.
2. En cas d'échec, établir la cause réelle sans modifier la campagne déjà démarrée.
3. Développer séparément un branchement en observation sur **authentification réelle Core**, sans appeler `commit`. Tester le changement de liaison, les collisions de versions, le rejeu, la révocation et les sources d'autres profils.
4. Qualifier les compteurs DCGM NVLink TX/RX sous charge lors d'un **autre** test autorisé, jamais simultanément à l'endurance en cours.
5. Contrôler les scopes OAuth et la révocation des jetons MCP sur le LIVA avec identité de test ; aucune collecte de secret réel.
6. Revoir humainement les résultats et le rollback avant une éventuelle intégration applicative ou activation.

**Aucune fusion vers `main` ni vers `refactor/architecture-v1` et aucune modification du stockage mémoire réel n'ont été effectuées.**
