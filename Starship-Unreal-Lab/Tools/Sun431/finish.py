"""Record the reviewed ordinary release and exact installed identities."""
import json, hashlib, shutil, sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
E = LAB / 'Automation/Evidence/Sun431'
OUT = E / 'normal-r1'
def read(p): return json.loads(Path(p).read_bytes())
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def ref(p): return dict(path=str(p), sha256=sha(p))
def write(p, value):
    Path(p).write_bytes((json.dumps(value, ensure_ascii=False, indent=2)+'\n').encode('utf-8'))

def visual():
    images=[]
    for height in (720,1080):
        receipt=OUT/f'outer{height}.json'; r=read(receipt)
        assert r['passed'] and r['pid'] is None and r['ordinaryArtStartup']
        assert r['sha256']==read(OUT/'plan.json')['normalExecutableSHA']
        for name in ('outer-hub-trade','belt-mine-arrival','silent-relay-arrival','recovery-save-failed'):
            images.append(dict(height=height,state=name,**ref(Path(r['output'])/(name+'.png')),sourceReceipt=str(receipt)))
    write(OUT/'visual-review.json',dict(passed=True,sha256=r['sha256'],images=images,
        method='Codex directly inspected all eight current ordinary Shipping originals.',
        findings=['Both sizes have readable location names, transaction controls, cargo and failure feedback without new clipping.',
          'Mine rock/processing structure and derelict dishes/broken trusses are visibly distinct; the landing pads and ship remain legible in direct and shadowed light.',
          'Actual regional loading is verified in the same runtime receipts; fixed solar alignment is covered by the current native Sun431 report.'],
        limitations=['Exterior frames use a fixed diagnostic observer, not the default chase camera.',
          'Navigation is accelerated in the independent fixture; this is not manual piloting or station walking acceptance.',
          'Regional scenery is greybox; only the authored pad contacts participate in gameplay collision. Final materials and station interiors remain separate candidates.']))
    write(E/'originals-for-claude.json',dict(task='MAIN431',sha256=r['sha256'],images=images,prototypeOnly=True,authorAssetsChanged=False))

def desktop():
    prior=LAB/'Automation/Evidence/Outer425/desktop-installation.json'; r=read(prior)
    installed=OUT/'installed.json'; i=read(installed)
    assert i['installed'] and i['version']==431
    assert sha(r['executable'])==read(OUT/'outer1080.json')['sha256']
    for link in r['links']: assert sha(link['path'])==link['sha256']
    r.update(version=431,executableSha256=sha(r['executable']),programReceipt=str(installed),
        priorReceipt=str(prior),programUpdated=True,shortcutChanged=False,personalSaveAccessed=False)
    write(E/'desktop-installation.json',r)

def editor():
    p=read(E/'editor/installation-plan-r1.json')
    r=read(LAB/'Automation/Evidence/runtime-candidate.json'); b=read(p['buildStatus'])
    assert (LAB/r['buildStatus']).resolve()==Path(p['buildStatus']).resolve()
    assert b['state']=='completed' and b['exitCode']==0
    for k,v in p['sourceHashes'].items():
        assert sha(LAB/'Plugins/WayfarerRuntime/Source'/k)==v
        assert sha(Path(b['package'])/'Plugins/WayfarerRuntime/Source'/k)==v
    for f in p['files']: assert sha(f['target'])==f['sha256']
    assert sha(p['config']['target'])==p['config']['afterSHA256']
    dll=LAB/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'
    assert sha(dll)==r['dllHash'].lower()
    reports=sorted((LAB/'Automation/Evidence').glob('VerifyPlayEntry-*-status.json'),key=lambda x:x.stat().st_mtime)
    status=reports[-1]; v=read(status)
    assert v['state']=='completed' and v['exitCode']==0 and status.stat().st_mtime>Path(p['buildStatus']).stat().st_mtime
    check=LAB/'Automation/Evidence/play-entry-final.json'; proof=read(check)
    assert proof['passed'] and not proof['personalSaveAccessed'] and check.stat().st_mtime>Path(p['buildStatus']).stat().st_mtime
    dest=E/'editor-entry-verification.json'; shutil.copy2(check,dest)
    write(E/'editor-installation.json',dict(task='MAIN431',version=431,installed=True,verified=True,
        module=ref(dll),build=ref(p['buildStatus']),backup=r['backup'],verification=ref(dest),verificationStatus=ref(status),
        assetsReceipt=ref(E/'editor/assets-installed.json'),sourceHashes=p['sourceHashes'],personalSaveAccessed=False))

if __name__=='__main__':
    {'visual':visual,'desktop':desktop,'editor':editor}[sys.argv[1]]()
    print(sys.argv[1]+' recorded')
