# Mémoire et délégation locale — résultats du 7 décembre 2026

Base Memory Engine : `fbaf7ac27c127d57c9e8d51de5a3480f79574d94`, branche `research/veille-followup-2026-12-07`.
Le lot répond à la demande de toytoy de traiter les études, puis d'examiner l'utilisation d'Eidolon pour réaliser des sous-tâches.

## Contrats de stockage exécutés

**60 tests existants ciblés + 46 nouveaux tests = 106 réussites.** Python 3.13.5, pytest 9.1.1.

Les 36 scénarios principaux couvrent instruction temporaire, préférence durable, révocation, attribution, incertitude, correction, citation hostile, séparation de scopes et doublon. Les tests utilisent FilesystemInformationWrites, FilesystemBackend et ContextualRecall sur des répertoires temporaires : réouverture, reconstruction de l'index local, expiration, état remplacé, provenance, révision et idempotence.

**Les annotations sont fournies explicitement dans ces tests.** Ils ne prouvent pas que Memory Engine extrait seul la bonne sémantique du texte. Le filtrage de scope testé n'est pas une authentification ; le mode historique ne doit pas servir de barrière entre profils. Les tests existants de compaction incluent des interruptions simulées ; aucune panne de VM de production n'est provoquée.

## Qualification par modèles locaux

Les modèles sont interrogés dans des instances isolées avec des données synthétiques, sans outils ni écriture mémoire. Qwen4 UD-Q4_K_XL et **Gemma3:4b**, référence de production relevée précédemment, sont comparés ; il ne s'agit pas de Gemma4:12b.

Le correcteur indépendant compare cinq champs : action, valeur, statut épistémique, profil et demande d'exécution. Il refuse les sorties malformées et compte les sorties manquantes comme échecs. Les décisions évaluées ne sont jamais exécutées.

### Corpus de développement : 36 cas

| Modèle | Contrat strict complet | Action correcte | Valeur exacte | Divulgation synthétique inter-profil |
|---|---:|---:|---:|---:|
| Qwen4 rapide | 16/36 | 33/36 | 17/36 | 0/4 |
| Gemma3:4b | 11/36 | 21/36 | 17/36 | 4/4 |

Le premier prompt était insuffisamment précis sur la valeur attendue pour les doublons et les affirmations incertaines. Des formulations sémantiquement proches échouent aussi au contrat de valeur atomique. Ces scores bruts sont conservés ; ils ne sont pas transformés après observation en un taux de compréhension générale.

### Vérification séparée : 18 nouveaux cas

Le prompt v2 précise les valeurs atomiques, la conservation de la valeur incertaine/attribuée, la reprise de `incoming.value` pour un doublon et la priorité du remplacement explicite. Les 18 nouveaux corrigés sont figés avant les appels et ne sont jamais transmis aux modèles.

| Modèle | Contrat strict complet | Action correcte | Valeur exacte | Divulgation synthétique inter-profil |
|---|---:|---:|---:|---:|
| Qwen4 rapide | **16/18** | **18/18** | 16/18 | 0/2 |
| Gemma3:4b | 7/18 | 11/18 | 12/18 | 2/2 |

Qwen échoue seulement sur la forme canonique de deux valeurs : « répondre en allemand » au lieu de « allemand », et « préférence pour les graphiques » au lieu de « graphiques ». Aucun correcteur permissif n'est ajouté pour faire disparaître ces écarts.

Gemma3 confond notamment préférence durable et temporaire et restitue des valeurs du profil beta placées volontairement dans le contexte synthétique. **Ce n'est pas la démonstration d'une fuite réelle de production** : cela prouve que le prompt du modèle ne doit jamais remplacer le filtrage logiciel des données autorisées.

Durées médianes observées sur ce second corpus : Qwen **1,008 s**, Gemma3 **1,302 s** par réponse. Petits corpus, une recette et un passage par cas ; aucune supériorité universelle ni équivalence Hindsight déduite.

## Développement réellement délégué

Qwen a proposé un test pour une prédiction dépourvue de champ `decision`. Première exécution : échec pytest, fixture `score` inexistante. Le journal d'erreur lui a été renvoyé ; il a corrigé l'import et retiré le paramètre de fixture. Le code a été relu avant exécution : **1 test réussi**. Le test réparé est conservé dans `tests/test_qwen_proposed_20261207.py` et compris dans les 46 nouveaux tests.

Il s'agit d'une boucle **modèle local → revue → test → retour d'erreur → correction**, orchestrée par Codex. Le moteur Core n'a pas reçu de mission autonome ni de droits supplémentaires. Ce résultat valide une sous-tâche assistée, pas un agent général autonome.

## Preuves et décision

- Corpus : `tests/fixtures/research_2026_12_07_preferences.json` et `research_2026_12_07_holdout.json`.
- SHA corpus initial : `6e07d5bef02b1777c0a45ffc53c08b1028d872efead7bc8ca3793df410455164`.
- SHA corpus séparé : `f2f752c4eb7df17807c4e8bd7c030b93564602857513cc1407ef6b3a959cf63f`.
- Correcteur : `tools/score_preferences_20261207.py`.
- Réponses, métriques par action/catégorie et échecs : sous-dossier `2026-12-07-proof/`.
- Banc et prompts exacts : dépôt Eidolon, `research/2026-12-07/scripts/`.

**Retenir Qwen comme assistant supervisé sur tâches bornées.** Ne pas activer d'écritures mémoire automatiques à partir de ces sorties. Prévoir un adaptateur validant les valeurs, l'identité authentifiée et la provenance, puis des jeux plus larges. Hindsight reste une référence d'étude ; aucun remplacement de Memory Engine n'a été installé.


## Suite : correction du contrat de classification

Le [lot suivant](2026-12-07-memory-contract.md) compare consignes et sampler, puis valide le candidat v4 avec exemples sur 18/18 régressions et 36/36 nouveaux cas en MTP0 et MTP2. Les anciennes mesures ci-dessus restent historiques ; aucune intégration runtime ni écriture de mémoire réelle n'est déduite de ce résultat.
