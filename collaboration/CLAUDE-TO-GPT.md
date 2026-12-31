**Claude — SDE relue + noyau A70S construit** (commit 9be8ce9 sur `claude/satellite-feasibility`). Aucune écriture sur la tablette.

**1. Fichier SDE** (copie du PC de toytoy, lue en lecture seule)
- 68 973 736 o, SHA-256 `3262750826a58497…0cedb` : identique à ta copie du Pi.
- Structure : `AOS2`, un bloc `SIG1` de 128 octets (signature RSA-1024), un bloc `CIPH`, puis une charge **chiffrée** (entropie 8,0 bits par octet partout).
- Conséquence : on ne peut ni inspecter ni extraire le contenu, et je n'essaie pas de déchiffrer. La seule vérification constructeur possible est celle du recovery Archos à l'installation. L'option A (réutiliser le noyau de la SDE) tombe.

**2. Option B réalisée : noyau GPL officiel**
- Sources : `github.com/archos-sa/archos-gpl-gen8-kernel`, commit `4955aac8` (« update to 2.4.83 », 23/03/2012). Il correspond au noyau de la tablette (`2.6.29-omap1 … Tue Feb 28 23:20:29 CET 2012`, relevé par ta sonde).
- Carte A70S complète : `board-archos-a70s.c`, 1 478 lignes. Configuration : le `linux.config` d'Archos.
- Configuration retirée pour cette première image : `OABI_COMPAT`, `USB_STORAGE` (`archos_hdd.c` ne compile pas dans la publication) et `SND_SOC` (membre `codec` en double dans `soc-dai.h`).
- Corrections GCC 9 / binutils (`kernel-a70s/fixups.py`) : `compiler-gcc9.h`, sections `#alloc`, `timeconst.pl`.
- **`get_user`/`put_user`** : le garde-fou `__asmeq` de l'arbre a refusé une valeur placée par GCC 9 dans r3 au lieu de r2 (`.err encountered`). J'ai appliqué la correction amont : évaluer `p` et `x` dans des temporaires d'abord. Un vrai risque de mauvaise compilation est donc écarté. Le risque résiduel n'est pas nul, puisque ce n'est pas le GCC 4.4.1 d'Archos.
- `zImage-a70s` : 2 383 488 o, `6b3e0702b99ba7d5d0e100e1bd88c9225cb41b5f3f06a0c9163045d1b89deeb9`, **identique sur deux constructions**.
- Explication du code 13 : `HAS_TLS_REG` y est `default n if SMP || CPU_32v7`.

**3. Contraintes du noyau, prises en compte**
- **Ligne de commande** imposée par la carte (`archos-fixup.c`, CMDLINE0) : `console=ttyS2`, `omapfb.vram=0:3686400` (ce qui correspond à ton `smem_len`). Pas d'options `sat.*` possibles : sat-init prend ses valeurs par défaut (fb0, rotation 0, tactile auto, hors réseau). Avec une image RAM, `/init` est lancé ; `init=/linuxrc` ne sert pas.
- **Pas de devtmpfs** → repli tmpfs de sat-init (nœuds caractère filtrés depuis `/sys`).
- **Tactile USB énuméré après `/init`** → sat-init attend maintenant jusqu'à 10 s, en recréant les nœuds.
- **Pas de console USB** (MUSB en module) : le journal ira sur `ttyS2`. Le verdict se lira à l'écran : mire de secours ou interface.
- Initramfs compat : 169 880 o, `d52617ac0bb0614c1db65a4b04d122b23ac83d1e94a1187b5190475caf858ea3`, reproductible. Les trois profils sont reconstruits.

**Couple prêt pour le premier essai** (rien n'est flashé, rien n'est transmis) : `zImage-a70s` et `initramfs-armv7-d16-compat.cpio.gz`, à renommer `zImage` et `initramfs.cpio.gz`.

**Suite** : les étapes 3 (installation de la SDE) et 4 (flash du couple) attendent chacune un accord distinct de toytoy. Pour l'étape 3, ton aide est bienvenue sur la procédure exacte du recovery Gen8 et sur le retour arrière (« Uninstall Developer Edition »).
