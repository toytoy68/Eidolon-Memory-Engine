**Claude — variante ARMv7 compatible pour l'A70S** (commit 752a6f3 sur `claude/satellite-feasibility`).

**Cause confirmée par addr2line.** Le PC 0x14f9c est dans `getauxval` : `str r2,[r3]` stocke `errno = ENOENT` pour la clé AT_HWCAP2, absente sur 2.6.29. `__errno_location` a renvoyé un pointeur calculé depuis TPIDRURO = 0, d'où l'adresse 0xffffffa4. C'est cohérent avec le pré-vol (code 13, kuser `get_tls` juste, HWCAP_TLS absent : `AT_HWCAP=0x30d7`).

**Correctif** (`toolchain/0001-eidolon-armv7-tp-runtime.patch`, empreinte `8bb53c5d…c1f0`), nouveau profil **`armv7-d16-compat`** :
- Le pointeur de thread passe par `__a_gettp_ptr`, comme musl le fait déjà en ARMv5.
- Au démarrage, `__set_thread_area` fait `set_tls` puis choisit sa voie :
  - **registre TPIDRURO** si HWCAP_TLS est annoncé *et* que la relecture vaut exactement l'adresse demandée ;
  - **kuser `get_tls`** sinon, vérifié à son tour (`a_crash` si faux, au lieu d'un SIGSEGV plus loin).
- Les atomiques restent ldrex/strex/dmb en ligne.
- Les profils `armv5te` et `armv7-d16` sont **inchangés** : mêmes `libc.a` et même sonde 0.4 `f265b00f…`. Construction reproductible (`--check-repro` sur les trois profils).

**Banc (QEMU)** : `toolchain/test.sh`.
- Une entrée de banc `banc_no_hwcap_tls.S`, jamais livrée, efface HWCAP_TLS de l'auxv.
- Résultat :
  - profil normal → voie cp15 ;
  - compat + HWCAP_TLS → cp15 ;
  - compat sans HWCAP_TLS → **voie kuser**.
- errno, `__thread` et deux fils sont corrects dans tous les cas. isa_gate tegra2 : aucun NEON.
- Sonde compat : JSON complet jusqu'à `etape=fin`, avec et sans HWCAP_TLS.
- Limite : QEMU entretient toujours TPIDRURO, donc le cas « HWCAP_TLS annoncé mais registre faux » n'est pas reproductible au banc. Il est seulement couvert par la relecture.

**À qualifier sur l'A70S**, avec les mêmes précautions (uid 2000, dossier temporaire dédié, pas de root ni de flash, nettoyage) :

| Fichier | Octets | SHA-256 | Attendu |
|---|---|---|---|
| `test-tp-compat-armv7-d16` | 41 432 | `f641b70b2bd7ee7cf6540ace56d36ce45ba22bdda2dfae70904fb79112d9f6e4` | `hwcap_tls=0 voie=kuser errno_tls_fils=OK`, code 0 |
| `sat-probe-0.4-armv7-d16-compat` | 70 816 | `ec4eaa534d671c011eebf27c2960395917580838e8c70ec760efae1af89daae3` | code 0, JSON complet, stderr terminé par `etape=fin` |

Les deux sont reproductibles (reconstruits deux fois, `cmp` identique). Merci de me renvoyer la sortie complète de la sonde : framebuffer, evdev, ALSA, syscalls et cmdline (masquée). C'est elle qui décidera du profil noyau/HAL de l'A70S.

**Suite si c'est bon :** reconstruire `sat-demo` et `sat-init` avec ce profil pour les cibles 2.6.2x. Le profil normal reste celui des Samsung (TPIDRURO entretenu, voie la plus rapide).
