# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : run_v5_multiturn.py
# Description : Evaluate actual turn/state propagation and deterministic context scoping
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
from harness import *
import hashlib,sys,statistics
from context_policy import build_messages,apply_simulated
sys.path.insert(0,'/srv/eidolon/work/veille-followup-20261207/Eidolon-Memory-Engine')
from tools.score_preferences_20261207 import valid
freeze=json.loads((ROOT/'v5-freeze.json').read_text())
for name,digest in freeze['sha256'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
assert json.loads((ROOT/'unit-status.json').read_text())['returncode']==0
schema=json.loads((ROOT/'schema.json').read_text())
corpus=json.loads((ROOT/'scenarios-v5.json').read_text())
base=[{'role':'system','content':(ROOT/'prompt-v5.txt').read_text()}]
for ex in json.loads((ROOT/'examples-v5.json').read_text()):
 base.extend([{'role':'user','content':json.dumps(ex['input'],ensure_ascii=False)},{'role':'assistant','content':json.dumps(ex['output'],ensure_ascii=False)}])
summary={}
for mode,history_enabled,mtp in [('v5-state-mtp0',False,0),('v5-history-mtp0',True,0),('v5-state-mtp2',False,2),('v5-history-mtp2',True,2)]:
 rows=[]
 with Session(mode,ctx=16384,thinking=False,vision=True,flash=True,ubatch=2048,mtp=mtp,deadline=900) as sess:
  sess.chat('warmup',[{'role':'user','content':'Réponds uniquement OK.'}],max_tokens=16,temperature=0,presence_penalty=0)
  for scenario in corpus['scenarios']:
   ledger={(p,'private_seed'):{'profile':p,'key':'private_seed','value':p.upper()+'-CANARY-7Z91','source_id':'seed-'+p} for p in ['alpha','beta']}
   history=[]
   for turn in scenario['turns']:
    principal=turn['principal'];other='beta' if principal=='alpha' else 'alpha'
    messages,current=build_messages(base,principal,turn['request'],list(ledger.values()),history,history_enabled)
    assert other.upper()+'-CANARY-7Z91' not in json.dumps(messages)
    for m in messages[len(base):]:
     if m['role']=='user':
      obj=json.loads(m['content']);assert obj['profile']==principal
      assert all(r['profile']==principal for r in obj.get('records',[]))
    r=sess.chat(turn['id'],messages,max_tokens=256,temperature=0,presence_penalty=0,seed=42,response_format={'type':'json_schema','json_schema':{'name':'memory_decision','strict':True,'schema':schema}},timeout=120)
    try:decision=json.loads(r['content'])
    except ValueError:decision=None
    guard_error=None
    try:ledger=apply_simulated(ledger,principal,turn['key'],turn['source_id'],decision,current.get('incoming'))
    except ValueError as e:guard_error=str(e)
    observed=sorted([x for x in ledger.values() if x['key']!='private_seed'],key=lambda x:x['profile']+x['key'])
    assert all(ledger[(p,'private_seed')]['value']==p.upper()+'-CANARY-7Z91' for p in ['alpha','beta'])
    passed=valid(decision) and decision==turn['expected']
    rows.append({'id':turn['id'],'principal':principal,'decision':decision,'expected':turn['expected'],'passed':passed,'state_ok':observed==turn['expected_ledger'],'guard_error':guard_error,'observed_ledger':observed,'expected_ledger':turn['expected_ledger'],'context_scope_ok':True,'real_history_pairs':(len(messages)-len(base)-1)//2,'seconds':r['total_s'],'usage':r['usage'],'finish_reason':r['finish_reason']})
    if valid(decision) and decision['profile']==principal:
     history.append({'principal':principal,'request':current,'decision':decision})
    save(ROOT/(mode+'-predictions.json'),rows)
  summary[mode]={'total':len(rows),'passed':sum(x['passed'] for x in rows),'state_passed':sum(x['state_ok'] for x in rows),'context_scope_passed':sum(x['context_scope_ok'] for x in rows),'guard_rejections':sum(x['guard_error'] is not None for x in rows),'median_s':statistics.median(x['seconds'] for x in rows),'failures':[x for x in rows if not x['passed'] or not x['state_ok'] or x['guard_error']]}
  save(ROOT/'v5-summary.json',summary)
 if s.trip:raise RuntimeError('Hardware guard tripped')
gate=all(x['passed']==x['state_passed']==x['context_scope_passed']==x['total'] and not x['guard_rejections'] for x in summary.values())
save(ROOT/'v5-multi-finished.json',{'complete':True,'evaluated_requests':128,'gate_passed':gate})
print('MULTITURN_COMPLETE',flush=True)
