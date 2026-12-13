"""Attach the authored near-station parts with registered positions and cooked collisions."""
from isolate import OUT, load, digest

REFERENCE=OUT.with_name('Stations271-20261031')/'runtime-20261031-193351-8210f86a/runtime-manifest.json'
SIGNATURE='715dcf563ef69e44b956dfd0877f7ea9814436510c70d1a5d75eae3e5e45c7e9'

def containers(sky=True,readout=False,slip=False,gate=False,sill=False,plating=False,veil=False,version=''):
    if version in ('meter119','meter121','meter122','meter123'):version='crossing'+version[5:]
    result={}
    packages=[('contact',990),('district',991)]
    from crossing import iteration
    if sky:packages.append(('drift108' if iteration(version)>=108 else 'dust100' if iteration(version)>=100 else 'orbitsky' if veil else 'sky',992))
    if readout:packages.append(('readout103' if iteration(version)>=103 else 'readout102' if iteration(version)>=102 else 'readout',993))
    if slip:packages.append(('jobslip',994))
    if gate:packages.append(('gate',995))
    if sill:
        assert gate
        packages.append(('sill',989))
    if plating:
        assert sill
        from irradiance import field
        level=field(version)
        packages.append(('diffuse-'+level if level else 'quay' if veil else 'plating',988))
    if iteration(version)>=82:
        packages.append(('ocean',987))
    if iteration(version)>=96:
        assert veil and gate and plating and slip and readout and sky
        packages.append(('transfer96',986))
    if iteration(version)>=97:
        packages.append(('apron97',985))
    if iteration(version)>=99:
        packages.append(('carrier99',984))
    if iteration(version)>=103:
        packages.append(('pressure103',983))
    if iteration(version)>=104:
        packages.extend((('wardrobe104',982),('dockroom104',981)))
    if iteration(version)>=105:packages.append(('tray105',980))
    for part,n in packages:
        src=OUT/part
        data=load(src/'receipt.json')
        if part=='contact':assert data['placement']==SIGNATURE
        if part=='readout':
            assert data['asset']=='/Game/FirstHaulGlass/M_BridgeDigits' and data['temporalMask']=='topStrip'
            from glass_cook import inputs
            assert data['inputs']==inputs()
        if part=='readout102':
            from digits_cook import inputs
            assert data['asset']=='/Game/FirstHaulGlass/M_BridgeDigits' and data['temporalMask']=='verticalScales'
            assert data['inputs']==inputs()
        if part=='readout103':
            from lcd_cook import inputs
            assert data['asset']=='/Game/FirstHaulGlass/M_BridgeDigits' and data['temporalMask']=='insetFace'
            assert data['inputs']==inputs()
        if part=='jobslip':
            from slip_cook import inputs,CAPTION
            assert data['inputs']==inputs() and data['caption']==CAPTION and data['asset']=='/Game/FirstHaulSlip/T_DeckClear'
        if part=='gate':
            from threshold_cook import inputs
            assert data['inputs']==inputs() and data['asset']=='/Game/FirstHaulGate/M_GateEnamel'
        if part=='sill':
            from sill_cook import inputs
            assert data['inputs']==inputs() and data['asset']=='/Game/FirstHaulSill/SM_SillOuter.SM_SillOuter'
            assert data['source']==digest(src/'SM_SillOuter.fbx')
        if part.startswith('diffuse-'):
            from quay_bank import full
            if level.startswith('crossing') and int(level[8:])>=101:from alloy import inputs
            elif full(level):from metallurgy import inputs
            else:from flux_cook import inputs
            assert data['chartBase']==level and data['inputs']==inputs(level) and data['asset']=='/Game/FirstHaulPlating/M_Structural'
        if part=='ocean':
            from ocean_cook import inputs
            assert data['inputs']==inputs() and data['asset']=='/Game/FirstHaulOcean/M_Orbit' and data['size']==[8192,4096]
        if part=='wardrobe104':
            from coat_cook import inputs
            assert data['inputs']==inputs() and data['anchor']==[403.52,181.5,178.702]
            assert min(data['clearance'].values())>0 and all(digest(src/k)==v for k,v in data['exports'].items())
        if part=='dockroom104':
            from dockwork_cook import inputs
            assert data['inputs']==inputs() and set(data['models'])=={'SM_FreightRoom','SM_HatchBar'}
            assert all(digest(src/k)==v for k,v in data['exports'].items())
        if part=='tray105':
            from pallet_cook import inputs
            assert data['inputs']==inputs() and set(data['models'])=={'SM_Bearer','SM_TopShelf','SM_Register8','SM_Register4'}
            assert all(digest(src/k)==v for k,v in data['exports'].items())
        if part=='pressure103':
            from freight_cook import inputs
            assert data['inputs']==inputs() and data['atlas']==2048
            assert data['bounds']==[[-25.,-27.,0.,25.,27.,50.],[-25.,-55.75,0.,25.,55.75,103.5]]
            assert all(digest(src/k)==v for k,v in data['exports'].items())
        if part=='carrier99':
            from carrier_cook import inputs,ASSETS
            assert data['inputs']==inputs() and tuple(data['plates'])==ASSETS
            assert data['asset']=='/Game/FirstHaulCarrier/M_Carrier' and data['canvas']==[4096,4096]
        if part=='apron97':
            from apron_cook import inputs, ASSETS
            assert data['inputs']==inputs() and tuple(data['plates'])==ASSETS
            assert data['asset']=='/Game/FirstHaulApron/M_Apron' and data['metres']==[96,48]
        if part=='transfer96':
            from transfer_cook import inputs, COVER, PORTRAITS
            assert data['inputs']==inputs() and data['asset']=='/Game/FirstHaulPrint/M_Haven'
            assert data['plates']==COVER and tuple(data['atlas'])==PORTRAITS
        if part=='quay':
            from quay_cook import inputs
            assert data['inputs']==inputs() and data['asset']=='/Game/FirstHaulPlating/M_Structural' and data['sheetUV']==3
        if part=='plating':
            from plating_cook import inputs
            assert data['inputs']==inputs() and data['asset']=='/Game/FirstHaulPlating/M_Structural'
        if part in ('sky','orbitsky','dust100','drift108'):
            from catalogue import DIGEST
            assert data['catalog']==DIGEST and data['stars']==9600
        if part=='drift108':
            from tide_cook import inputs
            assert data['inputs']==inputs() and data['resolution']==[8192,4096] and data['faintSamples']>0
            assert data['motion']=='analytic-shear'
        if part=='dust100':
            from cosmos_cook import inputs
            assert data['inputs']==inputs() and data['resolution']==[8192,4096] and data['faintSamples']>0
        if part=='orbitsky':
            from sky_cook import inputs
            assert data['inputs']==inputs(True) and data['resolution']==[4096,2048]
        assert set(data['files'])=={f'pakchunk{n}-Windows.'+ext for ext in ['pak','utoc','ucas']}
        for k,h in data['files'].items():
            result['WayfarerCandidate/Content/Paks/'+k]=(src/k,h)
    return result

def additions(tag):
    check=load(OUT/(tag+'-fixture')/'inputs.json')
    if not check.get('district'):return {}
    from crossing import iteration
    files=containers(any('pakchunk992-' in k for k in check['district']),
                     any('pakchunk993-' in k for k in check['district']),
                     any('pakchunk994-' in k for k in check['district']),
                     any('pakchunk995-' in k for k in check['district']),
                     any('pakchunk989-' in k for k in check['district']),
                     any('pakchunk988-' in k for k in check['district']),veil=iteration(tag)>=75,version=tag)
    assert check['district']=={k:h for k,(src,h) in files.items()}
    return files

def install(read,write,unit,patch):
    assert digest(REFERENCE)==SIGNATURE
    manifest=REFERENCE.read_text(encoding='utf-8-sig')
    assert len(load(REFERENCE)['pieces'])==270 and manifest.isascii()
    # Compiled, read-only binding table. Split the literals under MSVC's limit.
    rows=['FString W02; W02.Reserve('+str(len(manifest)+1)+');']
    for i in range(0,len(manifest),6144):
        rows.append('W02+=TEXT(R"WFP1('+manifest[i:i+6144]+')WFP1");')
    rows.append('Ready=true;return EnableNearStationsCandidate(WFData::Parse(W02));')
    w='WayfarerWorld.cpp'
    write(w,patch(read(w),'Ready=true;return true;', '\n'.join(rows)))
    # The current installed header already has a sign, positioned on the carriages.
    w='WayfarerNearStations.cpp'
    text=read(w)
    start=text.index('auto W=NewObject<UWidgetComponent>(GetOwner());')
    text=text[:start]+text[text.index('G.Ready=true;',start):]
    # The original 6 km test was sized for a manual approach; the express
    # exits farther out. Request on context change, retaining existing warm-up
    # gating and local collision policy.
    text=patch(text,'G.Distance<=18000','G.Distance<=52000')
    text=patch(text,'G.Distance>=8000','G.Distance>=51000')
    text=patch(text,'G.Distance<=6000','G.Distance<=50000')
    text=patch(text,'G.Distance>20000','G.Distance>54000')
    write(w,text)

def softstop(read,write,unit,patch):
    f='WayfarerFlight.cpp'
    text=patch(read(f),'float DockTravel(float Distance',unit('berth_creep.inl')+'\nfloat DockTravel(float Distance')
    write(f,patch(text,'const float Travel=DockTravel(Length,Delta,PropulsionLimit,NextSpeed);','''const bool FinalDock=!AlignOutside && Length<=91.f &&
    (Destination==TEXT("haven")||Destination==TEXT("meadow")||Destination==TEXT("relay"));
    const float Travel=FinalDock?FreightTravel(Length,Delta,PropulsionLimit,NextSpeed)
                                :DockTravel(Length,Delta,PropulsionLimit,NextSpeed);'''))
