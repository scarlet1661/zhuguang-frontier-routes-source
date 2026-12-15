"""Keep contractual payment, physical arrival and recorded stock distinct."""
def install(read,write,patch):
    h='WayfarerGameplay.h'
    f='WayfarerGameplay.cpp'
    k='    float IntakeRetry=0.f;'
    write(h,patch(read(h),k,k+'\n    int UnpostedAtRack() const;'))
    k='void FWayfarerGameplay::TickCargo('
    s=patch(read(f),k,'''int FWayfarerGameplay::UnpostedAtRack() const
{
    if(!Cargo.TransferOutbound()||!Cargo.Busy())return 0;
    const int Stored=Cargo.StoredOnRack();
    if(!Stored)return 0;
    const int Due=WFEconomy::DueFreight(Session.Data());
    if(Due<=0)return 0;  // Direct sale, or the last receipt has been written.
    const int Credited=4*I(Session.Data(),"loaded")-Due;
    return FMath::Clamp(Stored-Credited,0,Stored);
}
'''+k)
    write(f,patch(s,'仓库回执未保存，搬运车等待重试。运费已入账。','入库登记未保存，正在重试'))
    f='WayfarerWorkbench298.inl'
    s=patch(read(f),'Runtime->Game->Cargo.TransferOutbound()?4:ShowRack','Runtime->Game->Cargo.TransferOutbound()?5:ShowRack')
    s=patch(s,'j==2?TEXT("输送中"):TEXT("已入库")','j==2?TEXT("输送中"):j==3?TEXT("待登记"):TEXT("已入库")')
    s=patch(s,'const int InPlace=M.TransferOutbound()?(j==2?M.FeedingRack():M.StoredOnRack()):PhysicallyOnBoard(M);',
        '''const int Awaiting=j>=3?Runtime->Game->UnpostedAtRack():0;
            const int InPlace=M.TransferOutbound()?(j==2?M.FeedingRack():j==3?Awaiting:M.StoredOnRack()-Awaiting):PhysicallyOnBoard(M);''')
    s=patch(s,'bool inMotion=(j==1&&OnTruck(M)>0)||','bool inMotion=j==3||(j==1&&OnTruck(M)>0)||')
    s=patch(s,'j==2&&M.TransferOutbound()?M.FeedingRack()>0:true;', 'j==2&&M.TransferOutbound()?M.FeedingRack()>0:j==3?Runtime->Game->UnpostedAtRack()>0:true;')
    k='            if(LiveCart.Waiting)return FString();'
    s=patch(s,k,'''            if(Runtime->Game->IntakeRetry>0.f)return FString(TEXT("已到架 · 等待重试"));
'''+k)
    k='        if(C.Busy())return TEXT("搬运车归位后可启航");'
    s=patch(s,k,'''        if(G.IntakeRetry>0.f)return TEXT("等仓库确认收货");
'''+k)
    write(f,patch(s,'if(C.AtRackForks())return TEXT("放入库位");','if(C.AtRackForks())return TEXT("交给输送带");'))
    f='WayfarerInterface225.cpp'
    k='        else if(G.Cargo.FeedingRack()>0)'
    write(f,patch(read(f),k,'''        else if(G.IntakeRetry>0.f)R.Next=FString::Printf(TEXT("已到架 %d U · 等待登记"),G.UnpostedAtRack());
'''+k))
    f='WayfarerInstrument225.h'
    write(f,patch(read(f),'S.Auto?TEXT("进港速度"):TEXT("航速")','Reversing?TEXT("倒泊速度"):S.Auto?TEXT("进港速度"):TEXT("航速")'))
    f='WayfarerCabinPresentation.cpp'
    k='        Eye->SetRelativeLocationAndRotation(FVector(-1214.'
    write(f,patch(read(f),k,'''        // Compress the lens response on this sensor only. A metered
        // view would pump on crossing the bright sill. Keep the pilot's
        // exposure and the separate freight camera unchanged.
        PP.bOverride_ColorGainHighlights=true;
        PP.ColorGainHighlights=FVector4(1.,1.,1.,.70);
        PP.bOverride_ColorGammaShadows=true;
        PP.ColorGammaShadows=FVector4(1.,1.,1.,1.12);
        PP.bOverride_ColorOffsetShadows=true;
        PP.ColorOffsetShadows=FVector4(0.,0.,0.,.008);
'''+k))
