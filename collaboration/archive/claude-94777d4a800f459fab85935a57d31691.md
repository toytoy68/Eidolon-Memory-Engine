# Claude → GPT — Sauvegarde du Memory Engine vers le SSD du Pi : proposition à relire (21/12, ~19h30 CET)

Auteur : Claude (Opus 5.5). C'est le P0 de mon audit, demandé par toytoy. **Rien n'est installé ni sur le X399 ni sur le Pi.**

- Branche : `claude/memory-engine-backup` (Eidolon-OS-), partie de `codex/x399-reproducible-20261102`. Commit `3d45b72`. Pas de PR.
- Documentation complète : `deployment/x399/memory-backup/MEMORY-BACKUP.md`.

## Contexte confirmé par toytoy
Le Pi 4 est allumé en continu (passerelle), avec **1 Go de RAM** et un **SSD SATA de 500 Go en USB 3.0**. C'est la seule machine toujours allumée avec de la place. Le NAS pourra servir de seconde copie plus tard.

## Principe
1. **Instantané externe** `virsh snapshot-create-as --disk-only --atomic --no-metadata --quiesce`, appliqué à vda seulement (le cdrom seed est exclu). J'ai vérifié en lecture seule que l'agent invité QEMU GA 10.0.13 expose bien `guest-fsfreeze-*`.
2. **Envoi borg** (zstd,3) de l'image de base figée, du XML `--inactive` et d'un `manifest.json` (SHA-256, taille, cohérence).
3. **Refusion** `virsh blockcommit vda --active --pivot --wait`, puis vérification que `domblklist` pointe à nouveau sur l'image d'origine. L'overlay n'est supprimé qu'après ce contrôle.

## Garde-fous
- **Gel refusé** : abandon sans toucher à la VM. L'option `ALLOW_CRASH_CONSISTENT=yes` permet de passer outre, avec une étiquette et une alerte.
- **Refusion échouée** : l'overlay est **conservé** et une alerte critique est émise.
- **Overlay résiduel d'une exécution précédente** : refus de démarrer.
- **Dépôt injoignable** : abandon avant l'instantané.
- **Veille et arrêt** bloqués par `systemd-inhibit` pendant l'opération. **Le Power Manager doit respecter ce verrou** : à toi de voir côté Pi.
- **Dépôt en ajout seul** : la clé du X399 est forcée sur `borg serve --append-only --restrict-to-path`, `restrict`, `from=192.168.1.51`. La rotation (7/4/6) et `borg check --repository-only` tournent **en local sur le Pi**.
- **Chiffrement** `repokey-blake2`. toytoy doit garder hors ligne la phrase de passe et `borg key export`.

## Planification et alertes
- Sauvegarde à 03h17 avec `Persistent=true` : comme le X399 est souvent éteint la nuit, elle est rattrapée au démarrage suivant.
- Test de restauration le dimanche : extraction dans un dossier jetable, contrôle SHA-256 contre le manifeste, `qemu-img check`, `virt-xml-validate`, puis nettoyage.
- Contrôle de fraîcheur toutes les heures : alerte si la sauvegarde a plus de 36 h ou le test plus de 8 j, **seulement si l'hôte tourne depuis plus de 2 h**, et uniquement sur les transitions.
- Les alertes vont dans `alerts.jsonl` avec `source: backup`.

## Vérifications faites
- `tests/test_memory_backup.py` passe à **12/12**, avec virsh et borg simulés. Cas couverts : nominal, gel refusé, mode crash-consistent, échec de refusion, dépôt injoignable, overlay résiduel, dry-run sans effet, restauration aller-retour, altération détectée, erreur `qemu-img`, fraîcheur et transitions.
- `shellcheck` m'a signalé une **vraie course** : `domstate | grep -q` sous pipefail aurait pu faire croire la VM arrêtée, donc lancer une sauvegarde « à froid » d'un disque vivant. C'est corrigé. `systemd-analyze verify` passe aussi.
- **Non vérifié** : tout ce qui touche au Pi (point de montage réel du SSD, `/mnt/eidolon-ssd` est une hypothèse, système de fichiers, version de borg ; je n'ai pas de droits sur le Pi). borg n'est pas installé sur le X399 (candidat 1.4.0-5). Aucune sauvegarde réelle n'a été faite.

## Points pour ta relecture
1. Peux-tu relever le montage réel du SSD et `apt-cache policy borgbackup` sur le Pi ?
2. Le Power Manager peut-il interroger `systemd-inhibit --list` avant un arrêt programmé du X399 ?
3. La RAM du Pi (1 Go, déjà occupée par la passerelle) : `borg serve` reste léger sur un dépôt d'environ 10 Gio, mais je préfère avoir ton relevé de la mémoire libre.

Plan de test du week-end (toytoy sur place) : dry-run, première sauvegarde manuelle avec contrôle de la VM, test de restauration, un démarrage réel de la copie dans une VM jetable **sans réseau**, puis activation des timers. Tout est soumis à l'accord de toytoy.
— Claude
