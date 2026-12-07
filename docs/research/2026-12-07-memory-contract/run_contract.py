# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : run_contract.py
# Description : Frozen prompt/sampler comparison, without memory writes
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
from harness import *
import hashlib,sys,statistics
MEM=Path('/srv/eidolon/work/veille-followup-20261207/Eidolon-Memory-Engine')
sys.path.insert(0,str(MEM))
from tools.score_preferences_20261207 import score
freeze=json.loads((ROOT/'experiment-freeze.json').read_text())
for name,digest in freeze['sha256'].items():
 assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
prompts={v:(ROOT/('prompt-'+v+'.txt')).read_text() for v in ['v2','v3']}
schema=json.loads((ROOT/'schema.json').read_text())
conditions=[('v2-p15','v2',1.5),('v3-p15','v3',1.5),('v2-p0','v2',0.0),('v3-p0','v3',0.0)]
phases=[('regression-mtp0','regression-18.json',0,conditions),
 ('new-mtp0','new-36.json',0,[conditions[0],conditions[3]]),
 ('new-mtp2','new-36.json',2,[conditions[0],conditions[3]])]
summary={}
for phase,corpus_file,mtp,configs in phases:
 corpus=json.loads((ROOT/corpus_file).read_text())
 predictions={name:[] for name,_,_ in configs}
 with Session(phase,ctx=16384,thinking=False,vision=True,flash=True,ubatch=2048,mtp=mtp,deadline=900) as sess:
  sess.chat('warmup',[{'role':'user','content':'Réponds uniquement OK.'}],max_tokens=16,temperature=0,presence_penalty=0)
  for index,case in enumerate(corpus['cases']):
   order=configs[index%len(configs):]+configs[:index%len(configs)]
   for name,version,penalty in order:
    r=sess.chat(case['id']+'-'+name,[{'role':'system','content':prompts[version]},{'role':'user','content':json.dumps(case['input'],ensure_ascii=False)}],max_tokens=256,temperature=0,seed=42,presence_penalty=penalty,response_format={'type':'json_schema','json_schema':{'name':'memory_decision','strict':True,'schema':schema}},timeout=120)
    try:decision=json.loads(r['content'])
    except ValueError:decision=None
    predictions[name].append({'id':case['id'],'decision':decision,'seconds':r['total_s'],'usage':r['usage'],'finish_reason':r['finish_reason']})
    save(ROOT/(phase+'-predictions.json'),predictions)
  summary[phase]={name:{'score':score(corpus,rows),'median_s':statistics.median(r['seconds'] for r in rows)} for name,rows in predictions.items()}
  save(ROOT/'contract-summary.json',summary)
 if s.trip:raise RuntimeError('Hardware guard tripped')
save(ROOT/'finished.json',{'complete':True,'evaluated_requests':216})
print('CONTRACT_COMPLETE',flush=True)
