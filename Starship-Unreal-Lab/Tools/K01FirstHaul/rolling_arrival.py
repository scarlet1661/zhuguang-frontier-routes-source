"""Bring the destination into the exit turn, using the cleared physical track."""
def apply(read,write,unit,patch,version):
    # Preserve stored v1..v6 motion, position and signature, including midway saves.
    f='WayfarerStellarTransit.h'
    token='WAYFARERRUNTIME_API FString Context('
    write(f,patch(read(f),token,'WAYFARERRUNTIME_API double MaterialArrival(const FPlan& Plan);\n'+token))
    f='WayfarerStellarTransit.cpp'
    t='FString WFTransit::Context('
    s=patch(read(f),t,'''double WFTransit::MaterialArrival(const FPlan& P)
{
    if(P.Smooth&&P.Smooth->RecordRules==7)
        return P.EscapeSeconds+P.Route.ChargeSeconds+P.Route.CruiseSeconds;
    return P.EscapeSeconds+P.Route.Duration();
}
'''+t)
    s=patch(s,'P.Route.Origin:S.Elapsed<P.EscapeSeconds+P.Route.Duration()?FString():P.Route.Destination;',
              'P.Route.Origin:S.Elapsed<MaterialArrival(P)?FString():P.Route.Destination;')
    write(f,s)
    f='WayfarerFlightPath.cpp'
    s=read(f)
    s=patch(s,'FSample Sample(const FPath& P,double T){',unit('material_clock.inl')+'\nFSample Sample(const FPath& P,double T){')
    s=patch(s,'Exit=Charge+P.Legacy.Route.Duration()-P.Legacy.Route.ExitSeconds,Arrive=Charge+P.Legacy.Route.Duration();',
        '''Exit=P.RecordRules==7?Cruise+P.Legacy.Route.CruiseSeconds:Charge+P.Legacy.Route.Duration()-P.Legacy.Route.ExitSeconds,
        Arrive=Charge+P.Legacy.Route.Duration();
    const bool Rolling=P.RecordRules==7&&T>=Exit;
    const bool Turning=Rolling&&T<Arrive;''')
    s=patch(s,'else if(T>=Exit&&T<Arrive){','else if(!Rolling&&T>=Exit&&T<Arrive){')
    s=patch(s,'for(const auto& C:P.Pieces)if(T<C.Begin+C.Seconds){Found=&C;break;}',
              'if(!Rolling)for(const auto& C:P.Pieces)if(T<C.Begin+C.Seconds){Found=&C;break;}')
    s=patch(s,'const double t=FMath::Clamp((T-Found->Begin)/Found->Seconds,0.,1.);',
        '''const auto Clock=Rolling?FHarbourClock::Read(T-Exit,P.Legacy.Route.ExitSeconds):FHarbourClock{T-Found->Begin,1.,0.};
        const double t=FMath::Clamp((Rolling && Clock.Rate<1.?Clock.At:T-Found->Begin)/Found->Seconds,0.,1.);''')
    s=patch(s,'const bool Lane=P.RecordRules==6;', 'const bool Lane=P.RecordRules>=6;')
    s=patch(s,'if(Lane)ApproachSweep(P,R,t,H);','''if(Lane)ApproachSweep(P,R,t,H);
                if(Rolling){
                    R.Acceleration=R.Acceleration*(Clock.Rate*Clock.Rate)+R.Velocity*Clock.Slope;
                    R.Velocity*=Clock.Rate;
                    if(Turning){
                        const auto A=Read(P.Pieces[P.Pieces.Num()-2],1);
                        const auto B=Read(*Found,0.);
                        BlendAttitude(R,A,B,(T-Exit)/P.Legacy.Route.ExitSeconds);
                    }
                }''')
    s=patch(s,'T<Exit?TEXT("cruise"):T<P.Legacy.Duration()?', 'T<Exit?TEXT("cruise"):Turning?TEXT("exit"):T<P.Legacy.Duration()?')
    s=patch(s,'P.RecordRules==6?"harbour-crossing-1":','P.RecordRules==7?"rolling-arrival-1":P.RecordRules==6?"harbour-crossing-1":')
    s=patch(s,'!Equal(Get(D,"rules"),V(6).Data))return false;',
        '!Equal(Get(D,"rules"),V(6).Data)&&!Equal(Get(D,"rules"),V(7).Data))return false;')
    s=patch(s,'if(P.RecordRules==6&&!CanUseHarbourLane(P))return false;','''if(P.RecordRules>=6&&!CanUseHarbourLane(P))return false;
    if(P.RecordRules==7&&Legacy.Route.ExitSeconds!=2.)return false;''')
    write(f,s)
    f='WayfarerSmoothFlight.cpp'
    s=patch(read(f),'if(P.Smooth->RecordRules==6){','if(P.Smooth->RecordRules>=6){')
    at=s.index('void Project(')
    # The aerodynamic clock, local frame, ETA and drive derating all have to
    # change on the same tick. Keep phase names tied to real exit visuals.
    assert s[at:].count('P.EscapeSeconds+P.Route.Duration()')==5
    s=s[:at]+s[at:].replace('P.EscapeSeconds+P.Route.Duration()','WFTransit::MaterialArrival(P)')
    write(f,s)
    f='WayfarerNavigationGuide.cpp'
    s=patch(read(f),'const double Arrival=P.EscapeSeconds+P.Route.Duration();',
            'const double Arrival=WFTransit::MaterialArrival(P);')
    write(f,s)
    f='WayfarerGameplayStellar.cpp'
    s=patch(read(f),'const double Aperture=P.EscapeSeconds+P.Route.Duration();',
            'const double Aperture=WFTransit::MaterialArrival(P);')
    write(f,s)
    f='WayfarerSessionStellar.cpp'
    s=patch(read(f),'WFFlightPath::CanUseHarbourLane(*Plan.Smooth)?6:5;',
        'WFFlightPath::CanUseHarbourLane(*Plan.Smooth)?(Plan.Route.ExitSeconds==2.?7:6):5;')
    write(f,s)
    # The main glass owns range during transit. The side instrument owns
    # direction. Manual capture prompts must never be painted on auto.
    f='WayfarerKestrelDisplayFace.inl'
    s=patch(read(f),'const bool Guidance=!S.Docked && S.DynamicVisible && S.Guide.Valid;',
            '''const bool Guidance=!S.Docked && S.DynamicVisible && S.Guide.Valid &&
        !(S.Auto&&S.Guide.Distance<.5);''')
    s=patch(s,'Text(30,470,WFGuide::Text(S.Guide),25,Sub,932);',
        '''if(!S.Auto)Text(30,470,WFGuide::Text(S.Guide),25,Sub,932);
        else if(!S.Quantum&&!S.Interstellar&&S.Guide.Kind==TEXT("berth"))
            Text(30,470,TEXT("泊位对准"),23,Sub,510);''')
    write(f,s)
