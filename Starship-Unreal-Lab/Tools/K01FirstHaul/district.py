"""Attach the authored near-station parts with registered positions and cooked collisions."""
from isolate import OUT, load, digest

REFERENCE=OUT.with_name('Stations271-20261031')/'runtime-20261031-193351-8210f86a/runtime-manifest.json'
SIGNATURE='715dcf563ef69e44b956dfd0877f7ea9814436510c70d1a5d75eae3e5e45c7e9'

def containers(sky=True,readout=False,slip=False,gate=False,sill=False,plating=False,veil=False,version=''):
    result={}
    packages=[('contact',990),('district',991)]
    if sky:packages.append(('orbitsky' if veil else 'sky',992))
    if readout:packages.append(('readout',993))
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
    from crossing import iteration
    if iteration(version)>=82:
        packages.append(('ocean',987))
    for part,n in packages:
        src=OUT/part
        data=load(src/'receipt.json')
        if part=='contact':assert data['placement']==SIGNATURE
        if part=='readout':
            assert data['asset']=='/Game/FirstHaulGlass/M_BridgeDigits' and data['temporalMask']=='topStrip'
            from glass_cook import inputs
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
            from flux_cook import inputs
            assert data['chartBase']==level and data['inputs']==inputs(level) and data['asset']=='/Game/FirstHaulPlating/M_Structural'
        if part=='ocean':
            from ocean_cook import inputs
            assert data['inputs']==inputs() and data['asset']=='/Game/FirstHaulOcean/M_Orbit' and data['size']==[8192,4096]
        if part=='quay':
            from quay_cook import inputs
            assert data['inputs']==inputs() and data['asset']=='/Game/FirstHaulPlating/M_Structural' and data['sheetUV']==3
        if part=='plating':
            from plating_cook import inputs
            assert data['inputs']==inputs() and data['asset']=='/Game/FirstHaulPlating/M_Structural'
        if part in ('sky','orbitsky'):
            from catalogue import DIGEST
            assert data['catalog']==DIGEST and data['stars']==9600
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
