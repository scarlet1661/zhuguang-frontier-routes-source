"""ZG-DESK-117. One volume for everything and three below it: the air and machines of the ship, its drive, and what the
player's own hands do. Text in two sources. No header, no asset, no save field, no rule of the game."""

GAIN = '''            slip(Cur.Air117,To.Air117,.0009f);slip(Cur.Drive117,To.Drive117,.0009f);slip(Cur.Hand117,To.Hand117,.0009f);
            // From one place to listen to the next in half a second, without a corner at either end.
            auto ease=[&](float Target::*What){slip(Mid117.*What,To.*What,.00014f);slip(Cur.*What,Mid117.*What,.00014f);};
            ease(&Target::Fan);ease(&Target::Near);ease(&Target::Thrust117);ease(&Target::Hull117);
'''

MIX = '''            // Three voices. The air and the machines, the drive, and what a hand has set in motion. Each has its own level
            // in front of the reflections, so a voice that is off leaves nothing behind in any of them.
            const float AirBody=Base+.115f*Fan*Bass+Roll;
            const float DriveBody=Engine+Pulse+Counter*(1.f-.37f*Cur.Recovery)+
                Cur.Dock*(.023f*Phase[16].wave(114+32*Cur.Dock)+.045f*Grind+.18f*Wash);
            const float HandBody=Low+Air+Coupling+.09f*Mount+.051f*Shoe;
            const float AirSide=.035f*Fan+.074f*Cur.Gate,DriveSide=.056f*Spin+.051f*Flow+.065f*Cur.Glint;
            const float FootPan=LeftFoot?.12f:-.12f;
            // While a crate changes hands the other two step back by eight decibels. Not when the player has no use for the cue.
            if(YieldLeft117>0)--YieldLeft117;
            Yield117+=((YieldLeft117>0?1.f:0.f)-Yield117)*(YieldLeft117>0?.0014f:.00006f);
            const float Room117=1.f-.6f*Yield117*FMath::Min(1.f,Cur.Hand117*8.f);
            const float AirGain=Cur.Air117*Room117,DriveGain=Cur.Drive117*Cur.Hull117*Room117;
            const float OutL=AirGain*(AirBody+(1.f-Cur.Pan)*Cur.Near*Tool+AirSide*Vent)+DriveGain*(DriveBody+Drive388*(1.f-Cur.Ear388)+DriveSide*Vent)
                +Cur.Hand117*(HandBody+(1.f+FootPan)*Tread+(1.f-Cur.Pan)*Knock117);
            const float OutR=AirGain*(AirBody+(1.f+Cur.Pan)*Cur.Near*Tool+AirSide*Vent2)+DriveGain*(DriveBody+Drive388*(1.f+Cur.Ear388)+DriveSide*Vent2)
                +Cur.Hand117*(HandBody+(1.f-FootPan)*Tread+(1.f+Cur.Pan)*Knock117);
'''

TAIL = '''            float SongL=0,SongR=0,TurnL=0,TurnR=0;
            Music.mix(SongL,SongR,TurnL,TurnR,Cur.Dawn,Flow,Cur.QPos,Trim);
            Reaction.render(TurnL,TurnR,Cur.SpinRate,Cur.Recovery,Cur.DriftSide,A,B,C,Trim);
            l+=AirGain*SongL+DriveGain*TurnL;r+=AirGain*SongR+DriveGain*TurnR;
'''

LEVELS = '''        // The player's levels. A quiet game keeps its latches and crates a little longer than its engine: they carry news.
        {
            using namespace WFSound117;
            const float All=Curve(Main);
            X.Air117=All*Curve(Air);X.Drive117=All*Curve(Drive);
            X.Hand117=All>0.f?Level(Main)*.01f*Curve(Hand):0.f;X.Step117=FMath::Pow(Level(Main)*.01f,.66f);   // footsteps go down with the rest
            X.Hull117=G.Seated||G.External?1.f:.8f;
            Trial.Left=FMath::Max(0.f,Trial.Left-Delta);
            const int32 Row=Run||Trial.Left<=0.f?-1:Trial.Row;
            if(Row>=0){
                X.Power=Title?1.f:FMath::Min(1.f,Trial.Left*4.f);
                if(Row==Main||Row==Air)X.Fan=1.05f;
                if(Row==Main||Row==Drive)X.Turbine=.6f;
                if(Trial.Knock&&Trial.Left<.95f){One|=Latch;Trial.Knock=false;}      // once, when the slider has come to rest
            }
            if(!Run&&!Title&&Row!=Main){                                             // over a pause nothing else wakes up with it
                if(Row!=Air)X.Air117=0.f;
                if(Row!=Drive)X.Drive117=0.f;
                if(Row!=Hand)X.Hand117=0.f;
            }
        }
'''


def install(change, read, unit):
    change('GameRuntime.cpp',
        ('namespace WFInteriorSound {\nenum Pulse', unit('sound117_levels.inl') + 'namespace WFInteriorSound {\nenum Pulse'),
        ('    float Stress388=0, Slip388=0, Return388=0, Ear388=0;\n',
         '    float Stress388=0, Slip388=0, Return388=0, Ear388=0;\n    float Air117=0, Drive117=0, Hand117=0, Step117=1, Thrust117=.87f, Hull117=1;\n'),
        # the title's chord belongs to the ship's air, the cruise chord to the drive
        ('    void mix(float& L,float& R,float visibility,float speed,float travel,float drift) {\n',
         '    void mix(float& L,float& R,float& DriveL,float& DriveR,float visibility,float speed,float travel,float drift) {\n'),
        ('        L+=saddle+weight*(.0031f*wingA+.001f*wingB);\n        R+=saddle+weight*(.0031f*wingB+.001f*wingA);\n',
         '        DriveL+=saddle+weight*(.0031f*wingA+.001f*wingB);\n        DriveR+=saddle+weight*(.0031f*wingB+.001f*wingA);\n'),
        ('    float Stagger=0,Secondary=0,Kind=0;\n', '    float Stagger=0,Secondary=0,Kind=0;\n    float Yield117=0;int32 YieldLeft117=0;Target Mid117;\n'),
        ('            Secondary=(Fire&Park)?.25f:.4f;Stagger=(Fire&Drop)?.12f:.064f;\n        }\n',
         '            Secondary=(Fire&Park)?.25f:.4f;Stagger=(Fire&Drop)?.12f:.064f;\n            YieldLeft117=8640;\n        }\n'),
        ('            Heel=(Walk?.71f:1.08f)*(1.f+.10f*noise());\n', '            Heel=(Walk?.71f:1.08f)*(1.f+.10f*noise())*To.Step117;\n'),
        ('            slip(Cur.Power,To.Power,.00083f);\n', '            slip(Cur.Power,To.Power,.00083f);\n' + GAIN),
        # the three places a player listens from differ in these two. They used to change within a tenth of a second.
        ('            slip(Cur.Fan,To.Fan,.00044f);', '            '),
        ('            slip(Cur.Near,To.Near,.00033f);', '            '),
        ('            const float Spin=Cur.Turbine, Whine=', '            const float Spin=Cur.Turbine*Cur.Thrust117, Whine='),
        ('+(.115f*Fan+.55f*Spin+.72f*Flow)*Bass+', '+(.55f*Spin+.72f*Flow)*Bass+'),
        # from the helm the hold is thirty metres away. The rover may be faint there, the lock it closes may not.
        ('            const float Force=.000051f*Mount+.000028f*Thud*Cur.Near+.000028f*Shoe;\n',
         '            const float Near117=FMath::Max(Cur.Near,.62f);\n            const float Force=.000051f*Mount+.000028f*Thud*Near117+.000028f*Shoe;\n'),
        ('            const float Servo=Cur.Near*(Tool+High+.088f*Thud);\n', '            const float Knock117=Near117*(High+.088f*Thud);\n'),
        ('            const float Body=Base+Engine+Pulse+Low+Air+Roll+Coupling+Counter*(1.f-.37f*Cur.Recovery)+.09f*Mount+.051f*Shoe+\n'
         '                Cur.Dock*(.023f*Phase[16].wave(114+32*Cur.Dock)+.045f*Grind+.18f*Wash);\n'
         '            const float Side=(.035f*Fan+.056f*Spin+.051f*Flow+.065f*Cur.Glint+.074f*Cur.Gate);\n'
         '            const float FootPan=LeftFoot?.12f:-.12f;\n'
         '            const float OutL=Body+Drive388*(1.f-Cur.Ear388)+(1.f+FootPan)*Tread+(1.f-Cur.Pan)*Servo+Side*Vent;\n'
         '            const float OutR=Body+Drive388*(1.f+Cur.Ear388)+(1.f-FootPan)*Tread+(1.f+Cur.Pan)*Servo+Side*Vent2;\n', MIX),
        ('            Music.mix(l,r,Cur.Dawn,Flow,Cur.QPos,Trim);\n'
         '            Reaction.render(l,r,Cur.SpinRate,Cur.Recovery,Cur.DriftSide,A,B,C,Trim);\n', TAIL),
        ('+.31f*BrakeHold+.18f*F.ManeuverOrder.Size())*(G.External?1.16f:.87f);\n', '+.31f*BrakeHold+.18f*F.ManeuverOrder.Size());\n'),
        ('        if(Run||Title||Mixer){\n            if(!Mixer)create(Rig);\n', '        X.Thrust117=G.External?1.16f:.87f;\n' + LEVELS + '        if(Run||Title||Mixer){\n            if(!Mixer)create(Rig);\n'))
    change('ClientHUD.cpp',
        ('namespace WFLook302 {int32 Rate(int32);bool Flipped(int32);void Edit(int32,int32);void Slide(int32,float);bool Commit();}\n',
         'namespace WFLook302 {int32 Rate(int32);bool Flipped(int32);void Edit(int32,int32);void Slide(int32,float);bool Commit();}\n'
         'namespace WFSound117 {int32 Level(int32);bool Quiet(int32);void Edit(int32,int32);void Slide(int32,float);bool Commit();}\n'),
        ('        if(EditKeys329(Event))return FReply::Handled();\n', '        if(EditKeys329(Event)||EditSound117(Event))return FReply::Handled();\n'),
        ('        if(TakeFocus329&&BindingDesk329&&', '        if(TakeFocus329&&(BindingDesk329||SoundDesk117)&&'),
        ('\nvoid SelectTitle(const FString& Id){\n    if(WFEntry::IsCovering())return;\n    if(TitleSettings&&Id==TEXT("controls")){ShowKeys329();return;}\n',
         unit('sound117_page.inl') + '\nvoid SelectTitle(const FString& Id){\n    if(WFEntry::IsCovering())return;\n    if(TitleSettings&&Id==TEXT("controls")){ShowKeys329();return;}\n    if(TitleSettings&&Id==TEXT("sound")){ShowSound117();return;}\n'),
        ('        Item(TEXT("controls"),TEXT("按键设置"),2,531,611,247,60,19);\n',
         '        Item(TEXT("controls"),TEXT("按键设置"),2,531,611,247,60,19);\n        Item(TEXT("sound"),TEXT("声音"),2,531,681,247,60,19);\n'),
        ('        WFLook302::Commit();\n', '        WFLook302::Commit();WFSound117::Commit();\n'),
        ('            BindingDesk329=false;WaitingKey329=false;TakeFocus329=false;\n        }\n        if(Runtime->PursuitPractice.IsSet()&&',
         '            BindingDesk329=false;WaitingKey329=false;TakeFocus329=false;\n        }\n'
         '        if(SoundDesk117){\n            if(G.Paused&&!G.ReportOpen&&!Runtime->PursuitPractice.IsSet()){DrawSound117();return;}\n            SoundDesk117=false;TakeFocus329=false;\n        }\n'
         '        if(Runtime->PursuitPractice.IsSet()&&'),
        ('                    [this](){SetLargeText(!LargeText);Rebuild();})];\n',
         '                    [this](){SetLargeText(!LargeText);Rebuild();})];\n                Body->AddSlot().AutoHeight().Padding(0,4)[Button(TEXT("声音"),[this](){ShowSound117();})];\n'))
