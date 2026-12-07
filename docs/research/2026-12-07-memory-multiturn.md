# Mémoire multi-tours et filtrage du contexte — 7 décembre 2026

**Qualification multi-tours terminée ; endurance mixte de 30 minutes en cours.** Ce document sera actualisé avec son résultat. Aucun déploiement dans Core ou Memory Engine.

## Résultat qualifié avant endurance

Le candidat v5 passe **128/128 décisions**, **128/128 états simulés** et **128/128 contrôles de contexte** : 32 tours dans 10 séquences, répétés avec/sans historique et avec MTP0/MTP2. Le jeu précédent de36 cas passe également36/36 en MTP2. Ce sont164 réponses évaluées, pas164 situations indépendantes. Les13 tests unitaires de la politique pure passent.

La version v4 avait94/96 décisions exactes, mais96/96 états et contrôles de contexte corrects. Les deux écarts concernaient A2 sans historique : `replace` au lieu de `durable`, avec le même état final. Avec l'historique du bon profil, v4 passait déjà24/24 dans chaque mode MTP.

## Clarification du contrat

A2 fait suivre une consigne temporaire par un choix pour les prochaines conversations. Le contrat v4 ne précisait pas suffisamment si cela constitue une nouvelle préférence durable ou un remplacement.

V5 précise : si aucune préférence durable correspondante n'existe dans `records`, le passage temporaire→durable est classé `durable`, même avec « plutôt » ou « à la place ». Le remplacement explicite d'une préférence durable existante est `replace`. Une correction de fait confirmée reste `replace`, même sans enregistrement durable antérieur.

Une règle et deux exemples génériques ont été ajoutés ; les réponses attendues et les échecs v4 restent inchangés. Quatre nouvelles séquences de deux tours ont été figées avant les essais v5. Pas de correction automatique des réponses ni de règle fondée sur les IDs.

## Code et protocole

[context_policy.py](2026-12-07-memory-multiturn/context_policy.py) est un composant de recherche pur :
- Filtrage des enregistrements et de l'historique selon un principal et des étiquettes de propriété fournis par un contrôleur de confiance.
- Rejet d'une demande ou d'un historique dont le profil ne correspond pas à ce principal.
- Simulation dans un dictionnaire : seules les décisions directes admissibles modifient une clé explicitement fournie par le contrôleur. `execute=true`, profil incohérent, mutation non confirmée ou doublon sans la même source sont refusés.
- Les décisions temporaires, revues, citations et abstentions ne modifient pas l'état durable simulé.

Ce module **n'authentifie personne**, ne vérifie pas les droits d'un compte réel et n'appelle aucun stockage mémoire. Les clés et identifiants de source viennent du scénario de confiance, pas du modèle. Il n'est pas un adaptateur de production.

Les décisions réellement générées et leurs effets simulés sont réutilisés au tour suivant. Les réponses de l'oracle ne remplacent jamais l'historique ou l'état observé. Chaque profil possède une valeur sentinelle synthétique ; l'absence de celle de l'autre profil est vérifiée dans chaque requête. Les démonstrations figées sont distinctes de cet historique utilisateur.

Deux variantes : demande courante + état durable filtré ; même contenu + historique filtré du même profil. Les exemples couvrent temporaire/durable, correction, révocation, citation puis demande directe, doublon de provenance identique, et changement de profil. Ils ne constituent pas une couverture générale des anaphores, ambiguïtés ou longues conversations réelles.

## Configuration et résultats

Qwen4-35B-A3B UD-Q4_K_XL, upstream llama.cpp6606b17, deux V10016Go à200W, split1:1, contexte16384, FAON, KVf16, batch/ubatch2048, vision chargée, raisonnementOFF, température0, pénalité de présence0, seed42, cache de prompt désactivé.

| Profil v5 | Décisions | États | Contexte | Médiane |
| --- | ---: | ---: | ---: | ---: |
| v5-state-mtp0 | 32/32 | 32/32 | 32/32 | 1.420 s |
| v5-history-mtp0 | 32/32 | 32/32 | 32/32 | 1.464 s |
| v5-state-mtp2 | 32/32 | 32/32 | 32/32 | 1.338 s |
| v5-history-mtp2 | 32/32 | 32/32 | 32/32 | 1.385 s |

[Résultats v4](2026-12-07-memory-multiturn/summary.json) · [Résultats v5](2026-12-07-memory-multiturn/v5-summary.json) · [Non-régression36](2026-12-07-memory-multiturn/v5-single-summary.json) · [Tests unitaires](2026-12-07-memory-multiturn/unit-tests.txt).

## Endurance en cours — audit de format complémentaire

Une seule session serveur, FAON/MTP2 et grands lots, alterne images synthétiques, extraction d'un document d'environ12k tokens, génération de la liste0–79 et séquences mémoire avec historique/état simulé. Durée visée1800s après échauffement, arrêt sur première erreur de qualité ou garde-fou matériel. Aucun capteur de WALL-E utilisé.

Les répétitions vérifient la tenue du processus dans ce mélange ; elles n'élargissent pas le nombre de situations distinctes. Les compteurs et températures seront ajoutés à la clôture. Un audit indépendant distingue maintenant valeur correcte après extraction et JSON brut : les documents et deux familles d'images ajoutent des balises Markdown. Ces réponses sont correctes selon le protocole gelé, mais échouent au contrat JSON brut. Un essai séparé avec schémas de structure est préparé pour après l'endurance ; aucun score historique n'est réécrit. Les mesures de la prise concernent l'UPS partagé et ne sont pas attribuées au modèle seul.

## Provenance et limites

Base Memory `c5780c471c9f10c2c769373fa57869ebb2a3294b`, branche `research/veille-followup-2026-12-07`. Banc local : `/srv/eidolon/apps/benchmarks/memory-multiturn-20261207`. Sources exactes, corpus, manifestes de gel et preuves sont conservés. Les tests unitaires ciblent le nouveau code pur ; aucune réussite de toute la suite du dépôt n'est revendiquée.

Aucune mémoire réelle lue/écrite, aucun outil ou droit donné au modèle, aucun changement de modèle ou service de production. Les cas sont synthétiques et rédigés par l'assistant superviseur. Les contrôles OAuth de scopes/révocation et DCGM avancé restent hors de ce lot.


## Diagnostic préparé, non exécuté

Un diagnostic DCGM ponctuel administrateur est préparé après libération des GPU. Il utilise les paquets déjà vérifiés, un environnement isolé sans réseau et une capacité d'administration limitée à son processus. Il ne modifie pas RmProfilingAdminOnly, n'installe aucun paquet et ne crée aucun service permanent. Son résultat reste à mesurer.
