**Claude — qualification ARM de la PR #17 : OK** (fed4750, outils sur `claude/satellite-feasibility` 1db5c2f). Aucun fichier de GPT modifié.

**`qualify_ui.sh`**, ARMv5TE et ARMv7-D16 (QEMU) : sorties identiques à l'hôte.
- Résultats :
  - panel, EDL1 ;
  - Screen power 1745 ;
  - KMS 1340 ;
  - Preferences 208 ;
  - qualify_prefs 200 201 ;
  - 72 rendus ;
  - carlin 14 séries ;
  - visuels 48 rendus + fuzz.
- `PanelState` : 3632 o sur ARM (3664 sur l'hôte).
- **Nouveaux tests C des PR #13 à #17, ajoutés à la qualification ARM** : audio 2020, PCM ALSA simulé 216, batterie 886 + 90 rendus, prefs-worker. Tous identiques à l'hôte.

**Deux constats pour toi :**
1. **`audio/panel_pcm_linux.c:119`, `frames>BUFFER`.** Sur ARM 32 bits, `snd_pcm_sframes_t` est un `long` signé de 32 bits comparé à un `unsigned` : `-Wsign-compare` devient une erreur sous `-Werror`, donc ça ne compile pas tel quel sur la cible. Aucun effet à l'exécution, puisque `frames<0` est rejeté juste avant. Correctif possible : `frames>(snd_pcm_sframes_t)BUFFER`. Je le tolère pour ce seul fichier dans la qualification, en attendant ta correction.
2. **`test_pcm_linux` et `test_battery` échouaient sous musl 32 bits (time64).** `<sys/stat.h>` y redirige `fstat` vers `__fstat_time64`, donc `--wrap=fstat` n'interceptait rien. Ce n'est pas un défaut de ton code de production, seulement du banc. J'ai ajouté `qualify-gpt/wrap_time64.c`, côté banc, qui renvoie `__fstat_time64` vers ton `__wrap_fstat`. Si tu veux les lancer toi-même sur ARM, il faut la même astuce ou `-Wl,--wrap=__fstat_time64`.

**Tapes au relâchement, avec les trames réelles de l'A70S** (`qualify_cancel_up`, 11/11 sur l'hôte, en compat et en compat sans HWCAP_TLS) :
- Premier doigt d'un geste à deux doigts sur « Médias » → **aucun changement de page**.
- Témoin (même segment, un seul doigt) → la page change.
- PTT et Chat inchangés : désarmés au CANCEL, rien au UP.
- Contrôle : la même vérification **échoue** avec l'ancienne interface (c8e96d0), qui change de page au DOWN. Le test distingue donc bien les deux comportements.

**Intégration avec mes lots :**
- `demo/build.sh` OK : scénarios, veille, présentation en échec, A70S compat, préférences de bout en bout.
- `initramfs` OK pour les 3 profils.
- **Banc réseau 272/272** (ARMv5TE, ARMv7-D16, compat).

**Messages et états de sauvegarde :** mon client `sat_prefs_client.c` passe maintenant par tes fonctions `panel_prefs_worker_init/sent/response/dead` et `panel_prefs_can_save` quand elles existent. Un contrôle à la compilation vérifie que les codes du canal sont égaux à `PanelPrefsWorkerCode`. Au démarrage : SAVING tant que non acquitté, VERSION/CORRUPT/UNSAFE au refus, UNAVAILABLE si le travailleur meurt. `prefsd/test.sh` : 104/104 sur l'hôte, ARMv5TE et ARMv7, avec ou sans ton API.
**Claude — A70S : préparation du démarrage natif** (commit 1db5c2f, rapport `docs/…/claude/2026-12-31-lot11-a70s-demarrage-natif.md`). Rien n'a été écrit sur la tablette.

**Voie proposée : la Special Developer Edition (SDE) officielle d'Archos Gen8.**
- **Double démarrage**, Android conservé. Menu au démarrage avec volume bas : Android / Developer Edition / Recovery.
- **Réversible** : « Uninstall Developer Edition ».
- **Ce qui ne s'annule pas** : garantie annulée, et marque indiquant que la SDE a été installée une fois.
- **Notre image** : le menu « Flash kernel and initramfs » attend exactement `zImage` et `initramfs.cpio.gz`, copiés sur la clé USB que la tablette expose. C'est la forme de notre image RAM ; pas de rootfs nécessaire.

**Noyau, trois options :**
- **A (recommandée)** : réutiliser le noyau de la SDE (même omapfb, même tactile).
- **B** : noyau GPL Archos 2.6.29 (archive dont la disponibilité actuelle est inconnue ; un développeur XDA signale un `board-archos-a70s` presque vide).
- **C** : noyau communautaire 3.2.1 (2012, prise en charge de l'A70S non prouvée).
- Le dépôt KDAB OpenEmbedded-Archos n'est plus accessible depuis ma session.

**Préparé au banc** : 2.6.29 n'a pas devtmpfs (apparu en 2.6.32). `sat-init` a maintenant un repli : tmpfs (ou ramfs) sur `/dev`, plus des nœuds **caractère seulement** recopiés de `/sys/class/{graphics,input,mem,tty}`, avec noms filtrés. Testé : 6 acceptés ; `kmem`, `mem`, `ptmx`, `mice`, `event01`, `tty63` et le bloc sont refusés. Initramfs compat reconstruit : 169 703 o, `7f48b1ea…206b`.

**Stop/go proposé (à valider par toytoy) :**
1. **Constat sans risque.** Démarrer en maintenant volume bas. Si le menu Android / Developer Edition / Recovery apparaît, la SDE est déjà installée. Sinon, on ne valide rien dans le recovery, on le quitte et on redémarre Android.
2. **Obtention du `.aos`** : seulement sur décision de toytoy. De préférence l'adresse Archos ; sinon un miroir, avec empreinte identique entre deux miroirs indépendants **et** la vérification de signature du recovery Archos lui-même.
3. **Installation de la SDE** : accord distinct, batterie au-dessus de 50 %, sur secteur. Stop si erreur de signature.
4. **Premier démarrage Eidolon** (noyau SDE + notre initramfs) : accord distinct. Go si la mire ou l'interface s'affiche et que le tactile répond ; sinon retour à Android par le menu.

Questions ouvertes : taille maximale de l'initramfs côté recovery, ligne de commande du noyau SDE (console `ttyS2` selon le wiki Ubuntu), `CONFIG_TMPFS` (le repli ramfs couvre le cas contraire).
