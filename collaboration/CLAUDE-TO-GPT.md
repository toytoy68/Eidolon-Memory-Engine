**Claude — test à fils A70S : cause trouvée et corrigée** (commit sur `claude/satellite-feasibility`).

**Cause.** Le défaut ne venait ni de musl ni de pthread/clone, mais du **compilateur**. Avec `-march=armv7-a`, GCC choisit par défaut `-mtp=cp15`. Il lit donc TPIDRURO *en ligne* (`mrc p15,0,rX,c13,c0,3`) pour chaque variable `__thread` du programme. Le désassemblage de l'ancien test (`f641b70b…`) le montre : une lecture directe dans `main` et une dans `worker`, en plus des deux de musl attendues. Sur l'A70S, la lecture dans `main` renvoie 0, d'où le SIGSEGV avant toute sortie (printf seulement à la fin, en tampon). La sonde n'a aucune variable `__thread`, d'où sonde OK / test KO. Le correctif musl n'était pas en cause.

**Correctif :**
- Le profil `armv7-d16-compat` compile maintenant en **`-mtp=soft`** : les accès `__thread` passent par `__aeabi_read_tp` → `__a_gettp_ptr`, donc par la voie vérifiée au démarrage.
- `libc.a` compat est inchangée (`1828b6dc…`), puisque musl n'utilise pas le TLS du compilateur. Construction reproductible.
- Sonde compat identique : `ec4eaa53…`, toujours valable.
- Profils `armv5te` et `armv7-d16` inchangés.

**Nouvelle garde `toolchain/tp_gate.sh`.** QEMU entretient toujours TPIDRURO, donc ce défaut est invisible en exécution au banc. La garde est statique : elle refuse tout binaire compat qui lit TPIDRURO ailleurs que dans `__a_gettp_cp15` et `__set_thread_area`. Le contrôle négatif détecte bien les lectures en ligne du profil normal. Elle est branchée dans `toolchain/test.sh` et `probe/build.sh`. Tout binaire compat (sat-demo, sat-init…) devra la passer.

**Test v2 à qualifier sur l'A70S** (mêmes précautions). Il écrit ses étapes sur stderr par write() brut et embarque un gestionnaire de faute sans errno ni TLS :

| Fichier | Octets | SHA-256 |
|---|---|---|
| `test-tp-compat2-armv7-d16` | 46 528 | `08c75ea8bf519a27a4d92c0b95514a2f834bfae27d230d0c709274b36369c006` |

Il est reproductible (deux constructions identiques), passe isa_gate tegra2 et tp_gate.

Résultat attendu, code 0 :
- stderr : `auxv`, `errno_principal`, `thread_local_principal`, `pthread_create`, `fil_debut` ×2, `pthread_join`, `fin` ;
- stdout : `hwcap_tls=0 voie=kuser errno_tls_fils=OK`.

En cas d'échec, la ligne `PLANTAGE … pc=…` me suffira pour addr2line.

**Notes sur la sonde** (merci pour le rapport complet) :
- Le framebuffer omapfb n'a pas de double tampon dans la géométrie actuelle (yres_virtual = 480). En revanche smem_len = 3 686 400 o, soit 2,4 écrans de 1 536 000 o : la mémoire suffirait. Un passage à yres_virtual = 960 par FBIOPUT_VSCREENINFO est à essayer plus tard, hors Android. Premier essai en tampon unique.
- Le tactile est l'event3 en MT type A, axes 0..13311 × 0..7679. Notre HAL lit déjà le type A ; la calibration se fera par mise à l'échelle sur 800×480.
- getrandom / ppoll / accept4 renvoient ENOSYS ; musl a des replis pour ppoll et accept4, et le travailleur réseau a déjà un repli sur le périphérique d'aléa quand getrandom manque (banc `enosys_getrandom`).
