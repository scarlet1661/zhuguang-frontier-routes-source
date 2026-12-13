"""A legible K-01 dispatch map, instrument and greenhouse. No simulation edits."""
def carriage(read,write,patch):
    from pathlib import Path
    from hashlib import sha256
    f='WayfarerCargoPresentation.cpp'
    if sha256(read(f).encode()).hexdigest()!='ad685c6106d4e68b3cd7eb2110025b3158e7c2354e8f7b6398ee57e2ee0788a5':
        raise ValueError('Unexpected freight presentation base for CARRIAGE-03')
    author=Path(__file__).resolve().parents[3]/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1/candidate-firsthaul-carriage-03'/f
    data=author.read_bytes()
    if sha256(data).hexdigest()!='e296077cf78b5b39b640b455c8be336fe6401bba16900644231556205fb03911':
        raise ValueError('CARRIAGE-03 source checksum mismatch')
    write(f,data.decode('utf-8-sig'))
    # Re-centre the two-line inscription below the end pictogram. Retain the
    # physical paper, side recesses, foreground straps and normal depth tests.
    f='WayfarerCargoLabelPresentation.inl'
    s=read(f)
    if sha256(s.encode()).hexdigest()!='4c46f86bfe8c3acc8b7465588b0b982d916f964f69f65a6c80dc86684dd7c321':
        raise ValueError('Unexpected label base')
    write(f,patch(s,'Mount.Point(Center.X,Center.Y,true)',
                    'Mount.Point(Center.X,Center.Y+(Mount.Layout==TEXT("P3")?.57:.12),true)'))

def fittings(read,write,unit,patch):
    f='WayfarerHangarSigns.cpp'
    s=patch(read(f),'        const V3 focus=Centre+D*248.;',unit('receiver_rims.inl')+'\n        const V3 focus=Centre+D*248.;')
    s=patch(s,'''            M.pad(Primer,y,j*1690.,Half*.50-202.,1505.,48.,72.,54.,7.);
            M.pad(HardSteel,y,j*1690.-341.,Half*.5-209.,635.,69.,78.,20.,5.);
            M.pad(Edge,y,j*1690.-31.,Half*.50-204.,62.,77.,96.,12.,6.);''',unit('collector_faces.inl').strip())
    s=patch(s,'Fin[Porcelain]=Fin[Edge];',
            'Fin[Porcelain]=facing(Owner,{.335f,.457f,.535f},{.027f,.059f,.085f},.25f,.64f);')
    # The idle grow beds still catch sunlight on the outer layer of glazing.
    # Lower the reflectance of the unlit recess only, not that of live houses.
    s=patch(s,'FarmGlass->SetVectorParameterValue(TEXT("Emission"),Running?FLinearColor(.438f,.772f,.253f):',
          '''FarmGlass->SetVectorParameterValue(TEXT("Tint"),Running?FLinearColor(.113f,.169f,.093f):
            Connect?FLinearColor(.047f,.038f,.018f):FLinearColor(.009f,.014f,.015f));
        FarmGlass->SetVectorParameterValue(TEXT("Emission"),Running?FLinearColor(.488f,.855f,.308f):''')
    write(f,s)

def integrate(read,write,unit,patch):
    f='WayfarerHangarSigns.cpp'
    s=patch(read(f),'static bool localProduction(',unit('growlights.inl')+'\nstatic bool localProduction(')
    s=patch(s,'habitatWalk(M,true);','habitatWalk(M,true);\n    thirdHouseRidge(M);')
    s=patch(s,'{.145f,.217f,.149f},{.016f,.021f,.018f}', '{.047f,.065f,.059f},{.002f,.005f,.004f}')
    s=patch(s,'Running?FLinearColor(.357f,.672f,.269f):','Running?FLinearColor(.438f,.772f,.253f):')
    s=patch(s,'Connect?FLinearColor(.306f,.148f,.037f):FLinearColor(.016f,.021f,.018f)',
            'Connect?FLinearColor(.238f,.117f,.025f):FLinearColor(.002f,.005f,.004f)')
    write(f,s)

    f='WayfarerHoldPlan298.h'
    s=patch(read(f),'Line(631,259,774,259,Rule);',unit('cart_track.inl')+'        else {\n        Line(631,259,774,259,Rule);')
    s=patch(s,'Line(756,270,765,270,Dim,3);','Line(756,270,765,270,Dim,3);\n        }')
    s=patch(s,'if(Cargo.RoverVisible){','if(Cargo.UsesCustomRig()&&Cargo.RoverVisible){')
    write(f,s)
    f='WayfarerWorkbench298.inl'
    # When a crate is supported by both sets of forks use transfer language.
    # Stock still moves only at the actual drop; payment stays independent.
    s=patch(read(f),'static FString TruckStatus(const FWayfarerCargo& C){','''static bool OnRackForks(const FWayfarerCargo& C){
    return !C.UsesCustomRig() && C.Busy() && C.HasCarrier() && C.CarrierVisible &&
           FMath::Abs(C.ReceiveYaw)>87.f && C.RoverPosition.X>21.f;
}
static FString TruckStatus(const FWayfarerCargo& C){''')
    s=patch(s,'if(!C.HasCarrier())return TEXT("返回取货");','''if(!C.HasCarrier())return TEXT("返回取货");
    if(OnRackForks(C))return TEXT("从货架托起");''')
    s=patch(s,'if(C.TransferOutbound()){\n        if(!C.PendingUnits())', '''if(OnRackForks(C)){
        if(C.TransferOutbound())return FString::Printf(TEXT("待取 %d U    落架中 %d U    入库 %d U"),Left,Truck,C.ReceivedThisBatch());
        return FString::Printf(TEXT("待取 %d U    托起中 %d U"),Left,Truck);
    }
    if(C.TransferOutbound()){
        if(!C.PendingUnits())''')
    write(f,s)

    f='WayfarerInstrument225.h'
    s=patch(read(f),'''        if(Staged){
            const double At=25+971*Split;
            Line(At,48,At,57,Sub,2);
        }
''','')
    s=patch(s,'// The index mark stays still while the local guidance takes ownership.',
            '// No division mark: local guidance takes over on the same rail.')
    s=patch(s,'if(Slowing||Brake) {','if((Slowing||Brake)&&FMath::Abs(S.Speed)>.05) {')
    s=patch(s,'Text(703,27,WFUI225::Metres(S.Guide.Distance),37,Main,218,true);',
            '''if(Staged)Text(703,27,FString(TEXT("距港 "))+WFUI225::Metres(S.Guide.Distance),31,Main,230,true);
        else Text(703,27,WFUI225::Metres(S.Guide.Distance),37,Main,218,true);''')
    s=patch(s,'Text(703,27,S.Distance,31,Main,230,true);','''FString Range=S.Distance;
            if(Staged&&Range.RemoveFromStart(TEXT("直线 ")))Range=FString(TEXT("距港 "))+Range;
            Text(703,27,Range,31,Main,230,true);''')
    write(f,s)
