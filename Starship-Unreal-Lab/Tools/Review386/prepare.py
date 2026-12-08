"""Bind the accepted patrol marker presentation; never modify author packages."""
import hashlib,json
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/Review386';OUT.mkdir(parents=True,exist_ok=True)
P=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
def change(p,a,b):
 s=p.read_text('utf-8-sig');assert s.count(a)==1,(p,a[:100]);s=s.replace(a,b);p.write_text(s,'utf8')
for name in ('Private/WayfarerFlightVisuals.cpp','Private/WayfarerPractice385Audit.inl'):
 p=P/name;b=OUT/'backup'/name;b.parent.mkdir(parents=True,exist_ok=True);assert not b.exists();b.write_bytes(p.read_bytes())
p=P/'Private/WayfarerFlightVisuals.cpp'
change(p,'for(int I=0;I<6;++I)for(int L=0;L<3;++L)','for(int I=0;I<BuoySlots;++I)for(int L=0;L<3;++L)')
change(p,'FIntPoint Viewport,double Clock)','FIntPoint Viewport,double Clock,WFFlightVisuals::EPatrolCue Patrol)')
change(p,'PlaceBuoys(Scene,Attitude.Inverse(),Eye,64,Viewport.X,Clock);','PlaceBuoys(Scene,Attitude.Inverse(),Eye,64,Viewport.X,Clock,Patrol);')
change(p,'int32 W,double Clock)','int32 W,double Clock,WFFlightVisuals::EPatrolCue Patrol)')
change(p,'for(int I=0;I<6;++I){\n        const bool Active=','for(int I=0;I<BuoySlots;++I){\n        const bool Active=')
change(p,'auto C=Buoys[I*3+L];','const bool Rendezvous=Patrol!=WFFlightVisuals::EPatrolCue::None&&S0.References[I].Id.StartsWith(TEXT("range/patrol/"));\n        auto C=Buoys[I*3+L];')
change(p,'FMath::Clamp(400./WorldPerPixel,3.,14.)','FMath::Clamp(400./WorldPerPixel,Rendezvous?6.:3.,14.)')
change(p,'const FLinearColor Tint=Left?','const FLinearColor Tint=Rendezvous?FLinearColor::White:Left?')
change(p,'(Pulse?6.:1.)*Fade','(Rendezvous?WFFlightVisuals::PatrolGain(Patrol,Clock):(Pulse?6.:1.))*Fade')
old='auto P=C->GetComponentLocation();Markers.Add(V(Make({{"gate",I/6+1},{"side",I/3%2?"right":"left"},{"lod",I%3},{"positionCm",Array({P.X,P.Y,P.Z})},{"hidden",C->bHiddenInGame}})).Data);'
new='''auto P=C->GetComponentLocation();float Gain=0;FLinearColor Tint=FLinearColor::Black;
        if(auto D=Cast<UMaterialInstanceDynamic>(C->GetMaterial(C->GetNumMaterials()-1))){D->GetScalarParameterValue(FMaterialParameterInfo(TEXT("Intensity")),Gain);D->GetVectorParameterValue(FMaterialParameterInfo(TEXT("Tint")),Tint);}
        const auto& Id=BuoyIdentity[I/3];
        Markers.Add(V(Make({{"id",Id},{"gate",I/6+1},{"side",Id.EndsWith(TEXT("/top"))?"top":I/3%2?"right":"left"},{"lod",I%3},{"positionCm",Array({P.X,P.Y,P.Z})},{"scale",C->GetComponentScale().X},{"intensity",Gain},{"tint",Array({Tint.R,Tint.G,Tint.B})},{"hidden",C->bHiddenInGame}})).Data);'''
change(p,old,new)
p=P/'Private/WayfarerPractice385Audit.inl'
change(p,'FVector2D Center;','FVector2D Center=FVector2D::ZeroVector;')
# Read-only marker telemetry, not fake brightness or scene overrides.
change(p,'{"clock",P.Elapsed}', '{"markers",WFData::A(R.FlightVisuals->Inspect(),"markers")},{"clock",P.Elapsed}')
note='''## MAIN386 · 巡逻接应三灯正式接入（Codex，2026-11-06）

接续MAIN383已验三灯与MAIN385已发布追尾相机。仅在双推进接应演练使用白色左右/顶三灯，接近按演练时钟1.2秒周期长亮短灭，进入常亮6、错过常亮1；远景卡6–14px。复用Flight237资产，NoCollision，无新贴图/灯光，正式港口的六浮标和存档规则不改。UI-12仍由Claude制作，不抢改HUD。

Codex独占FlightVisuals/FlightVisualState/Interceptor局部和Review386验收。先NullRHI验证三灯位置、同步、暂停/结果、切换其它演练和退出清理，再普通Shipping两档原图、正常时间闪烁及完整货运/航行，满足门禁后更新桌面与编辑器。保留作者冻结包、Unity及个人档；不占输入、不弹窗口。修正既有审计无有效投影时未初始化坐标，仅影响诊断字段。旧MAIN385未归因consent记录保持，不放宽安全门禁；本轮待提交。

**给Claude**：继续MAIN383的UI-12紧凑HUD完整阶段及同演练暂停/结果页备用；已有交互不重做。工程正在接入既有三灯，稍后给同版原图与SHA；不挪灯、不重渲长片、不改冻结包。当前无作者阻断项，N374-01仍随下次实际UI-11合并。

'''
for p in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
 t=p.read_text('utf-8-sig');assert '## MAIN386' not in t;i=t.index('## MAIN385');p.write_text(t[:i]+note+t[i:],'utf8')
(OUT/'scope.json').write_text(json.dumps(dict(task='MAIN386',baseVersion=385,authorPackageSHA='7443bb4bf051a4d8630799da637a3b2fddb99ca0df10b7d40cf2850618fef851',personalSaveAccessed=False,ui12='in progress, not modified'),indent=2),'utf8')
print('MAIN386 registered; patrol rendering adapted')
