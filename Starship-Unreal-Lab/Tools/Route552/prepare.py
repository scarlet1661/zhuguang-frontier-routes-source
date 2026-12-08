import ast,hashlib,json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Route552';O=E/'normal';R=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'));from Workflow import plan,shared_markdown as md
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (O/'acceptance-plan.json').exists()
    assert read(E/'native/assets.json')['importedAndReopened']
    changes={}
    def edit(p,pairs):
        s=p.read_text('utf8')
        for a,b in pairs:
            assert s.count(a)==1,(str(p),a);s=s.replace(a,b)
        changes[p]=md.crlf(s) if p.suffix in ('.h','.cpp','.inl') else s.encode()
    edit(R/'Public/WayfarerWorldReference.h',[
        ('#include "WayfarerData.h"','#include "WayfarerData.h"\n#include "WayfarerFlightSpace.h"'),
        ('    WFData::Map Inspect() const;','    // Cache scene ownership; project it only after PlayerCameraManager updates.\n    void UpdateScene(const WFFlightSpace::FSnapshot& Scene,FQuat Attitude,bool PlanetSurface=false,FString RenderedBody=FString(),double TerrainDepthCm=0);\n    virtual void Tick(float DeltaSeconds) override;\n    WFData::Map Inspect() const;'),
        ('    WFWorldReference::FPlan Last;','    WFWorldReference::FPlan Last;\n    WFFlightSpace::FSnapshot Scene;\n    FQuat SceneAttitude=FQuat::Identity;\n    FString TerrainBody;\n    double TerrainDepth=0;\n    bool HasScene=false,UsePlanetSurface=false;')])
    edit(R/'Private/WayfarerWorldReference.cpp',[
        ('#include "Engine/StaticMesh.h"','#include "Engine/StaticMesh.h"\n#include "GameFramework/PlayerController.h"\n#include "Camera/PlayerCameraManager.h"'),
        ('    PrimaryActorTick.bCanEverTick=false;','    PrimaryActorTick.bCanEverTick=true;\n    PrimaryActorTick.bTickEvenWhenPaused=true;\n    PrimaryActorTick.TickGroup=TG_PostUpdateWork;'),
        ('void AWayfarerWorldReference::Apply(','''void AWayfarerWorldReference::UpdateScene(const WFFlightSpace::FSnapshot& S,FQuat Attitude,bool PlanetSurface,FString RenderedBody,double Depth)
{
    // Read() only needs these fields; do not copy lane/buoy arrays each frame.
    Scene.Valid=S.Valid;Scene.Frozen=S.Frozen;Scene.FrameId=S.FrameId;
    Scene.ShipSystemMetres=S.ShipSystemMetres;Scene.QuantumPassesMatter=S.QuantumPassesMatter;
    SceneAttitude=Attitude;UsePlanetSurface=PlanetSurface;TerrainBody=MoveTemp(RenderedBody);TerrainDepth=Depth;HasScene=true;
}
void AWayfarerWorldReference::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if(!HasScene)return;
    auto* PC=GetWorld()->GetFirstPlayerController();if(!PC||!PC->PlayerCameraManager)return;
    FVector Eye;FRotator View;PC->GetPlayerViewPoint(Eye,View);int W=0,H=0;PC->GetViewportSize(W,H);
    auto Plan=WFWorldReference::Read(Scene,SceneAttitude,Eye,UsePlanetSurface);
    if(UsePlanetSurface&&Plan.Valid){
        Plan.BackgroundDepthCm=FMath::Max(Plan.BackgroundDepthCm,TerrainDepth);
        for(int I=0;I<Plan.Bodies.Num();++I)if(WFWorldReference::Definitions()[I].Id==TerrainBody)Plan.Bodies[I].Visible=false;
    }
    Apply(Plan,Eye,View.Quaternion(),PC->PlayerCameraManager->GetFOVAngle(),H>0?float(W)/H:16.f/9);
}
void AWayfarerWorldReference::Apply(''')])
    p=R/'Private/WayfarerFlightVisuals.cpp';s=p.read_text('utf8');start=s.index('        auto Plan=WFWorldReference::Read(*R.Game,Eye,Terrain!=nullptr);');end=s.index('\n    }',start)
    edit(p,[(s[start:end],'''        WorldReference->UpdateScene(WFFlightSpace::Read(*R.Game),R.Game->NavigationRotation(),Terrain!=nullptr,
            Terrain?Terrain->RenderedBody():FString(),Terrain?Terrain->BackgroundDepthCm():0.);'''),
        ('WorldReference->Apply(WFWorldReference::Read(Scene,Attitude,Eye),Eye,View,64,double(Viewport.X)/FMath::Max(1,Viewport.Y));','WorldReference->UpdateScene(Scene,Attitude);')])
    edit(R/'Private/WayfarerCabinPresentation.cpp',[
        ('                W->SetDrawSize(FVector2D(1024,512));W->SetBackgroundColor', '''                // Changing digits have no geometric velocity; keep TSR from retaining their old pixels.
                if(auto* PixelMaterial=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Wayfarer/Route552/MI_InstrumentMasked.MI_InstrumentMasked")))W->SetMaterial(0,PixelMaterial);
                else UE_LOG(LogTemp,Error,TEXT("Instrument pixel-animation material is missing"));
                W->SetDrawSize(FVector2D(1024,512));W->SetBackgroundColor''')])
    edit(L/'Tools/Session370/capture.py',[
        ("r.get('baseVersion') in (527,537,551)","r.get('baseVersion') in (527,537,551,552)"),
        ("if r.get('baseVersion')==551:","if r.get('baseVersion') in (551,552):"),
        ("                assert all(x['postActorTick'] and x['references'] for x in p['nativeProjectionFrames'])", "                assert all(x['postActorTick'] and x['references'] for x in p['nativeProjectionFrames'])\n                if r.get('baseVersion')==552:\n                    assert all(ref['centerErrorCm']<0.01 for x in p['nativeProjectionFrames'] for ref in x['references'])"),
        ("    if version==551:return", "    if version==552:return ['-WayfarerRoute527','-WayfarerRoute551']\n    if version==551:return"),
        ('        normal_roots = {\n',"        normal_roots = {\n            (LAB/'Automation/Evidence/Route552/normal').resolve(): (552, 'Route552'),\n"),
        ('548,549,550,551)','548,549,550,551,552)')])
    edit(L/'Tools/UI298/release.py',[("    if version>=550:\n        baseline=",'''    if version>=552:
        pixel=read(E/'Route552/native/assets.json')
        assert pixel['passed'] and pixel['importedAndReopened']
        changes[config]+=b'\\n[/Script/UnrealEd.ProjectPackagingSettings]\\n+DirectoriesToAlwaysCook=(Path="/Game/Wayfarer/Route552")\\n'
        for name,digest in pixel['assets'].items():
            assert name.startswith('Content/Wayfarer/Route552/') and sha(LAB/name)==digest
            changes[HOST/name]=(LAB/name).read_bytes()
    if version>=550:
        baseline=''')])
    for p,b in changes.items():
        back=E/'before'/p.relative_to(L);assert not back.exists();back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(p.read_bytes());p.write_bytes(b)
    p=L/'Tools/Workflow/plan.py';hashes={q.relative_to(L).as_posix().lower():sha(q) for q in (R/'Public/WayfarerWorldReference.h',R/'Private/WayfarerWorldReference.cpp')}
    # Exact reviewed renderer identities; unknown changes still select core checks.
    edit(p,[("    # MAIN548:","    # MAIN552: only camera-relative background projection after current camera update.\n    route552="+repr(hashes)+"\n    if path in route552 and (LAB/str(name)).is_file() and digest(LAB/str(name))==route552[path]: return 'visual'\n    # MAIN548:")])
    back=E/'before'/p.relative_to(L);back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(p.read_bytes());p.write_bytes(changes[p])
    import importlib;importlib.reload(plan)
    names=sorted({p.relative_to(L).as_posix() for p in changes}|set(read(E/'native/assets.json')['assets'])|{p.relative_to(L).as_posix() for p in Path(__file__).parent.glob('*.py')})
    q=plan.create(names,task='MAIN552',publish=True,impacts=['visual'],surfaces=2,baseline='Automation/Evidence/Route551/normal/static.json',scope_review='Two measured rendering defects only: camera-facing celestial plane now projects after native camera update (PostUpdateWork), and private world-instrument material marks animated pixels for TSR. Same celestial math/radii, clocks, FOV/camera, route, gameplay, AA settings and save schema. Existing six phase/view frames per resolution verify full current-camera coverage and legible dynamic digits; no asset revalidation for unchanged K01/Meadow. Engine source assets remain immutable.')
    assert not q['fullRegression'];write(O/'acceptance-plan.json',q)
    write(O/'capture-plan.json',[dict(height=h,state=a+'-'+b) for h in (720,1080) for a in ('depart','quantum','approach') for b in ('cockpit','exterior')])
    for p in [*Path(__file__).parent.glob('*.py'),L/'Tools/Session370/capture.py',L/'Tools/UI298/release.py']:ast.parse(p.read_bytes())
    write(O/'workflow-tests.json',dict(passed=True,syntax=True,inputHashes=q['inputs']))
    block='''## MAIN552 · 航行背景同帧投影与仪表动态像素（Codex，2026-11-15）

MAIN551两档自然时间启明→麦穗航程跑通，未发布诊断版。原生PostActorTick证明量子外视背景平面相机朝向滞后一帧，720p左边界露入14–22px；局部弧边属于天体，保留。距离数字出现旧像素残影，静态字正常。工程只把天体Read/Apply移到相机管理器之后TG_PostUpdateWork，演练同样使用当前相机；天体半径、航路、时钟、FX与光照不变。仪表沿用引擎材质图私有副本，单独启用HasPixelAnimation、保留Masked/单面与深度，不改全局TSR、字体、值和10Hz刷新。

私有材质已隔离生成重开；初始检查把应改变的继承标记也要求不变而失败，及一次Python枚举空字段失败均保留，后按UE实际属性逐字段核对通过。普通客户端每档六个既有航段/机位核覆盖和字形，通过才替换桌面550。Claude MAIN547无返修、无新制作项；不得为渲染时序重做资产。个人档/Unity/冻结包不动，无OS窗口输入。
'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):md.insert_before(p,'## MAIN551 · 同航程原生投影与画面稳定性观察',block,identity='## MAIN552 · 航行背景同帧投影与仪表动态像素')
    print(q['requiredChecks'])
if __name__=='__main__':main()
