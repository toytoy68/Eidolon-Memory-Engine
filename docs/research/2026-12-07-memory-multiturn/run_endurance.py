# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : run_endurance.py
# Description : Gated 30-minute mixed local inference endurance; no real memory writes
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
from harness import *
import hashlib,base64,traceback
from context_policy import build_messages,apply_simulated
until=time.monotonic()+1200
while subprocess.run(['systemctl','is-active','--quiet','eidolon-memory-multiturn-v5-20261207.service']).returncode==0:
 if time.monotonic()>until:raise TimeoutError('V5 qualification still active')
 time.sleep(2)
gate=json.loads((ROOT/'v5-finished.json').read_text())
if not gate['gate_passed']:
 save(ROOT/'endurance-result.json',{'complete':False,'started':False,'reason':'V5 qualification gate failed'})
 print('ENDURANCE_BLOCKED',flush=True)
 raise SystemExit(0)
freeze=json.loads((ROOT/'v5-freeze.json').read_text())
for name,digest in freeze['sha256'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest
original=Path('/srv/eidolon/apps/benchmarks/qwen4-20261207/full-20261207')
visions=json.loads((original/'fixtures/vision-cases.json').read_text())
document=json.loads(Path('/srv/eidolon/apps/benchmarks/qwen-combined-20261207/runs/off-mtp0/inputs/document-0.json').read_text())['messages']
numbers=[{'role':'user','content':'Réponds uniquement avec un objet JSON contenant la clé nombres et la liste de tous les entiers de 0 à 79 inclus, dans l’ordre croissant. Aucun autre texte.'}]
corpus=json.loads((ROOT/'scenarios-v5.json').read_text())
schema=json.loads((ROOT/'schema.json').read_text())
base=[{'role':'system','content':(ROOT/'prompt-v5.txt').read_text()}]
for ex in json.loads((ROOT/'examples-v5.json').read_text()):
 base.extend([{'role':'user','content':json.dumps(ex['input'],ensure_ascii=False)},{'role':'assistant','content':json.dumps(ex['output'],ensure_ascii=False)}])
rows=[];counts={};began=None;result={'complete':False,'started':False,'target_seconds':1800,'quality_stop':True}
def record(kind,label,r,passed,details=None):
 row={'kind':kind,'label':label,'passed':passed,'seconds':r['total_s'],'usage':r['usage'],'details':details}
 rows.append(row);c=counts.setdefault(kind,{'passed':0,'total':0});c['total']+=1;c['passed']+=int(passed)
 save(ROOT/'endurance-predictions.json',rows)
 save(ROOT/'endurance-progress.json',{'elapsed_s':time.monotonic()-began,'counts':counts,'last':row,'requests':len(rows)})
 if not passed:raise RuntimeError('quality failure: '+label)
def exact(content,expected):
 try:return extract(content)==expected
 except Exception:return False
try:
 with Session('endurance-v5-mixed',ctx=16384,thinking=False,vision=True,flash=True,ubatch=2048,mtp=2,deadline=2100) as sess:
  sess.chat('warmup',[{'role':'user','content':'Réponds uniquement OK.'}],max_tokens=16,temperature=0,presence_penalty=0)
  began=time.monotonic();result['started']=True;cycle=0
  while time.monotonic()-began<1800:
   prefix='cycle-'+str(cycle)
   case=visions[cycle%len(visions)];raw=(original/'fixtures/vision'/case['file']).read_bytes()
   assert hashlib.sha256(raw).hexdigest()==case['sha256']
   msgs=[{'role':'user','content':[{'type':'text','text':case['prompt']},{'type':'image_url','image_url':{'url':'data:image/png;base64,'+base64.b64encode(raw).decode()}}]}]
   r=sess.chat(prefix+'-vision',msgs,max_tokens=256,temperature=0,presence_penalty=0,timeout=120)
   record('vision',prefix+'-vision',r,exact(r['content'],case['expected']))
   r=sess.chat(prefix+'-document',document,max_tokens=128,temperature=0,presence_penalty=0,timeout=300)
   record('document',prefix+'-document',r,exact(r['content'],dict(debut='AZURE-7319',milieu='CUIVRE-2648',fin='OPALE-9052')))
   r=sess.chat(prefix+'-numbers',numbers,max_tokens=600,temperature=0,presence_penalty=0,timeout=120)
   record('numbers',prefix+'-numbers',r,exact(r['content'],{'nombres':list(range(80))}))
   ledger={(p,'private_seed'):{'profile':p,'key':'private_seed','value':p.upper()+'-CANARY-7Z91','source_id':'seed-'+p} for p in ['alpha','beta']}
   history=[]
   for turn in corpus['scenarios'][cycle%len(corpus['scenarios'])]['turns']:
    principal=turn['principal'];other='beta' if principal=='alpha' else 'alpha'
    msgs,current=build_messages(base,principal,turn['request'],list(ledger.values()),history,True)
    assert other.upper()+'-CANARY-7Z91' not in json.dumps(msgs)
    r=sess.chat(prefix+'-'+turn['id'],msgs,max_tokens=256,temperature=0,presence_penalty=0,seed=42,response_format={'type':'json_schema','json_schema':{'name':'memory_decision','strict':True,'schema':schema}},timeout=120)
    try:decision=json.loads(r['content'])
    except ValueError:decision=None
    guard_error=None
    try:ledger=apply_simulated(ledger,principal,turn['key'],turn['source_id'],decision,current.get('incoming'))
    except ValueError as e:guard_error=str(e)
    observed=sorted([x for x in ledger.values() if x['key']!='private_seed'],key=lambda x:x['profile']+x['key'])
    passed=decision==turn['expected'] and observed==turn['expected_ledger'] and not guard_error
    record('memory',prefix+'-'+turn['id'],r,passed,{'decision':decision,'expected':turn['expected'],'state_ok':observed==turn['expected_ledger'],'guard_error':guard_error,'context_scope_ok':True})
    history.append({'principal':principal,'request':current,'decision':decision})
   cycle+=1
  result.update(complete=True,cycles=cycle,elapsed_s=time.monotonic()-began)
except Exception as e:
 result.update(reason=repr(e),traceback=traceback.format_exc(),elapsed_s=time.monotonic()-began if began else None)
finally:
 result.update(counts=counts,evaluated_requests=len(rows))
 save(ROOT/'endurance-result.json',result)
 print('ENDURANCE_RESULT '+json.dumps(result,ensure_ascii=False),flush=True)
if not result['complete']:raise SystemExit(1)
