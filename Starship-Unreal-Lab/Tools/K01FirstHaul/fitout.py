"""Bind the web solids, not approximations of the solids, to their parent meshes."""
import hullpaint
import kestrel_cook as shell

def apply(read,write,unit,patch,version):
    from crossing import iteration
    key,r,slots=shell.source_catalog() if iteration(version)>=170 else shell.catalog()
    moving=r['parts']['moving']
    palette=r['parts']['paint']
    issued=set()

    def src(file):
        s=read(file)
        first,body=s.split('\n',1)
        assert first.startswith('#include ')
        return first+'\n'+unit('fitout.inl')+'\n'+body
    def dress(condition,name,parent,fail):
        mesh=moving.get(name,name)
        issued.add(mesh)
        assert r['assets'][mesh]['pivotCm']==[0,0,0]
        rows=[]
        for role in slots[mesh]:
            col=palette[role]
            c=','.join('%.8ff'%(v/255.) for v in bytes.fromhex(col['srgb']))
            ink=mesh==shell.FITS and not role.startswith('tool') and role not in ('bronze','window','well','chamber')
            rows.append('            {TEXT("%s"),FLinearColor(%s,1),%.5ff,%.5ff,%d.f}'%(role,c,col['rough'],col['metal'],ink))
        return """
        if(%s){
            static const WFKestrelSkin::FFinish RFResin[]={
%s
            };
            if(!WFKestrelSkin::Lay(%s,TEXT("%s"),MakeArrayView(RFResin))){
                UE_LOG(LogTemp,Error,TEXT("Missing Kestrel fitting %s"));
                %s
            }
        }"""%(condition,',\n'.join(rows),parent,mesh,mesh,fail)
    def substitute(code,mesh):
        rec=hullpaint.package(code)[1]
        new=r['assets'][mesh]
        assert slots[mesh]==rec['slots']==new['materials'] and new['pivotCm']==rec['pivotCm']
        issued.add(mesh)
        names=','.join('TEXT("%s")'%x for x in slots[mesh])
        return """
        if(FString(Rail.MeshAsset).EndsWith(TEXT(".%s"))){
            static const TCHAR* const RFSections[]={%s};
            UStaticMesh* RFBase=WFKestrelSkin::Find(TEXT("%s"));
            if(!RFBase||RFBase->GetStaticMaterials().Num()!=Rail.Slots)return false;
            TArray<UMaterialInterface*> RFSaved;
            for(int32 RFIndex=0;RFIndex<Rail.Slots;++RFIndex){
                const FName RFName(RFSections[RFIndex]);
                const int32 RFSource=Body->GetMaterialIndex(RFName);
                const FName RFSlot=RFBase->GetStaticMaterials()[RFIndex].MaterialSlotName;
                if(!RFSlot.IsNone()&&RFSlot!=RFName)return false;
                RFSaved.Add(Body->GetMaterial(RFSource==INDEX_NONE?RFIndex:RFSource));
                if(!RFSaved.Last())return false;
            }
            Body->SetMobility(EComponentMobility::Movable);
            if(!Body->SetStaticMesh(RFBase))return false;
            for(int32 RFIndex=0;RFIndex<Rail.Slots;++RFIndex)Body->SetMaterial(RFIndex,RFSaved[RFIndex]);
            UE_LOG(LogTemp,Display,TEXT("Kestrel pressed sheet %%s"),Rail.OwnerId);
        }"""%(code,names,mesh)

    file='WayfarerCabinPresentation.cpp'
    s=patch(src(file),'/Game/FirstHaulCarrier/M_Carrier.M_Carrier','/Game/FirstHaulKestrel/M_Carrier.M_Carrier')
    anchor='if(!Body||Body->GetNumMaterials()!=Rail.Slots)return false;'
    new=''.join(substitute(code,mesh)for code,mesh in shell.CARRIER.items())
    new+=dress('FString(Rail.MeshAsset).EndsWith(TEXT(".SM_K01_ForwardShell829"))',shell.FITS,'Body','return false;')
    write(file,patch(s,anchor,anchor+new))

    file='WayfarerKestrelHelm.cpp'
    s=src(file)
    liner=r['parts']['glass']
    name=liner['liner']
    if iteration(version)>=173:
        # The 13-face posts have been returned into the lining with both
        # UV channels. Keep the registered original meshes for the old cook.
        from quarterlight import POSTS
        assert tuple(liner['steppedReturn']['posts'])==POSTS
        hook='        auto* C=NewObject<UStaticMeshComponent>(this,Mesh->GetFName());'
        skip=' || '.join('Mesh->GetFName()==FName(TEXT("%s"))'%post for post in POSTS)
        s=patch(s,hook,'        if('+skip+')continue;\n'+hook)
    issued.add(name)
    new=slots[name]
    assert len(new)==19 and all(k.startswith('M_') for k in new)
    order=','.join('TEXT("MI_%s")'%k[2:] for k in new)
    anchor='        C->SetStaticMesh(Mesh);\n        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);'
    s=patch(s,anchor,"""        if(Mesh->GetFName()==FName(TEXT("%s"))){
            UStaticMesh* RFLiner=WFKestrelSkin::Find(TEXT("%s"));
            static const TCHAR* const RFNames[]={%s};
            if(!RFLiner||RFLiner->GetStaticMaterials().Num()!=int32(UE_ARRAY_COUNT(RFNames)))return false;
            C->SetStaticMesh(RFLiner);
            for(int32 RFSlot=0;RFSlot<RFLiner->GetStaticMaterials().Num();++RFSlot){
                const FName RFWant(RFNames[RFSlot]);
                UMaterialInterface* RFExisting=nullptr;
                for(const FStaticMaterial& RFMat:Mesh->GetStaticMaterials()){
                    if(RFMat.MaterialInterface&&RFMat.MaterialInterface->GetFName()==RFWant){
                        RFExisting=RFMat.MaterialInterface;
                        break;
                    }
                }
                if(!RFExisting)return false;
                C->SetMaterial(RFSlot,RFExisting);
                if(C->GetMaterial(RFSlot)!=RFExisting)return false;
            }
            UE_LOG(LogTemp,Display,TEXT("Kestrel glazing seated on R34 with 19 original finishes"));
        }else C->SetStaticMesh(Mesh);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);"""%(liner['original'],name,order))
    anchor='const FString PartName=S(D,"name");'
    leaves=''.join(dress('PartName==TEXT("%s")'%k,k,'C','Status.MissingAssets.Add(PartName);return;')
                   for k in ('PortSkinFwd84','PortSkinAft84'))
    s=patch(s,anchor,anchor+leaves)
    retired='2467,2468,2469,2470,2471,2472,2480,2481,2483,2507'
    if iteration(version)>=170:
        assert 'toolOxide' in slots[shell.FITS]
        retired+=',2515,2516'
    s=patch(s,'for(int32 Number=2467;Number<=2472;Number++){','for(int32 Number : {'+retired+'}){')
    write(file,s)

    file='WayfarerMechanisms.cpp'
    s=src(file)
    anchor='            Nodes.Add(Id,C);'
    new=''.join(dress('FCString::Strcmp(Name,TEXT("%s"))==0'%door,'Box_'+door,'C','return;')
                for door in ('DoorIn','DoorOut'))
    s=patch(s,anchor,anchor+new)
    anchor='        C->RegisterComponent();N.Add(Id,C);'
    new=dress('i==1','RoofLid','C','return;')+dress('i>=8 && i<=11','RoofStep','C','return;')
    new+=''.join(dress('i==%d'%(4+i),'RoofFlight%d'%i,'C','return;')for i in range(4))
    write(file,patch(s,anchor,anchor+new))
    assert issued==set(slots)
