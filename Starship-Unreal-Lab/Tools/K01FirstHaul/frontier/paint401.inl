        if(Flightdeck && Index==2 && Camera401!=0){
            const auto& B=Berth401;
            Box(0,0,1024,78,Ink(TEXT("142A32")));
            if(B.Valid){
                Text(25,39,Stop401(),52,B.ToStop<-.05?Error:B.ToStop<1.?Warn:Main,477);
                Text(998,39,Rate401(),51,Motion401.Rate<-.05?Warn:Teal,471,true);
            }else{
                Text(26,39,TEXT("倒泊"),51,Main,283);
                Text(991,39,TEXT("测距不可用"),47,Warn,518,true);
            }
            if(Camera401==2 && Stern.GetResourceObject()){
                FSlateDrawElement::MakeBox(Out,Layer++,Geo(14,82,996,265),&Stern,ESlateDrawEffect::None,FLinearColor::White);
                Box(505,82,14,24,Teal);
            }else{
                Box(14,82,996,265,Ink(TEXT("101E22")));
                Text(318,207,CameraText401(),78,Camera401<0?Error:Sub,455);
            }
            if(!B.Valid)return Layer;
            // An orthographic projection along the room axis, separate from
            // the camera image. Two rails are fixed, the stern slides between them.
            const double Span401=B.Door?14.:8.46;
            auto RailX401=[&](double Metres401){return 512.+FMath::Clamp(Metres401/Span401,-1.12,1.12)*428.;};
            const double LP=RailX401(-B.Half),RP=RailX401(B.Half);
            auto Mark401=[&](int Side,double D){
                return D<=.005?Error:D<.6?Warn:B.Near==Side?Teal:Sub;
            };
            const auto L=Mark401(-1,B.Left),R=Mark401(1,B.Right),Rear=Mark401(0,B.Tail);
            Box(14,347,996,45,Ink(TEXT("10242C")));
            Line(30,370,994,370,Rule,3);
            Box(LP-6,348,12,40,L);Box(RP-6,348,12,40,R);
            const double LT=RailX401(B.AftLeft),RT=RailX401(B.AftRight);
            if(RT-LT>1.){
                Box(LT,364,RT-LT,13,Main);
                Box(LT,358,14,24,L);Box(RT-14,358,14,24,R);
            }
            Box(508,346,8,39,Teal);
            auto Cell401=[&](int Side,const FString& Name401,double Gap,FLinearColor C){
                const double Col=347.+Side*332.;
                const bool Selected401=(Side==B.Near);
                if(Selected401){
                    Box(Col,392,326,115,Ink(TEXT("17363D")));
                    Box(Col,392,326,5,C);
                }
                Text(Col+19,426,Name401,40,Selected401?Main:Sub,296);
                Text(Col+19,475,Limit401(Gap)+TEXT(" m"),59,Selected401||Gap<.6?C:Main,296);
            };
            Cell401(-1,B.Door?TEXT("左门框"):TEXT("左泊线"),B.Left,L);
            Cell401(0,TEXT("尾线"),B.Tail,Rear);
            Cell401(1,B.Door?TEXT("右门框"):TEXT("右泊线"),B.Right,R);
            return Layer;
        }
