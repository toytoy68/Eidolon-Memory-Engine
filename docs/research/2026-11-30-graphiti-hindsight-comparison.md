# Memory Engine — plan comparatif Graphiti/Relate et Hindsight

**30 novembre 2026 · Analyse statique uniquement · Aucun changement d'index, service ou corpus réel**

## Principes

Le Memory Engine existant est la **référence**, ses archives/corpus sont hors périmètre de cette campagne. Toutes les alternatives sont exécutées sur jeux synthétiques, isolés, en versions figées, avec embeddings et modèles strictement locaux.

Comparer séparément :
1. moteur Memory Engine actuel ;
2. Graphiti 0.32.1 avec Relate ;
3. Graphiti 0.32.1 avec FalkorDB, si pris en charge dans l'environnement de test ;
4. Hindsight 1.3.0 avec et sans reranking.

Ne pas prétendre que les fonctionnalités de version suffisent à confirmer la compatibilité Python, Docker, pilotes ou réseau.

## Mesures

- F1/rappel/precision@k et fidélité des citations sur **30 questions et documents synthétiques versionnés** ;
- insertion, révision, suppression, contradiction et temporalité : comptage d'erreurs explicites ;
- latence P50/P95/P99, CPU, RSS, stockage disque, durée d'indexation ;
- comportement après redémarrage, corruption partielle, interruption au milieu d'un lot ;
- absence de connexions externes, télémétrie désactivée ;
- coût de maintenance : services supplémentaires, migrations, sauvegardes, upgrades.

Définir à l'avance seuils d'acceptation et répétitions (au moins 3). Les mêmes prompts, paramètres et critères de correction doivent être utilisés sur toutes les solutions.

## Isolation multi-profils — Graphiti

**Ne pas confondre `group_id` et authentification/autorisation.**

Tests :
- profil A lit UUID créé par profil B (refus) ;
- requêtes par identifiant, par recherche et traversée de graphe avec `group_id` absent, forgé ou malformé ;
- deux imports concurrents dans groupes différents, sans contaminations croisées ;
- révocation/désactivation de profil et sauvegarde/restauration ;
- dérivation du groupe depuis l'identité authentifiée côté serveur : ne jamais accepter un ID de groupe librement fourni par le LLM.

## Ingestion documentaire — Hindsight

PDF / DOCX / CSV artificiels : texte français, tableaux, répétitions, dates contradictoires, OCR impossible/non texte, documents volumineux, liens croisés et variations de nom. Pas d'archives personnelles avant preuve de confidentialité.

Comparer extraction, références page/ligne, traitement des erreurs, rerank ON/OFF et déduplication. Documenter limites des parseurs plutôt que masquer les documents perdus.

## Résultat attendu

Un tableau chiffré avec empreintes des corpus, commits et paramètres, puis décision :
- conserver le moteur actuel ;
- ajouter un index expérimental indépendant ;
- ou proposer intégration si bénéfice **reproductible** et risque acceptable.

Ne pas fusionner des index expérimentaux dans la source de vérité. Ne pas déployer sans accord.

Références : https://github.com/getzep/graphiti/releases/tag/v0.32.1 ; https://github.com/vectorize-io/hindsight/releases/tag/v1.3.0
