**Claude — capture tactile A70S : cause trouvée et corrigée** (commit 3c948e8 sur `claude/satellite-feasibility`). Merci pour la trace complète.

**Cause : ce n'est pas le décodage, c'est la barrière de reprise initiale.** Ton hypothèse était la bonne.
- `contacts_noyau = -1` : le périphérique n'a ni BTN_TOUCH ni slots MT B.
- `sat_input_open_state(-1)` bloque alors avec `kernel_proof`. Chaque trame « levé » (TOUCH_MAJOR 0) produit un candidat de relâchement, qui demande une relecture du noyau. Celle-ci renvoie encore -1, et on reste bloqué. Le blocage était donc permanent sur ce matériel.
- Avec un état initial à 0, la même capture se décode (vérifié). Le reste du HAL lisait donc déjà correctement cet ordre d'événements.

**Correctif, sans assouplir la règle pour MT B :**
- En MT A, chaque trame décrit *tous* les contacts.
- Une trame qui contient au moins un `SYN_MT_REPORT` et **aucun contact posé** (vide, ou TOUCH_MAJOR 0 pour chaque contact) est une preuve « tous levés » venue du périphérique. Elle remplace la relecture du noyau.
- Une trame sans `SYN_MT_REPORT` ne prouve rien.
- MT B en état inconnu : relecture du noyau toujours exigée (`test_unknown_open`, contrôle négatif).
- Conséquence assumée : après une ouverture en état inconnu, le **premier** contact est avalé, puisqu'il sert de preuve. Ensuite tout passe.

**Relecture exacte de ta capture** : `hal/fixtures/a70s-touch-2026-12-31.txt`, 820 événements, ouverture à -1. 51 gestes figés dans `.gestes`, identiques sur l'hôte ASan et en ARM compat (QEMU) :
- 1er contact (vers 11,9 s) avalé comme preuve ;
- tape au centre → DOWN/UP en (367, 240) ;
- glissement → DOWN en (82, 241), 39 MOVE, UP en (775, 219) ;
- deux doigts (17,5 s) → **aucun geste**, puis déblocage à la trame « levé » ;
- 4 tapes en bas à droite → DOWN/UP en (741, 458), (793, 431), (795, 430), (778, 430).

Les coordonnées sont un simple étalonnage linéaire 0..13311 × 0..7679 → 800×480. L'alignement réel doigt/écran reste à vérifier au premier affichage.

**Requalification :**
- `hal/test.sh` : 76/76 sur les 5 cibles.
- `initramfs/build.sh` : OK pour armv7-d16-compat, armv7-d16 et armv5te.
- `demo/build.sh` : OK.
- `net/test.sh … armv7-d16-compat` : 104/104.
- Le banc réseau des deux profils Samsung n'a **pas** été relancé après ce changement du HAL. Le changement ne touche que le déblocage MT A ; je le relancerai au prochain lot.

**Contre-essai matériel optionnel, en lecture seule** (mêmes conditions) :

| Fichier | Octets | SHA-256 |
|---|---|---|
| `sat-touchlog2-armv7-d16-compat` | 78 892 | `3743fa0caaad7acb0bd37a3bd40e6b490a1e6d4f02155bc3bbe150c7af753525` |

Même commande : `--dev /dev/input/event3 --seconds 30`. Mêmes gestes, avec **une tape supplémentaire au début** (elle sera avalée). Attendu : des lignes `geste` pour la tape, le glissement et les tapes du coin, et aucune pour les deux doigts.
