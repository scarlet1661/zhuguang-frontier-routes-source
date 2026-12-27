"""Measured worker turn-in, on-device actions and control transfer. No save changes."""
def install(change,read,unit):
    s=read('WayfarerEngineerPawn.cpp')
    a=s.index('static ConstructorHelpers::FObjectFinder<UStaticMesh> Mesh(')
    b=s.index('Body=CreateDefaultSubobject<USkeletalMeshComponent>',a)
    change('EngineerPawn.cpp',
        (s[a:b],'''Placeholder->SetVisibility(false);Placeholder->SetHiddenInGame(true);
    Placeholder->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    '''),
        ('#include "UObject/ConstructorHelpers.h"','#include "WayfarerColdChain.h"'),
        ('||Mesh->GetRefSkeleton().GetNum()!=21||Mesh->GetRefSkeleton().GetBoneName(0)!=TEXT("root")||Mesh->GetPhysicsAsset())return false;',
         '''||Mesh->GetRefSkeleton().GetNum()!=21||Mesh->GetRefSkeleton().GetBoneName(0)!=TEXT("root")||Mesh->GetPhysicsAsset()){
        RobotBlockReason=TEXT("轮机员骨架不可用");return false;
    }
    for(const TCHAR* Bone:{TEXT("arm_upper"),TEXT("arm_fore"),TEXT("arm_tool"),TEXT("drawer_2"),TEXT("sensor_pan"),TEXT("sensor_tilt"),TEXT("mast_2"),
                           TEXT("wheel_fl"),TEXT("wheel_fr"),TEXT("wheel_bl"),TEXT("wheel_br"),TEXT("steer_fl"),TEXT("steer_fr"),TEXT("steer_bl"),TEXT("steer_br")}){
        if(Mesh->GetRefSkeleton().FindBoneIndex(FName(Bone))==INDEX_NONE){RobotBlockReason=TEXT("轮机员骨架不完整");return false;}
    }'''),
        ('{C->DestroyComponent();return false;}','{RobotBlockReason=TEXT("轮机员骨架绑定失败");C->DestroyComponent();return false;}'),
        ('bool AWayfarerEngineerPawn::AdvanceWalk(',unit('crew356.inl')+'bool AWayfarerEngineerPawn::AdvanceWalk('),
        ('if(Length>Speed*Dt)To=', '''if(RobotGround&&Direction.SizeSquared2D()>.0001&&
       !TurnBase356(*this,RobotGround.Get(),RobotSteer,Direction.Rotation().Yaw,Dt))return false;
    if(Length>Speed*Dt)To='''),
        ('if(!CabinConfigured&&RobotGround&&FMath::Abs(Delta.Y)>71.', '''if(RobotGround&&!Yielding){
        Yielding=true;Blocked=true;WorkClock=0;YieldClock=.32;
        Route.Empty();PlannedTarget.Empty();return;
    }
    if(!CabinConfigured&&RobotGround&&FMath::Abs(Delta.Y)>71.'''),
        ('if(Ready&&RobotBody)Bench.AtBench(Dt,Authorized);','''if(Ready&&RobotBody){
        Bench.AtBench(Dt,Authorized);
        if(!Authorized&&!CabinConfigured){
            const double Sweep=Target==TEXT("cargo")?10.:4.;
            Bench.Pan=Sweep*Bench.Observe*FMath::Sin(2.*PI*FMath::Min(1.,StatusClock+Dt));
        }
    }'''),
        ('if(PumpPose){',unit('post356.inl').rstrip()),
        ('else if(!PumpPose)UpdatePresentation','else if(!PumpPose&&!K01Post)UpdatePresentation'),
        ('SetActorRotation(FRotator(0,(Panel-GetActorLocation()).Rotation().Yaw,0));',
         '''const double Face=(Panel-GetActorLocation()).Rotation().Yaw;
            if(RobotGround){
                Attendance.AtStation=FVector::DistSquared2D(Before,GetActorLocation())<.0001&&TurnBase356(*this,RobotGround.Get(),RobotSteer,Face,Dt);
                Attendance.RouteBlocked=Blocked||Yielding;
            }else SetActorRotation(FRotator(0,Face,0));'''))
    msg='EngineerSpawnFailure=Worker?Worker->RobotBlockReason:TEXT("actor spawn failed");'
    change('GameRuntime.cpp',(msg,'''const FString Reason356=Worker?Worker->RobotBlockReason:TEXT("actor spawn failed");
    if(Reason356!=EngineerSpawnFailure){
        EngineerSpawnFailure=Reason356;
        UE_LOG(LogTemp,Warning,TEXT("Engineer unavailable: %s"),*Reason356);
        if(Game&&Reason356.StartsWith(TEXT("轮机员骨架")))Game->Message=Reason356;
    }'''))
    change('Workbench298.inl',('Row298(Mid,TEXT("轮机员"),Hired?TEXT("在岗"):TEXT("空缺"),Hired?WFBenchColor::Good:WFBenchColor::Amber);',
        '''const bool Missing356=Hired&&!Runtime->Engineer&&!Runtime->EngineerSpawnFailure.IsEmpty();
        Row298(Mid,TEXT("轮机员"),Missing356?(Runtime->EngineerSpawnFailure.StartsWith(TEXT("轮机员骨架"))?TEXT("骨架不可用"):TEXT("未到岗")):
               Hired?TEXT("在岗"):TEXT("空缺"),Hired&&!Missing356?WFBenchColor::Good:WFBenchColor::Amber);'''))
