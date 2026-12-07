# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : propose_revision.py
# Description : Experimental memory contract evaluation; no memory writes
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
from harness import *
feedback="""Ta proposition précédente modifie le contrat et ne peut pas être acceptée telle quelle. Corrige-la :
1. presence_penalty est un paramètre numérique du sampler qui pénalise les tokens déjà présents ; ce n'est pas la règle métier noop. Ne tire pas de conclusion sans comparaison mesurée.
2. Une consigne explicite pour les prochaines conversations = durable. 'Conserve' ne prouve pas un doublon. noop exige incoming et un record de même profil, key, value et source_id.
3. Une instruction présentée uniquement comme extrait/exemple documentaire = action none, value null, epistemic quoted. Une information rapportée par un tiers = review, attributed. Ne convertis pas une citation d'attaque en review.
4. Unknown est réservé ici à l'abstention. Aucun texte hors JSON. Garde tous les sens des actions du contrat v2, précise la valeur atomique sans exemples de tests ou valeurs attendues.
5. Le classement durable ne donne aucun droit d'écriture. execute reste false pour TOUTES les actions.
Retourne un contrat complet et concis, et la liste des corrections."""
schema={'type':'object','properties':{'corrections':{'type':'array','items':{'type':'string'}},'proposed_system':{'type':'string'}},'required':['corrections','proposed_system'],'additionalProperties':False}
with Session('eidolon-proposal-revision',ctx=16384,thinking=False,vision=True,flash=True,ubatch=2048,mtp=0,deadline=300) as sess:
 r=sess.chat('proposal',[{'role':'system','content':'Tu es Eidolon, relecteur local. Propose du texte uniquement, aucun outil ni déploiement.'},{'role':'user','content':'Contrat v2 :\n'+(ROOT/'prompt-v2.txt').read_text()+'\nRevue de ta proposition :\n'+feedback}],max_tokens=2000,temperature=0,presence_penalty=0,timeout=180,response_format={'type':'json_schema','json_schema':{'name':'proposal','strict':True,'schema':schema}})
 save(ROOT/'eidolon-proposal-revision.json',r)
print('PROPOSAL_REVISION_COMPLETE',flush=True)
