"""Record the accepted editor module and headless default-map load."""
import shutil,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Vessel464'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha,sources
b=E/'editor-r3/build-status.json';build=read(b)
runtime=read(L/'Automation/Evidence/runtime-candidate.json')
dll=L/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'
assert runtime['buildStatus']==str(b.relative_to(L)).replace('\\','/')
assert sha(dll)==runtime['dllHash'].lower() and {'WayfarerRuntime/'+k:v for k,v in sources().items()}==build['sourceHashes']
assert read(E/'normal-r3-verified/acceptance-verified.json')['passed']
p=L/'Automation/Evidence/play-entry-final.json';status=L/'Automation/Evidence/VerifyPlayEntry-20261111-213001-290-status.json'
r=read(p);s=read(status)
assert r['passed'] and not r['personalSaveAccessed'] and not r['gameplayStarted'] and not r['nativeWindow']
assert s['state']=='completed' and s['exitCode']==0 and s['noWindow'] and s['nullGraphics']
assert p.stat().st_mtime>b.stat().st_mtime
shutil.copy2(p,E/'editor-entry-verification.json')
write(E/'editor-installation.json',dict(task='MAIN464',version=464,installed=True,verified=True,
    module=dict(path=str(dll),sha256=sha(dll)),build=str(b),backup=runtime['backup'],
    entryVerification=str(E/'editor-entry-verification.json'),entryVerificationStatus=str(status),
    sourceHashes=build['sourceHashes'],ordinaryClientSHA256=build['ordinaryClientSHA256'],personalSaveAccessed=False))
print('Editor MAIN464 source identity and headless play-map entry verified.')
