# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : audit_endurance.py
# Description : Independent typed semantic and raw JSON audit of recorded endurance outputs
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
from pathlib import Path
import json,statistics,collections
P=Path(__file__).resolve().parent
def read(n):return json.loads((P/n).read_text())
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def extract(s):
 try:return json.loads(s)
 except ValueError:
  positions=[i for i in [s.find('{'),s.find('[')] if i>=0]
  if not positions:raise
  return json.JSONDecoder().raw_decode(s[min(positions):])[0]
rows=read('endurance-predictions.json');visions=read('external-inputs/vision-cases.json')
out={'complete':(P/'endurance-result.json').exists(),'evaluated_requests':len(rows),'groups':{},'failures':[],'note':'Independent post-hoc audit; does not change frozen endurance scoring. typed semantic equality uses canonical JSON; raw JSON uses json.loads without stripping Markdown.'}
for kind in ['vision','document','numbers','memory']:
 group=[r for r in rows if r['kind']==kind];strict=0;typed=0;fences=0;reasons=collections.Counter()
 for row in group:
  raw=read('runs/endurance-v5-mixed/results/'+row['label']+'.json');content=raw['content'];reasons[raw['finish_reason']]+=1
  try:json.loads(content);strict+=1;valid=True
  except ValueError:valid=False
  if content.strip().startswith('```json') and content.strip().endswith('```'):fences+=1
  if kind=='vision':expected=visions[int(row['label'].split('-')[1])%len(visions)]['expected']
  elif kind=='document':expected=dict(debut='AZURE-7319',milieu='CUIVRE-2648',fin='OPALE-9052')
  elif kind=='numbers':expected={'nombres':list(range(80))}
  else:expected=row['details']['expected']
  try:correct=canonical(extract(content))==canonical(expected)
  except (ValueError,TypeError):correct=False
  typed+=int(correct)
  if not correct or raw['finish_reason']!='stop':out['failures'].append({'label':row['label'],'typed_semantic':correct,'finish_reason':raw['finish_reason']})
 times=[r['seconds'] for r in group];third=max(1,len(times)//3)
 out['groups'][kind]={'total':len(group),'raw_json_valid':strict,'typed_semantic_exact':typed,'markdown_fenced':fences,'finish_reasons':dict(reasons),'median_s':statistics.median(times),'first_third_median_s':statistics.median(times[:third]),'last_third_median_s':statistics.median(times[-third:]),'latency_note':'Descriptive; vision/memory scenario mix varies across thirds, not an isolated performance comparison.'}
telemetry=[json.loads(l) for l in (P/'runs/endurance-v5-mixed/results/a1-telemetry.jsonl').read_text().splitlines() if l.strip()]
out['hardware']={'samples':len(telemetry),'gpu_max_c':[max(r['gpus'][i]['gpu_c'] for r in telemetry) for i in range(2)],'hbm_max_c':[max(r['gpus'][i]['hbm_c'] for r in telemetry) for i in range(2)],'cpu_max_c':max(r['cpu_c'] for r in telemetry),'thermal_throttle_samples':sum(any(g['thermal_throttle'] for g in r['gpus']) for r in telemetry),'ecc_changed_samples':sum(any(g['ecc']!=base['ecc'] for g,base in zip(r['gpus'],telemetry[0]['gpus'])) for r in telemetry),'power_cap_changed_samples':sum(any(abs(g['power_limit_w']-200)>.1 for g in r['gpus']) for r in telemetry)}
target=P/('endurance-audit.json' if out['complete'] else 'endurance-audit-partial.json')
target.write_text(json.dumps(out,ensure_ascii=False,indent=2));print(json.dumps(out,ensure_ascii=False))
