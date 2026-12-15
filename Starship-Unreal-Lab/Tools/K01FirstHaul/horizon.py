"""The two orbital terminals use the same contractor's service section.
Keep the historic manifest intact for the farm, replace the entire old relay
skin and its obsolete collision rows together. No overlay on either station.
"""
import irradiance

def install(read,write,unit,patch,version):
    name='WayfarerHangarSigns.cpp'
    s=read(name)
    s=s[:s.index('static void radiator(Metal& M)')]+s[s.index('struct OrbitPier{'):]
    s=s[:s.index('struct TransferArc : OrbitPier{')]+s[s.index('struct DockJacket:OrbitPier'):]
    import quayhead
    form=quayhead.revise if int(version[8:])>=95 else lambda k,s:s
    s=form('freight',s)
    a=s.index('// A concourse in free fall')
    b=s.index('UPrimitiveComponent* dawn(',a)
    solids='\n'.join(form(k,unit(k+'.inl')) for k in ['keel','morningstar','meridian'])
    if int(version[8:])>=98:
        import pocket
        solids=pocket.recast(solids,patch)
    if int(version[8:])>=100:
        import sunward
        solids=sunward.recast(solids,patch)
    if int(version[8:])>=101:
        import parade
        solids=parade.recast(solids,patch)
    s=s[:a]+solids+'\n'+s[b:]
    s=patch(s,'''if(Exterior){DawnPort H(M);H.build();}
    else if(Row==1){DawnMoorings D(M);D.build();}''',
             '''if(Exterior){Crown H(M);H.customs();H.station();H.commonDecks();}
    else if(Row==1){Crown H(M);H.berthHouse();H.headstock(false);}''')
    s=patch(s,'Finish,TEXT("HavenDistrict")','Finish,Exterior?TEXT("HavenDistrict"):TEXT("HavenPiers")')
    orig='!FCString::Strcmp(TagName,TEXT("HavenDistrict"))'
    assert s.count(orig)==2
    s=s.replace(orig,orig+' || !FCString::Strcmp(TagName,TEXT("HavenPiers"))')
    s=patch(s,'radiator(M);receivingBridge(M);relayCabin(M);\n    TransferArc Link(M);Link.crest();',
            'ObserverCity City(M);City.build();')
    if int(version[8:])>=105:
        from opposite import recast
        s=recast(s,patch,unit)
    if int(version[8:])>=107:
        import forecastle
        s=forecastle.recast(s,patch,unit)
    if int(version[8:])>=124:
        a=s.index('struct ObserverCity:Keel{')
        b=s.index('UPrimitiveComponent* dawn(',a)
        s=s[:a]+unit('observatory.inl')+'\n'+s[b:]
    if int(version[8:])>=127:
        # Both light bake and runtime see the same dockyard section.
        a=s.index('struct Crown : Keel {')
        b=s.index('// Daybreak,',a)
        c=s.index('UPrimitiveComponent* dawn(',b)
        s=s[:a]+s[b:c]+unit('haven_gate.inl').replace('    // INSERT ORBITAL YARD',unit('shipwright.inl')).replace('    // INSERT TERMINAL STACK',unit('transfer_stack.inl'))+'\n'+s[c:]
    write(name,s)
    name='WayfarerNearStations.cpp'
    s=patch(read(name),'    FGroup DawnGroup;', '''    // Remove the legacy relay and all of its collision together. Complete()
    // requests the shared typeface, instantiates the new station and builds
    // the physical surfaces for both the moving tram and the terminal.
    Pending.FindChecked(TEXT("relay")).Rows.Reset();
    FGroup DawnGroup;''')
    write(name,s)
    irradiance.finish(read,write,unit,patch,version)
