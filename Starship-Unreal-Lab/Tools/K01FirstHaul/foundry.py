"""Build the Meridian port outfit in the private FirstHaul source selection only."""

def mill(s,unit,patch):
    # One surface generator for the native runtime, bake, WebGL and clearances.
    def replace(a,b):
        nonlocal s
        s=patch(s,a,b)
    replace('    void quad(V3 A,V3 B,',unit('mill_uv.inl')+'    void quad(V3 A,V3 B,')
    replace('if((N|Out)<0.){Swap(B,D);N*=-1.;}',
            'if((N|Out)<0.){if(D.Equals(A,.0001))Swap(B,C);else Swap(B,D);N*=-1.;}')
    replace('if(!D.Equals(A,.0001))Face.Append({I,I+2,I+3});','if(!D.Equals(A,.0001))Face.Append({I,I+2,I+3});\n        rolled(I);')
    replace('for(int k=2;k<P.Num();k++)Face.Append','rolled(I);\n        for(int k=2;k<P.Num();k++)Face.Append')
    replace('S0.Normal,S0.UV,TArray<FColor>()','S0.Normal,S0.UV,S0.MidCm,S0.SpanCm,TArray<V2>(),TArray<FColor>()')
    return s

def install(read,write,patch,unit,version):
    file='WayfarerHangarSigns.cpp'
    s=read(file)
    def replace(a,b):
        nonlocal s
        s=patch(s,a,b)
    def between(a,b,code):
        pos=s.index(a)
        replace(s[pos:s.index(b,pos+len(a))],code.rstrip()+'\n')
    # Use the existing nine swatches and separate their finishes in the BRDF.
    replace('auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Wayfarer/Materials/M_Industrial.M_Industrial"));',
            'auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulPlating/M_Structural.M_Structural"));')
    s=mill(s,unit,patch)
    replace('Hull->SetCastShadow(false);','''Hull->SetCastShadow(!FCString::Strcmp(TagName,TEXT("FreightShutter")) ||
                          !FCString::Strcmp(TagName,TEXT("FreightBack")) ||
                          !FCString::Strcmp(TagName,TEXT("RelayEquipment")) ||
                          !FCString::Strcmp(TagName,TEXT("FreightThreshold")));''')
    replace('Opaque({.022f,.032f,.042f},.69,.11),Opaque({.094f,.132f,.152f},.43,.41)',
            'Opaque({.0145f,.019f,.024f},.74,.14),Opaque({.068f,.084f,.087f},.53,.49)')
    replace('Opaque({.69f,.676f,.567f},.6,.24),Opaque({.43f,.49f,.51f},.38,.56)',
            'Opaque({.50f,.488f,.408f},.52,.11),Opaque({.315f,.334f,.322f},.39,.65)')
    replace('Opaque({.08f,.23f,.26f},.24,.48)','Opaque({.043f,.134f,.147f},.25,.43)')
    replace('Finish[Primer]=Opaque(Port.Paint,.59,.2);Finish[Mark]=Opaque(Port.Stripe,.50,.18);',
            'Finish[Primer]=Opaque(Port.Paint*.61f,.61,.16);Finish[Mark]=Opaque(Port.Stripe*.83f,.50,.18);')
    if version=='orbit67':
        write(file,s)
        return
    hook='UPrimitiveComponent* relayEquipment(AWayfarerWorld& Owner,USceneComponent* Base){'
    if version!='meridian68':
        from hashlib import sha256
        from yard_stage import YARD
        from crossing import iteration
        renew=iteration(version)>=74
        src=YARD.parents[1]/('candidate-firsthaul-uplink-07' if renew else 'candidate-firsthaul-uplink-06')/'relay_work.inl'
        if iteration(version)>=92:
            src=YARD.parents[1]/'candidate-firsthaul-uplink-10'/'relay_work.inl'
        blob=src.read_bytes()
        pinned=('03370e39e11dc7e5e07e098b027e02b185fcc0e81b0e38a25937cf2a643744d0' if renew else '7eca64ae6c93805727615041e5099eac8a4b0055f56ea20bce505e888faeebcd')
        if iteration(version)>=92:
            pinned='d9cdeb1e1f3ee249565a48f2ad63acfc8e4c0d7256642bf405674a50a0962fad'
        if sha256(blob).hexdigest()!=pinned:
            raise ValueError('Changed uplink after joint intake')
        plate=blob.decode('utf-8-sig')
        focus='        const V3 focus=Centre+D*248.;'
        if iteration(version)<92:plate=patch(plate,focus,unit('receiver_rims.inl')+'\n'+focus)
        between('static void radiator(Metal& M){' if renew else 'static void receivingBridge(Metal& M){',hook,plate)
        assert s.count(focus)==(0 if iteration(version)>=92 else 1) and s.count('static void relayCabin(')==1
    pier=unit('orbital_pier.inl')
    pier=pier[:pier.index('    // Structure A.')] + pier[pier.index('    void arc()'):pier.index('    // C. The three vaults')] + '};\n'
    migrated=version not in ('meridian68','arcade69')
    if migrated:
        pier=pier[:pier.index('// This room is a protected volume')]+'};\n'+unit('transfer_arc.inl')
        between('static void cradle(Metal& M){','static void serviceDeck(',unit('quay_keel.inl'))
    if migrated and version not in ('crest70','slipway71'):
        pier+='\n'+unit('dock_jacket.inl')
        between('static void serviceDeck(', '// On the existing 6 m', unit('loading_walk.inl'))
    replace(hook,pier+'\n'+hook)
    first=s.index('    UMaterialInterface* Paint[Count]',s.index(hook))
    replace(s[first:s.index('    for(auto I:Paint)',first)],unit('orbit_finish.inl'))
    hook='    radiator(M);receivingBridge(M);relayCabin(M);'
    replace(hook,hook+('\n    TransferArc Link(M);Link.crest();' if migrated else '\n    OrbitPier Study(M);Study.backplane();Study.arc();'))
    # Replace, rather than overlay, the old stamped trays and socketing.
    between('// Cross-section from the measured moving leaf','static void frame(',unit('pressure_leaf.inl'))
    between('                Carriage.pad(Seal,698,640','                Owner.FarmNotice=', '                Carriage.pad(Seal,698,640,1018,257,18.,24.9,4.,1.);')
    between('            Carriage.pad(HardSteel,700,630,1320','            auto* TailSheet=', '            pressureWeb(Carriage,Side,true);')
    between('            // Each roller shoe','            Carriage.mount(', '            // Directly attached to the legacy driven leaf.')
    from promenade_source import gates
    gate=patch(unit('gate_cast.inl'),'    // INSERT_QUAY_OUTFIT',gates() if iteration(version)>=127 else unit('quay_face.inl'))
    between('static void frame(', 'static void aft(', gate)
    between('            // Side returns wrap the front of the existing outer box.', '            Fixed.place({0,Side*2385.,0}', '            // Portal skirt integrated into the casting.')
    between('        Fixed.place({4870,0,0}', '        // Same HabitatArc,', '        // Destination on the continuous lintel.')
    replace('{5049,0,1778},{1,0,0},1521,353', '{5089,0,1831},{1,0,0},1514,299')
    between('static void aft(Metal& M,double Side){','// traffic. Drums',unit('back_leaf.inl'))
    from crossing import iteration
    if iteration(version)>=75:
        replace('            Hull->CreateMeshSection(Index++,S0.Vertex,',unit('yard_bounce.inl')+'\n            Hull->CreateMeshSection(Index++,S0.Vertex,')
        replace('S0.SpanCm,TArray<V2>(),TArray<FColor>()','S0.SpanCm,Returns,TArray<FColor>()')
    write(file,s)
