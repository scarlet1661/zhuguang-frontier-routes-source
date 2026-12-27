"""Single-owner gestures, focus return and offer-bound transactions."""
def install(change,read,unit):
    hook='    void Construct(const FArguments& Args){Runtime=Args._Runtime;Font=Args._Font;if(GConfig'
    button='class SQuayButton333 final : public SButton {\npublic:'
    change('ClientHUD.cpp',
        (button,unit('press334.inl')+'\n'+button+'\n'+unit('button334.inl')),
        (hook,hook[:-len('if(GConfig')]+'''
        FSlateApplication::Get().OnApplicationActivationStateChanged().AddSPLambda(this,
            [this](bool Active334){MarketActive334(Active334);});
        if(GConfig'''),
        ('TradePanel.Synchronize(G);ModulePanel446.Synchronize(G);','SyncOffer334(G);ModulePanel446.Synchronize(G);'))
    confirm='BenchAction(TEXT("trade:confirm"),Trade.Buying?TEXT("确认买入"):TEXT("确认卖出"),[this](){'
    close='TradePanel.Clear();if(FreightLens252)FreightLens252->PostTrade=true;Rebuild();'
    returning='if(Next!=Bench&&!TradePanel.Completed)TradePanel.Clear();'
    reentry='else if(Next==EBench::Work){RepairSection=false;ReadingBerthBoard=false;}'
    enter='if(Key==EKeys::Enter&&Bench!=EBench::Helm){'
    bench=read('WayfarerWorkbench298.inl')
    closers=[x.strip() for x in bench.splitlines() if close in x]
    assert len(closers)==2 and all('trade:cancel' in x or 'Feedback.IsEmpty' in x for x in closers)
    change('Workbench298.inl',
        ('void CaptureKey333(){',unit('market334.inl')+'\nvoid CaptureKey333(){'),
        ('if(RequestedKey333.IsEmpty())return;','if(Inactive334||RequestedKey333.IsEmpty())return;'),
        (returning,'const bool MarketReturn334=Next!=Bench&&Next==EBench::Dock&&DockSection==TEXT("market");\n        '+returning),
        (reentry+'\n        Rebuild();',reentry+'\n        Rebuild();if(MarketReturn334)GoodsFocus334();'),
        (enter,enter+'''
            if(Inactive334||(Bench==EBench::Dock&&DockSection==TEXT("market")&&!Folio.IsEmpty()))return true;
            if(AtGoods334()&&TradePanel.Quote&&B(TradePanel.Quote,"ok"))return OfferEnter334(Repeat);'''),
        ('&&!Folio.IsEmpty()){FoldDesk();Rebuild();return true;}','&&!Folio.IsEmpty()){FoldDesk();Rebuild();GoodsFocus334();return true;}'),
        *((x,x.replace(close,'LeaveOffer334();')) for x in closers),
        ('[this](){TradePanel.Clear();Rebuild();});','[this](){LeaveOffer334();});'),
        ('TEXT("加工采购"):Trade.Buying?TEXT("买入报价"):TEXT("卖出报价"))',
         'TEXT("加工采购"):Restated334==TradePanel.Quote?TEXT("报价已更新"):Trade.Buying?TEXT("买入报价"):TEXT("卖出报价"))'),
        (confirm,confirm.replace('[this]','[this,Quote]')+'''
                if(Inactive334||!AtGoods334()||!Quote||TradePanel.Quote!=Quote||
                   S(Quote,"good")!=Good298||I(Quote,"qty")!=Quantity)return;
                if(!TradePanel.CanConfirm(*Runtime->Game)){Rebuild();return;}'''))

def observer(hud,patch):
    # The calling camera and keyboard are always virtual. Activate only the
    # offscreen Slate instance, using the regular in-process activation signal.
    hud=patch(hud,'if(bPadDown&&bHitsPad)bPadReply=', '''if(bPadDown&&(bHitsPad||(BuyButton&&PathPad.IsValid()&&PathPad.ContainsWidget(BuyButton))))bPadReply=''')
    hud=patch(hud,'else if(bPadMove&&bHoldingPad)bPadReply=',
        '''else if((bPadMove&&bHoldingPad)||Gesture==TEXT("hover"))bPadReply=''')
    hud=patch(hud,'else if(Gesture==TEXT("up")&&bHoldingPad)bPadReply=',
        '''else if(Gesture==TEXT("up")&&(bHoldingPad||BuyButton))bPadReply=''')
    anchor='else if(Gesture==TEXT("lost")&&bHoldingPad){SlatePerson->ReleaseCapture(Finger);bPadReply=true;}'
    hud=patch(hud,anchor,anchor+'''
                            else if(FParse::Param(FCommandLine::Get(),TEXT("RenderOffScreen"))){
                                if(Gesture==TEXT("deactivate")||Gesture==TEXT("activate")){
                                    SlateApp.ProcessApplicationActivationEvent(Gesture==TEXT("activate"));
                                    if(Gesture==TEXT("deactivate")&&SlatePerson->HasCapture(Finger))
                                        SlatePerson->ReleaseCapture(Finger);
                                    bPadReply=true;
                                }else if(Gesture==TEXT("shift")&&Runtime.IsValid()&&Runtime->Game&&AtGoods334()&&
                                      Runtime->Game->Session.Dock()==TEXT("haven")&&TradePanel.Quote&&
                                      !Runtime->Game->Cargo.Busy()&&!WFLane::HasQuay()&&
                                      !FParse::Param(FCommandLine::Get(),TEXT("WayfarerSharedLane"))&&
                                      !FCString::Strifind(FCommandLine::Get(),TEXT("WayfarerGatewayPort="))){
                                    Runtime->Game->Session.WorkQuay(double(WFEconomy::ShiftDuration()));
                                    bPadReply=true;
                                }
                            }''')
    return patch(hud,'FString HitNames;', '''PadResult->SetBoolField(TEXT("deactivated"),Inactive334);
                        PadResult->SetBoolField(TEXT("active"),SlateApp.IsActive());
                        PadResult->SetStringField(TEXT("selected"),Good298);
                        PadResult->SetBoolField(TEXT("renewed"),Restated334.IsValid()&&Restated334==TradePanel.Quote);
                        if(TradePanel.Quote)PadResult->SetObjectField(TEXT("offer"),Clone(TradePanel.Quote));
                        FString HitNames;''')
