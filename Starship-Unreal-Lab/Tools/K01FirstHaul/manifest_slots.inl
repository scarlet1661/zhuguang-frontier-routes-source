        const auto Mint=Color(TEXT("80dfc4")),EmptyInk=Color(TEXT("304653")),Guide=Color(TEXT("b5c6c9"));
        auto Block=[&](float X,float Y,float W,float H,FLinearColor C){
            FSlateDrawElement::MakeBox(Out,Layer,Geo.ToPaintGeometry(Point(W,H),FSlateLayoutTransform(Point(X,Y))),
                FCoreStyle::Get().GetBrush("WhiteBrush"),ESlateDrawEffect::None,C);
        };
        // White space between the two rows is the aisle. The two narrow
        // auxiliary racks never masquerade as installed slots in a new game.
        Text(2,2,TEXT("货位分布"),18,Guide);
        Line(131,18,596,18,Rule,1);
        const float X[]={2,305,305,2,457},Y[]={56,56,226,226,226},W[]={282,290,138,282,138};
        for(int J=0;J<5;++J){
            const bool Installed=Cargo.UsesCustomRig()?Cargo.SlotCapacity(J)>0:((J!=2&&J!=4)||Upgrade>=(J==2?1:2));
            const float L=X[J],T=Y[J],Width=W[J],R=L+Width;
            const auto Where=FString::Printf(TEXT("货位 %d"),J+1);
            const bool Wide=Width>200.f;
            if(!Installed){
                Line(L,T+1,R,T+1,Rule,1);
                Text(L+10,T+15,Where,17,Dim);
                Text(L+10,T+62,TEXT("未安装"),18,Dim);
                continue;
            }
            const int Max=Cargo.SlotCapacity(J);
            const int Physical=Cargo.BayUnitsOnBoard(J);
            const bool Moving=Cargo.BayMoving(J);
            const int Due=Cargo.PendingInboundAt(J);
            const int Offload=Cargo.PendingOutboundAt(J);
            const bool PendingRelease=Moving&&Stage==Phase::Grip;
            const float Jaw=Cargo.Pawl(J);
            const bool Locked=Physical>0&&!Cargo.UsesCustomRig()&&Jaw>=1.f;
            const bool Transit=Moving&&!Outbound&&Cargo.CarrierVisible&&Cargo.HasCarrier();
            const bool Engaging=Physical>0&&!Cargo.UsesCustomRig()&&Jaw<1.f;
            const auto Accent=Engaging||Due||Offload?Amber:Locked?Mint:Guide;
            auto Bed=Accent;Bed.A=Moving||Engaging?.115f:.048f;
            Block(L,T,Width,143,Bed);
            Line(L,T,R,T,Accent,Moving||Engaging?3:1);
            Text(L+12,T+11,Where,17,Guide);
            if(Wide){
                FString Message;
                if(PendingRelease)Message=Jaw>0?TEXT("松锁中"):TEXT("已解锁");
                else if(Offload)Message=Moving?TEXT("取货中"):TEXT("待卸");
                else if(Due)Message=Transit?TEXT("转运中"):TEXT("预留");
                else if(Engaging)Message=TEXT("锁紧中");
                else if(Locked)Message=TEXT("已固定");
                else if(Physical)Message=TEXT("在位");
                if(!Message.IsEmpty())Text(R-100,T+11,Message,17,Accent);
            }
            const bool Incoming=Due>0&&Physical==0;
            const FString Readout=Incoming?FString::Printf(TEXT("预留 %d U"),Due):FString::Printf(TEXT("%d / %d U"),Physical,Max);
            Text(L+12,T+52,Readout,Wide?26:18,Incoming?Amber:Ink);
            if(Max<=0)continue;
            const float Step=(Width-20)/float(Max);
            for(int K0=0;K0<Max;++K0){
                const float A=L+12+Step*K0,Span=Step-4;
                const bool Reserved=K0>=Physical&&K0<Physical+Due;
                if(Reserved){
                    Line(A,T+116,A+Span,T+116,Amber,1.7f);
                    Line(A,T+126,A+Span,T+126,Amber,1.7f);
                }else if(K0<Physical){
                    Block(A,T+115,Span,12,Locked?Mint:Amber);
                }else Block(A,T+115,Span,12,EmptyInk);
            }
            ++Layer;
            // Jaw travel is read through the same pose function as the pallet.
            if(Engaging&&Wide)Line(L+12,T+101,L+12+Jaw*(Width-24),T+101,Amber,2);
        }
