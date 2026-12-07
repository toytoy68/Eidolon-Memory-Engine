# ==========================================================
# Projet      : Eidolon
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : dcgm_admin_probe_v2.py
# Description : Bounded read-only DCGM diagnostic with temporary administrator capability
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
import pathlib,subprocess,json,os,tempfile,hashlib
BASE=pathlib.Path('/srv/eidolon/apps/benchmarks/memory-multiturn-20261207')
OLD=pathlib.Path('/srv/eidolon/apps/benchmarks/qwen-combined-20261207/dcgm')
assert os.geteuid()==0
assert json.loads((BASE/'endurance-result.json').read_text())['complete'], 'Endurance must complete first'
assert subprocess.run(['systemctl','is-active','--quiet','eidolon-mixed-endurance-20261207.service']).returncode!=0, 'Endurance unit active'
assert not subprocess.check_output(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader'],text=True).strip(), 'Compute GPU busy'
expected={
'libdcgm_4.8.0-2_amd64.deb':'6e4e607c68421fdf6cd95b9123a8177dd02a743f02c9bf009ed73ebdb8809aac',
'datacenter-gpu-manager-4-python3_4.8.0-2_amd64.deb':'95cb6d95ccbf08f43445db3ab506ccf2d21f295aadfb23e8102e770eab0d5b80',
'datacenter-gpu-manager-4-proprietary_4.8.0-2_amd64.deb':'f5dbddb35182f61640dff0b3835c07cb8bc324674b7e2a12a1988eee3b6e825e',
'dcgm_probe_v3.py':'b55b4ab9a5b3cb6d1c2c40103ff588426d679e78c0982d2743e7405420f70565'}
with tempfile.TemporaryDirectory(prefix='eidolon-dcgm-probe-',dir='/var/tmp') as temp:
 stage=pathlib.Path(temp);root=stage/'root';root.mkdir()
 for name,digest in expected.items():
  data=(OLD/name).read_bytes();assert hashlib.sha256(data).hexdigest()==digest, name+' hash mismatch'
  (stage/name).write_bytes(data)
  if name.endswith('.deb'):subprocess.run(['dpkg-deb','-x',str(stage/name),str(root)],check=True,timeout=15)
 args=['bwrap','--unshare-pid','--unshare-net','--unshare-ipc','--unshare-uts','--unshare-cgroup','--die-with-parent','--new-session','--cap-drop','ALL','--cap-add','CAP_SYS_ADMIN','--ro-bind','/usr','/usr','--symlink','usr/bin','/bin','--symlink','usr/sbin','/sbin','--symlink','usr/lib','/lib','--symlink','usr/lib64','/lib64','--proc','/proc','--ro-bind','/sys','/sys','--dev','/dev','--tmpfs','/tmp','--tmpfs','/run','--dir','/etc','--ro-bind','/etc/ld.so.cache','/etc/ld.so.cache','--ro-bind','/etc/alternatives','/etc/alternatives','--ro-bind',str(root),'/opt/dcgm','--ro-bind',str(stage/'dcgm_probe_v3.py'),'/probe.py','--chdir','/tmp','--clearenv','--setenv','PATH','/usr/bin:/bin','--setenv','HOME','/tmp','--setenv','PYTHONDONTWRITEBYTECODE','1','--setenv','PYTHONPATH','/opt/dcgm/usr/share/datacenter-gpu-manager-4/bindings/python3','--setenv','LD_LIBRARY_PATH','/opt/dcgm/usr/lib/x86_64-linux-gnu:/opt/dcgm/usr/libexec/datacenter-gpu-manager-4','--setenv','__DCGM_DBG_FILE','/tmp/dcgm.log']
 for dev in ['/dev/nvidia1','/dev/nvidia2','/dev/nvidiactl']:
  assert pathlib.Path(dev).exists()
  args+=['--dev-bind',dev,dev]
 args+=['/usr/bin/python3','/probe.py']
 print(json.dumps({'kind':'diagnostic_configuration','data':{'uid':os.geteuid(),'capability':'CAP_SYS_ADMIN only inside bwrap; host user namespace required for NVIDIA profiling','read_only_probe_sha256':expected['dcgm_probe_v3.py'],'package_sha256':{k:v for k,v in expected.items() if k.endswith('.deb')},'network':'isolated','gpu_nodes':['nvidia1','nvidia2','nvidiactl'],'driver_parameter_changed':False,'installation':False,'persistent_daemon':False}}),flush=True)
 result=subprocess.run(args,capture_output=True,text=True,timeout=45)
 print(result.stdout,end='',flush=True)
 print(json.dumps({'kind':'diagnostic_status','data':{'returncode':result.returncode,'stderr':result.stderr}}),flush=True)
 raise SystemExit(result.returncode)
