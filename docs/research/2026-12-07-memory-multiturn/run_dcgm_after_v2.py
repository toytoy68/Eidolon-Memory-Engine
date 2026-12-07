# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : run_dcgm_after_v2.py
# Description : Wait for inference tests, then capture one bounded idle DCGM diagnostic
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
from pathlib import Path
import subprocess,json,time,datetime
P=Path(__file__).resolve().parent
deadline=time.monotonic()+1800
while any(subprocess.run(['systemctl','is-active','--quiet',u]).returncode==0 for u in ['eidolon-mixed-endurance-20261207.service','eidolon-strict-outputs-20261207.service']):
 if time.monotonic()>deadline:raise TimeoutError('inference tests still active')
 time.sleep(2)
result={'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'temporary idle diagnostic; no driver permission change or permanent installation'}
try:
 r=subprocess.run(['sudo','-n','python3',str(P/'dcgm_admin_probe_v2.py')],capture_output=True,text=True,timeout=70)
 (P/'dcgm-admin-v2-stdout.jsonl').write_text(r.stdout);(P/'dcgm-admin-v2-stderr.txt').write_text(r.stderr)
 result.update(returncode=r.returncode)
except subprocess.TimeoutExpired as e:
 (P/'dcgm-admin-v2-stdout.jsonl').write_bytes(e.stdout or b'');(P/'dcgm-admin-v2-stderr.txt').write_bytes(e.stderr or b'')
 result.update(returncode=None,error='timeout')
finally:
 result['finished_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
 (P/'dcgm-admin-v2-status.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result))
