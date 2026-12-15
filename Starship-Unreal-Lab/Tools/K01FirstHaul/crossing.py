"""One continuous player's route. Build on the last verified source set."""
def iteration(version):
    if version in ('meter119','meter121','meter122','meter123'):return int(version[5:])  # registered observer-only comparison, with the old lens
    return int(version[8:]) if version.startswith('crossing') and version[8:].isdecimal() else 0

def install(read,write,unit,patch,version):
    # Version 6 only applies to a newly signed departure between local orbital
    # ports. Never reinterpret state from older flights as the new arc.
    name='WayfarerFlightPath.h'
    slot='WAYFARERRUNTIME_API FSample Sample('
    write(name,patch(read(name),slot,'WAYFARERRUNTIME_API bool CanUseHarbourLane(const FPath& Path);\n'+slot))
    name='WayfarerFlightPath.cpp'
    s=read(name)
    def r(a,b):
        nonlocal s
        s=patch(s,a,b)
    slot='FSample Sample(const FPath& P,double T){'
    r(slot,unit('approach_lane.inl')+'\n'+slot)
    r('if(P.RecordRules==5){','if(P.RecordRules>=5){')
    r('if(P.RecordRules==5 && Found==','if(P.RecordRules>=5 && Found==')
    r('P.RecordRules==5?"port-momentum-1"','P.RecordRules==6?"harbour-crossing-1":P.RecordRules==5?"port-momentum-1"')
    r('!Equal(Get(D,"rules"),V(5).Data))return false;', '!Equal(Get(D,"rules"),V(5).Data)&&!Equal(Get(D,"rules"),V(6).Data))return false;')
    r('if(!P.Valid||S(Record(P),"geometryHash")','if(P.RecordRules==6&&!CanUseHarbourLane(P))return false;\n    if(!P.Valid||S(Record(P),"geometryHash")')
    begin=s.index('            constexpr double k=.655;')
    end=s.index('            R.Velocity*=rate;',begin)
    r(s[begin:end],'''            constexpr double k=.655;
            // Reallocate roughly 3 seconds from distant braking to near-station
            // flight. Preserve the 20 s gate timer and the 32 m/s handover.
            constexpr double Bias=.852;
            const bool Lane=P.RecordRules==6;
            const double a=1.-t;
            const double tau=Lane?t+Bias*a*(1.-a*a):t+k*t*a;
            const double rate=Lane?1.+Bias*(3.*a*a-1.):1.+k*(1.-2.*t);
            const double curvature=Lane?-6.*Bias*a:-2.*k;
            R=Read(*Found,tau);
            R.Acceleration=R.Acceleration*(rate*rate)+R.Velocity*(curvature/Found->Seconds);
''')
    line='R.Acceleration=R.Acceleration*(1.-w)+D*(w*12.*t*(1.-t)/(H*H));'
    r(line,line+'\n                if(Lane)ApproachSweep(P,R,t,H);')
    write(name,s)
    name='WayfarerSessionStellar.cpp'
    write(name,patch(read(name),'Plan.Smooth->RecordRules=5;','Plan.Smooth->RecordRules=WFFlightPath::CanUseHarbourLane(*Plan.Smooth)?6:5;'))
    name='WayfarerGameplayStellar.cpp'
    write(name,patch(read(name),'P.Smooth->RecordRules==5&&From.Smooth','P.Smooth->RecordRules>=5&&From.Smooth'))
    name='WayfarerSmoothFlight.cpp'
    s=read(name)
    r('P.Smooth->RecordRules==5 && S.Elapsed','P.Smooth->RecordRules>=5 && S.Elapsed')
    r('const auto Look=Inbound?B0.Back:-B0.Back;', '''FVector3d Look=Inbound?B0.Back:-B0.Back;
        FVector3d Vertical=B0.Up;
        if(P.Smooth->RecordRules==6){
            // The NOSE follows a real sight line, never a correction to the
            // player's field of view. Keep space beside the berth to read
            // the service arm as it moves across the glass.
            const FVector3d Here=B0.ToLocal(R.Position);
            const double u=FMath::Clamp((T-Arrival)/P.ApproachSeconds,0.,1.);
            const double Track=.54+.39*Ease((u-.61)/.26);
            const FVector3d Drift=B0.Right*Here.X+B0.Up*Here.Y;
            Look=(B0.Back*(-Here.Z)-Drift*Track).GetSafeNormal();
            const double bank=-.095*FMath::Clamp(Here.X/300.,-1.,1.)*Ease((u-.4)/.24);
            Vertical=FQuat4d(Look,bank).RotateVector(B0.Up);
        }''')
    r('R.Up,Look,B0.Up,FMath::Clamp','R.Up,Look,Vertical,FMath::Clamp')
    write(name,s)
    if iteration(version)>=76:
        import terminal
        terminal.install(read,write,unit,patch,version)
    if iteration(version)>=79:
        import irradiance
        irradiance.install(read,write,unit,patch,version)
    if iteration(version)>=80:
        import navigation_skin
        navigation_skin.install(read,write,unit,patch,version)
    if iteration(version)>=81:
        import aspect
        aspect.install(read,write,unit,patch,version)
    if iteration(version)>=82:
        import ocean
        ocean.install(read,write,unit,patch,version)
    if iteration(version)>=83:
        head='WayfarerFlightVisuals.h'
        token='    WFFlightVisuals::FState State;'
        write(head,patch(read(head),token,token+"""
#define WF_WINDOW_SCATTER 1
    UPROPERTY() TArray<TObjectPtr<class URectLightComponent>> OrbitReturns;"""))
        file='WayfarerFlightVisuals.cpp'
        token='    // The field is an additive transparent shell:'
        write(file,patch(read(file),token,unit('airlight.inl')+'\n'+token))
    if iteration(version)>=84:
        import farm_bent
        farm_bent.install(read,write,unit,patch,version)
    if iteration(version)>=86:
        import one_arrival
        one_arrival.install(read,write,unit,patch,version)
    if iteration(version)>=88:
        import pending_approach
        pending_approach.install(read,write,unit,patch,version)
    if iteration(version)>=89:
        import third_range
        third_range.install(read,write,unit,patch,version)
    if iteration(version)>=90:
        import first_light
        first_light.install(read,write,unit,patch,version)
    if iteration(version)>=91:
        import quay
        quay.install(read,write,unit,patch,version)
    if iteration(version)>=92:
        import home_scene
        home_scene.install(read,write,unit,patch,version)
    if iteration(version)>=93:
        import horizon
        horizon.install(read,write,unit,patch,version)
    if iteration(version)>=94:
        import concourse
        concourse.install(read,write,unit,patch,version)
    if iteration(version)>=96:
        import dispatch
        dispatch.install(read,write,unit,patch,version)
    if iteration(version)>=96:
        import port_dispatch
        port_dispatch.install(read,write,unit,patch,version)
    if iteration(version)>=97:
        import sliphouse
        sliphouse.install(read,write,unit,patch,version)
    if iteration(version)>=97:
        import billbook
        billbook.install(read,write,unit,patch,version)
    if iteration(version)>=98:
        import gantry_view
        gantry_view.install(read,write,unit,patch,version)
    if iteration(version)>=99:
        import carrier
        carrier.install(read,write,unit,patch,version)
    if iteration(version)>=99:
        import apron_service
        apron_service.install(read,write,unit,patch,version)
    if iteration(version)>=100:
        import footrail
        footrail.install(read,write,unit,patch,version)
    if iteration(version)>=101:
        import outer_gate
        outer_gate.install(read,write,unit,patch,version)
    if iteration(version)>=101:
        import eye_box
        eye_box.install(read,write,unit,patch,version)
    if iteration(version)>=102:
        import compass
        compass.install(read,write,unit,patch,version)
    if iteration(version)>=103:
        import case_upgrade
        case_upgrade.install(read,write,unit,patch,version)
    if iteration(version)>=104:
        import wardrobe
        wardrobe.install(read,write,unit,patch,version)
    if iteration(version)>=105:
        import foredeck
        foredeck.install(read,write,unit,patch,version)
    if iteration(version)>=106:
        import enroute
        enroute.install(read,write,unit,patch,version)
    if iteration(version)>=106:
        import soundmark
        soundmark.install(read,write,unit,patch,version)
    if iteration(version)>=108:
        import tide
        tide.install(read,write,unit,patch,version)
    if iteration(version)>=109:
        import ferryman
        ferryman.install(read,write,unit,patch,version)
    if iteration(version)>=110:
        import work_sheds
        work_sheds.install(read,write,unit,patch,version)
    if iteration(version)>=111:
        import pierworks
        pierworks.install(read,write,unit,patch,version)
    if iteration(version)>=112:
        import shore_leave
        shore_leave.install(read,write,unit,patch,version)
    if iteration(version)>=113:
        import billboard
        billboard.install(read,write,unit,patch,version)
    if iteration(version)>=114:
        import flared_port
        flared_port.install(read,write,unit,patch,version)
    if iteration(version)>=114:
        import port_sheets
        port_sheets.install(read,write,unit,patch,version)
    if iteration(version)>=115:
        import parcel
        parcel.install(read,write,unit,patch,version)
    if iteration(version)>=117:
        import manifest_link
        manifest_link.install(read,write,unit,patch,version)
    if iteration(version)>=117:
        import wing_watch
        wing_watch.install(read,write,unit,patch,version)
    if iteration(version)>=118:
        import counter_offer
        counter_offer.install(read,write,unit,patch,version)
    if iteration(version)>=118:
        import approach_read
        approach_read.install(read,write,unit,patch,version)
    if iteration(version)>=119:
        import split_ticket
        split_ticket.install(read,write,unit,patch,version)
    if iteration(version)>=120:
        import arrival_mix
        arrival_mix.install(read,write,unit,patch,version)
    if iteration(version)>=121:
        import range_line
        range_line.install(read,write,unit,patch,version)
    if iteration(version)>=122:
        # The last second has no orbital forecast. Continue into the harbour.
        name='WayfarerInstrument225.h'
        hot='if(Staged && Near && S.ModeId==TEXT("cruise"))Mode=TEXT("进港");'
        write(name,patch(read(name),hot,hot+'''
        if(Staged && S.ModeId==TEXT("orbital_approach") && S.ApproachLeadSpeed<0. &&
           S.Eta>=0. && S.Eta<=1. && S.Phase==TEXT("orbital_arrive"))
            Mode=TEXT("进港");'''))

    if iteration(version)>=123:
        bind_bins(read,write,unit,patch)
    if iteration(version)>=124:
        import harbour
        harbour.apply(read,write,unit,patch,version)
    if iteration(version)>=125:
        import cradles
        cradles.apply(read,write,unit,patch,version)
    if iteration(version)>=126:
        import shift
        shift.apply(read,write,unit,patch,version)
    if iteration(version)>=127:
        import public_landing
        public_landing.apply(read,write,unit,patch,version)
        import starboard
        starboard.apply(read,write,unit,patch,version)
    if iteration(version)>=130:
        import transfer_access
        transfer_access.apply(read,write,unit,patch,version)
    if iteration(version)>=132:
        import airframe_fit
        airframe_fit.apply(read,write,unit,patch,version)
    if iteration(version)>=133:
        import early_terminal
        early_terminal.apply(read,write,unit,patch,version)
    if iteration(version)>=134:
        import flightdesk
        flightdesk.apply(read,write,unit,patch,version)
    if iteration(version)>=135:
        import frame_policy
        frame_policy.apply(read,write,unit,patch,version)
        import atlas_ui
        atlas_ui.apply(read,write,unit,patch,version)
    if iteration(version)>=136:
        import workslate
        workslate.apply(read,write,unit,patch,version)
        import boarding_fit
        boarding_fit.apply(read,write,unit,patch,version)
    if iteration(version)>=137:
        import departure_read
        departure_read.apply(read,write,unit,patch,version)
    if iteration(version)>=138:
        import one_voice
        one_voice.apply(read,write,unit,patch,version)
        import chartroom
        chartroom.apply(read,write,unit,patch,version)
    if iteration(version)>=139:
        import readouts
        readouts.apply(read,write,unit,patch,version)
    if iteration(version)>=140:
        import ticker
        ticker.apply(read,write,unit,patch,version)
    if iteration(version)>=141:
        import port_sheet
        port_sheet.apply(read,write,unit,patch,version)
    if iteration(version)>=142:
        import port_copy
        port_copy.apply(read,write,unit,patch,version)
    if iteration(version)>=143:
        import run_sheet
        run_sheet.apply(read,write,unit,patch,version)
        import sail
        sail.apply(read,write,unit,patch,version)
    if iteration(version)>=173:
        import limb_light
        limb_light.install(read,write,patch)
    if iteration(version)>=144:
        import clear_copy
        clear_copy.apply(read,write,unit,patch,version)
        import light_front
        light_front.apply(read,write,unit,patch,version)
    if iteration(version)>=145:
        import cargo_desk
        cargo_desk.apply(read,write,unit,patch,version)
    if iteration(version)>=146:
        import docket
        docket.apply(read,write,unit,patch,version)
        import rolling_arrival
        rolling_arrival.apply(read,write,unit,patch,version)
    if iteration(version)>=147:
        import yard_edge
        yard_edge.apply(read,write,unit,patch,version)
        import bench_fit
        bench_fit.apply(read,write,unit,patch,version)
    if iteration(version)>=148:
        import counter_sign
        counter_sign.apply(read,write,unit,patch,version)
    if iteration(version)>=149:
        import stable_bid
        stable_bid.apply(read,write,unit,patch,version)
    if iteration(version)>=150:
        import receipt_book
        receipt_book.apply(read,write,unit,patch,version)
    if iteration(version)>=151:
        import sundries
        sundries.apply(read,write,unit,patch,version)
    if iteration(version)>=152:
        import desk_book
        desk_book.apply(read,write,unit,patch,version)
    if iteration(version)>=153:
        import after_payment,traverse
        after_payment.apply(read,write,unit,patch,version)
        traverse.apply(read,write,unit,patch,version)
    if iteration(version)>=154:
        import winter_crop
        winter_crop.apply(read,write,unit,patch,version)
    if iteration(version)>=156:
        import flight_glass
        flight_glass.apply(read,write,unit,patch,version)
    if iteration(version)>=159:
        import bloom
        bloom.apply(read,write,unit,patch,version)
    if iteration(version)>=160:
        import seedwalk
        seedwalk.apply(read,write,unit,patch,version)
    if iteration(version)>=161:
        import surface_layout
        surface_layout.apply(read,write,unit,patch,version)
    if iteration(version)>=162:
        import run_in
        run_in.apply(read,write,unit,patch,version)
    if iteration(version)>=166:
        import dial_type,fitout
        dial_type.apply(read,write,unit,patch,version)
        fitout.apply(read,write,unit,patch,version)
    if iteration(version)>=167:
        import shipmark
        shipmark.apply(read,write,unit,patch,version)
    if iteration(version)>=168:
        import ink_cut
        ink_cut.apply(read,write,unit,patch,version)
        import sky_return
        sky_return.apply(read,write,unit,patch,version)
    if iteration(version)>=173:
        import approach_light
        approach_light.install(read,write,unit,patch,version)
    if iteration(version)>=174:
        import intake_lane
        intake_lane.install(read,write,unit,patch)
        import stern_monitor
        stern_monitor.install(read,write,unit,patch)
        f='WayfarerWorld.cpp'
        write(f,patch(read(f),'''    FlightPosition=PositionCm;const auto Inverse=Attitude.Inverse();
    // This changes the presentation reference frame, not the physical velocity
    // of every station. Update attached collision bodies in the same operation.
    WorldFrame->SetRelativeLocationAndRotation(Inverse.RotateVector(-PositionCm),Inverse,false,nullptr,ETeleportType::TeleportPhysics);
    SkyFrame->SetRelativeRotation(Inverse,false,nullptr,ETeleportType::TeleportPhysics);''','''    const auto Inverse=Attitude.Inverse();
    // UE 5.9 resets the previous render transform on TeleportPhysics.
    // Let the station inherit motion when the reference frame moves
    // continuously. For a load or a large step during transit, discard
    // that discontinuity without inventing physics velocities.
    const bool Discontinuous=(PositionCm-FlightPosition).SizeSquared()>120000.*120000.
        || WorldFrame->GetRelativeTransform().GetRotation().AngularDistance(Inverse)>.45;
    const auto Move=Discontinuous?ETeleportType::TeleportPhysics:ETeleportType::None;
    FlightPosition=PositionCm;
    WorldFrame->SetRelativeLocationAndRotation(Inverse.RotateVector(-PositionCm),Inverse,false,nullptr,Move);
    SkyFrame->SetRelativeRotation(Inverse,false,nullptr,Move);'''))
        f='WayfarerNearStations.cpp'
        write(f,patch(read(f),'    SkylineRoot->SetRelativeTransform(ToFlight,false,nullptr,ETeleportType::TeleportPhysics);',
                        '    SkylineRoot->SetRelativeTransform(ToFlight,false,nullptr,ETeleportType::None);'))

    if iteration(version)>=175:
        import intake_receipt
        intake_receipt.install(read,write,patch)
    if iteration(version)>=176:
        import receipt_lens
        receipt_lens.install(read,write,patch)
    if iteration(version)>=177:
        import early_harvest
        early_harvest.install(read,write,patch)

def bind_bins(read,write,unit,patch):
    f='WayfarerHangarSigns.cpp'
    start='        FProcMeshSection Original=MoveTemp(Whole);'
    write(f,patch(read(f),start,unit('district_cells.inl')+'\n'+start))

# Snapshot copy shared by the main glass, outboard instruments and readback.
    f='WayfarerInterface225.cpp'
    marker='if(R.ModeId==TEXT("interstellar_exit"))R.Mode=TEXT("跃迁退出");'
    write(f,patch(read(f),marker,marker+'''
    if (R.FreightStrip && R.Auto && R.DynamicVisible && !R.Docked) {
        if (R.ModeId==TEXT("orbital_approach") && R.Phase==TEXT("orbital_arrive") && R.Eta>=0.) {
            if (R.ApproachLeadSpeed>=0.) R.Mode=TEXT("减速进近");
            else if (R.Eta<=1.) R.Mode=TEXT("进港");
        } else if (R.ModeId==TEXT("cruise") && R.Segment==TEXT("approach") &&
                   R.Guide.Valid && R.Guide.Kind==TEXT("berth") && R.Eta<0.) R.Mode=TEXT("进港");
    }'''))
