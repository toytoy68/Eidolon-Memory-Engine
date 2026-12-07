# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : run_v5.py
# Description : Sequence isolated research sessions without concurrent GPU load
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
import pathlib,subprocess,time,json
p=pathlib.Path(__file__).parent
until=time.monotonic()+1200
while subprocess.run(['systemctl','is-active','--quiet','eidolon-memory-multiturn-20261207.service']).returncode==0:
 if time.monotonic()>until:raise TimeoutError('V4 still active')
 time.sleep(2)
assert (p/'finished.json').exists()
for script in ['run_v5_multiturn.py','run_v5_single.py']:
 subprocess.run(['/usr/bin/python3','-u',str(p/script)],check=True,cwd=p)
multi=json.loads((p/'v5-multi-finished.json').read_text());single=json.loads((p/'v5-single-summary.json').read_text())
gate=multi['gate_passed'] and single['score']['passed']==single['score']['total']
(p/'v5-finished.json').write_text(json.dumps({'complete':True,'gate_passed':gate,'evaluated_requests':164},indent=2))
print('V5_COMPLETE gate='+str(gate),flush=True)
