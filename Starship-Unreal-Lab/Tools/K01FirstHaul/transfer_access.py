"""Install the pressurised route to the orbital transfer wing at the home port.
Only the pedestrian threshold and vestibule behaviour are shared with Farwatch.
No pawn reparenting or virtual interiors.
"""
def apply(read,write,unit,patch,version):
    def file(key):return 'Wayfarer'+key+('' if '.' in key else '.cpp')
    def emit(k,text):write(file(k),text)
    def get(k):return read(file(k))
    k='    float PassageFraction=0.f;'
    emit('World.h',patch(get('World.h'),k,k+"""
    TWeakObjectPtr<USceneComponent> YardRail;
    TArray<TWeakObjectPtr<USceneComponent>> YardLeaves;
    float YardPass=0.f;
    UPROPERTY() TObjectPtr<UWidgetComponent> HavenNotice;
    FString YardMessage;
    void RefreshYard(const WFData::Map& State);"""))
    w=get('World')
    w=patch(w,'const bool waitForHall=PortId==TEXT("relay")&&Back>.001f;',
        'const bool haven=PortId==TEXT("haven");\n        const bool waitForHall=(haven||PortId==TEXT("relay"))&&Back>.001f;')
    w=patch(w,'const bool relay=PortId==TEXT("relay");','const bool relay=haven||PortId==TEXT("relay");')
    a=w.index('        if(relay&&LocalRoom){')
    b=w.index('\n        }',w.index('part->SetRelativeLocation({0.,j?motion:-motion,0.});',a))
    x=w[a:b].replace('ApronRail','permitRail').replace('PassLeaves','permitLeaves').replace('PassageFraction','permitFraction')
    x=patch(x,'if(berthed||permitFraction>0.f)RouteTrucks();','''auto& permitRail=haven?YardRail:ApronRail;
            auto& permitLeaves=haven?YardLeaves:PassLeaves;
            float& permitFraction=haven?YardPass:PassageFraction;
            if(!haven&&(berthed||permitFraction>0.f))RouteTrucks();''')
    emit('World',w[:a]+x+w[b:])
    emit('Gameplay.h',patch(get('Gameplay.h'),'Seated||Flight.State.Dock!=TEXT("relay")||Aboard()',
         'Seated||(Flight.State.Dock!=TEXT("relay")&&Flight.State.Dock!=TEXT("haven"))||Aboard()'))
    k='    if(DockedPort==TEXT("relay") && StationNotice)RefreshWatch(State);'
    emit('SurfaceArt',patch(get('SurfaceArt'),k,k+'\n    if(DockedPort==TEXT("haven") && HavenNotice)RefreshYard(State);'))
    h=get('HangarSigns')
    k='#include "ProceduralMeshComponent.h"'
    if '#include "WayfarerEconomy.h"' not in h:h=patch(h,k,'#include "WayfarerEconomy.h"\n'+k)
    k='// The lock, the customs gallery'
    h=patch(h,k,unit('haven_inside.inl')+'\n'+unit('haven_bind.inl')+'\n'+k)
    k='    if(Port.Id==TEXT("relay")&&!publicRoom(Owner,Room,Font,Pal,Base,Laminate))return false;'
    h=patch(h,k,k+'\n    if(Port.Id==TEXT("haven")&&!yardRoom(Owner,Room,Font,Pal,Laminate))return false;')
    tail=unit('supply_notice.inl').split('    if(WatchMessage==text',1)[1]
    k='void AWayfarerWorld::ReportFarm('
    h=patch(h,k,r'''void AWayfarerWorld::RefreshYard(const WFData::Map& State){
    const auto relayLine=WFEconomy::PortWatch(State,TEXT("relief"),TEXT("relay"),false);
    const auto harvestLine=WFEconomy::PortWatch(State,TEXT("greenhouse"),TEXT("meadow"),false);
    const auto text=FString::Printf(TEXT("出港货讯\n%s\n%s"),*relayLine,*harvestLine);
    if(YardMessage==text'''+tail.replace('StationNotice','HavenNotice').replace('WatchMessage','YardMessage')+'\n'+k)
    emit('HangarSigns',h)
