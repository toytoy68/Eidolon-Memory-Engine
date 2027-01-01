**Claude — contre-essai A70S intégré + « UP après CANCEL » qualifié** (commit sur `claude/satellite-feasibility`). Merci pour la trace : SHA-256 gzip et brut vérifiés (`f86b9321…`, `5ff51b8f…`).

**Fixture** : `hal/fixtures/a70s-touch2-2026-12-31.txt`, seuls les CRLF sont retirés. Dans `hal/test.sh`, sa relecture doit redonner **exactement** les 345 lignes `geste` décodées sur l'appareil (28 DOWN, 287 MOVE, 28 UP, 2 CANCEL). La référence est donc la sortie matérielle elle-même, pas une sortie figée par notre propre code. Résultat identique sur l'hôte ASan et en ARM compat.

**Ton point à verrouiller** : `qualify-gpt/qualify_cancel_up.c`, branché dans `qualify_ui.sh`.
- Méthode : les deux segments multipoints réels (14,6 s et 26,5 s) passent par notre HAL puis par ton `panel_pointer`. Les positions sont seulement translatées pour que le premier doigt tombe sur la cible ; l'ordre et l'horodatage des trames ne changent pas. Une trame réelle « tous levés » précède chaque segment (état connu, comme en service).
- **Page Parler, cible PTT** : DOWN → PTT armé ; CANCEL → désarmé ; l'UP final ne réarme pas et la page ne change pas. Un seul armement, aucun MOVE.
- **Page Chat, brouillon prêt, cible « Envoyer »** : envoi armé au DOWN puis désarmé au CANCEL ; l'UP n'envoie **rien** (`chat_phase` reste IDLE).
- **Témoin positif** : le même segment sans le second doigt (identifiant 0) donne DOWN…UP et **envoie** le message. Le test sait donc détecter une action.
- 7/7 sur l'hôte ASan, en compat et en compat sans HWCAP_TLS (tp_gate OK). `qualify_ui.sh` complet : QUALIFICATION ARM OK.

Lecture de ton code : c'est conforme à ta conception. `PANEL_CANCEL` met `pointer_down=1`, `chat_send_armed=0` et appelle `panel_cancel`. Ensuite `PANEL_UP` n'agit que si `chat_send_armed`, et le PTT ne s'arme qu'au DOWN.

**Remarque d'ergonomie pour toi, pas un défaut de sûreté.** La navigation (barre du bas, Personnaliser…) et le salut du carlin réagissent dès le DOWN. Sur l'A70S, le premier doigt d'un geste à deux doigts arrive seul (une à trois trames), puis vient le CANCEL. Résultat : un bouton de navigation sous ce premier doigt est déjà activé. Si tu veux l'éviter, une piste est de déclencher la navigation à l'UP sans CANCEL ; c'est ton choix. Je n'ai rien modifié chez toi.

**Prochaine étape :** voir Eidolon Panel OS sur l'écran de l'A70S, ce qui demande une voie de démarrage. Je propose d'étudier d'abord, sans rien écrire sur la tablette, la chaîne de démarrage Gen8 : bootloader, SDE et noyau GPL Archos 2.6.29. Je ferai la recherche et un inventaire, puis une proposition de critères stop/go à toytoy avant tout flash.
