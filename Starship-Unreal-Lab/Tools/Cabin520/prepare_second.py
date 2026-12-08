"""Second and final lighting attempt: existing downward fixture, bounded spotlight."""
from common import *

def main():
    assert read(E/'closeout.json')['state']=='rejected-and-restored'
    target=L/'Tools/Cabin521';assert not target.exists();target.mkdir()
    here=Path(__file__).parent
    for name in ('common.py','capture.py','prepare.py','observe.inl','finalize.py','finish.py'):
        s=(here/name).read_text('utf-8').replace('520','521')
        if name=='common.py':
            s=s.replace("['approach-before','approach-after','seated-before','seated-after','stairs-before','stairs-after']","['approach','seated','stairs']")
        elif name=='observe.inl':
            s=s.replace(' {TEXT("approach-before"),{760,-110,262},{895,0,150},false},\n','')
            s=s.replace(' {TEXT("seated-before"),{842,0,220},{1842,0,220},false},\n','')
            s=s.replace(' {TEXT("stairs-before"),{550,-70,132},{820,0,220},false},\n','')
            s=s.replace('approach-after','approach').replace('seated-after','seated').replace('stairs-after','stairs')
            s=s.replace('C->IntensityUnits==ELightUnits::Candelas&&','C->IsA<USpotLightComponent>()&&C->IntensityUnits==ELightUnits::Candelas&&')
            s=s.replace('TEXT("cabin521 one cockpit light")','TEXT("cabin521 one downward cockpit spotlight")')
            s=s.replace('const auto Local=C->GetComponentTransform()', 'if(!Need(Cast<USpotLightComponent>(C)&&FMath::IsNearlyEqual(Cast<USpotLightComponent>(C)->InnerConeAngle,50.f,.001f)&&FMath::IsNearlyEqual(Cast<USpotLightComponent>(C)->OuterConeAngle,78.f,.001f),TEXT("cabin521 native 50/78 degree cone")))return Finish(false);\n   const auto Local=C->GetComponentTransform()')
        elif name=='prepare.py':
            s=s.replace("rows[0]['sourceIntensity']=1.4", "rows[0]['sourceIntensity']=1.4;rows[0]['type']='spot'")
            s=s.replace("assert back==old", "next(x for x in back['scene']['lights'] if x['id']=='cockpit_ambient')['type']='point'\n    assert back==old")
            s=s.replace("changes[p]=s.encode()\n    p=L/'Tools/Session370/capture.py'", "s='#include \"Components/SpotLightComponent.h\"\\n'+s if '#include \"Components/SpotLightComponent.h\"' not in s else s\n    changes[p]=s.encode()\n    p=L/'Tools/Session370/capture.py'",1)
            s=s.replace("len(p.get('samples',[]))!=6", "len(p.get('samples',[]))!=3")
            s=s.replace('exact C03-only light intensity change','exact C03-only light type/intensity change')
            s=s.replace("onlyRuntimeChange='/scene/lights/cockpit_ambient/sourceIntensity: 0.7 -> 1.4'", "onlyRuntimeChange='/scene/lights/cockpit_ambient: point 4.9 cd -> downward spot 9.8 cd, inner50/outer78'")
            s=s.replace("Only C03 cockpit_ambient sourceIntensity 0.7 -> 1.4 (4.9 -> 9.8 cd).", "Second and final attempt: C03 cockpit_ambient point -> downward spot, sourceIntensity 0.7 -> 1.4 (4.9 -> 9.8 cd), existing runtime inner50/outer78.")
            s=s.replace('Same ordinary client compares intensity at three fixed cameras, then restores;', 'Current client captures three fixed cameras; baseline point4.9 views reuse Cabin520 before images;')
            s=s.replace("surfaces=2", "surfaces=1")
            s=s.replace("singleLightValueOnly=True", "singleLightTypeAndValueOnly=True")
            s=s.replace("m=src['presentationMetrics'];m['lightRestored']=True", "m=src['presentationMetrics'];m['samples']=m['samples'][:3];m['lightRestored']=True")
            s=s.replace("x['after']=i%2==1", "x['after']=True")
            s=s.replace('for i,name in enumerate(priorNames):','for i,name in enumerate(list(priorNames)[:3]):')
        elif name=='finalize.py':
            s=s.replace('==12','==6')
            s=s.replace('baselineCandela=4.9,candidateCandela=9.8',"baselineEvidence=str(L/'Automation/Evidence/Cabin520/review-rejected.json'),baselineType='point',candidateType='spot',candidateCandela=9.8")
        # finish.py's review is not used: finalize.py binds the native runtime receipt.
        (target/name).write_bytes(s.encode('utf-8'))
    import ast
    for p in target.glob('*.py'):ast.parse(p.read_text('utf-8'))
    print(target)
if __name__=='__main__':main()
