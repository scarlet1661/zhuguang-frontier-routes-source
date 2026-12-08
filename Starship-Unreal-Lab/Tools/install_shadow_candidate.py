"""Install only the exact QA-accepted opaque RuntimeWorld Nanite packages."""
import argparse
import ctypes
import datetime
import importlib.util
import json
from pathlib import Path
import shutil

LAB=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--trial',required=True);args=parser.parse_args()
trial=(LAB/args.trial).resolve()
assert trial.is_relative_to(LAB/'Automation/Evidence/ShadowTrial')
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
spec=importlib.util.spec_from_file_location('observer',LAB/'Tools/Verify-ShippingRuntime.py')
observer=importlib.util.module_from_spec(spec);spec.loader.exec_module(observer)
sha=observer.sha
assert observer.normal_token(observer.kernel.GetCurrentProcess())
assert not any(n in ('unrealeditor.exe','unrealeditor-cmd.exe') for n in observer.processes().values()),'Editor/commandlet open; preserve work'
status=read(trial/'status.json');request=read(trial/'request.json');result=read(trial/'geometry-material-collision.json')
assert status['state']=='completed' and status['qaRestored'] and status['queueWarningAbsent']
assert {s['station'] for s in status['stations']}=={'haven','relay','meadow'}
assert len(result['meshes'])==54 and len(result['materials'])==5
for s in status['stations']:
    assert not s['vsmWarnings']
    capture=read(Path(s['preview'])/'preview.json')
    assert capture['rendered'] and capture['station']==s['station'] and len(capture['images'])==5
    assert not capture['mapModified'] and not capture['nativeWindow'] and not capture['personalSaveAccessed']
items=result['meshes']+result['materials']
for item in items:
    rel=item['path']
    assert rel.startswith('Content/Wayfarer/Runtime/World/') and rel.endswith('.uasset')
    assert sha(LAB/rel)==request['files'][rel],'Original asset changed since QA: '+rel
    assert sha(trial/'Candidate'/rel)==item['sha256'],'QA candidate changed: '+rel
kernel=observer.kernel
kernel.CreateFileW.argtypes=[ctypes.c_wchar_p,ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p,ctypes.c_uint32,ctypes.c_uint32,ctypes.c_void_p]
kernel.CreateFileW.restype=ctypes.c_void_p
lease=kernel.CreateFileW(str(LAB/'Automation/headless.lock'),0xC0000000,0,None,4,0x80,None)
assert lease!=ctypes.c_void_p(-1).value,'Project is busy'
stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
backup=LAB/'Automation/Backups'/('main131-world-shadow-install-'+stamp);backup.mkdir(parents=True)
protected={p:sha(LAB/p) for p in ['Content/Wayfarer/Maps/WayfarerPlay.umap','Content/Wayfarer/Maps/KestrelLab.umap','Config/DefaultEngine.ini','Config/DefaultGame.ini']}
report=dict(task='MAIN-131-world-shadow-install',trial=str(trial),backup=str(backup),files=[],protected=protected,
            collisionChanged=False,gameplayChanged=False,personalSaveAccessed=False,unityChanged=False,passed=False)
installed=[]
try:
    for item in items:
        rel=item['path'];dest=backup/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(LAB/rel,dest)
    (backup/'manifest.json').write_text(json.dumps(dict(request=request,report=report),indent=2),encoding='utf-8')
    for item in items:
        rel=item['path'];assert sha(LAB/rel)==request['files'][rel]
        target=LAB/rel;temporary=target.with_suffix('.shadow-pending')
        assert not temporary.exists();shutil.copy2(trial/'Candidate'/rel,temporary)
        assert sha(temporary)==item['sha256'];temporary.replace(target);installed.append(item)
        report['files'].append(dict(path=rel,beforeSha256=request['files'][rel],afterSha256=item['sha256']))
    assert all(sha(LAB/p)==h for p,h in protected.items())
    report['passed']=True
except Exception:
    # Restore only our installed version, never any subsequent user's edit.
    for item in reversed(installed):
        rel=item['path'];assert sha(LAB/rel)==item['sha256']
        shutil.copy2(backup/rel,LAB/rel)
    raise
finally:
    kernel.CloseHandle(lease)
    (LAB/'Automation/Evidence/runtime-world-shadow-installation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(dict(installed=len(installed),backup=str(backup),protectedUnchanged=True)))
