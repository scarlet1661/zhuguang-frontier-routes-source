"""Install only the separately reviewed hull resources, then freeze a focused release plan."""
import json,shutil,sys
from pathlib import Path
import material_adapter as a
LAB,OUT=a.LAB,a.OUT
sys.path.insert(0,str(LAB/'Tools'))
from Workflow import plan
def write(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2),'utf-8')
def run():
    from stage_integration import check_visual
    review=check_visual()
    receipt=OUT/'native'/a.DIGEST/'native-assets.json';native=a.r.read(receipt)
    a.require(native['reopened'] and len(native['files'])==4,'Reopened private asset receipt required')
    for name,digest in native['files'].items():
        a.require(name.startswith('Content/Exterior417/'),'Unexpected asset scope')
        src,dst=a.HOST/name,LAB/name;a.require(a.sha(src)==digest,'Asset changed')
        if dst.exists():a.require(a.sha(dst)==digest,'Destination conflict')
        else:dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
    write(OUT/'asset-install.json',dict(task='MAIN417',installed=True,files=native['files'],sourceReceipt=str(receipt),
        sourceReceiptSHA256=a.sha(receipt),originalAssetsUntouched=True,personalSaveAccessed=False,
        rollback='Restore the MAIN416 hull binding. Original and previously installed hull resources remain intact.'))
    paths=['Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerExteriorPresentation411.h']+list(native['files'])
    paths+=['Tools/Workflow/plan.py','Tools/UI298/release.py','Tools/Session370/capture.py']
    paths += [p.relative_to(LAB).as_posix() for p in sorted(Path(__file__).parent.glob('*.py'))]
    p=plan.create(paths,task='MAIN417',publish=True,baseline='Automation/Evidence/Exterior416/normal/static.json',
        scope_review='One reviewed material-only hull copy: unchanged geometry/normal/tangent/collision, four original material slots retained and one private slot appended. No gameplay, lights, saves or other ship parts changed. Reuse phase127 normal title-resume and native binding checks; two right-side shots per resolution. No freight regression.')
    a.require(not p['fullRegression'] and len(p['sourceDelta'])==1,'Unexpected runtime scope')
    a.require(plan.classify('Content/Unreviewed/mesh.uasset')=='core','Unknown asset gate weakened')
    a.require(all(plan.classify(n)=='visual' for n in native['files']),'Private visual asset classification')
    write(OUT/'normal/acceptance-plan.json',p)
    write(OUT/'normal/capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in ['starboard-oblique','starboard-rear']])
    write(OUT/'normal/workflow.json',dict(passed=True,inputHashes=p['inputs'],unknownMeshStillCore=True,normalPlanIsFocused=True))
    print(dict(checks=p['requiredChecks'],captures=4))
if __name__=='__main__':run()
