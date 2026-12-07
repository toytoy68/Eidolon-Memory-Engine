# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : support_full.py
# Description : Experimental memory contract evaluation; no memory writes
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
MAX_SECONDS=3600
from pathlib import Path
import os,json,time,subprocess,threading,signal,urllib.request,urllib.error,traceback,math
import pynvml as nv
import re
BASE=Path(__file__).resolve().parent
UUIDS=['GPU-a7716f02-4fbb-b36c-8b0c-2ec78c75be75','GPU-c9d9173f-6303-6998-7a60-a379b9a0d60b']
PORT=18084
server=None
stop=threading.Event()
trip=[]
rows=[]
started=time.time()
def save(name,value):
 p=BASE/name;p.parent.mkdir(exist_ok=True,parents=True)
 t=p.with_suffix(p.suffix+'.tmp');t.write_text(json.dumps(value,ensure_ascii=False,indent=2));t.replace(p)
def terminate():
 if server and server.poll() is None:
  try:os.killpg(server.pid,signal.SIGTERM)
  except ProcessLookupError:pass
def sample():
 cpu=[]
 for d in Path('/sys/class/hwmon').glob('hwmon*'):
  if (d/'name').read_text().strip()=='k10temp':
   for l in d.glob('temp*_label'):
    if l.read_text().strip()=='Tdie':cpu.append(float(l.with_name(l.name.replace('_label','_input')).read_text())/1000)
 if not cpu:raise RuntimeError('CPU Tdie unavailable')
 out={'epoch':time.time(),'cpu_c':max(cpu),'gpus':[]}
 for u,h in zip(UUIDS,handles):
  f=nv.nvmlDeviceGetFieldValues(h,[nv.NVML_FI_DEV_MEMORY_TEMP])[0]
  if f.nvmlReturn!=nv.NVML_SUCCESS:raise RuntimeError('HBM sensor unavailable')
  attr={nv.NVML_VALUE_TYPE_DOUBLE:'dVal',nv.NVML_VALUE_TYPE_UNSIGNED_INT:'uiVal',nv.NVML_VALUE_TYPE_UNSIGNED_LONG:'ulVal',nv.NVML_VALUE_TYPE_UNSIGNED_LONG_LONG:'ullVal',nv.NVML_VALUE_TYPE_SIGNED_LONG_LONG:'sllVal'}[f.valueType]
  if not -2<=time.time()-f.timestamp/1e6<=5:raise RuntimeError('HBM sensor stale')
  m=nv.nvmlDeviceGetMemoryInfo(h)
  ecc=[nv.nvmlDeviceGetTotalEccErrors(h,e,c) for e in [nv.NVML_MEMORY_ERROR_TYPE_CORRECTED,nv.NVML_MEMORY_ERROR_TYPE_UNCORRECTED] for c in [nv.NVML_VOLATILE_ECC,nv.NVML_AGGREGATE_ECC]]
  reasons=nv.nvmlDeviceGetCurrentClocksThrottleReasons(h)
  out['gpus'].append(dict(uuid=u,gpu_c=nv.nvmlDeviceGetTemperature(h,nv.NVML_TEMPERATURE_GPU),hbm_c=float(getattr(f.value,attr)),vram_mib=m.used/1048576,power_w=nv.nvmlDeviceGetPowerUsage(h)/1000,power_limit_w=nv.nvmlDeviceGetPowerManagementLimit(h)/1000,ecc=ecc,thermal_throttle=bool(reasons&(nv.nvmlClocksThrottleReasonHwThermalSlowdown|nv.nvmlClocksThrottleReasonSwThermalSlowdown))))
 mem={}
 for line in Path('/proc/meminfo').read_text().splitlines():
  k,v=line.split(':',1)
  if k in ['MemAvailable','SwapFree','SwapTotal']:mem[k]=int(v.split()[0])*1024
 out['host_memory']=mem
 if server and server.poll() is None:
  try:
   for line in Path('/proc/'+str(server.pid)+'/status').read_text().splitlines():
    if line.startswith('VmRSS:'):out['server_rss_mib']=int(line.split()[1])/1024
  except FileNotFoundError:pass
 if server and server.poll() is None:
  pids={server.pid}
  for handle in handles:
   pids.update(p.pid for p in nv.nvmlDeviceGetComputeRunningProcesses(handle))
  processes=[]
  for pid in sorted(pids):
   try:
    values={}
    for line in Path('/proc/'+str(pid)+'/status').read_text().splitlines():
     if line.startswith(('VmRSS:','VmHWM:')):values[line.split(':',1)[0]]=int(line.split()[1])/1024
    try:
     for line in Path('/proc/'+str(pid)+'/smaps_rollup').read_text().splitlines():
      if line.startswith('Pss:'):values['Pss']=int(line.split()[1])/1024
    except (OSError,ValueError):pass
    processes.append(dict(pid=pid,**values))
   except (OSError,ValueError):pass
  out['inference_process_memory_mib']=processes
  out['inference_rss_sum_mib']=sum(x.get('VmRSS',0) for x in processes)
  if processes and all('Pss' in x for x in processes):out['inference_pss_sum_mib']=sum(x['Pss'] for x in processes)
 try:
  with urllib.request.urlopen('http://192.168.1.197/rpc/PM1.GetStatus?id=0',timeout=1) as r:meter=json.load(r)
  out['meter']={'epoch':time.time(),'power_w':float(meter['apower']),'scope':'upstream UPS, shared installation; not GPU-only or X399-only'}
 except Exception:out['meter']=None
 return out
def check(s,baseline):
 if s['cpu_c']>=70:raise RuntimeError('CPU >=70C')
 for g,old in zip(s['gpus'],baseline['gpus']):
  if not (0<=g['gpu_c']<83 and 0<=g['hbm_c']<83):raise RuntimeError('GPU/HBM >=83C or invalid')
  if g['ecc']!=old['ecc']:raise RuntimeError('New ECC error')
  if g['thermal_throttle']:raise RuntimeError('Thermal throttle')
  if abs(g['power_limit_w']-200)>.1:raise RuntimeError('Power cap changed')
def monitor():
 last_kernel=0
 try:
  with (BASE/'results/a1-telemetry.jsonl').open('w') as f:
   while not stop.is_set():
    s=sample();check(s,baseline);rows.append(s);f.write(json.dumps(s)+'\n');f.flush()
    if time.time()-started>MAX_SECONDS:raise RuntimeError('Session wall time budget exceeded')
    if time.monotonic()-last_kernel>10:
     kernel=subprocess.check_output(['sudo','-n','journalctl','-k','-b','--since','@'+str(int(started)),'--no-pager'],text=True,timeout=4)
     (BASE/'results/a1-kernel.log').write_text(kernel)
     if re.search(r'NVRM: Xid|GPU has fallen off|Hardware Error|Machine check|hard LOCKUP|soft lockup',kernel,re.I):raise RuntimeError('New kernel hardware error')
     last_kernel=time.monotonic()
    stop.wait(1)
 except BaseException as e:
  trip.append(str(e));save('results/a1-guard-trip.json',{'error':str(e),'epoch':time.time()});terminate()
def api(path,payload=None,timeout=10):
 req=urllib.request.Request('http://127.0.0.1:'+str(PORT)+path,data=None if payload is None else json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=timeout) as r:return json.load(r)
def chat(label,messages,extra=None):
 if trip:raise RuntimeError(str(trip))
 payload={'model':'qwen4-local','messages':messages,'max_tokens':512,'temperature':.7,'top_p':.8,'top_k':20,'min_p':0,'presence_penalty':1.5,'seed':42+(int(label.rsplit('-',1)[-1]) if label.rsplit('-',1)[-1].isdigit() else 0),'stream':True,'stream_options':{'include_usage':True},'cache_prompt':False}
 if extra:payload.update(extra)
 save('inputs/'+label+'.json',payload)
 req=urllib.request.Request('http://127.0.0.1:'+str(PORT)+'/v1/chat/completions',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
 t=time.monotonic();first_event=None;first_text=None;events=[];content='';calls={};usage={};finish=None
 with urllib.request.urlopen(req,timeout=180) as r:
  for line in r:
   if trip:raise RuntimeError(str(trip))
   if time.monotonic()-t>240:raise TimeoutError('request total timeout')
   if not line.startswith(b'data:'):continue
   raw=line[5:].strip()
   if raw==b'[DONE]':break
   ev=json.loads(raw);events.append(ev)
   if ev.get('usage'):usage=ev['usage']
   for ch in ev.get('choices',[]):
    d=ch.get('delta',{})
    if any(d.get(k) for k in ['content','reasoning_content','tool_calls']) and first_event is None:first_event=time.monotonic()-t
    if d.get('content'):
     if first_text is None:first_text=time.monotonic()-t
     content+=d['content']
    if ch.get('finish_reason'):finish=ch['finish_reason']
    for c in d.get('tool_calls',[]):
     v=calls.setdefault(c['index'],{'id':'','type':'function','function':{'name':'','arguments':''}})
     if c.get('id'):v['id']=c['id']
     for k in ['name','arguments']:
      if c.get('function',{}).get(k):v['function'][k]+=c['function'][k]
 result=dict(label=label,content=content,tool_calls=list(calls.values()),first_event_s=first_event,first_text_s=first_text,total_s=time.monotonic()-t,usage=usage,finish_reason=finish,events=events)
 save('results/'+label+'.json',result);print(label,json.dumps({k:v for k,v in result.items() if k!='events'},ensure_ascii=False),flush=True)
 return result
