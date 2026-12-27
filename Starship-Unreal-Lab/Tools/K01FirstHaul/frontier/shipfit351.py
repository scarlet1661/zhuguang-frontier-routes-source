"""Keep the K01 listing, fit preview, live controllers and maintenance reticle on one mount."""
def install(change,read,unit):
    origin='constexpr double CentreY[]={20.0,0.0,-20.0};'
    mount='static TArray<Bank> Racks;'
    change('KestrelHelm.cpp',
           (origin,unit('socket351.inl')),
           (mount,origin+'\n'+mount),
           ('constexpr double offset[]={20.0,0.0,-20.0};',''),
           ('part->SetRelativeLocation(FVector(0.,offset[n],0.));','part->SetRelativeLocation(FVector(0.,CentreY[n],0.));'),
           ('const double reach=(-940.41-start.X)/dir.X;','const double reach=(FasciaX351-start.X)/dir.X;'),
           ('if(FMath::Abs(stop.Z-68.)>10.25)','if(FMath::Abs(stop.Z-FasciaZ351)>10.25)'))
    lens='#include "ProceduralMeshComponent.h"'
    declarations='''namespace ZGCartridge {
        bool View351(AActor&,UProceduralMeshComponent**,FTransform&,FVector*,int*);
        int Instruments351(AActor&,UProceduralMeshComponent**,int*);
        bool Proof351(AActor&,UProceduralMeshComponent&,int);
    }
    '''
    panel='bool Intersects=false,Remove=false;'
    update='if(refreshHull)MovePanels(datum);'
    stock='class SBenchStock final:public SLeafWidget {'
    change('ClientHUD.cpp',
           (lens,lens+'\n'+declarations),
           (panel,panel+'\nint Paint351=-1;'),
           ('~FHaulLens252(){Shelf.Drop();','~FHaulLens252(){Face351.Drop();Deck351.Drop();Shelf.Drop();'),
           ('void MovePanels(const FTransform& datum){',unit('exposure351.inl')+'\nvoid MovePanels(const FTransform& datum){'),
           (update,'if(refreshHull){MovePanels(datum);Inserts351(datum);}'),
           (stock,unit('rack351.inl')+'\n'+stock))
    desk=read('WayfarerWorkbench298.inl')
    start=desk.index('Mid->AddSlot().AutoHeight().Padding(0,12,0,0)[WatchLabel(why[part]')
    end=desk.index('Kicker(Right,before==RigDraft?',start)
    assert 'Fitting248(Hull246(E)' in desk[start:end] and end-start<850
    warm='if(lens&&!lens.IsUnique()&&lens->Ready()&&lens->Subject.IsValid()&&lens->Source.IsValid()){'
    invoice=desk.index('int orders314=0;',end)
    stop=desk.index('CR298(price),WFBenchColor::Text,true);',invoice)+len('CR298(price),WFBenchColor::Text,true);')
    assert '新购合计' in desk[invoice:stop] and stop-invoice<560
    change('Workbench298.inl',
           (desk[invoice:stop],'''FString charges351;
        for(int i351=0;i351<3;++i351){
            const int id351=shown.slot(i351);
            if(!id351||(I(quote,"owned")&(1<<id351)))continue;
            if(!charges351.IsEmpty())charges351+=TEXT("  +  ");
            charges351+=FString::Printf(TEXT("%c  %d"),TCHAR('A'+i351),ZGBus::Modules[id351].Price);
        }
        if(!charges351.IsEmpty()){
            const auto cost351=SNew(SHorizontalBox);
            cost351->AddSlot().FillWidth(1).VAlign(VAlign_Center)[WatchLabel(charges351,17,WFBenchColor::Secondary)];
            cost351->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(TEXT("新购  "),17,WFBenchColor::Secondary)];
            cost351->AddSlot().AutoWidth()[WatchLabel(CR298(price),25,WFBenchColor::Text,true)];
            Right->AddSlot().AutoHeight().Padding(0,5)[cost351];
        }'''),
           ('Kicker(Right,before==RigDraft?TEXT("现装余量"):TEXT("换装后余量"));',''),
           ('FString(label)+TEXT("不足"):FString(label),use>limit?', 'FString(label)+TEXT("不足"):FString(label)+TEXT("余量"),use>limit?'),
           ('Right->AddSlot().AutoHeight().Padding(0,12)[loads];','Right->AddSlot().AutoHeight().Padding(0,6)[loads];'),
           (desk[start:end],unit('shipfit351.inl')+'\nint power=I(quote,"kw"),heat=I(quote,"heat"),price=I(quote,"price");\n'),
           (warm,warm+'\nif(DockSection==TEXT("rig"))return;'))
