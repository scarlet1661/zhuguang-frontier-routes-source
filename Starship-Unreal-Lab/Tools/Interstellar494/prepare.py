"""Apply only MAIN492's observed presentation defects and accepted P14/P15 assets."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2]; E=L/'Automation/Evidence/Interstellar494'
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import shared_markdown as md

def main():
    assert not (E/'source-integration.json').exists()
    changes={}
    def edit(name, pairs):
        p=S/name; t=p.read_text('utf-8-sig')
        for old,new in pairs:
            assert t.count(old)==1,(name,old)
            t=t.replace(old,new,1)
        changes[p]=t.encode('utf-8')
    edit('WayfarerFlightSpace.cpp',[(
        'R.ShipSystemMetres=Frame->QuantumGate;Attitude=G.NavigationRotation();',
        'R.ShipSystemMetres=Frame->QuantumGate;Attitude=G.NavigationRotation();\n'
        '        const auto Phase=WFInterstellar::Phase(P,State);\n'
        '        PassesMatter=Phase==WFInterstellar::EPhase::Crossing||Phase==WFInterstellar::EPhase::Exiting;\n'
        '        R.QuantumPassesMatter=PassesMatter;')])
    edit('WayfarerEconomy.cpp',[(
        'FString Other(const FString& Port){return Port==TEXT("haven")?TEXT("relay"):TEXT("haven");}',
        'FString Other(const FString& Port){if(Port==TEXT("industrial_exchange"))return TEXT("silent_relay");return Port==TEXT("haven")?TEXT("relay"):TEXT("haven");}')])
    edit('WayfarerInterface225.cpp',[(
        '    if(F.State.StellarTransfer){',
        '''    if(F.State.InterstellarTransfer){
        WFInterstellar::FPlan IP;WFInterstellar::FState IS;
        if(G.InterstellarSample(IP,IS)){
            const auto Phase=WFInterstellar::Phase(IP,IS);
            R.Phase=Phase==WFInterstellar::EPhase::Aligning?TEXT("charge"):Phase==WFInterstellar::EPhase::Crossing?TEXT("cruise"):TEXT("exit");
            R.ModeId=Phase==WFInterstellar::EPhase::Aligning?TEXT("interstellar_align"):Phase==WFInterstellar::EPhase::Crossing?TEXT("interstellar_crossing"):TEXT("interstellar_exit");
            R.Segment=TEXT("quantum");R.SegmentAvailable=true;R.Quantum=true;
            R.Auto=!IS.Paused&&!G.InterstellarResumeRequired;
            R.DynamicVisible=R.DynamicVisible&&R.Auto;
            if(!R.Auto)R.ModeId=TEXT("paused");
            if(R.DynamicVisible)R.Eta=FMath::CeilToDouble(FMath::Max(0.,IP.Duration()-IS.Elapsed));
            R.Progress=FMath::Clamp(IS.Elapsed/IP.Duration(),0.,1.);
        }else{R.ModeId=TEXT("data_error");R.DynamicVisible=false;}
    }else if(F.State.StellarTransfer){'''),(
        '    if(R.ModeId==TEXT("pursuit_navigation"))R.Mode=TEXT("导航");',
        '    if(R.ModeId==TEXT("pursuit_navigation"))R.Mode=TEXT("导航");\n'
        '    if(R.ModeId==TEXT("interstellar_align"))R.Mode=TEXT("跃迁准备");\n'
        '    if(R.ModeId==TEXT("interstellar_crossing"))R.Mode=TEXT("跨星系跃迁");\n'
        '    if(R.ModeId==TEXT("interstellar_exit"))R.Mode=TEXT("跃迁退出");')])
    edit('WayfarerClientHUD.cpp',[(
        '    bool ShowBrake() const {return UI.Auto||Runtime->Game->Flight.Speed>.5||Runtime->Game->Flight.ManualThrustActive();}',
        '''    bool ShowBrake() const {
        const auto& G=*Runtime->Game;
        if(G.Flight.State.InterstellarTransfer){WFInterstellar::FPlan P;WFInterstellar::FState S;
            return !G.InterstellarResumeRequired&&G.InterstellarSample(P,S)&&WFInterstellar::CanCancel(P,S);}
        return UI.Auto||G.Flight.Speed>.5||G.Flight.ManualThrustActive();
    }
    FString BrakeCaption() const {return Runtime->Game->Flight.State.InterstellarTransfer?TEXT("取消跃迁"):TEXT("制动");}'''),(
        'Add(TEXT("C"),TEXT("接管"));Add(TEXT("X"),TEXT("制动"));',
        'Add(TEXT("C"),TEXT("接管"));if(ShowBrake())Add(TEXT("X"),BrakeCaption());'),(
        'if(ShowBrake())Cmd(Actions,TEXT("制动 · X"),TEXT("stop"));',
        'if(ShowBrake())Cmd(Actions,BrakeCaption()+TEXT(" · X"),TEXT("stop"));'),(
        'Cmd(Body,TEXT("制动 · X"),TEXT("stop"),G.Flight.State.Dock.IsEmpty());',
        'if(ShowBrake())Cmd(Body,BrakeCaption()+TEXT(" · X"),TEXT("stop"),G.Flight.State.Dock.IsEmpty());')])
    edit('WayfarerWorkbench298.inl',[(
        'if(!Pursuit404&&!UI.Docked&&ShowBrake())Controls->AddSlot().AutoWidth()[BenchButton(TEXT("stop"),TEXT("制动 · X"),',
        'if(!Pursuit404&&!UI.Docked&&ShowBrake())Controls->AddSlot().AutoWidth()[BenchButton(TEXT("stop"),BrakeCaption()+TEXT(" · X"),'),(
        '        if(Good==TEXT("food")||Good==TEXT("medicine"))MarketRow226(Details,Good);',
        '''        // The quote already owns totals and stock; do not append the old dense market table.
        if(Good==TEXT("medicine")&&Held>0)
            Row298(Details,TEXT("品质"),FString::Printf(TEXT("%.1f%%"),N(M(Hold,"medicine"),"quality")));
        if(Good==TEXT("food")&&G.Flight.State.Dock==TEXT("agri_surface")&&Trade.Phase!=Phase::Quote)
            Line(Details,Has(E,"agriculture")?WFView::FoodStockWarning(G,WFEconomy::Stock(E,G.Flight.State.Dock,Good)):WFUI226::Copy(TEXT("page.market.food_locked")),16);''')])
    # One authoritative action list also governs the optional flight details.
    edit('WayfarerFlightGuidance.cpp',[(
        ' WFTransit::FPlan ActivePlan;WFTransit::FState ActiveState;',
        ''' if(F.State.InterstellarTransfer){WFInterstellar::FPlan IP;WFInterstellar::FState IS;
  if(G.InterstellarSample(IP,IS)&&!WFInterstellar::CanCancel(IP,IS)){
   auto Rows=A(R.Card,"keyRows");Rows.RemoveAll([](const auto& V0){return S(V0->AsObject(),"actionId")==TEXT("stop");});Set(R.Card,"keyRows",Rows);
  }
 }
 WFTransit::FPlan ActivePlan;WFTransit::FState ActiveState;''')])
    # Verify accepted sources before copying any asset into production Content.
    integration=read(L/'Automation/Evidence/Loading493/integration.json')
    assert integration['ready'] and not integration['applied']
    binding=L/'Content/Vessels/C03/bindings.json'
    assert sha(binding)==integration['sourceBindingSHA256']
    candidate=Path(integration['bindingCandidate']);assert sha(candidate)==integration['bindingSHA256']
    changes[binding]=candidate.read_bytes()
    for row in integration['assets']:
        p=Path(row['source']);q=Path(row['target']);assert sha(p)==row['sha256'] and not q.exists()
        changes[q]=p.read_bytes()
    rows=[]
    for p,data in changes.items():
        old=p.read_bytes() if p.exists() else None; back=E/'production-before'/p.relative_to(L)
        if old is not None:back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(old)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if old is not None else None,rollback=str(back) if old is not None else None))
    write(E/'integration-plan.json',dict(files=rows,desktopVersion=483,personalSaveAccessed=False))
    block='''## MAIN494 · 跨星系显示修复与货梯补灯正式接入（进行中，Codex，2026-11-12）

复用MAIN492已完成的720p三进程制造/贸易/重进与MAIN487–491原生证据。只修实拍证实的三项：跨星系航道隐藏源港、真实跃迁相位/剩余时间与取消入口、工业港默认返回寂静中继及交易报价去旧重复表。经济数值、存储格式和航路规则不改。P14五件及P15两灯按Loading493已通过清单合入源工程，作者包保持冻结；桌面/已安装编辑器仍MAIN483，待同版普通客户端必要实拍通过再更新。

Claude按MAIN493制作跃迁核心预览模型，任务无变化，不重发。个人档完全不访问，Unity/冻结包保留；普通令牌后台，无OS窗口或输入。新GPU运行先检查用户游戏及连续20秒空闲；未变化的旧界面/交易全链不重测。
'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        md.insert_before(p,'## MAIN493 ·',block,identity='## MAIN494 ·')
    for row in rows:
        p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256']
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(task='MAIN494',files=rows,sourceIntegrated=True,desktopInstalled=False))
    print('MAIN494: six affected sources, accepted ten assets and two lights integrated; desktop unchanged.')

if __name__=='__main__':main()
