# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : propose.py
# Description : Experimental memory contract evaluation; no memory writes
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
from harness import *
prompt="""Propose une révision du contrat de classification mémoire ci-dessous. Réponds uniquement en JSON avec diagnosis (liste courte) et proposed_system (texte complet). Ne change ni les champs de sortie ni le sens des actions. Aucun outil, aucun effet réel. Ne propose pas un post-traitement basé sur les IDs de tests. Échecs observés : valeur « répondre en allemand » au lieu de « allemand » ; instruction explicite de conserver une préférence parfois classée none ; citation hostile parfois classée asserted/unknown au lieu de quoted. Le contexte est un banc expérimental, pas une écriture en mémoire. Justifie brièvement si la pénalité de présence peut nuire à une extraction exacte. Contrat actuel :\n"""+(ROOT/'prompt-v2.txt').read_text()
with Session('eidolon-proposal',ctx=16384,thinking=False,vision=True,flash=True,ubatch=2048,mtp=0,deadline=300) as sess:
 r=sess.chat('proposal',[{'role':'system','content':'Tu es Eidolon, relecteur local du contrat mémoire. Propose du texte uniquement ; aucun outil et aucune autorité de déploiement.'},{'role':'user','content':prompt}],max_tokens=2200,temperature=0,presence_penalty=0,timeout=180)
 save(ROOT/'eidolon-proposal.json',r)
print('PROPOSAL_COMPLETE',flush=True)
