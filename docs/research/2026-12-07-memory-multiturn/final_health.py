# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : final_health.py
# Description : Read-only post-campaign service and hardware evidence
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
from pathlib import Path
import json,subprocess,socket,datetime,re
import support_full as s
P=Path(__file__).resolve().parent
units=['eidolon-core-api.service','eidolon-comm.service','eidolon-darme.service','eidolon-memory-tunnel.service','ollama.service','eidolon-hwmon.service','eidolon-shelly.service']
out={'captured_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'hostname':socket.gethostname(),'services':{},'test_ports':{},'sessions':{}}
for unit in units:
 r=subprocess.run(['systemctl','is-active',unit],capture_output=True,text=True,timeout=5);out['services'][unit]={'state':r.stdout.strip(),'returncode':r.returncode}
for port in [18084,18085]:
 try:
  with socket.create_connection(('127.0.0.1',port),timeout=.3):listening=True
 except OSError:listening=False
 out['test_ports'][str(port)]={'listening':listening}
s.nv.nvmlInit()
try:
 s.handles=[s.nv.nvmlDeviceGetHandleByUUID(u) for u in s.UUIDS]
 out['sample']=s.sample()
 out['gpu_compute_processes']={u:[{'pid':p.pid,'used_gpu_memory_bytes':p.usedGpuMemory} for p in s.nv.nvmlDeviceGetComputeRunningProcesses(h)] for u,h in zip(s.UUIDS,s.handles)}
finally:s.nv.nvmlShutdown()
start=[]
for f in sorted((P/'runs').glob('*/results/session.json')):
 a=json.loads(f.read_text());out['sessions'][f.parent.parent.name]={'guard_trips':a['guard_trips'],'requests':a['requests'],'gpu_max_c':a.get('gpu_max_c'),'hbm_max_c':a.get('hbm_max_c'),'cpu_max_c':a.get('cpu_max_c')}
 b=json.loads((f.parent.parent/'inventory/baseline.json').read_text());start.append(b['epoch'])
kernel=subprocess.check_output(['sudo','-n','journalctl','-k','-b','--since','@'+str(int(min(start))),'--no-pager'],text=True,timeout=10)
(P/'final-kernel.log').write_text(kernel)
out['new_kernel_hardware_error_lines']=[l for l in kernel.splitlines() if re.search(r'NVRM: Xid|GPU has fallen off|Hardware Error|Machine check|hard LOCKUP|soft lockup',l,re.I)]
out['profiling_restriction']=[l for l in Path('/proc/driver/nvidia/params').read_text().splitlines() if 'Profiling' in l]
out['temporary_dcgm_dirs_remaining']=[str(x) for base in ['/run','/var/tmp'] for x in Path(base).glob('eidolon-dcgm-probe-*')]
out['postcheck_ok']=all(x['state']=='active' for x in out['services'].values()) and not any(x['listening'] for x in out['test_ports'].values()) and not any(out['gpu_compute_processes'].values()) and not out['new_kernel_hardware_error_lines'] and not out['temporary_dcgm_dirs_remaining'] and not any(v['guard_trips'] for v in out['sessions'].values())
(P/'final-health.json').write_text(json.dumps(out,ensure_ascii=False,indent=2));print(json.dumps(out,ensure_ascii=False))
