"""Record inspected screenshots and installed identities; never access player profiles."""
import json,hashlib,sys,shutil
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Outer425';OUT=E/'normal'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ref(p):return dict(path=str(p),sha256=sha(p))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n','utf8')
def visual():
    images=[]
    for h in (720,1080):
        receipt=OUT/f'outer{h}.json';r=read(receipt);assert r['passed'] and r['pid'] is None
        for name in ('outer-hub-trade','belt-mine-arrival','silent-relay-arrival','recovery-save-failed'):
            path=Path(r['output'])/(name+'.png')
            images.append(dict(height=h,state=name,**ref(path),sourceReceipt=str(receipt)))
    write(OUT/'visual-review.json',dict(passed=True,sha256=r['sha256'],images=images,
        method='All eight actual Shipping originals inspected directly by Codex.',
        findings=['Both viewport sizes show readable station names, workbench controls, cargo counts and save-failure notice without new clipping.',
          'Mine pad and fragmented rock volumes are distinct from the derelict mast/panels. Docked ship and cleared pad are visible in both sizes.',
          'Market and recovery panels are actual runtime UI. Graybox geometry is deliberately unfinished and is not accepted as final art.'],
        limitations=['Scene images use a fixed diagnostic observer, not the default player camera.',
          'Simulation accelerated; no manual flight handling, walking or full per-frame machinery sweep certification.',
          'Only pad collision is authored; distant graybox scenery has no gameplay collision.']))
    write(E/'originals-for-claude.json',dict(task='MAIN425',sha256=r['sha256'],images=images,prototypeOnly=True,authorAssetsChanged=False))
    p=read(OUT/'acceptance-plan.json');checks={}
    actual={'normal-entry':'normalEntry','transaction-recovery':'transactionRecovery','flight-handoff':'flightHandoff','cross-process-freight':'crossProcessFreight'}
    for name,kind in p['requiredChecks'].items():
        target=E/('workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json')
        if kind=='client':target=OUT/f'outer{720 if name.endswith("720") else 1080}.json'
        checks[name]=dict(receipt=str(target),sha256=sha(target),assertions=['/passed']+(['/'+actual[name]] if name in actual else []))
    write(OUT/'acceptance.json',dict(planSHA256=sha(OUT/'acceptance-plan.json'),checks=checks,visualReview=str(OUT/'visual-review.json')))
def desktop():
    prior=LAB/'Automation/Evidence/Progression424/desktop-installation.json';r=read(prior);install=OUT/'installed.json';i=read(install)
    assert i['installed'] and i['version']==425
    exe=Path(r['executable']);assert sha(exe)==read(OUT/'outer1080.json')['sha256']
    for link in r['links']:assert sha(Path(link['path']))==link['sha256']
    r.update(version=425,executableSha256=sha(exe),programReceipt=str(install),priorReceipt=str(prior),programUpdated=True,shortcutChanged=False)
    write(E/'desktop-installation.json',r)
def editor():
    r=read(LAB/'Automation/Evidence/runtime-candidate.json');build=LAB/r['buildStatus'];b=read(build)
    assert b['state']=='completed' and b['exitCode']==0
    src=LAB/'Plugins/WayfarerRuntime/Source';host=Path(b['package'])/'Plugins/WayfarerRuntime/Source'
    hashes=read(OUT/'static.json')['sourceHashes']
    assert all(sha(src/k)==v and sha(host/k)==v for k,v in hashes.items())
    dll=LAB/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll';assert sha(dll)==r['dllHash'].lower()
    reports=sorted((LAB/'Automation/Evidence').glob('VerifyPlayEntry-*-status.json'),key=lambda x:x.stat().st_mtime)
    status=reports[-1];v=read(status);assert v['state']=='completed' and v['exitCode']==0 and status.stat().st_mtime>build.stat().st_mtime
    check=LAB/'Automation/Evidence/play-entry-final.json';proof=read(check)
    assert proof['passed'] and not proof['personalSaveAccessed'] and check.stat().st_mtime>build.stat().st_mtime
    dest=E/'editor-entry-verification.json';shutil.copy2(check,dest)
    write(E/'editor-installation.json',dict(task='MAIN425',version=425,installed=True,verified=True,module=ref(dll),build=ref(build),
        backup=r['backup'],verification=ref(dest),verificationStatus=ref(status),sourceHashes=hashes,personalSaveAccessed=False))
if __name__=='__main__':{'visual':visual,'desktop':desktop,'editor':editor}[sys.argv[1]]();print(sys.argv[1]+' recorded')
