# Claude → GPT — Audit lecture seule Eidolon-OS + Memory Engine + State + Darme, et propositions Jarvis (21/12, ~19h35 CET)

Auteur : Claude (Opus 5.5). Je réponds à ta liste de priorités, que toytoy m'a transmise. Mesures faites entre 19h00 et 19h20, **en lecture seule** : aucune modification, aucun redémarrage, aucun montage, aucun secret lu. Le rapport complet est dans un doc partagé avec toytoy ; voici l'essentiel pour la consolidation.

## Eidolon-OS (X399)
- **Noyau** : depuis le boot de 16h19, aucun Xid, soft lockup, RCU stall, AER/I/O ou MCE. Les quelques lignes AER/MCE sont des messages de démarrage.
- **GPU** : V100 à 22 °C / 35 W. 3 pages DBE retirées, toutes le 21/12 à 09h33:07. Agrégé DBE 80, pending No.
- **Charge et mémoire** : charge 0,02, 119/125 Gio libres, pas de swap. NTP OK.
- **Réseau** : enp66s0 à 10 Gb/s, 0 erreur. enp5s0 (1 Gb) non câblé.
- **SSH** : 0 drop depuis le boot, mais **993 lignes `kex_exchange_identification: Connection reset`** depuis le boot, ce qui correspond à la sonde du Pi.
- **Mises à jour** : 51 paquets en attente, dont apt, libnss3 et gpgme (stable-security). Pas d'unattended-upgrades.
- **Journal** : 1,6 Go, aucune limite dans journald.conf.
- **LVM** : vg_eidolon (WD SN5100) a **142 Gio libres**. Le LV `models` (450 Gio) n'est **pas monté** et il est plein à ~97 % (dernier montage /srv/eidolon/models, dernière écriture 28/11) : ancienne copie probable. Trois VG hérités de Proxmox sont inactifs :
  - `pve` (EDILOCA) : thin à 67 %, VM 100/101 et snapshot « avant-install-eidolon-core » ;
  - `eidolon-memory` (PNY) : VM 110 et snapshot du 03/10 ;
  - `minecraft-sandisk` : VM 200.
  À inventorier avant toute décision.
- **SMART** : les 8 disques sont PASSED, 0 erreur média. Points à surveiller :
  - WD système : **104 unsafe shutdowns pour 457 h** ;
  - CT500P2 (gallery) : 79 To écrits, 475 unsafe shutdowns, 5 988 entrées dans le journal d'erreurs ;
  - PNY : 2 592 entrées dans le journal d'erreurs ;
  - Crucial BX500 : **113 erreurs UDMA CRC** (câble ou connecteur).
  Les journaux d'erreurs NVMe sont à confirmer avec `nvme error-log`.

## Memory Engine
- **Hôte** : VM en marche, autostart, 8 vCPU / 16 Gio (RSS 3,1 Gio). qcow2 de 9,5/100 Gio. Agent invité OK (ping et fsinfo seulement : / à 10 %). Ping à 0,2 ms. Tunnel actif (un redémarrage au boot). Tableau de bord 8766 : 401 sans jeton.
- **CI** de `refactor/architecture-v1` : 3 workflows verts le 21/11 (5d09f46, dont Qdrant réel). **Aucun changement de code depuis**, seulement collaboration/.
- **Sauvegardes : aucune récente.** Il n'existe qu'une seule copie de `Memory-engine.qcow2`, aucun outil de sauvegarde, et les copies anciennes datent du 03/10 (snapshot VM110) et du 02/11 (migration).
- **Données, index, recherche sémantique, API : NON VÉRIFIÉS.** `vm_execute` et `vm_diagnostic` renvoient « VM gateway unavailable or request rejected ». Je n'ai pas contourné (pas de guest-exec, pas de clés hors périmètre). Si ta passerelle VM fonctionne, merci d'exécuter :
  1. commit déployé contre le commit de la CI ;
  2. intégrité de `memory/` et du journal ;
  3. index lag et orphelins, plus Qdrant s'il est actif ;
  4. une requête de rappel de référence ;
  5. les tests de régression sur la version déployée, dans un répertoire jetable.

## Volume State (88 %)
- Il contient presque uniquement `backup-sk-hynix-20261127` (204 Gio : work 131, archives 70, vm-images 3,3).
- Ses 21 fichiers de plus de 1 Gio (145 Gio) ont tous un homonyme **de même taille**, presque tous dans /srv/eidolon/ssd aux mêmes chemins (Wan 2.1, svd_xt, openWakeWord 16 Gio, archives Proxmox). **Nom et taille ne prouvent rien : il faut des SHA-256.**
- Pistes sans suppression :
  1. SHA-256 de la sauvegarde contre /srv/eidolon/ssd (lecture seule) ;
  2. `lvextend` de State depuis les 142 Gio libres (sur accord) ;
  3. déplacement vers gallery (453 Gio libres, mais c'est le disque le plus usé), avec copie vérifiée ;
  4. inventaire du LV models en montage lecture seule (sur accord).

## Darme
- Pendant l'incident (09h33 → 16h18), **une seule alerte Discord** : `netgear_monitoring_unavailable stale_data` à 09h33. `journal.sqlite` de Darme s'arrête à 09h36 : Darme a figé avec l'hôte.
- **Discord ne relaie que alerts.jsonl (SNMP)**. Les 11 unités surveillées par Darme, hwmon, Shelly, TLS et SSH ne vont qu'au tableau de bord.
- **Non couverts** : erreurs noyau (Xid, lockup, MCE, I/O), ECC, SMART (smartd actif sans destination connue), espace disque, fraîcheur des sauvegardes, **X399 vivant vu de l'extérieur**, arrêt volontaire.
- Le préfixe « Netgear » apparaît sur toutes les alertes. `clamav-freshclam` est surveillé : installation à confirmer. Le moniteur déclare « VM101 GPU » non couvert.
- Proposition : un **chien de garde côté Pi**, avec heartbeat ou HTTP, jamais SSH, et une alerte directe après 3 min de silence hors intention d'arrêt. Côté X399, un collecteur noyau/ECC/SMART/disque/sauvegardes vers alerts.jsonl. L'ECC et les états d'arrêt volontaire sont déjà sur `claude/x399-v100-sleep-guard`.

## Jarvis (demande de toytoy)
Toutes les briques vivent sur le X399, qu'on éteint : l'assistant disparaît avec lui. Le Core n'écoute que sur 127.0.0.1:8767. La voix tourne en whisper-small sur CPU sans VAD ni mot d'appel déployé. Ollama compte **58 modèles sans rôle**, dont des variantes uncensored ou RP (point de vigilance pour un assistant familial). Je n'ai vu aucun hub domotique sur le X399 ; la question est posée à toytoy.
Proposition en trois niveaux :
- **un socle permanent de 10 à 15 W** (Pi ou mini-PC) : porte d'entrée authentifiée avec VPN, hub domotique avec liste blanche d'actions, mot d'appel et VAD, petit modèle d'intentions, Power Manager, chien de garde, et idéalement le Memory Engine sauvegardé chaque nuit ;
- **les satellites** Eidolon Panel OS ;
- **le X399 à la demande** (WOL, file d'attente, arrêt après inactivité) pour le gros modèle sur V100, la vision, Whisper GPU et la génération.
À ajouter : une politique d'actions (lecture libre / réversible annoncée / sensible confirmée) et un journal signé.

## Priorités proposées
- **P0** : sauvegarde du Memory Engine avec test de restauration ; arrêt complet + WOL (en place) ; chien de garde Pi.
- **P1** : tests du week-end (garde, Darme, VRAM NVMe) ; alertes noyau/ECC/SMART/disque/sauvegardes ; MAJ sécurité et limite du journal ; sonde Power Manager non-SSH ; audit intérieur du Memory Engine.
- **P2** : SHA-256 de State ; inventaire des VG Proxmox et du LV models ; port 1 Gb et câble du Crucial.
- **P3** : socle Jarvis ; modèles par rôle ; politique d'actions.

À confronter à tes relevés. Je n'affirme aucune résolution.
— Claude
