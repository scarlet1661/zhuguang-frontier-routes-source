"""Specialize the proven MAIN417 guard/fixture once for three variants; old tools stay immutable."""
from pathlib import Path
import ast
import sys
sys.dont_write_bytecode=True
import common as c
import bundle


def replace(text,old,new,count=1):
    c.require(text.count(old)==count,'Template changed: '+old[:65])
    return text.replace(old,new)


def main():
    native=bundle.identity(c.SHA)
    out=bundle.comparison_folder(c.SHA);out.mkdir(parents=True,exist_ok=True)
    fixture=out/'WayfarerTerminal372Audit.inl'
    driver=Path(__file__).with_name('capture.py')
    c.require(not fixture.exists() and not driver.exists(),'Previous preparation retained')
    old=c.LAB/'Tools/Exterior417'
    raw=(old/'compare.inl.template').read_text('utf-8')
    raw=replace(raw,'const TCHAR* Candidate;','const TCHAR* Candidate;const TCHAR* Top;')
    raw=replace(raw,'float Fov;bool Candidate;','float Fov;int Variant;')
    raw=replace(raw,'Before,After;','Before,After,Top;')
    raw=replace(raw,'Protected=[&](bool Candidate)','Protected=[&](int Variant)')
    raw=replace(raw,'const bool Change=Candidate&&P.After.IsValid();auto* M=Change?P.After.Get():P.Before.Get();',
        'const bool Change=Variant>0&&P.After.IsValid();auto* M=Change?(Variant==2?P.Top.Get():P.After.Get()):P.Before.Get();')
    raw=replace(raw,'Protected(false)','Protected(0)')
    needle='P.After.Reset(LoadObject<UStaticMesh>(nullptr,Pair.Candidate));++Found;'
    raw=replace(raw,needle,needle+'\n     P.Top.Reset(LoadObject<UStaticMesh>(nullptr,Pair.Top));\n     if(!Need(P.Top.IsValid()&&P.Top->GetRenderData(),TEXT("T1 native asset present")))return Finish(false);')
    needle='const auto& A=M->GetStaticMaterials();const auto& B=P.After->GetStaticMaterials();'
    raw=replace(raw,needle,needle+'\n     const auto& T=P.Top->GetStaticMaterials();\n     if(!Need(T.Num()==B.Num(),TEXT("T1 keeps all five right material slots")))return Finish(false);\n     for(int J=0;J<B.Num();++J)if(!Need(T[J].MaterialSlotName==B[J].MaterialSlotName&&T[J].MaterialInterface==B[J].MaterialInterface,TEXT("T1 reuses exact material bindings")))return Finish(false);')
    raw=replace(raw,'View.Candidate?P.After.Get():P.Before.Get()',
        'View.Variant>0?(View.Variant==2?P.Top.Get():P.After.Get()):P.Before.Get()')
    raw=replace(raw,'if(View.Candidate)','if(View.Variant>0)')
    raw=replace(raw,'Protected(View.Candidate)','Protected(View.Variant)')
    raw=replace(raw,'{"candidate",View.Candidate}','{"candidate",View.Variant>0},{"variant",View.Variant}')
    pairs='{TEXT("/Game/Exterior408/Meshes/batch_013_part_02484.batch_013_part_02484"),TEXT("/Game/Exterior417/Meshes/batch_013_part_02484.batch_013_part_02484"),TEXT("/Game/Exterior420/Meshes/batch_013_part_02484.batch_013_part_02484")}'
    camera=c.read(c.LAB/'Automation/Evidence/Exterior419/combined-review-plan.json')['visualReview']['camera']
    vec=lambda v:'FVector('+','.join(f'{x:.9f}' for x in v)+')'
    names=['oblique-before','oblique-right','oblique-top']
    frames=[dict(name=n,variant=i,view='oblique') for i,n in enumerate(names)]
    cppframes=',\n'.join('{TEXT("%s"),%s,%s,76.0f,%d}'%(n,vec(camera['eyeUeCm']),vec(camera['targetUeCm']),i) for i,n in enumerate(names))
    raw=replace(raw,'@@PARTS@@',pairs);raw=replace(raw,'@@FRAMES@@',cppframes)
    c.require('View.Candidate' not in raw and '@@' not in raw,'Unconverted fixture')
    fixture.write_text(raw,'utf-8')
    text=(old/'capture.py').read_text('utf-8').replace('Exterior417','Exterior420').replace('MAIN417','MAIN420')
    text=replace(text,"SHOTS = {108: ['oblique-before','oblique-after','rear-after']}","SHOTS = {108: ['oblique-before','oblique-right','oblique-top']}")
    text=text.replace("ROOT/'native'/DIGEST/'native-assets.json'","ROOT/'native/native-assets.json'")
    needle="assert not p['samples'][0]['candidate'] and all(s['candidate'] for s in p['samples'][1:])"
    text=replace(text,needle,needle+"\n    assert [s['variant'] for s in p['samples']]==[0,1,2]\n    assert all(all(s[k]==p['samples'][0][k] for k in ('camera','rotation','fov','exposure','state')) for s in p['samples'])\n    assert p['samples'][1]['bindings'][0]['active'].startswith('/Game/Exterior417/')\n    assert p['samples'][2]['bindings'][0]['active'].startswith('/Game/Exterior420/')")
    text=replace(text,"parser.add_argument('--with-joints',action='store_true')","parser.add_argument('--with-joints',action='store_true')\n    parser.add_argument('--allow-gpu',action='store_true',help='Only after user GPU scope is reopened; all existing gates still apply')")
    text=replace(text,"else:print(json.dumps(capture(args.height),ensure_ascii=False,indent=2))", "else:\n        assert args.allow_gpu, 'This batch remains CPU-only until GPU scope is reopened'\n        print(json.dumps(capture(args.height),ensure_ascii=False,indent=2))")
    ast.parse(text);driver.write_text(text,'utf-8')
    p=dict(task='MAIN420',testOnly=True,baselineVersion=416,candidateManifestSha256=c.SHA,
        rightManifestSha256=c.OLD_SHA,nativeReceiptSha256=c.sha(c.ROOT/'native/native-assets.json'),
        nativeFiles=native['files'],fixtureSha256=c.sha(fixture),views={'oblique':camera},frames=frames,
        captureBudgetPerResolution=3,resolutions=[[1280,720],[1920,1080]],engineCompiled=False,gpuVerified=False,
        inputTemplateHashes={n:c.sha(old/n) for n in ('capture.py','compare.inl.template')},
        original417PreparationUnchanged=True)
    c.write(out/'comparison.json',p)
    # Only new rendering logic needs a small negative control; guard behavior is reused.
    try:bundle.comparison_folder('0'*64)
    except RuntimeError: rejected=True
    else:rejected=False
    c.require(rejected,'Wrong batch identity accepted')
    c.write(c.ROOT/'prepare-check.json',dict(passed=True,threeVariants=[0,1,2],sameCamera=True,
        plannedImages=6,wrongIdentityRejected=rejected,driverParses=True,oldToolsUnchanged=True,gpuStarted=False,
        compiled=False))
    print('Three-state fixture and existing guarded driver prepared; no GPU launched.')


if __name__=='__main__':main()
