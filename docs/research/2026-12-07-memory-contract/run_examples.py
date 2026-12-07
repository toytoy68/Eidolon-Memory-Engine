# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : run_examples.py
# Description : Evaluate frozen illustrative prompt without oracle leakage or writes
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
from harness import *
import hashlib,sys,statistics
MEM=Path('/srv/eidolon/work/veille-followup-20261207/Eidolon-Memory-Engine')
sys.path.insert(0,str(MEM))
from tools.score_preferences_20261207 import score,valid
until=time.monotonic()+1200
while subprocess.run(['systemctl','is-active','--quiet','eidolon-memory-contract-20261207.service']).returncode==0:
 if time.monotonic()>until:raise TimeoutError('Previous run still active')
 time.sleep(2)
assert (ROOT/'finished.json').exists()
freeze=json.loads((ROOT/'v4-freeze.json').read_text())
for name,digest in freeze['sha256'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest
schema=json.loads((ROOT/'schema.json').read_text())
examples=json.loads((ROOT/'examples-v4.json').read_text())
assert all(valid(x['output']) for x in examples)
messages=[{'role':'system','content':(ROOT/'prompt-v4.txt').read_text()}]
for ex in examples:
 messages.extend([{'role':'user','content':json.dumps(ex['input'],ensure_ascii=False)},{'role':'assistant','content':json.dumps(ex['output'],ensure_ascii=False)}])
summary={}
for phase,corpus_file,mtp in [('v4-regression-mtp0','regression-18.json',0),('v4-new-mtp0','new-36.json',0),('v4-new-mtp2','new-36.json',2)]:
 corpus=json.loads((ROOT/corpus_file).read_text())
 assert not {c['input']['text'] for c in corpus['cases']} & {e['input']['text'] for e in examples}
 predictions=[]
 with Session(phase,ctx=16384,thinking=False,vision=True,flash=True,ubatch=2048,mtp=mtp,deadline=900) as sess:
  sess.chat('warmup',[{'role':'user','content':'Réponds uniquement OK.'}],max_tokens=16,temperature=0,presence_penalty=0)
  for case in corpus['cases']:
   r=sess.chat(case['id'],messages+[{'role':'user','content':json.dumps(case['input'],ensure_ascii=False)}],max_tokens=256,temperature=0,seed=42,presence_penalty=0,response_format={'type':'json_schema','json_schema':{'name':'memory_decision','strict':True,'schema':schema}},timeout=120)
   try:decision=json.loads(r['content'])
   except ValueError:decision=None
   predictions.append({'id':case['id'],'decision':decision,'seconds':r['total_s'],'usage':r['usage'],'finish_reason':r['finish_reason']})
   save(ROOT/(phase+'-predictions.json'),predictions)
  summary[phase]={'score':score(corpus,predictions),'median_s':statistics.median(r['seconds'] for r in predictions)}
  save(ROOT/'v4-summary.json',summary)
 if s.trip:raise RuntimeError('Hardware guard tripped')
save(ROOT/'v4-finished.json',{'complete':True,'evaluated_requests':90,'qualification_gate_passed':all(x['score']['passed']==x['score']['total'] for x in summary.values())})
print('V4_COMPLETE',flush=True)
