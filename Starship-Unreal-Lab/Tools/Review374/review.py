"""Read-only MAIN374 delivery identity/state/material checks; outputs stay outside author packages."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
ROOT = LAB.parent
ART = ROOT/'Starship-Interior/artifacts/gameplay-art'
OUT = LAB/'Automation/Evidence/Review374'
UI = ART/'ART-UI-11-emergency-return-v1/staging-main372'
MAT = ART/'ART-OPT-01-material-consistency-v1/staging-p0'
UI_SHA = 'aa1b2cb55f9eb1d2ab0dcf324978ea65e653145758f2d6b8829dd899fd1ba94f'
MAT_SHA = 'db43ebeb74038a660eb3de28426ecfb7908f14f5abbdda891b6550eb89a5aa5b'
sys.path.insert(0, str(LAB/'Tools/Workflow'))
from handoff import verify, record
from builds import write
read = lambda p: json.loads(p.read_bytes())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    assert len(verify(UI,UI_SHA))==19
    assert len(verify(MAT,MAT_SHA))==22
    refs=read(UI/'data/r12.json'); inputs=read(UI/'inputs.json'); states=read(UI/'data/session-states.json')['states']
    old=read(LAB/'Automation/Evidence/Session373/resources.json')['images']
    for n in ('staging-main363','staging-main364','staging-main366'):
        verify(UI.with_name(n),refs[n]['sha256sums'])
    assert sha(LAB/'Docs/文案评审/玩家界面文案必读.md')==inputs['copyRules']
    idx=ROOT/refs['session372']['originals']; assert sha(idx)==refs['session372']['sha256']
    native=read(idx); assert native['actualShipping'] and not native['testOnly']
    mapped={str(Path(x['path']).resolve()):x for x in native['images']}
    images=[];new=[];metadataCorrections=[]
    for name,info in refs['images'].items():
        p=(UI/info['ref']).resolve(); assert sha(p)==info['sha256'],name
        if info['package']=='Session372':
            n=mapped[str(p)]; assert n['reviewed'] and n['purpose']=='author state-matched reuse'
            for k in ('phase','firstScreen','completionSaveFailed','sha256'):assert info[k]==n[k],(name,k)
            assert sha(Path(n['phaseReport']))==n['phaseReportSha256']
            s=n['state']; e=s['engineer']; d=s['ship_drive']; side=d['starboard_drive']
            expected=dict(credits=s['credits'],employed=e['employed'],assist=e['assist'],parts=e['parts'],budget=e['budget'],
                crewRequest=d.get('crew_request'),fieldJob=d.get('field_job'),patched=side.get('patched',False),capacity=round(side['capacity'],4))
            assert info['state']==expected,(name,expected)
            phase=read(Path(n['phaseReport']))
            sample=next(x for x in phase['presentationMetrics']['samples'] if x['file']==p.name)
            if info['alert']!=sample['ui']['alert'] or info['toast']!=sample['ui']['toast']:
                metadataCorrections.append(dict(name=name,file='data/r12.json',
                    supplied=dict(alert=info['alert'],toast=info['toast']),
                    expected=dict(alert=sample['ui']['alert'],toast=sample['ui']['toast']),
                    evidence=n['phaseReport'],scope='Metadata only; SHA-exact screenshots remain valid.'))
            new.append(dict(name=name,state=expected,path=str(p),firstScreen=n['firstScreen']))
        else:
            assert any(x['path']==str(p) and x['sha256']==info['sha256'] for x in old),name
        images.append(dict(name=name,path=str(p),sha256=info['sha256']))
    assert len(images)==118 and len(new)==8
    assert states['c-taken-wfail']['img']=='player-completion-failed'
    assert states['c-tretried']['img']=='player-completion-retried'
    assert states['r-tretried-first']['reopenCaptured'] and set(states['r-tretried-first']['on'])=={'act:enter'}
    source=UI/'source-main372/r12_shots.js'; js=source.read_text('utf8')
    a='executablePath: EDGE, headless: true'; assert js.count(a)==1
    js=js.replace(a,a+", args: ['--disable-gpu','--disable-gpu-compositing']")
    a="if (st.kind !== 'text') await p.screenshot({ path: path.join(OUT, String(r), id + '.png') });"
    assert js.count(a)==1
    js=js.replace(a,'// Existing images reused; behavioral assertions unchanged.')
    (OUT/'r12_shots_cpu.js').write_text(js,'utf8')
    write(OUT/'resources.json',dict(task='MAIN374',passed=True,package=str(UI),sha256sums=UI_SHA,files=20,
        images=images,uniqueImages=len({(x['path'],x['sha256']) for x in images}),newNativeMappings=new,states=len(states),
        browserSource=str(source),browserSourceSha256=sha(source),authorWritingBuildersNotRerun=True,
        metadataCorrections=metadataCorrections))
    mi=read(MAT/'inputs.json'); variants=read(MAT/'opt01_variants.json')
    checked=[]
    for group in ('sources','unrealAssetsReadOnly'):
        for key,row in mi[group].items():
            p=ROOT/row['path'];assert sha(p)==row['sha256'],(group,key)
            checked.append(dict(path=str(p),sha256=row['sha256']))
    assert mi['copyRules']==inputs['copyRules']
    assert mi['changedParts']==['part_02611']
    assert variants['parts']['part_02611']['slot']=='mat_0246'
    assert all(v['candidate'] is None for k,v in variants['parts'].items() if k!='part_02611')
    candidate=mi['candidate']['OPT01_c1_frame'];assert candidate==variants['candidates']['OPT01_c1_frame']
    assert candidate['Family']==0 and candidate['Metallic']==0 and candidate['Roughness']==.7
    assert all(0<=x<=1 for x in candidate['Tint'])
    stats=OUT/'cpu-material-stats.json'
    subprocess.run([sys.executable,'-B','-X','utf8',str(MAT/'source/opt01_stats.py'),str(MAT/'renders'),str(stats)],
        check=True,stdout=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
    recomputed=read(stats)
    for view,result in mi['result'].items():
        actual=recomputed[view]
        assert actual['frame']['meanChangePct']==result['frameChangePct']
        assert actual['shell']['meanChangePct']==result['shellChangePct']
        assert actual['outside']['maxAbsDiff8bit']<=1
    write(OUT/'material-resources.json',dict(task='MAIN374',passed=True,package=str(MAT),sha256sums=MAT_SHA,files=23,
        sourceAndAssetIdentities=checked,candidate=candidate,target='batch_013_part_02611',
        unchangedSharedMaterial='MI_mat_0246',cpuStatistics=str(stats),
        colorConclusion='Tint times 0.4 is an artistic candidate, not an exact sRGB-to-linear repair. No global conversion is authorized.',
        gpuVerified=False,installed=False))
    record(UI,UI_SHA);record(MAT,MAT_SHA)
    verify(UI,UI_SHA);verify(MAT,MAT_SHA)
    print(json.dumps(dict(passed=True,uiFiles=20,materialFiles=23,references=118,newNativeMappings=8,sourceAndAssetIdentities=len(checked))))

if __name__=='__main__':main()
