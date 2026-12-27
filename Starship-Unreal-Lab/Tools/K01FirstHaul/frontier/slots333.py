"""Give port states distinct silhouettes. Draw only from authoritative cargo data."""
def install(change,read,unit):
    hud=read('WayfarerClientHUD.cpp')
    bench=read('WayfarerWorkbench298.inl')
    def part(s,begin,end):
        i=s.index(begin)
        return s[i:s.index(end,i)]
    load=part(hud,'if(Scene==EPrismInk::LoadZone){','if(Scene==EPrismInk::Recess){')
    change('ClientHUD.cpp',
        ('class SPrismInk final:public SLeafWidget',unit('quay_focus333.inl')+'\nclass SPrismInk final:public SLeafWidget'),
        (load,unit('slot_ink333.inl')+'\n    '),
        ('line(0,h-2,w,h-2,fire,1.f,3.f);',
         '''const float mid=w*.5f;
            line(0,h-2,mid-10,h-2,fire,1.f,3.f);
            line(mid+10,h-2,w,h-2,fire,1.f,3.f);
            path({{mid-8,h-2},{mid,h-9},{mid+8,h-2}},salt,1.f,3.4f);'''),
        ('void BuildTree(FString Key){','void BuildTree(FString Key){\n        CaptureKey333();'),
        ('if(TakeFocus329&&BindingDesk329&&FSlateApplication::IsInitialized()){',
         'RestoreKey333();\n        if(TakeFocus329&&BindingDesk329&&FSlateApplication::IsInitialized()){'))
    old=part(bench,'for(int i=0;i<qty;++i)bars->AddSlot()', 'if(shelf.Inbound>0)bar->AddSlot()')
    totals='''bar->AddSlot().AutoHeight()[line];
        if(!done){
            bar->AddSlot().AutoHeight().Padding(0,7)
              [SNew(SBox).HeightOverride(15)
               [SNew(SPrismInk).Scene(EPrismInk::LoadZone).Reading(float(qty))
                 .Terminal(FVector4f(installed,0,0,0))]];
        }
        '''
    labels=part(bench,'if(tray.delta||moving306){','head->AddSlot().FillWidth(1).HAlign(HAlign_Right).VAlign(VAlign_Center).Padding(7,0,0,0)')
    info='''const int due333=busy?cargo.PendingInboundAt(i):0;
        const bool rolling333=moving306&&cargo.OnTruckUnits()>0;
        const int held333=FMath::Clamp(tray.sealed+due333,0,FMath::Max(0,tray.n-tray.aboard));
        FString marker333;
        if(tray.delta)marker333=FString::Printf(TEXT("%+d"),selling?-tray.delta:tray.delta);
        else if(rolling333)marker333=TEXT("在途");
        else if(due333)marker333=TEXT("待取");
        else if(moving306&&cargo.TransferOutbound())marker333=TEXT("待卸");
        else if(held333)marker333=TEXT("预留");
        else if(tray.aboard>=tray.n)marker333=TEXT("满");
        if(!marker333.IsEmpty()){
            head->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(8,0,0,0)
                [WatchLabel(marker333,16,changing?WFBenchColor::Amber:WFBenchColor::Text,tray.delta!=0)];
        }
        '''
    change('Workbench298.inl',
        ('    TSharedRef<SWidget> SelectedContent(',unit('quay_keys333.inl')+'\n    TSharedRef<SWidget> SelectedContent('),
        ('auto W=SNew(SButton).IsEnabled(Enabled).IsFocusable(Focusable).ButtonStyle(&WFBenchColor::Style',
         'auto W=SNew(SQuayButton333).IsEnabled(Enabled).IsFocusable(Focusable).ButtonStyle(&WFBenchColor::Style'),
        ('// A completed action can replace this button under the pointer.',
         'if(Bench==EBench::Dock&&Focusable&&Enabled)DockKeys333.Add(Id,W);\n        // A completed action can replace this button under the pointer.'),
        ('auto Select=SNew(SButton).ButtonStyle(&WFBenchColor::Style(EBenchControl::Row,Selected,false,false))',
         'auto Select=SNew(SQuayButton333).ButtonStyle(&WFBenchColor::Style(EBenchControl::Row,Selected,false,false))'),
        ('if(WFPackageAudit::Requested()||IsRunningCommandlet())AuditButtons.Add(TEXT("good:")+Good,Select);',
         '''DockKeys333.Add(TEXT("good:")+Good,Select);
            if(WFPackageAudit::Requested()||IsRunningCommandlet())AuditButtons.Add(TEXT("good:")+Good,Select);'''),
        ('if(Count)Pick298(Goods[(Goods.IndexOfByKey(Good298)+Count+(Key==EKeys::Down?1:-1))%Count]);',
         '''if(Count){
                const auto nextGood=Goods[(Goods.IndexOfByKey(Good298)+Count+(Key==EKeys::Down?1:-1))%Count];
                RequestedKey333=TEXT("good:")+nextGood;
                Pick298(nextGood);
            }'''),
        ('const bool changing=tray.delta>0||(busy&&cargo.BayMoving(i));',
         '''const bool changing=(tray.delta>0&&requested>tray.to-tray.available&&requested<=tray.to)||
            (busy&&cargo.BayMoving(i));'''),
        (labels,info),
        ('HeightOverride(13)\n            [SNew(SPrismInk).Scene(EPrismInk::LoadZone)',
         'HeightOverride(17)\n            [SNew(SPrismInk).Scene(EPrismInk::LoadZone)'),
        ('FVector4f(tray.aboard,tray.sealed,tray.delta,0)','FVector4f(tray.aboard,held333,tray.delta,0)'),
        ('auto bars=SNew(SHorizontalBox);\n        const FString title=done?',
         'const FString title=done?'),
        (old,totals),
        ('[WatchLabel(shortage,23,WFBenchColor::Amber)]','[BlockedSlot333(shortage,23)]'),
        ('Row298(Details,TEXT("金额"),TEXT("—"));Line(Details,S(Quote,"message"));',
         'Details->AddSlot().AutoHeight().Padding(0,8)[BlockedSlot333(S(Quote,"message"),19)];'))

def observer(hud,patch):
    # Walk the actual button subclass using exactly the same hit target,
    # visibility, enablement and label checks. Record keyboard focus read-only.
    assert 'class SQuayButton333 final : public SButton' in hud
    hud=patch(hud,'if(Type==FName(TEXT("SButton"))){',
        'if(Type==FName(TEXT("SButton")) || Type==FName(TEXT("SQuayButton333"))){')
    return patch(hud,'{"on",Info.Enabled},{"text",Info.Label}',
        '{"on",Info.Enabled},{"focus333",Info.Control->HasUserFocus(0).IsSet()},{"text",Info.Label}')
