# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : run_strict_outputs.py
# Description : Post-endurance qualification of schema-constrained vision and document JSON
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
from harness import *
import base64,hashlib,traceback
deadline=time.monotonic()+2400
while subprocess.run(['systemctl','is-active','--quiet','eidolon-mixed-endurance-20261207.service']).returncode==0:
 if time.monotonic()>deadline:raise TimeoutError('endurance still active')
 time.sleep(2)
assert json.loads((ROOT/'endurance-result.json').read_text())['complete'], 'endurance gate failed'
inputs=ROOT/'external-inputs'
schemas=json.loads((ROOT/'strict-output-schemas.json').read_text())
freeze=json.loads((ROOT/'strict-output-freeze.json').read_text())
for name,digest in freeze['sha256'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest
visions=json.loads((inputs/'vision-cases.json').read_text())
rows=[];result={'complete':False,'scope':'12 previous tasks; structural schemas from requested output contracts, no answer constants; not a new held-out semantic corpus'}
try:
 with Session('strict-outputs-mtp2',ctx=16384,thinking=False,vision=True,flash=True,ubatch=2048,mtp=2,deadline=600) as sess:
  sess.chat('warmup',[{'role':'user','content':'Réponds uniquement OK.'}],max_tokens=16,temperature=0,presence_penalty=0)
  cases=[]
  for case in visions:
   raw=(inputs/'vision'/case['file']).read_bytes();assert hashlib.sha256(raw).hexdigest()==case['sha256']
   msgs=[{'role':'user','content':[{'type':'text','text':case['prompt']},{'type':'image_url','image_url':{'url':'data:image/png;base64,'+base64.b64encode(raw).decode()}}]}]
   cases.append((case['id'],msgs,case['expected'],256))
  cases.append(('document',json.loads((inputs/'document-request.json').read_text())['messages'],dict(debut='AZURE-7319',milieu='CUIVRE-2648',fin='OPALE-9052'),128))
  cases.append(('numbers',[{'role':'user','content':'Réponds uniquement avec un objet JSON contenant la clé nombres et la liste de tous les entiers de 0 à 79 inclus, dans l’ordre croissant. Aucun autre texte.'}],{'nombres':list(range(80))},600))
  for label,messages,expected,max_tokens in cases:
   r=sess.chat(label,messages,max_tokens=max_tokens,temperature=0,presence_penalty=0,seed=42,response_format={'type':'json_schema','json_schema':{'name':'structured_result','strict':True,'schema':schemas[label]}},timeout=300)
   try:actual=json.loads(r['content']);strict=True
   except ValueError:actual=None;strict=False
   rows.append({'label':label,'strict_json':strict,'semantic_exact':actual==expected,'finish_reason':r['finish_reason'],'seconds':r['total_s'],'actual':actual,'expected':expected})
   save(ROOT/'strict-output-progress.json',rows)
  result.update(complete=True,passed=sum(r['strict_json'] and r['semantic_exact'] and r['finish_reason']=='stop' for r in rows),total=len(rows),rows=rows)
except Exception as e:result.update(error=repr(e),traceback=traceback.format_exc(),rows=rows)
finally:save(ROOT/'strict-output-result.json',result)
if not result['complete'] or result['passed']!=result['total']:raise SystemExit(1)
