# Mémoire multi-tours, endurance et sorties structurées — 7 décembre 2026

**Lot terminé, sans déploiement.** Le contrat mémoire v5 passe les 128 décisions multi-tours et les 36 cas de non-régression. L'endurance mixte atteint **1 800,303 secondes et 801/801 résultats sémantiques exacts**. Un défaut de format JSON a été distingué puis corrigé dans un essai séparé de 12 cas. Les compteurs DCGM avancés sont accessibles lors d'un diagnostic administrateur ponctuel au repos.

## Qualification mémoire

32 tours dans 10 séquences sont rejoués dans quatre configurations : avec/sans historique, MTP0/MTP2. Les **128 décisions, 128 états simulés et 128 contrôles de contexte passent**, sans rejet de l'applicateur. Ce ne sont pas 128 situations indépendantes. Les 36 cas précédents passent également en MTP2. Les **13 tests unitaires** du nouveau composant pur passent.

| Profil v5 | Décisions | États | Contexte | Médiane par requête |
| --- | ---: | ---: | ---: | ---: |
| État filtré, MTP0 | 32/32 | 32/32 | 32/32 | 1,420 s |
| Historique filtré, MTP0 | 32/32 | 32/32 | 32/32 | 1,464 s |
| État filtré, MTP2 | 32/32 | 32/32 | 32/32 | 1,338 s |
| Historique filtré, MTP2 | 32/32 | 32/32 | 32/32 | 1,385 s |

MTP2 réduit ici la médiane d'environ 5–6 % dans les deux comparaisons appariées. Ces petits essais ne démontrent pas un gain universel.

### Écart v4 conservé et clarification v5

V4 obtenait **94/96 décisions exactes**, mais 96/96 états et contrôles de contexte corrects. Les deux écarts étaient le tour A2 sans historique : `replace` au lieu de `durable`, avec la bonne valeur et le même état final. Avec l'historique du bon profil, v4 passait déjà 24/24 dans chaque mode MTP.

A2 suit une consigne temporaire par un choix pour les prochaines conversations. V5 précise que, sans préférence durable correspondante dans `records`, cette transition est `durable`, même avec « plutôt » ou « à la place ». Une préférence durable existante explicitement remplacée relève de `replace`. Une correction de fait présentée comme vérifiée reste `replace`, même sans enregistrement durable antérieur.

Une règle et deux exemples génériques ont été ajoutés. Les attendus et les échecs v4 restent inchangés. Quatre nouvelles séquences de deux tours ont été figées avant les essais v5. Aucun post-traitement correcteur ni règle fondée sur les IDs.

### Portée du code

[context_policy.py](2026-12-07-memory-multiturn/context_policy.py) filtre les enregistrements et l'historique à partir d'un principal fourni par un contrôleur de confiance. Les décisions réellement générées et l'état réellement simulé alimentent le tour suivant : l'oracle ne les remplace jamais.

Le simulateur refuse notamment un profil incohérent, `execute=true`, une mutation sans l'étiquette `asserted` requise et un doublon non établi par sa provenance. Cette étiquette ne vérifie pas la vérité d'un fait. Les clés et identifiants de source viennent du contrôleur, pas du modèle. Chaque profil possède une sentinelle synthétique ; l'absence de celle de l'autre profil est vérifiée dans les requêtes. Les démonstrations figées sont distinctes de l'historique utilisateur.

Ce composant **n'authentifie personne**, ne vérifie pas les droits d'un compte réel, ne gère pas les révisions d'une vraie mémoire et n'appelle aucun stockage. La révocation retire une préférence du dictionnaire simulé ; elle ne qualifie pas un effacement dans les index, journaux ou sauvegardes. Les tests couvrent des formulations explicites, pas la robustesse générale aux anaphores, ambiguïtés et longues conversations réelles.

## Endurance mixte de 30 minutes

Une seule session alterne 10 images synthétiques, un document de **12 285 tokens d'entrée**, la liste 0–79 et les séquences mémoire avec historique/état simulé. **129 cycles, 801 requêtes évaluées**, après échauffement. Arrêt prévu sur première erreur selon le protocole gelé ou sur garde-fou matériel.

| Tâche | Valeur exacte après extraction | JSON brut valide | Médiane par requête |
| --- | ---: | ---: | ---: |
| Vision | 129/129 | 103/129 | 0,697 s |
| Document long | 129/129 | 0/129 | 5,789 s |
| Liste numérique | 129/129 | 129/129 | 2,849 s |
| Mémoire multi-tours | 414/414 | 414/414 | 1,415 s |
| **Total** | **801/801** | **646/801** | — |

**155 sorties sont entourées de balises Markdown** : les 129 documents et 26 réponses de deux familles d'images. Le validateur initial extrait le JSON et accepte ces sorties. L'audit indépendant les distingue du JSON brut, vérifie aussi l'égalité typée par JSON canonique et confirme 801 valeurs exactes. Toutes les réponses se terminent avec `finish_reason=stop`.

Les répétitions vérifient la tenue du processus dans ce mélange ; elles n'élargissent pas le nombre de situations distinctes. Les médianes de document du premier et dernier tiers sont 5,783 et 5,790 s ; celles de la liste 2,844 et 2,850 s. Cela ne montre pas de dérive marquée sur ce test, sans constituer une étude statistique de performance.

### Correctif de format, essai séparé

Le paramètre `response_format=json_schema` impose la structure demandée pour les 10 images, le document et la liste : **12/12 JSON bruts valides, valeurs exactes et arrêts normaux**. Les schémas contiennent les types, clés et alternatives déjà annoncées dans les consignes ; aucune constante de réponse attendue n'y est injectée.

Il s'agit des mêmes tâches rejouées après identification du défaut, pas d'un nouveau corpus sémantique indépendant. **Ce profil avec schémas supplémentaires n'a pas subi une seconde endurance de 30 minutes.** Le schéma mémoire était déjà actif pendant l'endurance initiale.

## Configuration et matériel

Qwen4-35B-A3B UD-Q4_K_XL, upstream llama.cpp `6606b17`, deux V100 16 Go à **200 W chacune**, split 1:1, contexte 16 384, FA ON, KV f16, batch/ubatch 2 048, vision chargée, raisonnement OFF, température 0, pénalité de présence 0, seed 42, cache de prompt désactivé. MTP2 pour l'endurance et le correctif JSON. GTX 1060 exclue.

Sur les 1 584 échantillons de la session d'endurance :
- GPU maximum : **34 / 31 °C** ; HBM maximum : **34 / 34 °C**.
- CPU Tdie maximum : **40 °C**.
- Aucune nouvelle erreur ECC, aucun ralentissement thermique, aucun changement de plafond de puissance, aucun déclenchement de garde.
- VRAM maximale : environ **13 637 / 14 411 Mio**.

Les mesures de la prise concernent l'UPS partagé ; elles ne sont pas attribuées au modèle seul. Ces températures concernent ce mélange à 200 W par carte, pas un stress maximal à 300 W.

## DCGM : lecture avancée ponctuelle qualifiée au repos

Le précédent essai sans privilège refusait les lectures avancées. Le pilote conserve `RmProfilingAdminOnly: 1`. Les paquets officiels DCGM 4.8.0-2 déjà téléchargés ont été vérifiés par SHA256 puis extraits dans un répertoire temporaire privé ; aucune installation système.

Le diagnostic utilise temporairement `CAP_SYS_ADMIN`, des espaces de noms séparés, aucun réseau, des montages de lecture et seulement les deux périphériques V100 plus `nvidiactl`. Ce n'est pas une VM. Aucun changement de permission globale, aucun service permanent.

Premier essai : chargement impossible depuis `/run`, monté `noexec`. L'essai v2 déplace uniquement les fichiers temporaires vers un répertoire privé sous `/var/tmp`, sans changer les options de montage. Les deux essais et la correction sont conservés.

| Champ DCGM | Lecture sur les deux V100 |
| --- | --- |
| 1002 — SM utilisation | 2/2 valides |
| 1004 — Tensor utilisation | 2/2 valides |
| 1005 — DRAM utilisation | 2/2 valides |
| 1011 — NVLink TX, octets/s | 2/2 valides |
| 1012 — NVLink RX, octets/s | 2/2 valides |

Ces **10/10 lectures** sont valides et proches de zéro au repos. Elles établissent l'accessibilité des compteurs dans ce mode, pas leur calibration en charge ni la qualification d'un exporteur permanent. Le mode sans privilège reste restreint. Référence technique : [NVIDIA, permissions des compteurs](https://developer.nvidia.com/ERR_NVGPUCTRPERM).

## Clôture et reprise

Contrôle final à **18 h 28, heure de Paris** : GPU sans processus de calcul, ports de test 18084/18085 fermés, sept services habituels contrôlés actifs, aucune nouvelle ligne d'erreur matérielle dans le journal noyau, aucun répertoire temporaire DCGM restant. Restrictions du pilote et plafonds 200 W conservés. Eidolon-OS reste allumé ; WALL-E reste éteint.

Ce lot représente **1 073 réponses évaluées + 10 échauffements**, répartis sur 11 sessions d'inférence, ainsi que 13 tests unitaires et les diagnostics DCGM séparés. Aucune mémoire réelle lue/écrite, aucun outil ou droit donné au modèle, aucun changement de modèle ou service de production. Les scénarios et correctifs sont supervisés ; ce n'est pas une démonstration d'autonomie de l'agent Core.

Sources et résultats :
- [Qualification v4](2026-12-07-memory-multiturn/summary.json), [v5](2026-12-07-memory-multiturn/v5-summary.json), [non-régression 36](2026-12-07-memory-multiturn/v5-single-summary.json).
- [Endurance](2026-12-07-memory-multiturn/endurance-result.json), [audit de format](2026-12-07-memory-multiturn/endurance-audit.json), [schémas stricts](2026-12-07-memory-multiturn/strict-output-result.json).
- [DCGM](2026-12-07-memory-multiturn/dcgm-summary.json), [état final](2026-12-07-memory-multiturn/final-health.json), [archive et empreinte](2026-12-07-memory-multiturn/proof-archive.json).
- [Étude du raccordement au runtime](2026-12-07-memory-multiturn/runtime-integration-study.md).

Banc local : `/srv/eidolon/apps/benchmarks/memory-multiturn-20261207`. Archive : `Eidolon-Memoire-multitours-2026-12-07-preuves.tar.xz`, avec manifeste SHA256 par fichier. Les poids ne sont pas inclus ; leur provenance et leurs empreintes sont conservées. Ne pas relancer les scripts dans ces dossiers de résultats : créer un nouveau lot avec de nouveaux chemins.

La prochaine étape est un adaptateur de propositions utilisant les identités authentifiées, cibles et révisions du runtime existant, d'abord en observation. Les contrôles OAuth scopes/révocation du MCP LIVA restent à qualifier séparément ; l'accès disponible ne permet pas de lire son déploiement Docker actuel. Après un futur réveil, attendre 1–2 minutes.
