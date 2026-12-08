"""Incremental physical scene overlay; no installed assets or production source edits."""
import shutil,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];H=Path(__file__).parent;C=H/'candidate';SRC=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import shared_markdown as md
assert not C.exists()
shutil.copytree(L/'Tools/Interstellar490/candidate',C)
baseline=read(L/'Tools/Interstellar490/baseline.json')
def original(name):
    p=C/name
    if not p.exists():
        p.parent.mkdir(exist_ok=True,parents=True);shutil.copy2(SRC/name,p);baseline[name]=sha(SRC/name)
    return p,p.read_text('utf-8')
def save(p,s):p.write_text(s,encoding='utf-8',newline='\n')
def change(name,a,b):
    p,s=original(name);assert s.count(a)==1,(name,a,s.count(a));save(p,s.replace(a,b))
change('Private/WayfarerOuterPorts.cpp','if(!OuterContacts.IsEmpty())return OuterContacts.Num()==3;','if(!OuterContacts.IsEmpty())return OuterContacts.Num()==4;')
change('Private/WayfarerOuterPorts.cpp','if(WFCatalog::IsOuter(Place.Id)){','if(WFCatalog::IsOuter(Place.Id)||Place.Id==TEXT("industrial_exchange")){')
change('Private/WayfarerOuterPorts.cpp','const int Kind=Place.Id==TEXT("outer_hub")?0:','const int Kind=(Place.Id==TEXT("outer_hub")||Place.Id==TEXT("industrial_exchange"))?0:')
change('Private/WayfarerOuterPorts.cpp','for(int J=0;J<12;J++)Visual','if(Place.Id!=TEXT("industrial_exchange"))for(int J=0;J<12;J++)Visual')
change('Private/WayfarerOuterPorts.cpp','return OuterContacts.Num()==3;','return OuterContacts.Num()==4;')
change('Private/WayfarerOuterPorts.cpp','bool Ok=Root&&WFCatalog::IsOuter(Id);','bool Ok=Root&&(WFCatalog::IsOuter(Id)||Id==TEXT("industrial_exchange"));')
p,s=original('Private/WayfarerWorldStellar.cpp')
s=s.replace('const bool On=!Enabled||C.Port==Id;','const bool On=Enabled?C.Port==Id:C.Port!=TEXT("industrial_exchange");')
s=s.replace('const bool On=!ContextsEnabled||C.Port==ActiveContext;','const bool On=ContextsEnabled?C.Port==ActiveContext:C.Port!=TEXT("industrial_exchange");')
s=s.replace('(!ContextsEnabled||C.Port==ActiveContext)&&C.Visible','(ContextsEnabled?C.Port==ActiveContext:C.Port!=TEXT("industrial_exchange"))&&C.Visible')
save(p,s)
change('Private/WayfarerOuterArt.cpp','    for(const auto& P:Pieces){\n', '''    // Reuse the installed hub modules at their verified local offsets. The
    // remote port has its own root and collider ownership, never a moved home port.
    const int HomeCount=Pieces.Num();
    for(int J=0;J<HomeCount;++J)if(Pieces[J].Site==TEXT("outer_hub")){
        auto P=Pieces[J];P.Id.ReplaceInline(TEXT("outer_hub/"),TEXT("industrial_exchange/"));
        P.Site=TEXT("industrial_exchange");Pieces.Add(P);
    }
    Sites.Add(TEXT("industrial_exchange"));
    for(const auto& P:Pieces){
''')
change('Private/WayfarerFlightSpace.cpp','    if(R.Transit.HasTransit){','''    if(G.Flight.State.InterstellarTransfer){
        WFInterstellar::FPlan P;WFInterstellar::FState State;
        if(!G.InterstellarSample(P,State))return Reject(TEXT("invalid_interstellar_transit"));
        // The committed source remains the rendering owner until exit is saved.
        // There is no geometric interpolation between different star systems.
        R.FrameId=P.Origin.Port;Frame=WFStellar::Find(R.FrameId);
        if(!Frame)return Reject(TEXT("no_interstellar_frame"));
        R.ShipSystemMetres=Frame->QuantumGate;Attitude=G.NavigationRotation();
    }else if(R.Transit.HasTransit){''')
change('Private/WayfarerFlightSpace.cpp','    for(const auto& Body:WFStellar::Bodies()){','    if(Frame->System==TEXT("home"))for(const auto& Body:WFStellar::Bodies()){')
change('Private/WayfarerPlanetTerrain.cpp','if(S.Valid&&Frame&&!Q.ContainsNaN()','if(S.Valid&&Frame&&Frame->System==TEXT("home")&&!Q.ContainsNaN()')
change('Public/WayfarerWorldReference.h','WAYFARERRUNTIME_API FVector3d StarCenter();','WAYFARERRUNTIME_API FVector3d StarCenter(const FString& System=TEXT("home"));')
change('Private/WayfarerWorldReference.cpp','FVector3d WFWorldReference::StarCenter(){return {74795114062.30127,26749107915.682785,-24995245873.918896};}',
    'FVector3d WFWorldReference::StarCenter(const FString& System){return System==TEXT("neighbor_industrial")?FVector3d(-30.e9,8.e9,-10.e9):FVector3d(74795114062.30127,26749107915.682785,-24995245873.918896);}')
change('Private/WayfarerWorldReference.cpp','    for(const auto& B:Definitions()){','''    for(const auto& B:Definitions()){
        if(F->System!=TEXT("home")){
            FDisk D;D.Visible=false;D.Direction=D.SunDirection=FVector3d::XAxisVector;
            D.Axes[0]=FVector3d::XAxisVector;D.Axes[1]=FVector3d::YAxisVector;D.Axes[2]=FVector3d::ZAxisVector;
            R.Bodies.Add(D);continue;
        }''')
change('Private/WayfarerWorldReference.cpp','if(!Disk(StarCenter(),431334000.,R.Star))','if(!Disk(StarCenter(F->System),431334000.,R.Star))')
change('Private/WayfarerFlightVisuals.cpp','WFWorldReference::StarCenter(),Scene.ShipSystemMetres','WFWorldReference::StarCenter(Location->System),Scene.ShipSystemMetres')
change('Private/WayfarerGameRuntime.cpp','        Game->Session.RapidQuantumCandidate=Rapid;','''        Game->Session.RapidQuantumCandidate=Rapid;
        bool Interstellar=false;
        if(GConfig)GConfig->GetBool(TEXT("WayfarerFlightExperience"),TEXT("InterstellarRoutes"),Interstellar,GGameIni);
        Game->Session.InterstellarCandidate=Interstellar;''')
change('Private/WayfarerGameRuntime.cpp','for(const auto& L:WFStellar::Locations()){const double D=(L.Frame.Origin-WorldTo).Size();',
    'for(const auto& L:WFStellar::Locations()){if(L.System!=WFStellar::Find(Plan.Route.Origin)->System)continue;const double D=(L.Frame.Origin-WorldTo).Size();')
# Industrial ports only have the two trial trade directions. Do not let an
# existing broad upgrade query offer a transaction which replay must reject.
change('Private/WayfarerEconomy.cpp','Map UpgradeQuote(const Map& D,const FString& KeyName)\n{','Map UpgradeQuote(const Map& D,const FString& KeyName)\n{\n    if(S(M(D,"flight"),"dock")==TEXT("industrial_exchange"))return Reject("本站没有改装设施。");')
write(H/'baseline.json',baseline)
write(L/'Docs/ArtContracts/INTERSTELLAR-scene-main491.json',dict(task='MAIN491',testOnly=True,installed=False,
    scope=['Independent industrial root/pad and reused installed WORLD428 hub modules','Home planets/atmosphere/terrain never render in foreign coordinates',
           'Foreign star uses existing disk material; trial local position (-30,8,-10) Gm; no new celestial asset',
           'Interstellar visual snapshot reads committed origin until durable exit; existing quantum effects',
           'No new foreign refit/yard/orders, no persistence format change'],
    checks=['Native actual map context and collisions','Read-only sky/quantum snapshots from MAIN490 exact fixture states',
            'Ordinary Shipping and GPU required later, not passed by NullRHI']))
block='''## MAIN491 · 工业港场景与星系显示归属（进行中，Codex，2026-11-12）

MAIN490同档贸易已通过。Tools/Interstellar491隔离复用WORLD428北辰站模块和现有停机坪，建立工业港独立根与碰撞；本星系未启用局部场景时不把异星系港叠在启明。外星系不画青禾/月体/母巨星或地表；恒星沿用现有材质，独立本地位置试算。跨星系表现读取已提交源港，出口保存成功后才切换，不在两个参考系坐标间直线插值。启用只读配置InterstellarRoutes，生产默认不变。

新增一个实际缺口修复：工业港明确拒绝旧改装报价，避免报价可用但重放拒绝写盘。交易、制造、存储格式不改；复用MAIN487–490有效结果。本轮只原生场景碰撞/显示快照与必要服务守卫，随后普通Shipping/GPU；不重跑已过经济长链。个人档、Unity、作者包、生产资产不动。Claude P15仍在原任务，无重复派工。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.insert_before(p,'## MAIN490 · 工业港首条跨星系贸易往返',block,identity='## MAIN491 · 工业港场景与星系显示归属')
print('MAIN491 scene overlay prepared')
