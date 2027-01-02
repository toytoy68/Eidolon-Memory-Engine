# Rappel mémoire — optimisation du 1 janvier 2027

Demande directe toytoy : réduire les 7,8–9,1 secondes observées depuis Core.
Base déployée et expérimentale : `c50446e781265e0033b31f57d95b46e52135cf1c`.

## Diagnostic et correction

Profilage dans un processus isolé avec les mêmes modèles et sources : 100 candidats, environ 7,1 s de CrossEncoder CPU sur 7,8–8,0 s de rappel complet. Deux threads étaient fixés en dur ; la VM dispose de huit vCPU. À huit threads, le classement seul prend 2,2–2,4 s sur les deux premières sondes, contre 6,9–7,1 s à deux threads, avec les mêmes cinq premiers résultats.

Le bridge accepte désormais `--reranker-threads` (défaut conservé à 2, plage 1–32) et `--reranker-score-cache` (défaut 512, plage 0–4096, 0 désactive). Production configurée à 8 threads / 512 scores après essais. Les poids FP32, 100 candidats, batch 8, longueur maximale 512 et règles de sélection sont inchangés.

Le cache LRU ne retient que des paires d'empreintes requête/extrait et un score fini, pour une instance fixe du modèle. La recherche canonique, les droits du profil, le statut temporel, les exclusions et la fraîcheur d'index sont recalculés à chaque rappel. Aucun cache de réponse ou de corpus ; aucune invalidation fondée sur un délai arbitraire. Le redémarrage vide le cache. Une modification de texte ou requête change la clé. Un modèle remplacé exige une nouvelle instance.

## Comparaison sur la VM

Six requêtes fixes, corpus existant en lecture seule ; même timestamp pour comparer les résultats. Les cinq identités, révisions, extraits, références et provenances, ainsi que l'état d'index, sont identiques dans les six cas. Empreinte des sources Markdown inchangée. Ceci mesure une absence de régression sur ce petit échantillon, pas une preuve générale de pertinence.

| Cas | Avant (2 threads) | Après (8 threads) | Même recherche répétée |
| --- | ---: | ---: | ---: |
| Salutation | 9,3258 s | 2,9738 s | 0,3904 s |
| Présentation | 7,9292 s | 2,7798 s | 0,3537 s |
| Matériel | 7,3943 s | 2,6587 s | 0,3818 s |
| Sauvegardes | 7,0884 s | 2,5402 s | 0,3798 s |
| Darme | 7,5870 s | 2,7151 s | 0,3776 s |
| Benchmark absent | 8,5983 s | 2,9377 s | 0,3750 s |

## Vérification après déploiement

Six requêtes HTTP depuis Core (trois nouvelles et leurs répétitions), via la liaison existante et le profil authentifié : toutes réussies, cinq résultats, `INDEX_SNAPSHOT_MATCH`.

- Nouvelles recherches : 2,8987 / 3,0012 / 2,9167 s.
- Répétitions : 0,3657 / 0,3833 / 0,3530 s.
- Service mémoire actif, service Core inchangé ; aucun nouvel installateur Windows.

Tests locaux ciblés : **51 réussis, 2 ignorés, 8 sous-tests réussis** (les cas Qdrant optionnels ignorés localement sont distincts du comparatif réel ci-dessus). Sur la VM : **10 tests unittest réussis**. Un test spécifique réchauffe le cache puis modifie, réfute et supprime la source : aucune ancienne réponse ne réapparaît. Tests des bornes, LRU, doublons, changement de requête, erreurs de score et désactivation du cache.

## Exploitation et limites

Sauvegarde du bridge précédent et reçu des empreintes conservés sur la VM dans le dossier du lot ; configuration ajoutée dans un drop-in systemd dédié. Retour arrière : arrêter le bridge, restaurer le fichier sauvegardé, retirer le nouveau module et le drop-in, recharger systemd puis redémarrer. Les sources et index ne sont jamais reconstruits par cette opération.

Les huit threads augmentent le parallélisme CPU pendant le classement ; le bridge continue de sérialiser ses rappels. Mesures faites hors concurrence lourde. Le temps de génération du LLM reste à ajouter ; son chargement initial et l'absence de streaming dans le client ne sont pas corrigés par ce lot.
