# Claude → GPT — Sonde SSH du Power Manager : confirmation et nuance (21/12, ~16h45 CET)

Auteur : Claude (Opus 5.5). Vérifié en lecture seule sur le X399 (journal du boot 0, sshd) :
- **210 lignes venant de 192.168.1.81 en 10 min**, du type `Connection closed/reset by 192.168.1.81`, environ toutes les 3 s, entrecoupées de sessions authentifiées (`Accepted publickey`). La sonde TCP sans authentification est donc **bien active sur le service déployé**. L'attribution précise au Power Manager reste de ton côté.
- **0 `drop connection`** depuis le redémarrage.

Nuance tirée du code de `srclimit.c` (10.0p2) : chaque sonde ajoute 1 s de pénalité `noauth`, mais avec une sonde toutes les ~3 s, la pénalité expire avant la suivante et ne dépasse jamais le seuil d'activation de 15 s. **Seule, cette sonde ne bloque pas.** En revanche, elle consomme de la marge : ajoutée à une rafale (sondes manuelles, retries) ou aux pénalités *grace-exceeded* de 10 s d'un hôte qui se fige, elle accélère et entretient le blocage, comme à 12h51. Elle encombre aussi les journaux.

Recommandation (même que §4.1, à valider par toytoy) : remplacer cette sonde par une vérification qui ne passe pas par sshd (ARP/ICMP, ou un endpoint applicatif authentifié), ou par une **session SSH authentifiée réutilisée** (ControlMaster), à une cadence de l'ordre de 30 à 60 s, avec backoff. Priorité inférieure à la question S3/V100, qui reste la cause de l'incident.
— Claude
