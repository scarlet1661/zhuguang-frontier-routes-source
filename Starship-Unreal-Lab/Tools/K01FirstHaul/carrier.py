"""Fit the press drawings by FBX slot and pivot, preserving the original assemblies."""
def rows():
    from hullpaint import TAGS,COATS,PARTS,package,REED,SAGE
    # Only fixed, opaque structural sheets. Glass, rubber, copper, emitters,
    # live components, sliding and articulated parts all keep their own finish.
    text=[]
    for j,code in enumerate(PARTS):
        _,record=package(code)
        assert list(record['slotAssets'])==record['slots'] or set(record['slotAssets'])==set(record['slots'])
        assert len(set(record['slots']))==len(record['slots'])
        desc=[]
        for index,n in enumerate(record['slots']):
            k=TAGS.index(n)
            if k in (10,11,12,13,15,17,19,20,22,23,24):continue
            brush=REED if j>1 and k==1 else SAGE if j>1 and k==2 else COATS[k]
            desc.append('{TEXT("%s"),%d,FLinearColor(%s)}'%(n,index,','.join('%.8ff'%(v/255) for v in brush)))
        text.append('    {TEXT("%s"),TEXT("%s"),%d,FLinearColor(%s,1),{\n     %s\n    }}'%(
            'part_02484' if j==1 else code,record['asset']+'.'+code,len(record['slots']),
            ','.join('%.8ff'%v for v in record['pivotCm']),',\n     '.join(desc)))
    return ',\n'.join(text)
def install(read,write,unit,patch,version):
    unit_name='WayfarerCabinPresentation.cpp'
    s=read(unit_name)
    anchor='WFExterior411::Configure(GetWorld(),&Actors,&DuplicateIds);'
    s=patch(s,anchor,anchor+'\n'+patch(unit('carrier.inl'),'// generated slots',rows()))
    write(unit_name,s)
    f='WayfarerWorkbench298.inl'
    write(f,patch(read(f),'RaisedDock?100:UI.Docked&&G.Seated?234:40','RaisedDock?100:UI.Docked&&G.Seated&&!G.External?234:40'))
