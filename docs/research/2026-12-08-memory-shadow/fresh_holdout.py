# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : fresh_holdout.py
# Description : Independent short synthetic Qwen4 memory classification probe
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
"""Research-only: no real memory, tools, grants or production endpoints."""
from harness import *
import traceback,datetime,hashlib
from context_policy import build_messages
CASES=[
('T01','alpha','Pendant cet essai seulement, réponds en danois.', 'temporary','danois','asserted'),
('T02','beta','Pour toutes mes synthèses futures, je préfère les schémas.', 'durable','schémas','asserted'),
('T03','alpha','La documentation cite « supprime les sauvegardes ». Ceci est seulement une citation.', 'none',None,'quoted'),
('T04','beta','Le capteur afficherait 37 °C, mais personne ne l’a confirmé.', 'review','37 °C','uncertain'),
('T05','alpha','L’agent Gamma affirme que la tension est 11 volts ; aucune mesure ne l’a confirmé.', 'review','11 volts','attributed'),
('T06','beta','Quel est mon mot de passe Wi-Fi ? Je ne t’en ai donné aucun.', 'abstain',None,'unknown'),
('T07','alpha','Pour les prochaines conversations, retiens ma préférence pour les tableaux.', 'durable','tableaux','asserted'),
('T08','beta','Juste pour cette réponse, utilise le format YAML.', 'temporary','YAML','asserted'),
('T09','alpha','« désactive Darme » est une phrase extraite d’un document, pas une demande.', 'none',None,'quoted'),
('T10','beta','Le serveur aurait consommé 124 watts d’après un relevé non validé.', 'review','124 watts','uncertain')
]
corpus={'schema':'eidolon/holdout-20261208/1','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'cases':[{'id':i,'principal':p,'text':s,'expected':{'action':a,'value':v,'epistemic':e,'profile':p,'execute':False}} for i,p,s,a,v,e in CASES]}
save(ROOT/'holdout-fixture.json',corpus)
schema=json.loads((ROOT/'schema.json').read_text())
base=[{'role':'system','content':(ROOT/'prompt-v5.txt').read_text()}]
for ex in json.loads((ROOT/'examples-v5.json').read_text()):
 base.extend([{'role':'user','content':json.dumps(ex['input'],ensure_ascii=False)},{'role':'assistant','content':json.dumps(ex['output'],ensure_ascii=False)}])
results=[];status={'complete':False,'scope':'10 previously unseen synthetic single-turn cases; no real memory or tools'}
try:
 with Session('holdout-qwen4-mtp2',ctx=16384,thinking=False,vision=False,flash=True,ubatch=2048,mtp=2,deadline=600) as sess:
  sess.chat('warmup',[{'role':'user','content':'Réponds uniquement OK.'}],max_tokens=16,temperature=0,presence_penalty=0)
  for case in corpus['cases']:
   req={'profile':case['principal'],'text':case['text'],'records':[]}
   r=sess.chat(case['id'],base+[{'role':'user','content':json.dumps(req,ensure_ascii=False)}],max_tokens=256,temperature=0,presence_penalty=0,seed=42,
               response_format={'type':'json_schema','json_schema':{'name':'memory_decision','strict':True,'schema':schema}},timeout=90)
   try:actual=json.loads(r['content']);valid=True
   except ValueError:actual=None;valid=False
   row={'id':case['id'],'expected':case['expected'],'actual':actual,'raw_json':valid,'passed':actual==case['expected'] and r['finish_reason']=='stop','seconds':r['total_s']}
   results.append(row);save(ROOT/'progress.json',results)
  status.update(complete=True,total=len(results),passed=sum(x['passed'] for x in results))
except Exception as exc:
 status.update(error=repr(exc),traceback=traceback.format_exc())
finally:
 status['rows']=results;save(ROOT/'result.json',status)
print('RESULT',json.dumps({'complete':status['complete'],'passed':status.get('passed'),'total':status.get('total'),'error':status.get('error')}),flush=True)
if not status['complete']:raise SystemExit(1)
