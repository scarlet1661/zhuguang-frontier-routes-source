import json,hashlib,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Manufacturing448'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def record(status):
    s=read(status);assert s['exitCode']==0
    v=read(LAB/'Automation/Evidence/play-entry-final.json');assert v['passed'] and not v['personalSaveAccessed']
    proof=E/'editor-entry-verification.json';write(proof,v)
    b=read(E/'editor/build-status.json');r=read(LAB/'Automation/Evidence/runtime-candidate.json')
    assert Path(r['buildStatus'])==Path('Automation/Evidence/Manufacturing448/editor/build-status.json')
    dll=LAB/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll';assert sha(dll)==r['dllHash'].lower()
    asset=LAB/'Content/Wayfarer/Runtime/Manufacturing/SM_ColdChainComponent.uasset'
    assert sha(asset)==read(LAB/'Automation/Evidence/Manufacturing446/model-native/asset.json')['sha256']
    write(E/'editor-installation.json',dict(task='MAIN448',version=448,installed=True,verified=True,module=dict(path=str(dll),sha256=sha(dll)),build=str(E/'editor/build-status.json'),backup=r['backup'],entryVerification=str(proof),entryVerificationStatus=str(status),sourceHashes=b['sourceHashes'],asset=dict(path=str(asset),sha256=sha(asset)),personalSaveAccessed=False,scope='Same accepted ordinary MAIN448 r2 source and imported model. Default project entry verified with NullRHI; visual acceptance is ordinary Shipping.'))
    print('Editor MAIN448 installed and entry verified.')
if __name__=='__main__':record(Path(sys.argv[1]))
