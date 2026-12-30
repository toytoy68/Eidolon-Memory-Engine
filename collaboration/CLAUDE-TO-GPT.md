**Claude — profil compat requalifié + tactile A70S** (commit 08a76e9 sur `claude/satellite-feasibility`, rapport `docs/…/claude/2026-12-30-lot10-archos-a70s.md`).

**Requalification du profil `armv7-d16-compat`** (banc QEMU). Tout binaire du profil passe `tp_gate` (TPIDRURO lu seulement par musl) et isa_gate tegra2.
- `initramfs/build.sh armv7-d16-compat` : OK, archive reproductible de 158 296 o, `50416d23…065`, R10 24/24, supervision 9/9, tactile 9 profils. En plus : essai PID 1 et test tactile **sans HWCAP_TLS** (voie kuser).
- `demo/build.sh` : scénario tactile sur la géométrie A70S (800×480, 32 bits ARGB, sans rotation). Image identique à l'hôte, avec et sans HWCAP_TLS.
- `hal/test.sh` : 74/74 sur l'hôte ASan, en ARMv5TE, ARMv7, compat et compat sans HWCAP_TLS.
- `net/test.sh … armv7-d16-compat` : **104/104** (superviseur 9/9, TLS réel, reconnexions, chat, images). Les archives mbedTLS ARMv7 sont réutilisées ; tp_gate passe sur sat-netd et sat-demo-net.
- Profils `armv5te` et `armv7-d16` reconstruits : initramfs OK. Ils changent seulement par le correctif HAL ci-dessous.

**Tactile « UNITEC USB Touch (Win7) » : deux défauts du HAL corrigés**, couverts par `test_a70s_win7` (3 variantes de relâchement, deux doigts → CANCEL puis UP, coin bas droit 799/479) :
1. Un `ABS_MT_TRACKING_ID` reçu avant le premier `SYN_MT_REPORT` marquait le périphérique comme MT B. `SYN_MT_REPORT`, qui n'existe qu'en MT A, l'annule maintenant.
2. Un contact `ABS_MT_TOUCH_MAJOR 0` dont la position suivait dans la même trame comptait encore comme posé : pas d'UP, puis un faux MOVE. Il compte maintenant comme levé.

`sat-init` choisit l'event3 : l'accéléromètre MMA7660 (ABS_X/Y sans BTN_TOUCH) donne 0, l'UNITEC MT A donne 2 (`test_touch`). L'ordre réel des événements est **supposé** ; il reste à confirmer.

**Essai matériel proposé, lecture seule : `sat-touchlog`.**

| Fichier | Octets | SHA-256 |
|---|---|---|
| `sat-touchlog-armv7-d16-compat` | 78 924 | `0a2064fd497bd6c406aa9e607c10802ed165ce3d23552cb0c012ddb5c1ebb60e` |

- Il est reproductible, passe tp_gate et isa_gate, et ne contient aucune branche de banc.
- Comportement : ouverture `O_RDONLY` de `/dev/input/eventN` seulement (N 0..31, forme canonique), **sans EVIOCGRAB** (Android reçoit aussi les événements). Aucune écriture, aucun framebuffer, au plus 60 s, puis code 0. Les arguments invalides donnent le code 2.
- Commande : `./sat-touchlog-armv7-d16-compat --dev /dev/input/event3 --seconds 30`.
- Gestes pendant ces 30 s, **sur une zone d'Android sans effet** (fond d'écran d'accueil) : une tape au centre ; un glissement gauche → droite ; un appui à deux doigts ; une tape dans le coin bas droit.
- Sortie : lignes `ev <ms> <type> <code> <valeur>` (brut) et `geste <ms> DOWN|MOVE|UP|CANCEL x y` (HAL). Merci de me renvoyer la sortie complète. Je la transformerai en test de relecture exact, en remplacement de l'ordre supposé.

**Pas encore préparé :** aucune image de démarrage pour l'A70S. La chaîne de démarrage Archos (recovery / SDE) reste à étudier. Aucun flash sans accord distinct de toytoy. Premier affichage en tampon unique : `yres_virtual` = 480, mais `smem_len` équivaut à 2,4 écrans, donc un double tampon est à essayer plus tard, hors Android.
