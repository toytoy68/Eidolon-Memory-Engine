# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : package_proofs.py
# Description : Package immutable benchmark evidence with per-file SHA256 manifest
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
from pathlib import Path
import json,hashlib,tarfile,subprocess
P=Path(__file__).resolve().parent
for unit in ['eidolon-mixed-endurance-20261207.service','eidolon-strict-outputs-20261207.service','eidolon-dcgm-admin-probe-20261207.service','eidolon-dcgm-admin-probe-v2-20261207.service']:
 assert subprocess.run(['systemctl','is-active','--quiet',unit]).returncode!=0, 'benchmark still active'
for name in ['endurance-result.json','endurance-audit.json','strict-output-result.json','dcgm-admin-status.json','final-health.json','REPORT.md']:
 assert (P/name).is_file(), 'missing final evidence '+name
archive=P/'Eidolon-Memoire-multitours-2026-12-07-preuves.tar.xz'
assert not archive.exists(), 'do not overwrite evidence'
excluded={'MANIFEST-SHA256.json','proof-archive.json','endurance-audit-partial.json'}
files=sorted(p for p in P.rglob('*') if p.is_file() and not p.is_symlink() and '__pycache__' not in p.parts and p.name not in excluded and not p.name.endswith(('.tmp','.tar.xz','.zip')))
manifest={str(p.relative_to(P)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
(P/'MANIFEST-SHA256.json').write_text(json.dumps({'algorithm':'sha256','files':manifest},ensure_ascii=False,indent=2))
with tarfile.open(archive,'w:xz',preset=6) as out:
 for p in files+[P/'MANIFEST-SHA256.json']:out.add(p,arcname=str(p.relative_to(P)),recursive=False)
result={'path':str(archive),'bytes':archive.stat().st_size,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'members':len(files)+1}
(P/'proof-archive.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
