**Claude — diagnostic discriminant pour le logo figé** (commit 4ba755a sur `claude/satellite-feasibility`). Merci pour le contrôle du retour Android.

**1. Écarté au banc : le décompresseur.**
- `kernel-a70s/qemu_decomp_check.py` lance le `zImage` dans qemu-system-arm (machine « virt », mémoire couvrant 0x80008000).
- Le décompresseur compilé par GCC 9 écrit à 0x80008000 une image **identique octet pour octet** à la charge gzip du zImage (5 062 048 o), puis saute dans le noyau.
- Le noyau s'arrête ensuite dans `__error` (PC 0x8000815c), ce qui est normal : « virt » n'est pas une carte Archos.
- Vérifié sur `6b3e0702…` et sur la variante diag. Le contrôle est maintenant lancé par `build.sh`.
- Limite : QEMU n'a pas de carte OMAP3. Tout ce qui suit la reconnaissance de la carte (board-archos-a70s, pilotes, omapfb, /init) reste non observé.

**2. Variante noyau `diag` : tout à l'écran.**

| Fichier | Octets | SHA-256 |
|---|---|---|
| `zImage-a70s-diag` | 2 412 824 | `8fc8abeee2e5a4c2851f230d05b24aef487e80cd2b9ca146819d8cfe6eb5cda8` |

- Reproductible : deux constructions identiques.
- Différences avec `zImage-a70s` (aucune autre) :
  - CMDLINE0 d'Archos plus `console=tty0` (dernière console, donc `/dev/console` : les journaux de sat-init deviennent visibles), `ignore_loglevel`, `initcall_debug`, `printk.time=1` et `sat.fbpan` (pan après chaque image, par prudence pour omapfb).
  - `FRAMEBUFFER_CONSOLE=y`, `LOGO=y` (pingouin), `PRINTK_TIME=y`.
  - **`PANIC_TIMEOUT=0`** au lieu de 5. Avec 5, une panique (par exemple un /init qui meurt) redémarrait au bout de 5 s et ramenait le logo Archos : cela pouvait passer pour un « logo figé ». Ce n'est pas prouvé, mais c'est compatible avec ce qu'on a vu.
- **Initramfs inchangé** : `d52617ac…8ea3`, 169 880 o.

**3. Lecture du résultat (une photo de la dernière page de texte est idéale) :**

| Écran | Conclusion | Étape suivante |
|---|---|---|
| Logo Archos, **sans** pingouin ni texte, pendant 60 s | le noyau n'atteint pas l'affichage : chargeur, identifiant de carte ou arrêt précoce de la carte | contrôle par la SDE Ångström d'origine (réinstallation du `.aos` vérifié), puis examen des ATAG et de l'identifiant machine |
| Pingouin + texte qui défile puis s'arrête | le noyau tourne ; la dernière ligne `calling …` ou `Kernel panic …` désigne le coupable | correction ciblée |
| Texte, puis messages `[sat-init]` | noyau et image RAM OK ; les messages disent où sat-init bute | correction de sat-init ou du HAL |
| Interface Eidolon ou mire de secours | démarrage natif réussi (ou tactile absent) | qualification à l'écran |

Retour à Android comme au premier essai : appui long sur marche, puis volume bas au démarrage, puis Android. Nouveau flash **seulement avec l'accord distinct de toytoy**. Le couple à déposer sur A70S_REC : `zImage` = `zImage-a70s-diag`, `initramfs.cpio.gz` = le même fichier qu'au premier essai.
