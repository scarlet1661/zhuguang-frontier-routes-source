"""Couple near-orbit and berth sound to the ship. Distinguish this lift from the bill."""
def install(read,write,unit,patch,version):
    key='WayfarerGameRuntime.cpp'
    s=read(key)
    def edit(a,b):
        nonlocal s
        s=patch(s,a,b)
    edit('float Brake=0, Load=0, Dawn=0, QPos=0;', 'float Brake=0, Load=0, Dawn=0, QPos=0, SpinRate=0, DriftSide=0, Recovery=0;')
    edit('struct Field {\n    WakeChord Music;',unit('reaction_field.inl')+'\nstruct Field {\n    ReactionField Reaction;\n    WakeChord Music;')
    edit('slip(Cur.Load,To.Load,.00019f);','''slip(Cur.Load,To.Load,.00019f);
            slip(Cur.SpinRate,To.SpinRate,.00055f);slip(Cur.DriftSide,To.DriftSide,.00024f);
            slip(Cur.Recovery,To.Recovery,.00029f);''')
    edit('const float Body=Base+Engine+Pulse+Low+Air+Roll+Coupling+Counter+','const float Body=Base+Engine+Pulse+Low+Air+Roll+Coupling+Counter*(1.f-.37f*Cur.Recovery)+')
    edit('Cur.Dock*(.027f*Phase[16].wave(114+32*Cur.Dock)+.17f*Grind);',
         'Cur.Dock*(.023f*Phase[16].wave(114+32*Cur.Dock)+.045f*Grind+.18f*Wash);')
    edit('Music.mix(l,r,Cur.Dawn,Flow,Cur.QPos,Trim);','''Music.mix(l,r,Cur.Dawn,Flow,Cur.QPos,Trim);
            Reaction.render(l,r,Cur.SpinRate,Cur.Recovery,Cur.DriftSide,A,B,C,Trim);''')
    edit('if(Excited)X.Turbine*=.37f;', '''if(Excited)X.Turbine*=.37f;
            if(Active&&!Excited&&!Exit&&!Charge&&!Home){
                // Higher pressure on the leading rail. Smoothly transfer across the head
                // as the occupant turns, ignore discontinuities at frame changes.
                const float SpinRate=FMath::FindDeltaAngleRadians(Yaw,float(F.State.Yaw))/dt;
                if(FMath::Abs(SpinRate)<1.6f){
                    const float Pressure=FMath::SmoothStep(.007f,.18f,FMath::Abs(SpinRate));
                    const float Rpm=.54f*Pressure+.46f*FMath::SmoothStep(.17f,.69f,FMath::Abs(SpinRate));
                    X.SpinRate=Rpm;
                    X.DriftSide=FMath::Clamp(SpinRate*12.f,-1.f,1.f)*
                        float(FVector::DotProduct(FRotationMatrix(Look).GetUnitAxis(EAxis::Y),FVector::RightVector));
                }
                // Smooth, bounded deceleration instead of a single hard brake switch.
                const float DragLoad=FMath::Max(0.f,-Acc);
                X.Recovery=FMath::Sqrt(DragLoad/(DragLoad+71.f))*FMath::SmoothStep(1.f,20.f,SpeedNow);
            }''')
    write(key,s)
    key='WayfarerHoldPlan298.h'
    write(key,patch(read(key),'TEXT("收货区"),16,Dim','TEXT("本批入库"),16,Dim'))
    key='WayfarerWorkbench298.inl'
    s=patch(read(key),'TEXT("本港收支")','TEXT("运费与最近交易")')
    write(key,s)
