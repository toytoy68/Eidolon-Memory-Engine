# Passage du banc mémoire au runtime — étude du 7 décembre 2026

Statut : étude de raccordement, **non implémentée et non déployée**. Le candidat v5 classe des intentions dans un simulateur. Son score ne constitue pas un droit d'écriture.

## Points de raccordement réellement présents

Code examiné : Memory Engine `c5780c471c9f10c2c769373fa57869ebb2a3294b` et Core `b56b44132b695184e618f76925965495d66a0a00`. Les checkouts étaient propres.

- [ConversationAPI._client](https://github.com/toytoy68/Eidolon-Bootstrap-Framework/blob/b56b44132b695184e618f76925965495d66a0a00/eidolon-core/src/eidolon_core/conversation_api.py) authentifie le credential appairé ; le client et l'acteur viennent de ce credential, pas du corps de requête. Le jeton de lecture est explicitement refusé pour cette API.
- [BetaRuntime.profile / recall_for](https://github.com/toytoy68/Eidolon-Bootstrap-Framework/blob/b56b44132b695184e618f76925965495d66a0a00/eidolon-core/src/eidolon_core/beta_runtime.py) lie un client à un profil configuré. Le rappel appelle le pont avec le jeton et le port de ce profil et contrôle le profil attendu.
- Dans le même fichier, `preview` conserve une proposition et son empreinte ; `commit` vérifie le client et l'empreinte approuvée. Le chemin `remember` attend un reçu de création `remember-<request_id>`, révision 1. Il ne faut donc pas traiter ce chemin comme un service générique de modification ou suppression.
- [memory-policy-v0.1.md](https://github.com/toytoy68/Eidolon-Memory-Engine/blob/c5780c471c9f10c2c769373fa57869ebb2a3294b/schemas/memory-policy-v0.1.md) distingue planification et exécution. Une mise à jour exige une identité cible et sa révision ; une cible incertaine relève de REVIEW. Le statut épistémique n'est pas promu par le rôle de la source.
- [core/routing/policy.py](https://github.com/toytoy68/Eidolon-Memory-Engine/blob/c5780c471c9f10c2c769373fa57869ebb2a3294b/core/routing/policy.py) produit des plans purs. Le routeur CLI historique `services/memory-router/memory_router.py` est une autre interface de planification ; son nom ne signifie pas qu'il applique le contrat expérimental Qwen.

Ces observations portent sur le code versionné examiné ; elles ne prouvent pas que toutes les configurations déployées utilisent ces chemins.

## Correspondance à préserver

| Décision Qwen | Proposition possible | Condition avant un effet réel |
| --- | --- | --- |
| temporary | Contexte de conversation borné | Aucun enregistrement durable implicite |
| durable | Candidat de création | Profil authentifié, provenance, qualification et validation du parcours existant |
| replace | Proposition de correction | Identité cible et révision vérifiées ; conflit de révision refusé |
| revoke | Demande de retrait de préférence | Portée explicite et plan de retrait ; ce n'est pas un effacement physique complet |
| review | Élément à examiner | Aucun changement durable automatique |
| none / abstain | Aucune mutation | Conserver la distinction citation / information inconnue |
| noop | Doublon établi | Même identité de source et même contenu, dans le profil autorisé |

La clé `key` et `source_id` du simulateur sont fournis par des fixtures de confiance. Ils ne résolvent pas le choix d'une vraie mémoire, sa propriété, sa révision ou la provenance d'un message réseau. Le champ `execute=false` borne le contrat du modèle ; il n'est pas à lui seul un mécanisme d'autorisation.

## Lot suivant proposé

1. **Adaptateur pur de propositions.** Consommer la décision structurée et un contexte établi par le serveur. Conserver la décision originale, le texte source, le profil authentifié, la version du classifieur et les références disponibles. Ne pas convertir `asserted` en fait confirmé.
2. **Raccordement en mode observation.** Réutiliser l'identité authentifiée et le rappel déjà filtré. Comparer les propositions à une annotation humaine ; aucune invocation automatique de `commit`. Le modèle ne choisit ni jeton, ni port, ni profil destinataire.
3. **Cibles et concurrence.** Pour `replace`/`revoke`, résoudre l'identité et la révision hors du modèle ; refuser une ambiguïté. Le simulateur actuel n'offre ni contrôle de révision ni transaction réelle.
4. **Qualification des frontières.** Tester identité usurpée dans le texte/corps, source d'un autre profil, changement de liaison du client entre aperçu et validation, droits retirés, reçu discordant, révision périmée, reprise après réponse perdue et rejeu d'une même requête. Ce sont des obligations du prochain raccordement, pas des défaillances déjà démontrées du code existant.
5. **Activation séparée.** Seulement après validation du raccordement, envisager une activation limitée. Préserver les reçus, la traçabilité, les règles de retrait et de sauvegarde existantes.

## Autres limites ouvertes

Les contrôles OAuth scopes/révocation du MCP LIVA restent distincts des credentials appairés Core. Le compte LIVA observé ne permet pas de lire le déploiement Docker actuel : aucune qualification d'Auth0 à partir d'une ancienne archive de migration.

Le test de mémoire utilise des scénarios synthétiques et un état en dictionnaire. Il ne mesure pas un rappel vectoriel réel, la pertinence d'une mémoire retrouvée, l'oubli dans les sauvegardes, ni la robustesse générale d'une conversation longue.
