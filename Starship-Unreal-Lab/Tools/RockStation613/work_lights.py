"""Compare two localized work lights at the dark berth using the existing test-only cavern."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
import playable_study as game
from greybox import OUT, load
from north_drift import scene
from site_checks import hits

OUT = OUT/'work-lights'
SRC = game.lab/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
MARKER = 'cavern613 local lights on the engineering mesh'


def prepare():
    before=load(game.out/'review.json')['berth']
    assert game.digest(Path(before['path']))==before['sha256']
    geom,*_=scene()
    mesh=load(game.study/'north-query-study-cm.json')['replacement']
    geom['cavern']=np.array(mesh['vertices'])[mesh['triangles']]/100
    del geom['007'],geom['613 shell']
    lamps=[]
    for label,anchor,probe,target,cd,radius,inner,outer,rgb in [
        ('south bins','cavern',[100,-122,38],[74,-91,25],30000,114,18,32,[1.0,.85,.68]),
        ('north transfer','000',[30,73,23],[-8,108,14],9500,82,17,35,[.86,.92,1.0])]:
        start=np.asarray(probe,dtype=float)
        mount=start+[0,0,min(hits(geom[anchor],start,np.array([0,0,1])))]
        origin=mount-[0,0,.35]
        direction=np.asarray(target)-origin
        nearest=min((min(h),tag) for tag,g in geom.items() if len(h:=hits(g,origin,direction)))
        if nearest[1] not in {'011','002'} or nearest[0]<.91:
            raise ValueError((label,nearest))
        lamps.append(dict(label=label,mount=anchor,emitterM=origin.tolist(),mountM=mount.tolist(),aimM=target,
                          candela=cd,radiusM=radius,innerDeg=inner,outerDeg=outer,linearColor=rgb,
                          nearestSurface=nearest[1],lineFractionToFirstSurface=round(float(nearest[0]),4)))
    return dict(lamps=lamps,coordinates='site-local metres',baseline=before['sha256'],cavern=game.digest(game.out/'bundle/files.json'),
                scope='Only spot lights at the south bin row and north loading gantry. Existing roof, ship, bin meshes, packaged exposure and orbit are held. Geometry is the engineering study.')


def vector(values):
    return 'FVector('+','.join(f'{v*100:.3f}' for v in values)+')'


def edit(name,raw):
    assert name=='WayfarerRockMaterial578Audit.inl'
    s=raw.decode('utf-8-sig')
    def change(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    show='auto Show=[&](bool Candidate)'
    start=s.index(show)
    end=s.index(' auto Site=',start)
    s=s[:start]+'''static TArray<USpotLightComponent*> Lights;
 auto Show=[&](bool Enabled){for(auto* L:Lights)L->SetVisibility(Enabled);};
'''+s[end:]
    change('auto End=[&](bool OK){Show(true);return Make({',
           'auto End=[&](bool OK){for(auto* L:Lights)L->DestroyComponent();Lights.Empty();return Make({{"localLightingStudy",true},')
    code='''
  const auto* Cavern=All.FindByPredicate([](UStaticMeshComponent* M){
   return M->ComponentTags.Contains(TEXT("belt_mine/foundation574/rock00")) && M->GetStaticMesh() &&
     M->GetStaticMesh()->GetPathName()==TEXT("/Game/World428/Cavern613/SM_Cavern613Study.SM_Cavern613Study");});
  if(!Cavern||!Site())return Fail(TEXT("cavern613 local lights on the engineering mesh"));
  auto Lamp=[&](const FVector& P,const FVector& Target,float Cd,float Radius,float Inner,float Outer,FLinearColor Colour){
   auto* L=NewObject<USpotLightComponent>(R.Stations.Get(),NAME_None,RF_Transient);
   R.Stations->AddInstanceComponent(L);L->SetupAttachment(Site());
   L->SetMobility(EComponentMobility::Movable);L->SetRelativeLocation(P);L->SetRelativeRotation((Target-P).Rotation());
   L->SetUseInverseSquaredFalloff(true);L->SetIntensityUnits(ELightUnits::Candelas);L->SetIntensity(Cd);
   L->SetAttenuationRadius(Radius);L->SetSourceRadius(25);L->SetOuterConeAngle(Outer);L->SetInnerConeAngle(Inner);
   L->SetLightColor(Colour);L->SetCastShadows(true);L->SetVisibility(false);L->RegisterComponent();Lights.Add(L);
  };
'''
    for lamp in load(OUT/'inputs.json')['lamps']:
        r,g,b=lamp['linearColor']
        code+=f"  Lamp({vector(lamp['emitterM'])},{vector(lamp['aimM'])},{lamp['candela']},{lamp['radiusM']*100},{lamp['innerDeg']},{lamp['outerDeg']},FLinearColor({r},{g},{b}));\n"
    change('   Group=1;',code+'   Group=1;')
    change('!=(Variant?After.Get():Before.Get())','!=After.Get()')
    change('  Images.Add(V(Make({', '''
  if(Lights.Num()!=2||Lights[0]->IsVisible()!=(Variant==1)||Lights[1]->IsVisible()!=(Variant==1))
    return Fail(TEXT("cavern613 local light states"));
  Images.Add(V(Make({{"workLightsOn",Variant==1},''')
    return s.encode()


def build():
    sys.path.insert(0,str(game.lab/'Tools/Patrol334'))
    import flight_audit
    flight_audit.OUT=OUT/'build'
    flight_audit.OUT.mkdir(parents=True,exist_ok=True)
    assert not (flight_audit.OUT/'build.json').exists()
    game.write(OUT/'inputs.json',prepare())
    guard_receipts=OUT/'build'
    game.guard.guard.require_no_authorization(game.guard.guard.processes(),guard_receipts/'authorization.json',0)
    flight_audit.build(prepare=lambda:None,audit=SRC/'WayfarerPatch323Audit.inl',
                       edit_names={'WayfarerRockMaterial578Audit.inl'},edit_source=edit,marker=MARKER)


def capture():
    from Session370.capture import sources
    b=load(OUT/'build/build.json')
    binary=OUT/'build'/game.exe.name
    assert b['testOnly'] and b['hostRestored'] and game.digest(binary)==b['sha']
    assert {k.removeprefix('WayfarerRuntime/'):v for k,v in b['productionSources'].items()}==sources()
    assert prepare()==load(OUT/'inputs.json')
    game.capture('OreBin611',binary=binary,folder=OUT/'720')
    review()


def review():
    root=OUT/'720'
    r=load(root/'phase-108.json')
    metrics=r['presentationMetrics']
    assert r['actualPackagedClient'] and r['passed'] and metrics['localLightingStudy'] and metrics['arrived']
    a,b=metrics['samples']
    assert [a['workLightsOn'],b['workLightsOn']]==[False,True]
    assert all(a[k]==b[k] for k in ('camera','rotation','siteRoot','fov','exposure','state'))
    inputs=[root/s['file'] for s in [a,b]]
    old=load(game.out/'review.json')['berth']
    assert all(a[k]==old[k] for k in ('siteCameraCm','rotation','exposure','fov'))
    lum=[np.asarray(Image.open(p).convert('RGB'),dtype=float)@np.array([.2126,.7152,.0722]) for p in inputs]
    regions={'foreground silo':[1010,559,1110,586],'berth deck':[350,374,450,422],'crusher housing':[588,115,637,141],
             'north painted equipment':[136,128,171,195],'north steel frame':[205,186,274,277],'ship side':[608,361,652,370],
             'sky through service opening':[1180,56,1230,125]}
    values={}
    for key,(x,y,X,Y) in regions.items():
        values[key]=[round(float(np.median(l[y:Y,x:X])),1) for l in lum]
    game.write(OUT/'review.json',dict(testOnly=True,installed=False,size=[1280,720],sameCameraExposureAndSave=True,
               images={p.name:game.digest(p) for p in inputs},siteCameraCm=a['siteCameraCm'],exposure=a['exposure'],
               displayLumaMedian=values,regions=regions))
    print(values)


if __name__=='__main__':
    processes=game.guard.guard.processes
    def checked():
        if (game.lab/'Automation/stop-shipping-acceptance').exists():raise RuntimeError('User stop requested')
        return processes()
    game.guard.guard.processes=checked
    {'build':build,'capture':capture,'review':review}[sys.argv[1]]()
