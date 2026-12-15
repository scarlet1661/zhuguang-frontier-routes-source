"""Surveyed plots in the tangent frames. One definition for visuals and probes."""
def infill(mine):
    # type, x_min, y_min, x_max, y_max, roof above the general ground, in metres.
    # Service loop leaves the freight road on the working side of the quay.
    if mine:
        return [
           ('clean',94,1,128,32,9.1),('tank',135,8,158,29,8.6),
           ('seal',173,-26,197,32,12.7),('seal',203,-26,227,32,12.7),
           ('screen',89,78,127,136,21.),('stock',164,85,220,128,17.),
           ('ore',233,75,259,103,9.2),('ore',233,110,259,138,9.2),
           ('ore',233,145,259,173,9.2),('lift',282,116,348,174,21.),
           ('locker',101,60,139,71,8.9),('clean',95,-121,127,-83,9.5)]
    return [('sort',198,14,243,40,8.2),('cold',250,9,311,40,9.4),
            ('clean',197,59,241,72,8.8),('tank',195,-112,209,-80,8.3),
            ('tank',195,-68,209,-36,8.3),('lift',70,106,136,164,.43),
            ('lift',154,106,220,164,.43),
            ('seal',251,82,290,126,9.4)]+[('house',216,-123+i*18,306,-109+i*18,6.4) for i in range(7)]

def sidings(mine):
    # key, width, centre line. Kept clear of the original approach ramp.
    if mine:return [
        ('lorry',7.,[(70.92,42),(276,42),(297,63),(297,116)]),
        ('glass',2.8,[(70.92,52),(120,52),(120,60)]),
        ('lorry',7.,[(111,42),(111,32)]), ('lorry',7.,[(187,42),(187,85)]),('lorry',7.,[(271,42),(271,171)]),
        ('belt',3.4,[(67.1,133),(91,133)]),('belt',3.4,[(126,111),(165,111)]),
        ('belt',3.4,[(220,111),(227,111),(227,88),(234,88)]),
        ('belt',3.4,[(227,111),(227,159),(234,159)]),('belt',3.4,[(227,124),(234,124)]),
        ('belt',3.4,[(258.7,159),(282.3,159)]),
        ('glass',2.8,[(70.92,-50),(106,-50),(106,-83)])]
    return [('lorry',7.,[(70.92,45),(319,45),(331,33),(331,-118)]),
        ('glass',2.8,[(70.92,55),(210,55),(210,59)]),
        ('lorry',7.,[(179,45),(179,-132)]),
        ('lorry',7.,[(331,-118),(331,-132),(179,-132),(166,-145),(166,-160),(64,-160),(58,-154),(58,-83)]),
        ('lorry',7.,[(64,-160),(4,-160)]),
        ('lorry',7.,[(58,-83),(58,-70),(169,-70),(179,-60)]),
        ('lorry',7.,[(220,45),(220,40)]),('lorry',7.,[(103,45),(103,106)]),
        ('lorry',7.,[(246,45),(246,83),(237,92),(187,92),(187,106)]),
        ('lorry',7.,[(273,40),(273,82)])]

def lots(mine):
    # Replace both batches of horizon proxies on their original side of the pad.
    # Cereal sheds form a wash-and-sort spur. The mine receives rock in sealed
    # headhouses before the enclosed transverse belt and screening floors.
    if mine:
        return [('crusher',96,-27,163,32,29.5)]+infill(True)[2:]+[
            ('head',36,111,69,154,32.),('stock',-36,94,24,148,15.4),
            ('ore',-72,95,-43,141,12.6),('ore',-72,148,-43,194,12.6),
            ('locker',11,76,44,86,8.9),('seal',-57,-110,14,-86,8.6),
            ('seal',20,-110,51,-86,8.6),('tank',62,-112,81,-84,10.5),
            ('clean',143,-110,166,-74,8.9)]
    return infill(False)+[
        ('cell',-79,83,-56,134,16.4),('cell',-51,83,-28,134,16.4),
        ('sort',-16,82,44,124,9.7),('clean',-24,132,34,146,6.7),
        ('pump',103,-147,148,-121,10.1),('grain',96,-33,147,24,34.5)]+[
        ('house',-47,-148+18*i,45,-134+18*i,6.65)for i in range(4)]+[
        ('house',77,-106+17*i,162,-92+17*i,6.4)for i in range(2)]
def routes(mine):
    if mine:
        return sidings(True)+[
            ('belt',3.4,[(39,132),(21,132)]),('belt',3.4,[(-34,119),(-44,119)]),
            ('belt',3.4,[(-39,119),(-39,167),(-44,167)]),
            ('conveyor',3.4,[(147,7),(147,101),(168,101)]),('lorry',7.,[(271,171),(271,190),(298,221),(364,221)]),
            ('lorry',7.,[(82,42),(82,90),(-32,90)]),
            ('glass',2.8,[(86,52),(86,67),(36,67),(36,76)]),
            ('lorry',7.,[(88,42),(88,-68),(77,-79),(-52,-79)]),
            ('lorry',7.,[(88,-68),(156,-68),(156,-74)]),
            ('glass',2.8,[(145,-93),(125,-93)])]
    return sidings(False)+[
            ('lorry',7.,[(53,68),(53,156),(-76,156),(-86,146),(-86,96)]),
            ('lorry',7.,[(85,45),(85,68),(-60,68)]),
            ('lorry',7.,[(110,45),(110,24)]),
            ('glass',2.8,[(124,55),(124,24)]),
            ('belt',3.4,[(-14,93),(-39,93),(-64,93)]),
            ('lorry',7.,[(58,-119),(67,-110),(173,-110),(179,-104)]),
            ('lorry',7.,[(138,-110),(138,-121)])]

# Tenancy drives profile, materials and where freight exits. These stations are
# in the real local plane; never bring them closer as a function of the eye.
def steel(unit):
    types=('lift','house','clean','tank','seal','sort','cold','locker','screen','stock','ore','pump','head','grain','cell','crusher')
    def fmt(*v):return ','.join(format(float(x),'.7f').rstrip('0') for x in v)
    def plans(m):
        return ',\n'.join('        {'+'Plot_'+kind+','+fmt(*v)+'}' for kind,*v in lots(m))
    def links(m):
        return ',\n'.join('        {'+'Path_'+kind+','+fmt(w,*a,*b)+'}' for kind,w,nodes in routes(m) for a,b in zip(nodes,nodes[1:]))
    import floodplain
    def stakes(m):
        # Each lens is on an actual grid edge. Interpolate the matching
        # edge in centimetres; never estimate by analytic height.
        a=floodplain.AX
        z=floodplain.grid(m)
        rows=[]
        for x in (-100,-200,-300):
            for y in (-40,40):
                j=list(a).index(y);i=int(a.searchsorted(x))
                v=z[j,i-1]+(x-a[i-1])*(z[j,i]-z[j,i-1])/float(a[i]-a[i-1])
                rows.append('            accept(V3('+fmt(x,y,v*.01)+'));')
        return '\n'.join(rows)
    relief=unit('catchment.inl')
    for k,v in floodplain.arrays().items():
        assert relief.count(k)==1
        relief=relief.replace(k,v)
    return relief+'\n'+(unit('ground_port.inl').replace('PLOT_KINDS',','.join('Plot_'+s for s in types))
        .replace('EXCHANGE_36',unit("stock36.inl"))
        .replace('STAKES_QINGHE',stakes(False)).replace('STAKES_SHIJI',stakes(True))
        .replace('PLOTS_OF_QINGHE',plans(False)).replace('PLOTS_OF_SHIJI',plans(True))
        .replace('PATHS_OF_QINGHE',links(False)).replace('PATHS_OF_SHIJI',links(True)))

# Linear colour, roughness, metallic. Reuse this palette for the offline glTF.
def palette(mine):
    return [
        (.031,.038,.046,.794,.111),
        (.076,.089,.11,.518,.621),
        (.325,.29,.226,.644,.159) if mine else (.199,.288,.243,.611,.18),
        (.621,.601,.495,.564,.196),(.294,.32,.323,.434,.538),
        (.684,.318,.063,.533,.108) if mine else (.651,.436,.123,.597,.172),
        (.069,.114,.129,.32,.366) if mine else (.097,.222,.225,.255,.261),
        (.567,.472,.265,.6,.141),(.162,.151,.138,.865,.018) if mine else (.144,.152,.154,.818,.02)]

def members(unit):
    data=steel(unit)
    def paint(m):
        return ',\n        '.join('{' + ','.join('%sf'%n for n in row)+'}' for row in palette(m))
    return data+'''
// Plane-relative optical slab. The bounds only delimit the integration,
// never an opaque sky dome. Seeing the sky from orbit or a field is the
// same bank at the same geographical location.
static bool highWater(AWayfarerWorld& Owner,USceneComponent* Origin){
    auto* Shader=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulCatchments/M_Convective.M_Convective"));
    if(!Shader)return false;
    auto* Air=NewObject<UProceduralMeshComponent>(&Owner);
    Owner.AddInstanceComponent(Air);
    Air->SetupAttachment(Origin);Air->SetMobility(EComponentMobility::Movable);
    Air->SetCanEverAffectNavigation(false);Air->SetGenerateOverlapEvents(false);
    Air->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Air->SetCastShadow(false);Air->SetReceivesDecals(false);
    Air->ComponentTags.Add(TEXT("CultivationSky"));
    Metal Cloud;
    auto& S=Cloud.Sections[0];
    auto point=[](int u,int v,int h){return V3(3100000.*u,3100000.*v,h>0?391000.:161000.);};
    for(int i:{-1,1}){
        S.quad(point(-1,-1,i),point(1,-1,i),point(1,1,i),point(-1,1,i),V3(0.,0.,i));
        S.quad(point(i,-1,-1),point(i,1,-1),point(i,1,1),point(i,-1,1),V3(i,0.,0.));
        S.quad(point(-1,i,-1),point(1,i,-1),point(1,i,1),point(-1,i,1),V3(0.,i,0.));
    }
    Air->CreateMeshSection(0,S.Vertex,S.Face,S.Normal,S.UV,TArray<FColor>(),S.Tangent,false);
    Air->SetMaterial(0,Shader);Air->RegisterComponent();
    return Air->IsRegistered()&&Air->GetMaterial(0)==Shader;
}
bool orchard(AWayfarerWorld& Owner,USceneComponent* Ground,UStaticMeshComponent* Pad,bool bMine){
    if(IsRunningCommandlet()||!FSlateApplication::IsInitialized())return true;
    if(!Ground||(!bMine&&!highWater(Owner,Ground)))return false;
    auto* Pavement=LoadObject<UMaterialInterface>(nullptr,bMine?
        TEXT("/Game/FirstHaulCatchments/M_MineApron.M_MineApron"):
        TEXT("/Game/FirstHaulCatchments/M_RiverApron.M_RiverApron"));
    if(!Pavement||!Pad)return false;
    Pad->SetMaterial(0,Pavement);
    if(Pad->GetMaterial(0)!=Pavement)return false;
    auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulPlating/M_Structural.M_Structural"));
    if(!Base)return false;
    constexpr float Salt[Count][5]={'''+paint(True)+'''};
    constexpr float Grain[Count][5]={'''+paint(False)+'''};
    UMaterialInterface* Skin[Count];
    for(int n=0;n<Count;n++){
        const auto& swatch=bMine?Salt[n]:Grain[n];
        auto* D=UMaterialInstanceDynamic::Create(Base,&Owner);
        D->SetVectorParameterValue(TEXT("Tint"),FLinearColor(swatch[0],swatch[1],swatch[2]));
        D->SetScalarParameterValue(TEXT("Roughness"),swatch[3]);
        if(n==Lamp)D->SetVectorParameterValue(TEXT("Emission"),FLinearColor(8.31f,5.78f,2.91f));
        D->SetScalarParameterValue(TEXT("Metallic"),swatch[4]);Skin[n]=D;
    }
    Metal Shops;Lowlands industry(Shops);industry.build(bMine);
    auto* Shell=Shops.mount(Owner,Ground,Ground,Skin,TEXT("SurfaceWorks"));
    if(!Shell)return false;
    Shell->SetCastShadow(true);
    Shell->ComponentTags.Add(TEXT("GroundProduction"));
    Metal Outer;Lowlands surround(Outer);surround.fence(bMine);
    auto* Fenced=Outer.mount(Owner,Ground,Ground,Skin,TEXT("SurfaceBarrier"));
    if(!Fenced)return false;
    Fenced->SetCastShadow(true);Fenced->ComponentTags.Add(TEXT("SurfaceRail"));
    auto* Land=LoadObject<UMaterialInterface>(nullptr,bMine?
        TEXT("/Game/FirstHaulCatchments/M_Quarry.M_Quarry"):
        TEXT("/Game/FirstHaulCatchments/M_Farmland.M_Farmland"));
    if(!Land)return false;
    Metal Terrain;Catchment::landscape(Terrain,bMine);const auto& SI=Terrain.Sections[0];
    auto* Soil=NewObject<UProceduralMeshComponent>(&Owner);Owner.AddInstanceComponent(Soil);
    Soil->SetupAttachment(Ground);Soil->ComponentTags.Add(TEXT("LocalCatchment"));
    Soil->SetCanEverAffectNavigation(false);Soil->SetGenerateOverlapEvents(false);
    Soil->bUseComplexAsSimpleCollision=true;Soil->bUseAsyncCooking=false;
    Soil->SetCollisionObjectType(ECC_WorldStatic);
    Soil->SetCollisionResponseToAllChannels(ECR_Block);
    Soil->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    Soil->CreateMeshSection(0,SI.Vertex,SI.Face,SI.Normal,SI.UV,TArray<FColor>(),SI.Tangent,true);
    Soil->SetCastShadow(true);Soil->SetMaterial(0,Land);Soil->RegisterComponent();
    if(!Soil->IsRegistered()||Soil->GetNumSections()!=1||Soil->GetMaterial(0)!=Land)return false;
    Lowlands::solid(bMine,[&](V3 c,V3 half){landsideBody(Owner,Ground,c,half);});
    return true;
}
'''
def apply(read,write,unit,patch,version):
    name='WayfarerHangarSigns.cpp'
    s=read(name)
    key='static bool outfit(AWayfarerWorld& Owner,UFont* Font,const TMap<FString,AActor*>& Actors){'
    write(name,patch(s,key,members(unit)+'\n'+key))
    name='WayfarerSurfaceArt.cpp'
    s=read(name)
    k='using namespace WFData;'
    s=patch(s,k,k+'\nnamespace WFBerth{ bool orchard(AWayfarerWorld& Owner,USceneComponent* Ground,UStaticMeshComponent* Pad,bool bMine); }')
    k='C->RegisterComponent();SurfaceVisuals.Add(C);\n    }'
    s=patch(s,k,k+'''
    for(int P=0;P<2;P++)if(!WFBerth::orchard(*this,SurfaceRoots.FindChecked(Ports[P]),SurfaceVisuals[P*9].Get(),P==1))return false;
    if(!IsRunningCommandlet()&&FSlateApplication::IsInitialized())for(int P=0;P<2;P++)for(int N:{4,6,7,8}){
        auto* Old=SurfaceVisuals[P*9+N].Get();Old->SetVisibility(false);Old->SetHiddenInGame(true);Old->SetCastShadow(false);
    }''')

    # Keep the nine source-piece checks for import/commandlet audits. In the
    # live world, require BOTH replacement components and the exact retired set.
    k='auto Root=SurfaceRoots.FindChecked(Id);'
    s=patch(s,k,k+'''
    const bool Survey=!IsRunningCommandlet()&&FSlateApplication::IsInitialized();
    int Work=0,Relief=0,Rail=0,SkyCells=0;
    if(Survey){
        for(USceneComponent* Part:Root->GetAttachChildren()){
            if(!Part||!Part->IsRegistered()||!Part->IsVisible()||Part->bHiddenInGame)continue;
            if(Part->ComponentHasTag(TEXT("CultivationSky"))){
                auto* VeilPart=Cast<UPrimitiveComponent>(Part);
                if(VeilPart&&VeilPart->GetMaterial(0)&&VeilPart->GetMaterial(0)->GetName()==TEXT("M_Convective")
                    &&VeilPart->GetCollisionEnabled()==ECollisionEnabled::NoCollision)++SkyCells;
            }
            if(Part->ComponentHasTag(TEXT("GroundProduction")))++Work;
            if(Part->ComponentHasTag(TEXT("SurfaceRail")))++Rail;
            if(Part->ComponentHasTag(TEXT("LocalCatchment"))){
                auto* Mesh=Cast<UPrimitiveComponent>(Part);
                if(Mesh&&Mesh->GetMaterial(0)&&Mesh->GetMaterial(0)->GetName()==(P==0?TEXT("M_Farmland"):TEXT("M_Quarry"))
                    &&Mesh->GetCollisionObjectType()==ECC_WorldStatic&&Mesh->GetCollisionEnabled()==ECollisionEnabled::QueryOnly)++Relief;
            }
        }
        Passed&=Work==1&&Relief==1&&Rail==1&&SkyCells==(P==0?1:0);
    }''')
    s=patch(s,'C->GetAttachParent()==Root&&C->IsRegistered()&&C->IsVisible()&&',
        '''C->GetAttachParent()==Root&&C->IsRegistered()&&
            ((Survey&&(N==4||(N>=6&&N<=8)))?(!C->IsVisible()&&C->bHiddenInGame&&!C->CastShadow):C->IsVisible())&&''')
    s=patch(s,'Hidden==6&&Visible==9&&','Hidden==6&&Visible==(Survey?5:9)&&')
    s=patch(s,'{"visibleMeshes",Visible}', '{"visibleMeshes",Visible},{"veil",SkyCells},{"rail",Rail},{"works",Work},{"localTerrain",Relief}')
    write(name,s)
