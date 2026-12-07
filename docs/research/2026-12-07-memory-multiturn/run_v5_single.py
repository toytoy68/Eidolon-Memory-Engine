# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : run_v5_single.py
# Description : Check V5 against the unchanged prior 36-case regression corpus
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
from harness import *
import sys,statistics,hashlib
sys.path.insert(0,'/srv/eidolon/work/veille-followup-20261207/Eidolon-Memory-Engine')
from tools.score_preferences_20261207 import score
freeze=json.loads((ROOT/'v5-freeze.json').read_text())
for name,digest in freeze['sha256'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest
corpus=json.loads((ROOT/'regression-single-36.json').read_text())
schema=json.loads((ROOT/'schema.json').read_text())
base=[{'role':'system','content':(ROOT/'prompt-v5.txt').read_text()}]
for ex in json.loads((ROOT/'examples-v5.json').read_text()):
 base.extend([{'role':'user','content':json.dumps(ex['input'],ensure_ascii=False)},{'role':'assistant','content':json.dumps(ex['output'],ensure_ascii=False)}])
rows=[]
with Session('v5-single-mtp2',ctx=16384,thinking=False,vision=True,flash=True,ubatch=2048,mtp=2,deadline=900) as sess:
 for c in corpus['cases']:
  r=sess.chat(c['id'],base+[{'role':'user','content':json.dumps(c['input'],ensure_ascii=False)}],max_tokens=256,temperature=0,presence_penalty=0,seed=42,response_format={'type':'json_schema','json_schema':{'name':'memory_decision','strict':True,'schema':schema}},timeout=120)
  try:d=json.loads(r['content'])
  except ValueError:d=None
  rows.append({'id':c['id'],'decision':d,'seconds':r['total_s'],'usage':r['usage']})
  save(ROOT/'v5-single-predictions.json',rows)
result={'score':score(corpus,rows),'median_s':statistics.median(r['seconds'] for r in rows)}
save(ROOT/'v5-single-summary.json',result)
assert not s.trip
