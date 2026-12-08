"""Record verified MAIN388 editor installation independently of desktop release."""
import hashlib,json,shutil
from pathlib import Path
LAB=Path(__file__).resolve().parents[2]
OUT=LAB/'Automation/Evidence/Review388'
def read(p):
    b=p.read_bytes()
    return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p): return dict(path=str(p),sha256=sha(p))
cpu=read(OUT/'cpu.json'); runtime=read(LAB/'Automation/Evidence/runtime-candidate.json')
build=LAB/runtime['buildStatus']; status=read(build)
assert cpu['passed'] and status['state']=='completed' and status['exitCode']==0
assert read(OUT/'normal/static.json')['sourceHashes']==cpu['sourceHashes']
src=LAB/'Plugins/WayfarerRuntime/Source'
host=Path(status['package'])/'Plugins/WayfarerRuntime/Source'
assert all(sha(src/k)==v and sha(host/k)==v for k,v in cpu['sourceHashes'].items())
dll=LAB/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'
assert sha(dll)==runtime['dllHash'].lower()
verification=LAB/'Automation/Evidence/client-integration-verification.json'
r=read(verification)
assert r['passed'] and not r['personalSaveAccessed'] and not r['mapModified']
assert verification.stat().st_mtime>build.stat().st_mtime
shutil.copy2(verification,OUT/'editor-client-verification.json')
receipt=dict(task='MAIN388',version=388,installed=True,verified=True,module=ref(dll),build=ref(build),backup=runtime['backup'],verification=ref(OUT/'editor-client-verification.json'),sourceHashes=cpu['sourceHashes'],personalSaveAccessed=False,desktopUpdated=False)
(OUT/'editor-installation.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps(dict(editor=388,verified=True,desktopUpdated=False)))
