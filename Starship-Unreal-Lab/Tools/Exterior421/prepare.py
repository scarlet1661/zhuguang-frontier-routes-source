"""Publish the visually accepted right hull only; reuse the tested MAIN417 transaction."""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
OUT = LAB / 'Automation/Evidence/Exterior421'
sys.path.insert(0, str(LAB/'Tools/Exterior417'))
import stage_integration as stage
import material_adapter as a

def read(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p, x):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(x, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def check_visual():
    r = read(OUT/'isolated-visual-review.json')
    assert r['passed'] and r['selected']=='right417-only'
    assert r['right417']['approved'] and not r['topT1']['approved']
    root = LAB/'Automation/Evidence/Exterior420/compare-prepared'/r['candidateManifestSha256']
    expected = {}
    for h in (720,1080):
        folder = root/'shipping'/str(h)
        s = read(folder/'status.json')
        assert s['passed'] and s['pid'] is None and s['nativeWindows']==0
        assert not s['osInput'] and not s['personalSaveAccessed']
        assert s['sha256']==r['exeSha256'] and s['height']==h and s['phases']==[108]
        assert s['inputIdentitySha256']==sha(root/'audit-inputs.json')
        p = read(folder/'phase-108.json')['presentationMetrics']
        assert p['passed'] and p['restored'] and [v['variant'] for v in p['samples']]==[0,1,2]
        assert p['samples'][1]['bindings'][0]['active'].startswith('/Game/Exterior417/')
        for n,d in read(folder/'originals.json').items():
            assert sha(folder/n)==d
            expected[str((folder/n).resolve())]=d
    assert len(r['images'])==6 and {str(Path(x['path']).resolve()):x['sha256'] for x in r['images']}==expected
    return r

old_changes = stage.make_changes
def make_changes(name, text):
    text = old_changes(name, text)
    if name==stage.RUNTIME:
        text = text.replace('MAIN417 port and starboard hull materials applied',
                            'MAIN421 right hull material continuity applied')
    if name=='Tools/Session370/capture.py':
        text = text.replace("(LAB/'Automation/Evidence/Exterior417/normal').resolve(): (417, 'Exterior417'),",
                            "(LAB/'Automation/Evidence/Exterior421/normal').resolve(): (421, 'Exterior421'),")
        text = text.replace('normal_version in (411,416,417)', 'normal_version in (411,416,421)')
    return text

stage.STAGE = OUT/'integration-staged'
stage.make_changes = make_changes
stage.check_visual = check_visual

def run():
    check_visual()
    if not stage.STAGE.exists(): stage.prepare()
    # The four baseline identities and atomic rollback checks are unchanged.
    stage.apply()
    receipt = a.OUT/'native'/a.DIGEST/'native-assets.json'
    native = read(receipt)
    assert native['reopened'] and len(native['files'])==4
    for name,digest in native['files'].items():
        assert name.startswith('Content/Exterior417/')
        src,dst = a.HOST/name,LAB/name
        assert sha(src)==digest
        if dst.exists(): assert sha(dst)==digest
        else:
            dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(src,dst)
        assert sha(dst)==digest
    install = dict(task='MAIN421',installed=True,files=native['files'],
        sourceReceipt=str(receipt),sourceReceiptSHA256=sha(receipt),
        originalAssetsUntouched=True,personalSaveAccessed=False,
        rollback='Restore MAIN416 runtime binding; original assets retained.',
        excluded='T1 / Exterior420 is not installed or cooked')
    # The package builder consumes this asset namespace's receipt.
    for p in (a.OUT/'asset-install.json',OUT/'asset-install.json'):
        assert not p.exists() or read(p)==install
        write(p,install)
    sys.path.insert(0,str(LAB/'Tools'))
    from Workflow import plan
    paths=stage.FILES+list(native['files'])+[p.relative_to(LAB).as_posix() for p in Path(__file__).parent.glob('*.py')]
    p=plan.create(paths,task='MAIN421',publish=True,
        baseline='Automation/Evidence/Exterior416/normal/static.json',
        scope_review='Only the GPU-reviewed right hull material/UV delta, one additional slot and four private assets. Geometry, normals, tangents, lights, collision, gameplay and saves unchanged. T1 rejected for weak visual benefit, excluded from install. Reuse phase127 title-resume, live native bindings and two whole-ship views per resolution; no unrelated freight regression.')
    assert not p['fullRegression'] and len(p['sourceDelta'])==1
    assert plan.classify('Content/Unreviewed/mesh.uasset')=='core'
    assert all(plan.classify(n)=='visual' for n in native['files'])
    normal=OUT/'normal'
    write(normal/'acceptance-plan.json',p)
    write(normal/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in ('starboard-oblique','starboard-rear')])
    write(normal/'workflow.json',dict(passed=True,inputHashes=p['inputs'],unknownMeshStillCore=True,
        normalPlanIsFocused=True,rightOnlySelectionEnforced=True,topCandidateExcluded=True,
        reusedTransactionTests=str(LAB/'Automation/Evidence/Exterior418/integration-tool-check.json')))
    print(dict(task='MAIN421',installedAssets=4,checks=p['requiredChecks'],captures=4))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['apply','recover']);arg=p.parse_args()
    run() if arg.action=='apply' else stage.recover()
