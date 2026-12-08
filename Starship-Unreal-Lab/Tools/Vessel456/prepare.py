"""Ship-local robot route adapter; production and authored assets stay untouched."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]; HERE=Path(__file__).parent
SRC=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'; E=LAB/'Automation/Evidence/Vessel456'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Workflow.plan import create
from Workflow.shared_markdown import insert_before
C=HERE/'candidate'; C.mkdir(parents=True,exist_ok=True)
def put(name,s):
    p=C/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(s.encode('utf8'))
def change(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
for p in (LAB/'Tools/Vessel455/candidate').rglob('*'):
    if p.is_file():put(p.relative_to(LAB/'Tools/Vessel455/candidate'),p.read_text(encoding='utf-8-sig'))
s=(SRC/'Public/WayfarerRobotGround.h').read_text(encoding='utf-8-sig')
s=change(s,'bool Build(UWorld& World,FString* Reason=nullptr);','bool Build(UWorld& World,FString* Reason=nullptr,const FBox& Area=FBox(FVector(-1000,-240,-5),FVector(700,240,25)));')
s=change(s,'TArray<FTriangle> Triangles;','FBox SurfaceArea;\n        TArray<FTriangle> Triangles;')
put('Public/WayfarerRobotGround.h',s)
s=(SRC/'Private/WayfarerRobotGround.cpp').read_text(encoding='utf-8-sig')
s=change(s,'Build(UWorld& W,FString* Reason)','Build(UWorld& W,FString* Reason,const FBox& Area)')
s=change(s,'const FBox Area(FVector(-1000,-240,-5),FVector(700,240,25));','SurfaceArea=Area;')
s=change(s,'if(H>=-5&&H<=25)','if(H>=SurfaceArea.Min.Z&&H<=SurfaceArea.Max.Z)')
put('Private/WayfarerRobotGround.cpp',s)
s=(SRC/'Public/WayfarerEngineerPawn.h').read_text(encoding='utf-8-sig')
s=change(s,'bool Initialize(AWayfarerGameRuntime* OwnerRuntime);','''bool Initialize(AWayfarerGameRuntime* OwnerRuntime);
    // Call before Initialize, in the upright ship-local interior reference frame.
    // Supplies navigation only, never work attendance or a repair contact animation.
    bool ConfigureCabin(const FVector& HomeFeet,const FBox& WalkArea,const FBox& SurfaceArea);
    bool AdvanceTransit(float Delta,const FVector& FeetTarget);''')
s=change(s,'bool Spawned=false;','''bool Spawned=false,CabinConfigured=false;
    FVector CabinHome=FVector(200,-80,0);
    FBox WalkArea=FBox(FVector(-920,-200,-25),FVector(650,200,35));
    FBox SurfaceArea=FBox(FVector(-1000,-240,-5),FVector(700,240,25));''')
put('Public/WayfarerEngineerPawn.h',s)
s=(SRC/'Private/WayfarerEngineerPawn.cpp').read_text(encoding='utf-8-sig')
s=change(s,'P.X< -920||P.X>650||FMath::Abs(P.Y)>200','P.X<WalkArea.Min.X||P.X>WalkArea.Max.X||P.Y<WalkArea.Min.Y||P.Y>WalkArea.Max.Y')
s=change(s,'FVector(P.X,P.Y,35),FVector(P.X,P.Y,-25)','FVector(P.X,P.Y,WalkArea.Max.Z),FVector(P.X,P.Y,WalkArea.Min.Z)')
s=change(s,'for(auto P:{Home,FVector(240,-80,0),FVector(160,-80,0),FVector(240,80,0)})if(Supported(P,C)){','''TArray<FVector> Berths={CabinHome};
    if(!CabinConfigured)Berths.Append({FVector(240,-80,0),FVector(160,-80,0),FVector(240,80,0)});
    for(auto P:Berths)if(Supported(P,C)){''')
s=change(s,'return RobotGround?RobotHome:Home;','return RobotGround?RobotHome:CabinHome;')
s=change(s,'New->Build(*GetWorld(),&RobotBlockReason)','New->Build(*GetWorld(),&RobotBlockReason,SurfaceArea)')
s=change(s,'const FVector P=Home+FVector(DX,DY,0);','const FVector P=CabinHome+FVector(DX,DY,0);')
s=change(s,'for(int X=-880;X<=600;X+=40)for(int Y=-160;Y<=160;Y+=40){FVector N0;if(Supported(FVector(X,Y,0),N0,true))Nodes.Add(N0);}', '''const int X0=CabinConfigured?FMath::CeilToInt((WalkArea.Min.X+Radius)/40)*40:-880;
    const int X1=CabinConfigured?FMath::FloorToInt((WalkArea.Max.X-Radius)/40)*40:600;
    const int Y0=CabinConfigured?FMath::CeilToInt((WalkArea.Min.Y+Radius)/40)*40:-160;
    const int Y1=CabinConfigured?FMath::FloorToInt((WalkArea.Max.Y-Radius)/40)*40:160;
    for(int X=X0;X<=X1;X+=40)for(int Y=Y0;Y<=Y1;Y+=40){FVector N0;if(Supported(FVector(X,Y,CabinHome.Z),N0,true))Nodes.Add(N0);}''')
s += '''
bool AWayfarerEngineerPawn::ConfigureCabin(const FVector& H,const FBox& W,const FBox& S)
{
    if(Spawned||H.ContainsNaN()||!W.IsValid||!S.IsValid||!W.IsInsideOrOn(H)||!S.IsInsideOrOn(H))return false;
    CabinHome=H;WalkArea=W;SurfaceArea=S;CabinConfigured=true;return true;
}
bool AWayfarerEngineerPawn::AdvanceTransit(float Dt,const FVector& Destination)
{
    Attendance={};
    if(!Spawned||!Runtime||!Runtime->Game||Dt<=0||Dt>.1f||!FMath::IsFinite(Dt)||Destination.ContainsNaN()){FreezePresentation();return false;}
    const auto& G=*Runtime->Game;
    if(G.Blocked()||!G.Panel.IsEmpty()||G.ExitSaveFailed||G.EngineerSaveFailed||G.Session.ReadOnly){FreezePresentation();return false;}
    const FVector Before=GetActorLocation();UpdateRobotShape(Dt);YieldToPlayer(Dt);
    RepathClock-=Dt;
    if(!Yielding){
        if(PlannedTarget!=TEXT("transit")||WorkPoint!=Destination||(Blocked&&RepathClock<=0)){
            RequestWalk(Destination);WorkPoint=Destination;PlannedTarget=TEXT("transit");RepathClock=1.;
        }
        // Precise swept return to the measured flat berth, no snapping.
        AdvanceWalk(Dt,FVector::DistSquared2D(Destination,StandbyFeet())<.01?.25:4.);
    }
    UpdatePresentation(Dt,Before);
    return AtGoal()&&!Blocked&&!Yielding;
}
'''
put('Private/WayfarerEngineerPawn.cpp',s)
write(E/'test-plan.json',create([p.relative_to(LAB).as_posix() for p in HERE.rglob('*') if p.is_file()],task='MAIN456',test_only=True,
 scope_review='Robot berth/fold, four wheel support, ship-local route and yield only in actual C03 scene. Reuse passed cargo and walking. No job progress or save schema changes, no GPU.'))
block='''## MAIN456 · 雪鸮机器人停放与船型路径（Codex，2026-11-11，进行中）

复用MAIN455修复后的实际船体与安装机器人，不重验走路、货运和已通过机构。只在Tools/Vessel456隔离候选将机器人停放点、导航范围与地面高度带由船型提供；使用现装47.89cm/s移动、四轮贴地、收展和玩家让行，检查两制冷柜/两推进工位到达与返回。工位到达不冒充接触动作或维修完成，暂无C03设备接触点时不套用红隼动作。独立临时世界、不访问个人存档、无GPU/窗口/键鼠；正式工程和桌面448保持。Claude继续MAIN455货梯支承，未改派工。

'''
for p in [LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md']:
 insert_before(p,'## MAIN455 · 雪鸮实物装卸与坡边联动',block,identity='## MAIN456 · 雪鸮机器人停放与船型路径')
print('prepared isolated candidate')
