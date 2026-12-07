# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : harness.py
# Description : Experimental memory contract evaluation; no memory writes
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
from pathlib import Path
import sys,os,json,time,subprocess,threading,signal,urllib.request,urllib.error,statistics
ROOT=Path(__file__).resolve().parent
OLD=Path('/srv/eidolon/apps/benchmarks/qwen4-20261207')
sys.path.insert(0,str(OLD))
import support_full as s
def save(p,obj):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);t=p.with_suffix(p.suffix+'.tmp');t.write_text(json.dumps(obj,ensure_ascii=False,indent=2));t.replace(p)
def extract(text):
 try:return json.loads(text)
 except ValueError:
  positions=[p for p in [text.find('{'),text.find('[')] if p>=0]
  if not positions:raise
  return json.JSONDecoder().raw_decode(text[min(positions):])[0]
class Session:
 def __init__(self,name,engine='qwen',ctx=8192,mtp=0,thinking=True,vision=False,deadline=1800,flash=False,variant="baseline",kv="f16",ubatch=128,split="1,1"):
  self.split=split;self.flash=flash;self.variant=variant;self.kv=kv;self.ubatch=ubatch;self.name=name;self.engine=engine;self.ctx=ctx;self.mtp=mtp;self.thinking=thinking;self.vision=vision;self.dir=ROOT/'runs'/name;self.deadline=deadline
  self.port=18084 if engine=='qwen' else 18085
  for d in ['results','inputs','logs','inventory']:(self.dir/d).mkdir(parents=True,exist_ok=True)
  self.results=[];self.last_activity=time.time()
 def __enter__(self):
  s.MAX_SECONDS=self.deadline+30;s.BASE=self.dir;s.PORT=self.port;s.server=None;s.stop=threading.Event();s.trip=[];s.rows=[];s.started=time.time()
  s.nv.nvmlInit();s.handles=[s.nv.nvmlDeviceGetHandleByUUID(u) for u in s.UUIDS]
  try:
   for handle in s.handles:
    if s.nv.nvmlDeviceGetComputeRunningProcesses(handle):raise RuntimeError('GPU busy before session')
   s.baseline=s.sample();s.check(s.baseline,s.baseline);save(self.dir/'inventory/baseline.json',s.baseline)
   self.guard=threading.Thread(target=s.monitor,daemon=True);self.guard.start()
   env=dict(os.environ,CUDA_VISIBLE_DEVICES=','.join(s.UUIDS),OMP_NUM_THREADS='8')
   if self.engine=='qwen':
    args=json.loads((OLD/'inventory/a1-server-command.json').read_text())
    if self.variant=='patched':args[0]=str(ROOT/'build/bin/llama-server')
    args[args.index('--tensor-split')+1]=self.split
    args[args.index('--flash-attn')+1]='on' if self.flash else 'off'
    args[args.index('--ubatch-size')+1]=str(self.ubatch)
    args[args.index('--batch-size')+1]='2048' if self.ubatch>128 else '256'
    args+=['--cache-type-k',self.kv,'--cache-type-v',self.kv,'--verbose']
    for flag,val in [('--ctx-size',str(self.ctx)),('--reasoning','on' if self.thinking else 'off')]:args[args.index(flag)+1]=val
    args+=['--metrics']
    if self.thinking:args+=['--reasoning-effort','high']
    if self.mtp:args+=['--spec-type','draft-mtp','--spec-draft-n-max',str(self.mtp)]
    if self.vision:args+=['--mmproj',str(OLD/'models/mmproj-F16.gguf')]
    env['LD_LIBRARY_PATH']='/srv/eidolon/ssd/work/backlog-20261120/cuda129/lib'
   else:
    args=['/usr/local/bin/ollama','serve']
    env.update(OLLAMA_HOST='127.0.0.1:'+str(self.port),OLLAMA_MODELS='/srv/eidolon/models/ollama',OLLAMA_CONTEXT_LENGTH=str(self.ctx),OLLAMA_NUM_PARALLEL='1',OLLAMA_MAX_LOADED_MODELS='1',OLLAMA_FLASH_ATTENTION='0',OLLAMA_NO_CLOUD='1')
   save(self.dir/'inventory/config.json',dict(engine=self.engine,ctx=self.ctx,mtp=self.mtp,thinking=self.thinking,vision=self.vision,args=args))
   self.log=(self.dir/'logs/server.log').open('w');start=time.monotonic()
   s.server=subprocess.Popen(args,env=env,stdout=self.log,stderr=subprocess.STDOUT,start_new_session=True)
   while time.monotonic()-start<240:
    self.check()
    try:
     d=self.api('/health' if self.engine=='qwen' else '/api/tags',timeout=2)
     if d.get('status')=='ok' or 'models' in d:break
    except (OSError,ValueError):pass
    time.sleep(1)
   else:raise TimeoutError('server health timeout')
   self.load_seconds=time.monotonic()-start
   return self
  except BaseException:
   self.close();raise
 def check(self):
  if s.trip:raise RuntimeError('guard: '+str(s.trip))
  if s.server and s.server.poll() is not None:raise RuntimeError('server exited '+str(s.server.returncode))
  if time.time()-s.started>self.deadline:raise TimeoutError('session deadline')
 def api(self,path,payload=None,timeout=30):
  req=urllib.request.Request('http://127.0.0.1:'+str(self.port)+path,data=None if payload is None else json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
  with urllib.request.urlopen(req,timeout=timeout) as r:return json.load(r)
 def chat(self,label,messages,tools=None,max_tokens=2048,seed=42,temperature=None,response_format=None,timeout=300,cache_prompt=False,presence_penalty=None):
  self.check()
  if self.engine=='qwen':
   payload=dict(model='qwen4-local',messages=messages,max_tokens=max_tokens,temperature=(1 if self.thinking else .7) if temperature is None else temperature,top_p=.95 if self.thinking else .8,top_k=20,min_p=0,presence_penalty=(0 if self.thinking else 1.5) if presence_penalty is None else presence_penalty,seed=seed,stream=True,stream_options={'include_usage':True},cache_prompt=cache_prompt)
   if tools:payload['tools']=tools
   if response_format:payload['response_format']=response_format
   url='/v1/chat/completions'
  else:
   payload=dict(model='gemma3:4b' if self.engine=='gemma3' else 'gemma4:12b',messages=messages,think=self.thinking,stream=True,keep_alive='10m',options=dict(num_ctx=self.ctx,num_predict=max_tokens,num_thread=8,num_batch=256,temperature=1 if temperature is None else temperature,top_p=.95,top_k=64,seed=seed))
   if self.engine=='gemma3':payload.pop('think',None)
   if tools:payload['tools']=tools
   if response_format:payload['format']=response_format.get('json_schema',{}).get('schema','json')
   url='/api/chat'
  save(self.dir/'inputs'/f'{label}.json',payload)
  req=urllib.request.Request('http://127.0.0.1:'+str(self.port)+url,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
  start=time.monotonic();first_event=None;first_text=None;events=[];content='';reasoning='';calls={};usage={};finish=None
  with urllib.request.urlopen(req,timeout=timeout) as response:
   for line in response:
    self.check()
    if time.monotonic()-start>timeout:raise TimeoutError('request total timeout')
    if self.engine=='qwen':
     if not line.startswith(b'data:'):continue
     raw=line[5:].strip()
     if raw==b'[DONE]':break
     ev=json.loads(raw);events.append(ev)
     if ev.get('usage'):usage=ev['usage']
     choices=ev.get('choices',[])
     if not choices:continue
     d=choices[0].get('delta',{});finish=choices[0].get('finish_reason') or finish
    else:
     if not line.strip():continue
     ev=json.loads(line);events.append(ev);d=ev.get('message',{})
     if ev.get('error'):raise RuntimeError(ev['error'])
     if ev.get('done'):
      finish=ev.get('done_reason')
      usage={k:ev.get(k) for k in ['eval_count','eval_duration','prompt_eval_count','prompt_eval_duration','load_duration','total_duration']}
    think=d.get('reasoning_content') or d.get('reasoning') or d.get('thinking') or ''
    if (think or d.get('content') or d.get('tool_calls')) and first_event is None:first_event=time.monotonic()-start
    reasoning+=think
    if d.get('content'):
     if first_text is None:first_text=time.monotonic()-start
     content+=d['content']
    for number,c in enumerate(d.get('tool_calls',[])):
     idx=c.get('index',number if self.engine=='qwen' else len(calls))
     v=calls.setdefault(idx,dict(id='',type='function',function=dict(name='',arguments='')))
     if c.get('id'):v['id']=c['id']
     for key in ['name','arguments']:
      value=c.get('function',{}).get(key)
      if value is not None:
       if isinstance(value,dict):value=json.dumps(value)
       v['function'][key]+=value
  result=dict(label=label,content=content,reasoning=reasoning,tool_calls=list(calls.values()),first_event_s=first_event,first_text_s=first_text,total_s=time.monotonic()-start,usage=usage,finish_reason=finish)
  save(self.dir/'results'/f'{label}.json',result)
  self.results.append({k:v for k,v in result.items() if k not in ['reasoning','content','tool_calls']})
  save(self.dir/'results/progress.json',self.results)
  print(self.name,label,round(result['total_s'],2),finish,flush=True)
  return result
 def close(self):
  s.terminate()
  if s.server:
   try:s.server.wait(timeout=12)
   except subprocess.TimeoutExpired:
    try:os.killpg(s.server.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    s.server.wait()
  s.stop.set()
  if hasattr(self,'guard'):self.guard.join(timeout=6)
  info=dict(profile=self.name,load_seconds=getattr(self,'load_seconds',None),guard_trips=s.trip,elapsed_s=time.time()-s.started,requests=len(self.results))
  if s.rows:
   info.update(gpu_max_c=[max(r['gpus'][i]['gpu_c'] for r in s.rows) for i in range(2)],hbm_max_c=[max(r['gpus'][i]['hbm_c'] for r in s.rows) for i in range(2)],vram_peak_mib=[max(r['gpus'][i]['vram_mib'] for r in s.rows) for i in range(2)],cpu_max_c=max(r['cpu_c'] for r in s.rows))
   info['sampled_inference_rss_peak_mib']=max((r.get('inference_rss_sum_mib',0) for r in s.rows),default=0)
   info['sampled_inference_pss_peak_mib']=max((r.get('inference_pss_sum_mib',0) for r in s.rows),default=0)
   meters=[r['meter'] for r in s.rows if r.get('meter')]
   info['meter_samples']=len(meters)
   if len(meters)>1:
    gaps=[z['epoch']-a['epoch'] for a,z in zip(meters,meters[1:])];info['meter_max_gap_s']=max(gaps)
    if max(gaps)<5 and len(meters)==len(s.rows):info['shared_wall_wh']=sum((a['power_w']+z['power_w'])*dt/7200 for a,z,dt in zip(meters,meters[1:],gaps))
  try:info['after']=s.sample()
  except Exception as e:info['after_error']=str(e)
  save(self.dir/'results/session.json',info)
  s.nv.nvmlShutdown()
  if hasattr(self,'log'):self.log.close()
 def __exit__(self,typ,value,tb):
  if value:save(self.dir/'results/error.json',{'type':str(typ),'error':str(value)})
  self.close()
