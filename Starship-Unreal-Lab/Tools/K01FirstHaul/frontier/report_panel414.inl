FString ReportDraft,LastReportId;
    TSharedPtr<SFrameCut414> Pad414;
    void CommitCut414(FIntRect R,FVector2f A414,FVector2f B414){
        if(Runtime.IsValid()&&Runtime->Game&&Runtime->Game->ReportOpen&&!Runtime->ReportSaved){
            const FIntRect Cropped(
                R.Min.X+FMath::RoundToInt(R.Width()*FMath::Min(A414.X,B414.X)),
                R.Min.Y+FMath::RoundToInt(R.Height()*FMath::Min(A414.Y,B414.Y)),
                R.Min.X+FMath::RoundToInt(R.Width()*FMath::Max(A414.X,B414.X)),
                R.Min.Y+FMath::RoundToInt(R.Height()*FMath::Max(A414.Y,B414.Y)));
            if(Cropped.Width()>=32&&Cropped.Height()>=32){
                Clip413=Cropped;Choice413=5;Rebuild();
            }
        }
    }
    TStrongObjectPtr<UTexture2D> Frame413;
    FSlateBrush FrameBrush413;
    TSharedPtr<SMultiLineEditableTextBox> Note413;
    FIntRect Clip413{0,0,0,0};
    int32 Choice413=0;
    void DropFrame413(){
        Pad414.Reset();FrameBrush413.SetResourceObject(nullptr);Frame413.Reset();Note413.Reset();
        ReportDraft.Empty();LastReportId.Empty();Choice413=0;Clip413=FIntRect(0,0,0,0);
    }
    void Feedback413(){
        if(LastReportId!=Runtime->ReportId){
            DropFrame413();LastReportId=Runtime->ReportId;
            const FString Name=Runtime->ReportDirectory/TEXT("screenshot.png");
            if(IFileManager::Get().FileSize(*Name)>0)Frame413.Reset(FImageUtils::ImportFileAsTexture2D(Name));
            if(Frame413.IsValid()){
                FrameBrush413.SetResourceObject(Frame413.Get());
                FrameBrush413.DrawAs=ESlateBrushDrawType::Image;
            }else Choice413=-1;
        }
        const bool Saved=Runtime->ReportSaved;
        auto Head=SNew(SHorizontalBox);
        Head->AddSlot().FillWidth(1)[Plain(Saved?TEXT("已存本机"):TEXT("报告问题"),28)];
        Head->AddSlot().AutoWidth().VAlign(VAlign_Center)[Plain(WFField413::Badge(),17)];
        const FString Meta414=WFField413::Details(Runtime.Get());
        auto Left413=SNew(SVerticalBox);
        auto Right413=SNew(SVerticalBox);
        const bool Photo=Frame413.IsValid()&&Choice413>=0;
        if(Photo){
            const int32 W=Frame413->GetSizeX(),H=Frame413->GetSizeY();
            FIntRect R(0,0,W,H);
            if(Choice413==1)R=FIntRect(W/4,H/4,W-W/4,H-H/4);
            if(Choice413==2)R.Max.X=(W+1)/2;
            if(Choice413==3)R.Min.X=W/2;
            if(Choice413==4)R.Min.Y=H/2;
            if(Choice413==5)R=Clip413;
            Clip413=Choice413==0?FIntRect(0,0,0,0):R;
            FrameBrush413.SetUVRegion(FBox2f(FVector2f(float(R.Min.X)/W,float(R.Min.Y)/H),FVector2f(float(R.Max.X)/W,float(R.Max.Y)/H)));
            FrameBrush413.ImageSize=FVector2f(R.Width(),R.Height());
            auto Image414=SNew(SOverlay);
            Pad414.Reset();
            Image414->AddSlot()[SNew(SImage).Image(&FrameBrush413)];
            if(!Saved){
                TFunction<void(FVector2f,FVector2f)> Route414=[this,R](FVector2f P0,FVector2f P1){
                    CommitCut414(R,P0,P1);
                };
                Image414->AddSlot()[SAssignNew(Pad414,SFrameCut414,Route414)];
            }
            Left413->AddSlot().FillHeight(1)[SNew(SScaleBox).Stretch(EStretch::ScaleToFit)[Image414]];

            Line(Left413,FString::Printf(TEXT("%s   %d × %d"),Saved?TEXT("随附画面"):TEXT("拖选裁剪　·　全图还原"),R.Width(),R.Height()),16);
        }else{
            Pad414.Reset();
            Left413->AddSlot().FillHeight(1).HAlign(HAlign_Center).VAlign(VAlign_Center)[Plain(TEXT("不附截图"),22)];
        }
        if(!Saved&&Frame413.IsValid()){
            auto Choices=SNew(SHorizontalBox);
            auto AddChoice=[&](int32 N,const TCHAR* Caption){
                Choices->AddSlot().FillWidth(1).Padding(0,0,4,0)[Button(Caption,[this,N](){
                    Choice413=N;Rebuild();
                },true,FString(),Choice413==N,Choice413==N)];
            };
            AddChoice(0,TEXT("全图"));AddChoice(1,TEXT("中央"));AddChoice(2,TEXT("左侧"));
            AddChoice(3,TEXT("右侧"));AddChoice(4,TEXT("下方"));AddChoice(-1,TEXT("无图"));
            Left413->AddSlot().AutoHeight().Padding(0,4)[Choices];
        }
        if(!Saved){
            Line(Right413,TEXT("发生了什么？"),20);
            Right413->AddSlot().FillHeight(1).Padding(0,8,0,12)
                [SAssignNew(Note413,SMultiLineEditableTextBox).Text(T(ReportDraft)).Font(Style(19))
                .HintText(T(TEXT("例如，离港后左侧货箱闪烁")))
                .OnTextChanged_Lambda([this](const FText& Value){ReportDraft=Value.ToString();})];
            Line(Right413,TEXT("只存本机，不会自动上传。"),16);
            Line(Right413,TEXT("分享前隐去昵称、账号和聊天。"),16);
            if(!Runtime->ReportError.IsEmpty())Line(Right413,Runtime->ReportError,16);
            Right413->AddSlot().AutoHeight().Padding(0,12,0,4)[Button(TEXT("保存到本机"),[this](){
                WFField413::Select(LastReportId,Clip413,Choice413<0);
                Runtime->SubmitBugReport(ReportDraft);Rebuild();
            },true,FString(),false,true)];
        }else{
            Note413.Reset();
            Line(Right413,Runtime->ReportId,16);
            Line(Right413,TEXT("未上传。复制时不含描述和图片。"),16);
            Right413->AddSlot().FillHeight(1).Padding(0,8)[SNew(SScrollBox)+SScrollBox::Slot()[Plain(ReportDraft,18)]];
            Right413->AddSlot().AutoHeight().Padding(0,4)[Button(TEXT("打开报告目录"),[this](){
                if(Runtime.IsValid()&&Runtime->ReportSaved&&!IsRunningCommandlet())FPlatformProcess::ExploreFolder(*Runtime->ReportDirectory);
            })];
            Cmd(Right413,TEXT("复制定位信息"),TEXT("report_copy"));
        }
        Cmd(Right413,Saved?TEXT("关闭 · Esc"):TEXT("取消 · Esc"),TEXT("report_close"));
        auto Row=SNew(SHorizontalBox);
        Row->AddSlot().FillWidth(1.95f).Padding(0,0,28,0)[Left413];
        Row->AddSlot().FillWidth(1.f)[Right413];
        Root->AddSlot().HAlign(HAlign_Center).VAlign(VAlign_Center)[
            SNew(SScaleBox).Stretch(EStretch::ScaleToFit).StretchDirection(EStretchDirection::DownOnly)[
            SNew(SBox).WidthOverride(1140).HeightOverride(614)[
            SNew(SBorder).BorderImage(Theme->Brush(TEXT("panel_solid"))).Padding(28)[
            SNew(SVerticalBox)+SVerticalBox::Slot().AutoHeight()[Head]+SVerticalBox::Slot().AutoHeight().Padding(0,3,0,14)[Plain(Meta414,16)]+SVerticalBox::Slot().FillHeight(1)[Row]]]]];
    }
