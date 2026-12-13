"""Mount the signed yard. Index both reflectors on the B drum around its real axle."""
from pathlib import Path
from hashlib import sha256

YARD=(Path(__file__).resolve().parents[3]/'Starship-Interior'/'artifacts'/'gameplay-art'/
      'ART-SHIP-K01-interior-detail-v1'/'candidate-firsthaul-yard-04'/'yard.inl')
SIGNATURE='8abe33c2f4897a3e289f9e3213481dd3a64b9bdfac522c774bbdf5a5ffaac0c8'

def source(version):
    from player_changes import revised_yard
    if revised_yard(version):
        return (YARD.parents[1]/'candidate-firsthaul-yard-05'/YARD.name,
                '054c483606fb30397402c4e27bdd9b1a25d30cce2a23d29c4f1958f41bab0c98',314)
    return YARD,SIGNATURE,307

def install(read,write,patch,version):
    inp,expected,_=source(version)
    payload=inp.read_bytes()
    if sha256(payload).hexdigest()!=expected:raise ValueError("Signed yard changed after intake")
    file='WayfarerHangarSigns.cpp'
    text=patch(read(file),'static bool localProduction(',payload.decode('utf8')+'\nstatic bool localProduction(')
    text=patch(text,'    habitatWalk(M,true);','    storageYard(M);\n    habitatWalk(M,true);')
    # Clock only the mirror subassembly. The pressure shell, glazing and
    # greenhouse bracket retain the author's station-space placements.
    text=patch(text,'    const auto Z=V3::UpVector,Y=V3::YAxisVector;', '''    // At B's end cap the axial yard occupies the upward sector. Both
    // faces of the same mesh and the generated back frames use this basis.
    const bool LowerDrum=R==3000.;
    const auto Z=LowerDrum?V3::YAxisVector:V3::UpVector;
    const auto Y=LowerDrum?-V3::UpVector:V3::YAxisVector;''')
    write(file,text)
    file='WayfarerNearStations.cpp'
    text=patch(read(file),'        C->SetRelativeLocation(AWayfarerWorld::Port(G.Id)+Vec(R));C->SetRelativeRotation(FRotator(0,Contact(R)?0:90,0));','''        // Keep all LODs, six collision hulls and the stays rigidly together.
        // Pivots are per asset. Position offsets rotate around the *drum* axis.
        const FString AssetId=S(R,"id");
        const bool Clocked=AssetId==TEXT("SM_W02_Meadow_GreenhouseB_Mirrors") ||
            AssetId.StartsWith(TEXT("C_meadow_W02_Meadow_GreenhouseB_Mirrors__"));
        FVector P=Vec(R);
        FQuat Rotation=FRotator(0,Contact(R)?0:90,0).Quaternion();
        if(Clocked){
            const FQuat Index(FVector::ForwardVector,-UE_PI*0.5);
            const FVector Axle(1500.,24500.,-5500.);
            P=Axle+Index.RotateVector(P-Axle);
            Rotation=Index*Rotation;
        }
        C->SetRelativeLocationAndRotation(AWayfarerWorld::Port(G.Id)+P,Rotation);''')
    write(file,text)
