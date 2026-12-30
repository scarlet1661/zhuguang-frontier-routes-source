"""Keep the active page, cargo lock, receipts and vessel identity on one sized row."""


def install(change, read):
    # Both ends of the row size themselves from actual Slate widgets (including
    # the current lock badge). Only messages may scale in the remaining width.
    change("Workbench298.inl",
        ("void DrawWorkbench(){", "void DrawWorkbench(TSharedPtr<SVerticalBox>& Notices460){"),
        ("void Masthead250(TSharedRef<SOverlay> frame){",
         "void Masthead250(TSharedRef<SOverlay> frame, TSharedRef<SWidget> Tabs, TSharedRef<SWidget> Notices){"),
        ("    frame->AddSlot().VAlign(VAlign_Top).HAlign(HAlign_Right).Padding(0,SheetPlan.Tight?15.f:22.f,SheetPlan.Edge.Right+(SheetPlan.Tight?10.f:23.f),0)[id];",
         """    const float Top=SheetPlan.Tight?16.f:22.f;
    const float Left=SheetPlan.Edge.Left+SheetPlan.Nav+(SheetPlan.Tight?16.f:8.993f);
    const float Right=SheetPlan.Edge.Right+(SheetPlan.Tight?10.f:23.f);
    frame->AddSlot().VAlign(VAlign_Top).Padding(Left,0,Right,0)
    [SNew(SBox).HeightOverride(SheetPlan.Tight?92.f:99.f)
        [SNew(SHorizontalBox)
        +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Top).Padding(0,Top,0,0)[Tabs]
        +SHorizontalBox::Slot().FillWidth(1).Padding(16,4)
            [SNew(SScaleBox).Stretch(EStretch::ScaleToFit).StretchDirection(EStretchDirection::DownOnly)
                .HAlign(HAlign_Center).VAlign(VAlign_Center).Visibility(EVisibility::HitTestInvisible)
                [SNew(SBox).WidthOverride(560.f)[Notices]]]
        +SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Top).Padding(0,SheetPlan.Tight?15.f:22.f,0,0)[id]]];"""),
        ("        Masthead250(Frame);", "        Notices460=SNew(SVerticalBox);"),
        ("        if(!NavigationOpen580())Frame->AddSlot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(Paged?SheetPlan.Edge.Left+SheetPlan.Nav+(SheetPlan.Tight?16.f:8.993f):34.f,SheetPlan.Tight?16.f:22.f)[Tabs];",
         """        if(Paged)Masthead250(Frame,Tabs,Notices460.ToSharedRef());
        else if(!NavigationOpen580())Frame->AddSlot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(34.f,SheetPlan.Tight?16.f:22.f)[Tabs];"""))

    # Reparent the real widgets. Keep the sole event, clock, history, F1 and foot
    # placement. Never regenerate a notification from a copy of its text.
    h = read("WayfarerClientHUD.cpp")
    def move(anchor, name, inset):
        line, = (s for s in h.splitlines() if anchor in s and "Root->AddSlot()" in s)
        root, child = line.split("[SNew(SBox).", 1)
        assert child.endswith("]];")
        widget = "SNew(SBox)." + child[:-2]
        assert widget.count(inset) == 1
        padding = inset.replace(",10)", ",Notices460.IsValid()?6:10)")
        return line, ("        auto " + name + "=" + widget.replace(inset, padding) + ";\n"
                      "        if(Notices460.IsValid())Notices460->AddSlot().AutoHeight()[" + name + "];\n"
                      "        else " + root.strip() + "[" + name + "];")

    change("ClientHUD.cpp",
        ("if(Workbench)DrawWorkbench();", """TSharedPtr<SVerticalBox> Notices460;
        if(Workbench)DrawWorkbench(Notices460);"""),
        move("SAssignNew(AlertBox,SBorder)", "Warning460", "FMargin(14,10)"),
        move("[Notification.ToSharedRef()]", "Receipt460", "FMargin(16,10)"),
        ("FString LastMessage;TArray<FString> MessageHistory", "bool ReceiptSeen460=false;\n    FString LastMessage;TArray<FString> MessageHistory"),
        ("if(G.Message!=LastMessage){NavigationFailureToast=",
         "if(G.Message!=LastMessage){ReceiptSeen460=false;NavigationFailureToast="),
        ("auto Key=StructureKey();\n        if(Key!=LastStructure||Passed121())",
         """// Once a trade receipt was actually shown, going back to the quote,
        // pausing or opening another panel dismisses it for good. A fresh
        // notification with a changed gameplay message gets its own clock.
        if(!EventNotice.IsEmpty())ReceiptSeen460=false;
        else if(FPlatformTime::Seconds()<ToastUntil && !DisplayToast.IsEmpty() &&
                !LastMessage.IsEmpty() && LastMessage==TradePanel.LastOutcomeMessage &&
                DisplayToast==WFUI226::ShortText(WFUI225::Toast(G))){
            const bool Visible=!G.Paused && G.Panel.IsEmpty() && !ToastText().IsEmpty();
            if(Visible)ReceiptSeen460=true;
            else if(ReceiptSeen460)ToastUntil=0;
        }
        auto Key=StructureKey();
        if(Key!=LastStructure||Passed121())"""))
