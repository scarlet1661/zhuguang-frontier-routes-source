"""Enable the already accepted ordinary feature in the editor; preserve exact rollback."""
import hashlib,json,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Quantum441'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def enable():
    assert read(E/'normal-r4/installed.json')['installed']
    b=read(E/'editor/build-status.json');assert b['exitCode']==0
    r=read(LAB/'Automation/Evidence/runtime-candidate.json');assert Path(r['buildStatus'])==Path('Automation/Evidence/Quantum441/editor/build-status.json')
    dll=LAB/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll';assert sha(dll)==r['dllHash'].lower()
    p=LAB/'Config/DefaultGame.ini';raw=p.read_bytes();backup=E/'editor/DefaultGame-before441.ini'
    assert not backup.exists() and b'RapidQuantumRoutes=' not in raw
    marker=b'[WayfarerFlightExperience]\r\n';assert raw.count(marker)==1
    backup.write_bytes(raw);updated=raw.replace(marker,marker+b'RapidQuantumRoutes=True\r\n')
    assert p.read_bytes()==raw;p.write_bytes(updated)
    write(E/'editor/config-installation.json',{'path':str(p),'priorSHA256':sha(backup),'sha256':sha(p),'backup':str(backup),'change':'RapidQuantumRoutes=True; identical to accepted ordinary package flag; no user configuration or assets touched'})
def record(status):
    s=read(status);assert s['exitCode']==0
    report=LAB/'Automation/Evidence/play-entry-final.json';v=read(report);assert v['passed'] and not v['personalSaveAccessed']
    copy=E/'editor-entry-verification.json';copy.write_bytes(report.read_bytes())
    build=read(E/'editor/build-status.json');r=read(LAB/'Automation/Evidence/runtime-candidate.json');cfg=read(E/'editor/config-installation.json')
    dll=LAB/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll';assert sha(dll)==r['dllHash'].lower() and sha(Path(cfg['path']))==cfg['sha256']
    write(E/'editor-installation.json',dict(task='MAIN441',version=441,installed=True,verified=True,module={'path':str(dll),'sha256':sha(dll)},build=str(E/'editor/build-status.json'),backup=r['backup'],entryVerification=str(copy),entryVerificationStatus=str(status),sourceHashes=build['sourceHashes'],config=cfg,assetsChanged=False,personalSaveAccessed=False,scope='Same accepted ordinary source; editor default map/entry verified in NullRHI. Visual verification is ordinary Shipping.'))
    print('Editor MAIN441 installed, default entry verified; original configuration rollback retained.')
if __name__=='__main__':enable() if sys.argv[1]=='enable' else record(Path(sys.argv[2]))
