"""Install only the five GPU-reviewed private assets; preserve all originals."""
import hashlib,json,shutil,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence';OUT=E/'Exterior416'
sys.path.insert(0,str(LAB/'Tools'))
from Workflow import plan
SHA='e70dc447605a4d92bb4f5d349ccd8aa0fdb2129636d0ca74384dc1d2f9919da0'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n','utf8')
def main():
    receipt=E/'Exterior415/native'/SHA/'native-assets.json';native=read(receipt)
    assert native['reopened'] and native['nativeExecuted'] and len(native['files'])==5
    compare=E/'Exterior415/compare-prepared'/SHA/'shipping'
    images=[]
    for h in (720,1080):
        r=read(compare/str(h)/'status.json')
        assert r['passed'] and r['pid'] is None and r['nativeWindows']==0 and not r['osInput']
        for n,d in read(compare/str(h)/'originals.json').items():
            p=compare/str(h)/n;assert sha(p)==d
            images.append(dict(path=str(p),sha256=d,height=h))
    write(OUT/'isolated-visual-review.json',dict(passed=True,images=images,
        findings=['720p/1080p right shoulder material separation and cowl edge definition visibly improved.',
                  'No observed silhouette, door/stair or surrounding-scene change in the reviewed views.',
                  'Main hull remains plain; this is a local improvement, not a complete ship-art upgrade.'],
        scope='Full-game isolated Shipping still images, two angles; not manual flight or dynamic inspection.'))
    for name,digest in native['files'].items():
        assert name.startswith('Content/Exterior412/')
        src=LAB/'Automation/Work/Exterior415Assets'/name;dst=LAB/name
        assert sha(src)==digest
        if dst.exists():assert sha(dst)==digest
        else:dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
        assert sha(dst)==digest
    write(OUT/'asset-install.json',dict(task='MAIN416',installed=True,files=native['files'],
        originalAssetsUntouched=True,sourceReceipt=str(receipt),sourceReceiptSHA256=sha(receipt),
        rollback='Remove only these new private files and revert the two runtime includes; original meshes retained.',
        personalSaveAccessed=False))
    paths=['Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'+n for n in
           ('WayfarerExteriorPresentation411.h','WayfarerExterior411Audit.inl')]
    paths+=list(native['files'])+['Tools/Workflow/plan.py','Tools/UI298/release.py','Tools/Session370/capture.py',
                                'Tools/Exterior416/prepare.py','Tools/Exterior416/normal.py']
    p=plan.create(paths,task='MAIN416',publish=True,
        baseline='Automation/Evidence/Exterior411/normal-r1/static.json',
        scope_review='Only two reviewed no-collision right exterior meshes plus private shoulder MI/BC/ORM. Left assets, original meshes, lights, transforms, gameplay, save and collision unchanged. Reuse phase127 ordinary title-resume validation and two right-side views per resolution; no new freight regression.')
    normal=OUT/'normal';write(normal/'acceptance-plan.json',p)
    write(normal/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in ('starboard-oblique','starboard-rear')])
    assert plan.classify('Content/Unreviewed/mesh.uasset')=='core'
    assert all(plan.classify(n)=='visual' for n in native['files'])
    assert not p['fullRegression'] and len(p['sourceDelta'])==2
    write(normal/'workflow.json',dict(passed=True,unknownMeshStillCore=True,normalPlanIsFocused=True,
         inputHashes=p['inputs']))
    print(dict(installedAssets=5,checks=p['requiredChecks'],captures=4))
if __name__=='__main__':main()
