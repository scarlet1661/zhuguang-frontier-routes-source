"""Attach only a measured chart to its own geometry. Verification runs before
cold build; the client independently recomputes the tile stamp on admission."""
import hashlib,re
from isolate import load,OUT
import flux
def current_stations(version):
    return version.startswith("crossing") and int(version[8:])>=93

def field(version):
    if current_stations(version):
        if int(version[8:])>=163:return 'crossing163'
        if int(version[8:])>=160:return "crossing160"
        if int(version[8:])>=159:return "crossing159"
        if int(version[8:])>=133:return "crossing133"
        if int(version[8:])>=132:return "crossing132"
        if int(version[8:])>=131:return "crossing131"
        if int(version[8:])>=130:return "crossing130"
        if int(version[8:])>=129:return "crossing129"
        if int(version[8:])>=128:return "crossing128"
        if int(version[8:])>=127:return "crossing127"
        if int(version[8:])>=124:return "crossing124"
        if int(version[8:])>=107:return "crossing107"
        if int(version[8:])>=105:return "crossing105"
        if int(version[8:])>=101:return "crossing101"
        if int(version[8:])>=100:return "crossing100"
        if int(version[8:])>=98:return "crossing98"
        return 'crossing95' if int(version[8:])>=95 else 'crossing93'
    if version.startswith('crossing') and int(version[8:])>=92:
        return 'crossing92'
    if version.startswith("crossing") and int(version[8:])>=79:
        return "crossing78"
    return None

def coat(s,unit,patch,version):
    base=field(version)
    meta=load(OUT/('illumination-'+base)/'map.json')
    assert hashlib.sha256(flux.body(s).encode()).hexdigest()==meta['solid'],'new emission requires a new chart'
    assert 'Tilt=FRotator('+','.join(meta['euler'])+')' in s
    import quay_bank
    sheet=unit('yard_tiles.h')
    if quay_bank.full(base):
        assert meta['code']['quay_bank.py']==hashlib.sha256(unit('quay_bank.py').encode()).hexdigest()
        sheet=quay_bank.bank(sheet)
    s=patch(s,'struct Batch{',sheet+'\nstruct Batch{')
    s=patch(s,'void rolled(int32 First){','TArray<int32> Marks;\n    void rolled(int32 First){Marks.Add(First);')
    init="""// A chart must be checked in its entirety before using the first address.
        // If the host and integrator disagree, refuse this chart. Preserve
        // the original physical material and leave all other components alone.
        TArray<FColor> Registers[Count];
        unsigned int Stamp=0;
        int OriginRow=0,Limit=0,SamplesPer100=0;
"""
    for obj in meta['charts']:
        assert re.fullmatch('[A-Za-z]+',obj['tag'])
        assert obj['stamp']>0 and obj['height']<=obj['end']-obj['base']
        init+='''        if(!FCString::Strcmp(TagName,TEXT("%(tag)s"))){
            OriginRow=%(base)d;Limit=%(end)d;SamplesPer100=%(density)d;Stamp=%(stamp)du;
        }
'''%obj
    init+="""
        if(Stamp){
            QuayTiles Grid(OriginRow,Limit,SamplesPer100);
            for(int i=0;i<Count;++i){
                if(i==Lamp||i==Frost||i==Glass)continue;
                auto& B=Sections[i];
                auto& Reg=Registers[i];
                Reg.Reserve(B.Vertex.Num());
                for(int j=0;j<B.Marks.Num();j++){
                    int low=B.Marks[j],high=j+1<B.Marks.Num()?B.Marks[j+1]:B.Vertex.Num();
                    auto Rect=Grid.add(B.SpanCm[low].X,B.SpanCm[low].Y);
                    Reg.AddUninitialized(high-low);
                    for(int k=low;k<high;k++)Reg[k]=FColor(Rect.R,Rect.G,Rect.B,Rect.A);
                }
            }
            if(!Grid.valid||Grid.stamp!=Stamp){
                for(auto& X0:Registers)X0.Reset();
                Hull->ComponentTags.Add(TEXT("PlateRejected"));
            }else Hull->ComponentTags.Add(TEXT("PlateRegistered"));
        }
"""
    start=s.index('    UProceduralMeshComponent* mount(')
    head=s[:start]
    tail=s[start:]
    tail=patch(tail,'        Hull->bUseAsOccluder=false;',init+'        Hull->bUseAsOccluder=false;')
    tail=patch(tail,'Returns,TArray<FColor>(),S0.Tangent,false);','Returns,Registers[i],S0.Tangent,false);')
    return head+tail

def finish(read,write,unit,patch,version):
    name='WayfarerHangarSigns.cpp'
    src=read(name)
    if field(version) in ('crossing159','crossing160','crossing163'):
        import bloom
        src=bloom.recast(src,unit)
    write(name,coat(src,unit,patch,version))

def install(read,write,unit,patch,version):
    if not current_stations(version):
        finish(read,write,unit,patch,version)
    name='WayfarerNearStations.cpp'
    slot='Visible+=V;Contacts+=C;'
    s=patch(read(name),slot,'''int Matched=0,Stale=0;
        for(auto P:G.Insulation)if(auto X=P.Get()){
            Matched+=X->ComponentHasTag(TEXT("PlateRegistered"));
            Stale+=X->ComponentHasTag(TEXT("PlateRejected"));
        }
        '''+slot)
    write(name,patch(s,'{"shuttle",G.RailX}','{"shuttle",G.RailX},{"charted",Matched},{"stale",Stale}'))
