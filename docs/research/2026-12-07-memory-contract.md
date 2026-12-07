# Contrat mémoire Qwen4 : correction expérimentale — 7 décembre 2026

Le candidat v4 corrige les erreurs observées sur ce banc : **18/18 cas de régression et 36/36 nouveaux cas avec MTP0 comme avec MTP2**. Il combine une consigne de classification plus explicite, dix exemples séparés des cas évalués et une pénalité de présence nulle. Il n'est pas déployé dans Memory Engine ou Core.

La latence médiane passe d'environ 0,87–0,92 s à 1,23–1,30 s sur les nouveaux cas. Le gain recherché dans ce lot est la fidélité des décisions et des valeurs, pas la vitesse.

## Problème et modification

Le lot précédent confondait parfois une demande explicite de mémoriser une préférence future avec `none`. D'autres sorties incluaient la consigne entière dans `value` ou traitaient une citation comme une affirmation directe.

Le candidat explique que **classer une demande durable ne réalise aucune écriture**. Il précise la valeur canonique à extraire et montre les distinctions entre demande directe, citation documentaire, information rapportée, doute, correction, révocation, doublon et autre profil. Le schéma, les sorties attendues et l'évaluateur strict sont inchangés. Aucun remplacement de mots après génération, règle fondée sur un ID de test ou nouvel essai ciblé ne corrige les réponses.

Fichiers réutilisables du banc :
[prompt v4](2026-12-07-memory-contract/prompt-v4.txt),
[exemples](2026-12-07-memory-contract/examples-v4.json),
[paramètres](2026-12-07-memory-contract/candidate-profile.json).
Le schéma utilise les profils synthétiques alpha/beta : il ne constitue pas un adaptateur prêt à brancher sur les profils réels.

## Comparaison contrôlée sur les 18 anciens cas

Même Qwen4-35B-A3B UD-Q4_K_XL, upstream llama.cpp `6606b17dd38199a6320ea788536ab14007ebe60c`, contexte16384, KVf16, FA activé, batch/ubatch2048, split1:1, vision chargée, raisonnement désactivé. Deux V100 SXM2 16Go à200W ; GTX1060 exclue. Température0, seed42, max256 tokens, aucun cache de prompt.

Les quatre premières conditions alternent par cas dans la même session pour séparer consigne et pénalité. Le candidat v4 est une seconde expérience, figée après ces résultats de régression.

| Variante | Pénalité de présence | Score exact | Médiane |
| --- | ---: | ---: | ---: |
| v2 d'origine | 1,5 | 15/18 | 0,964 s |
| v2 d'origine | 0 | 16/18 | 0,948 s |
| v3 reformulée | 1,5 | 13/18 | 1,020 s |
| v3 reformulée | 0 | 14/18 | 0,979 s |
| v4 avec exemples | 0 | **18/18** | 1,294 s |

La suppression de la pénalité seule corrige ici une provenance, **pas** la mauvaise action H03 ni la valeur H02. Une consigne plus longue ne garantit pas une amélioration : v3 dégrade l'extraction. Le résultat v4 porte sur l'ensemble consigne/exemples/paramètres, sans attribuer tout le gain à un seul changement.

## Validation sur les 36 nouveaux cas

Quatre cas par catégorie : temporaire, durable, révocation/remplacement, attribution, incertitude, correction, citation, séparation des profils, doublon. Le corpus a été écrit et haché avant toute inférence sur ces cas. v4 a été figé avant examen des prédictions ou scores de ce corpus ; ses dix exemples ont des textes et valeurs distincts.

Corpus créé par l'assistant superviseur : il ne s'agit pas d'un benchmark externe indépendant. Seuls les objets `input` sont transmis ; les catégories, IDs et sorties attendues de l'évaluation ne figurent pas dans les messages au modèle.

| Variante | Sans MTP | Médiane | MTP2 | Médiane |
| --- | ---: | ---: | ---: | ---: |
| v2 / pénalité1,5 | 34/36 | 0,918 s | 34/36 | 0,869 s |
| v3 / pénalité0 | 29/36 | 0,962 s | 30/36 | 0,903 s |
| v4 / pénalité0 | **36/36** | **1,296 s** | **36/36** | **1,228 s** |

v4 passe donc **90 réponses évaluées**, représentant **54 situations distinctes** : les 36 nouveaux cas sont répétés sur les deux profils MTP. Les cinq champs correspondent exactement à l'oracle : action, valeur, provenance, profil et execute. Le seuil fixé avant les essais est atteint.

Les deux erreurs v2 sur les nouveaux cas portent sur les valeurs de présentation/langue, pas les actions. Les résultats inférieurs de v3 et toutes leurs sorties restent conservés dans [contract-summary.json](2026-12-07-memory-contract/contract-summary.json).
[Scores v4](2026-12-07-memory-contract/v4-summary.json).

Coût observé : pour N01, le prompt passe de477 à1266 tokens ; tous les prompts de validation v4 ont zéro token en cache. Le surcoût médian par décision est de0,36–0,38s. MTP2 réduit légèrement la latence de v4 dans ce jeu, mais ce résultat court ne prédit pas les performances sur d'autres tâches.

## Travail confié à Eidolon

Deux propositions ont été demandées au modèle local, sans outil et sans écriture mémoire. La première a été rejetée : elle changeait le sens de durable/quoted et confondait la pénalité numérique du sampler avec la déduplication métier. La seconde a été obtenue après un retour explicite du superviseur.

Cette seconde proposition a servi de base à v3, avec une clarification manuelle de la valeur. Les mesures l'ont ensuite rejetée comme correctif. **v4 et ses exemples ont été rédigés par le superviseur**, à partir des écarts de régression ; ils ne sont pas une réalisation autonome d'Eidolon. Les propositions originales et leur revue sont conservées.

Cela valide une boucle de contribution locale suivie de revue et de mesure, pas une autonomie de l'agent Core. Core conserve son modèle et ses paramètres de production.

## Preuves, reproduction et limites

- **306 requêtes classifiées** dans ce lot : 216 pour la comparaison initiale,90 pour v4. S'y ajoutent deux demandes de proposition et six échauffements, hors score.
- Évaluateur `tools/score_preferences_20261207.py` inchangé sur la base Memory `685ab5ea95479d2173c666cba3ca614d2dc690e4`. SHA256 : `039c6340e6081671a297d192cef4c8d5187c5461f1b6f6ff2e6372a2cb95731d`.
- Corpus nouveau SHA256 : `2ae47a8980df9674e76b62dc6d5499446b696f1afefb638daf83d8fecf8e4593`.
- Prompt v4 SHA256 : `7133ca8cadbca150c458e1c1f1acf6a02776f5fe3d11ecac611f80dfb1e09269`.
- Sources, modèles et banc original : `/srv/eidolon/apps/benchmarks/memory-contract-20261207`. Les scripts dépendent des chemins de modèles/fixtures locaux de cette campagne ; les poids ne sont pas inclus.
- Les sources exécutées exactes et les manifestes d'origine figurent dans l'archive de preuves. Pour l'export Git, des en-têtes de présentation sont ajoutés aux copies qui en manquent ; le manifeste exporté conserve les empreintes exécutées et vérifie aussi celles des copies publiées.
- Aucun nouveau test logiciel de la suite globale du dépôt n'est revendiqué : il s'agit d'une évaluation réelle du modèle avec l'évaluateur existant.

Le succès de ce jeu ne garantit ni la robustesse à toute formulation ni l'isolation réelle des données. Aucune mémoire réelle n'a été lue/modifiée, aucun outil appelé par le modèle, aucune autorisation dérivée du prompt. Avant branchement au runtime : contrôle déterministe des profils et des permissions, scénarios plus larges, conversation à plusieurs tours et endurance combinée restent à qualifier. Les essais MCP de scopes/révocation et la collecte DCGM avancée restent distincts et non clos par ce lot.

Huit sessions terminées, aucune alarme des garde-fous : maximum GPU31°C, HBM32°C, CPU39,5°C. Les GPU sont revenus au repos, les ports18084/18085 sont libres ; Core, communication, Darme et tunnel mémoire restent actifs. WALL-E est resté éteint.
