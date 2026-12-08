"""Bounded source integration; exact previous bytes retained outside source/frozen art."""
import hashlib,json
from pathlib import Path
LAB=Path(__file__).resolve().parents[2]; SRC=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
OUT=LAB/'Automation/Evidence/Specialization437/source-before';OUT.mkdir(parents=True,exist_ok=True)
changed={}
def edit(name,old,new,count=1):
    p=SRC/name;b=p.read_bytes();s=b.decode('utf-8-sig').replace('\r\n','\n')
    assert s.count(old)==count,(name,old[:80],s.count(old))
    backup=OUT/name
    if not backup.exists():backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(b)
    s=s.replace(old,new);p.write_bytes(s.replace('\n','\r\n').encode('utf8'))
    changed[name]=hashlib.sha256(p.read_bytes()).hexdigest()
for name in ['WayfarerEconomy.cpp','WayfarerSession.cpp','WayfarerColdChain.cpp','WayfarerCatalog.cpp','WayfarerClientHUD.cpp']:
    p=SRC/'Private'/name;first=p.read_text('utf-8-sig').splitlines()[0]
    edit('Private/'+name,first, '#include "WayfarerShipProfile.h"\n'+first)
edit('Private/WayfarerEconomy.cpp','return 24+4*Level(E,TEXT("hold"));','return 24+4*Level(E,TEXT("hold"))+WFShipProfile::CapacityOffset(E);')
edit('Private/WayfarerEconomy.cpp','Map UpgradeQuote(const Map& D,const FString& KeyName)\n{','Map UpgradeQuote(const Map& D,const FString& KeyName)\n{\n    if(KeyName.StartsWith(TEXT("profile_")))return WFShipProfile::Quote(D,KeyName);')
edit('Private/WayfarerEconomy.cpp','        else if(Kind==TEXT("upgrade"))\n','        else if(Kind==TEXT("ship_fit")){if(I(D,"state_schema")<WFShipProfile::Schema||!WFShipProfile::Apply(Replay,Entry))return false;}\n        else if(Kind==TEXT("upgrade"))\n')
edit('Private/WayfarerSession.cpp','FWayfarerActionResult FWayfarerSession::Upgrade(const Map& Q)\n{','''FWayfarerActionResult FWayfarerSession::Upgrade(const Map& Q)
{
    if(S(Q,"key").StartsWith(TEXT("profile_"))){
        auto Current=UpgradeQuote(S(Q,"key"));
        if(!B(Current,"ok"))return Failure(S(Current,"message"));
        if(!Equal(V(Current).Data,V(Q).Data))return Failure(TEXT("改装报价已变化。"));
        auto D=Clone(State);if(!WFShipProfile::Apply(M(D,"economy"),M(Current,"event")))return Failure(TEXT("配置未更改。"));
        Set(D,"credits",I(D,"credits")-I(Current,"price"));Set(D,"state_schema",FMath::Max(WFShipProfile::Schema,I(D,"state_schema")));
        return Commit(D,S(M(Current,"event"),"to")==TEXT("cold_chain")?TEXT("冷链配置已安装。"):TEXT("已切回通用货运。"));
    }''')
edit('Private/WayfarerGameplay.cpp','bool FWayfarerGameplay::Upgrade(const Map& Quote){if(!RemoteServices()||Cargo.Busy())return false;auto Result=Session.Upgrade(Quote);Message=Result.Message;if(Result.Ok)Cargo.Sync(Session.Data());return Result.Ok;}',
    'bool FWayfarerGameplay::Upgrade(const Map& Quote){if(!RemoteServices()||Cargo.Busy())return false;auto Before=Clone(Session.Data());auto Result=Session.Upgrade(Quote);Message=Result.Message;if(Result.Ok){if(S(Quote,"key").StartsWith(TEXT("profile_")))Cargo.Enqueue(Before,Session.Data());else Cargo.Sync(Session.Data());}return Result.Ok;}')
edit('Private/WayfarerColdChain.cpp','WarmRate(WFEconomy::Level(E,TEXT("insulation")))','WFShipProfile::WarmRate(E,WFEconomy::Level(E,TEXT("insulation")))')
edit('Private/WayfarerColdChain.cpp','WarmRate(WFEconomy::Level(M(D,"economy"),TEXT("insulation")))','WFShipProfile::WarmRate(M(D,"economy"),WFEconomy::Level(M(D,"economy"),TEXT("insulation")))')
edit('Public/WayfarerSaveStore.h','LatestEnvelopeVersion=25','LatestEnvelopeVersion=26')
edit('Public/WayfarerCatalog.h','LatestSaveSchema=16','LatestSaveSchema=17')
edit('Private/WayfarerSaveStore.cpp','int32 EnvelopeVersion(const Map& State){','int32 EnvelopeVersion(const Map& State){if(I(State,"state_schema")>=17)return 26;')
edit('Private/WayfarerCatalog.cpp','bool UnsupportedState(const Map& D)\n{','bool UnsupportedState(const Map& D)\n{\n    if(WFShipProfile::Unsupported(D))return true;')
edit('Private/WayfarerBusiness.cpp','else if(Kind==TEXT("upgrade"))Investment-=Delta;','else if(Kind==TEXT("upgrade"))Investment-=Delta;\n        else if(Kind==TEXT("ship_fit"))Investment+=N(R,"cost")-Delta;')
edit('Private/WayfarerViewTrade.cpp','else if(Kind==TEXT("upgrade"))Investment-=I(Row,"delta");','else if(Kind==TEXT("upgrade"))Investment-=I(Row,"delta");else if(Kind==TEXT("ship_fit"))Investment+=I(Row,"cost")-I(Row,"delta");')
edit('Private/WayfarerViewTrade.cpp','        else if(Kind==TEXT("processing_start"))Line=',
    '        else if(Kind==TEXT("ship_fit"))Line=(S(Row,"to")==TEXT("cold_chain")?FString(TEXT("冷链配置")):FString(TEXT("通用货运")))+(B(Row,"purchase")?FString::Printf(TEXT(" · 投入 %d CR"),I(Row,"cost")-I(Row,"delta")):TEXT(" · 切换"));\n        else if(Kind==TEXT("processing_start"))Line=')
edit('Private/WayfarerWorkbench298.inl','        Line(Detail,Name(Refit),30);','''        Line(Mid,TEXT("专长"),22);
        for(FString Id:{TEXT("profile_freight"),TEXT("profile_cold_chain")}){
            const bool Cold=Id==TEXT("profile_cold_chain"),Selected=WFShipProfile::Current(E)==(Cold?TEXT("cold_chain"):TEXT("freight"));
            const FString Caption=FString(Cold?TEXT("冷链运输"):TEXT("通用货运"))+(Selected?TEXT("     当前"):TEXT(""));
            Mid->AddSlot().AutoHeight().Padding(0,3)[BenchButton(TEXT("refit:")+Id,Caption,[this,Id](){Refit=Id;CloseRefitQuote();},true,Id==Refit)];
        }
        if(Refit.StartsWith(TEXT("profile_"))){
            const bool Cold=Refit==TEXT("profile_cold_chain"),Owned=WFShipProfile::OwnedCold(E);
            const auto Offer=G.Session.UpgradeQuote(Refit);const bool Current=WFShipProfile::Current(E)==(Cold?TEXT("cold_chain"):TEXT("freight"));
            Line(Detail,Cold?TEXT("冷链运输"):TEXT("通用货运"),30);
            Row298(Detail,TEXT("可用货位"),FString::Printf(TEXT("%d U"),24+4*WFEconomy::Level(E,TEXT("hold"))-(Cold?4:0)));
            Row298(Detail,TEXT("故障升温"),FString::Printf(TEXT("%.2f °C/s"),WFCold::WarmRate(WFEconomy::Level(E,TEXT("insulation")))*(Cold?.5:1.)));
            if(Cold)Row298(Detail,TEXT("设备占位"),TEXT("4 U"));
            if(Current)return;
            if(Cold&&!Owned){Row298(Detail,TEXT("自备配件"),TEXT("4 U"));Row298(Detail,TEXT("装配费"),CR298(300));}
            else Row298(Detail,TEXT("切换费用"),CR298(0));
            if(!B(Offer,"ok"))Line(Detail,S(Offer,"message"));
            const bool Quoted=UpgradeQuote&&B(UpgradeQuote,"ok")&&S(UpgradeQuote,"key")==Refit;
            if(Quoted){
                Row298(Detail,TEXT("完成后余额"),CR298(I(D,"credits")-I(UpgradeQuote,"price")));
                BenchAction(TEXT("upgrade:confirm"),DockOrderFailure().IsEmpty()?(Cold&&!Owned?TEXT("确认装配"):TEXT("确认切换")):TEXT("重试安装"),[this](){ConfirmRefit();},B(Offer,"ok")&&!G.Cargo.Busy()&&!G.Session.ReadOnly,true);
                BenchAction(TEXT("upgrade:cancel"),TEXT("取消报价"),[this](){CloseRefitQuote();});
            }else BenchAction(TEXT("upgrade:quote:")+Refit,Cold&&!Owned?TEXT("查看价格"):TEXT("切换配置"),[this](){UnsavedOrderStep.Empty();UpgradeQuote=Runtime->Game->Session.UpgradeQuote(Refit);Rebuild();},B(Offer,"ok")&&!G.Cargo.Busy()&&!G.Session.ReadOnly,true);
            return;
        }
        Line(Detail,Name(Refit),30);''')
edit('Private/WayfarerWorkbench298.inl','WFCold::WarmRate(Level),WFCold::WarmRate(Level+1)','WFShipProfile::WarmRate(E,Level),WFShipProfile::WarmRate(E,Level+1)')
write=OUT.parent/'changed-source.json';write.write_text(json.dumps(changed,indent=2),encoding='utf8')
print('Integrated',len(changed),'existing sources plus two new profile sources.')
