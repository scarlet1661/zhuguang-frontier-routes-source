"""An elevated loading arm, rooted in the inclined ring rather than the slipway."""
def grade(s,patch,unit):
    s=patch(s,'UPrimitiveComponent*& Tram)','UPrimitiveComponent*& Tram, UPrimitiveComponent*& Track)')
    s=patch(s,'ShipmentArm Arm(M);Arm.build();',"""Metal Rail;ShipmentArm Arm(Rail);Arm.build();
    Track=Rail.mount(Owner,Base,Base,Paint,TEXT("Mooring"));
    const FQuat Tilt=FRotator(5.45,0.,-6.5).Quaternion();
    const FVector Foot(1400.,-12200.,200.);
    Track->SetRelativeLocationAndRotation(AWayfarerWorld::Port(TEXT("relay"))+Foot-Tilt.RotateVector(Foot),Tilt);
    Track->SetVisibility(false);Track->SetHiddenInGame(true);""")
    s=patch(s,'Tram=Car.mount(Owner,Base,Base','Tram=Car.mount(Owner,Track,Track')
    s=patch(s,'Tram->SetRelativeLocation(AWayfarerWorld::Port(TEXT("relay"))+FVector(6800.,-9200.,700.));','Tram->SetRelativeLocation(FVector(18009.,-9200.,700.));')
    k='!FCString::Strcmp(TagName,TEXT("PortLighter")) ||\n                          '
    s=patch(s,k,k+'!FCString::Strcmp(TagName,TEXT("Mooring")) ||\n                          ')
    s=patch(s,'sky=.10+.265','sky=.034+.22')
    s=patch(s,'apron=.026+.132','apron=.016+.133')
    s=patch(s,'apron+=.035*li;','apron+=.014*li;')
    s=patch(s,'Ext.Y<=226. && Ext.X>=29. && Ext.X<=502.','Ext.Y<=260. && Ext.X>=29. && Ext.X<=750.')
    s=patch(s,'{2.65f,1.54f,.58f}','{1.18f,.646f,.266f}')
    s=patch(s,'{.633f,.914f,.941f}','{.348f,.614f,.694f}')
    return s

def routine(s,patch):
    s=patch(s,'relayEquipment(AWayfarerWorld&,USceneComponent*,UPrimitiveComponent*&);','relayEquipment(AWayfarerWorld&,USceneComponent*,UPrimitiveComponent*&,UPrimitiveComponent*&);')
    s=patch(s,'UPrimitiveComponent* Tram=nullptr;','UPrimitiveComponent *Tram=nullptr,*Track=nullptr;')
    s=patch(s,'ParentFrame,Tram);','ParentFrame,Tram,Track);')
    s=patch(s,'G.Insulation.Add(Tram);G.Trolley=Tram;G.RailTime=0.;G.RailX=68.;','G.Insulation.Add(Tram);G.Insulation.Add(Track);G.Trolley=Tram;G.RailTime=11.;G.RailX=180.09;')
    s=patch(s,'const FVector P=(Position-Centre)*.01;','''const FQuat Tilt=FRotator(5.45,0.,-6.5).Quaternion();
                const FVector Foot(14.,-122.,2.);
                const FVector P=Tilt.UnrotateVector((Position-Centre)*.01-Foot)+Foot;''')
    s=patch(s,'Coach->SetRelativeLocation(Centre+FVector','Coach->SetRelativeLocation(FVector')
    return s
