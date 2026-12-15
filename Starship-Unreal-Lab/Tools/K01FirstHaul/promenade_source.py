"""Plate, upholstery and vehicles share the studio and shipping generators."""
from cradles import author

def gates():
    room=author("sill-22","quay_face.inl","bdea1476b6a4958a42f704c4b50e9df1218e4dd216729e3c6e11e7134a9dbc4d")
    a=room.index("        // floor: room slab")
    b=room.index("        // front: solid sill",a)
    from pathlib import Path
    # Twin fixings at the wall and a return into the back anchor.
    assert room.count("for(double u:{3175.,ue})")==1
    room=room.replace("for(double u:{3175.,ue})","for(double u:{u1+10.,3175.,ue})")
    return room[:a]+Path(__file__).with_name("quay_soffit.inl").read_text('utf8')+'\n'+room[b:]

def feeder(source):
    vehicle=author("reserved-21","vessel.inl","21ce675a3f4722b4b845cf806876ba0fef8722cc00af228455d0c508f48418c4")
    assert source.count('// CargoLighter')==1
    return source.replace('// CargoLighter',vehicle)

def interior(unit):
    island=author("dockside-23","public.inl","53a7e8bfbef649b5013697e075b7239ba035e99cd1209d450be21a7288b86314")
    # Metal, glassware, plastic and upholstery need independent finishes.
    island+="""
static void seathouse(Metal& M,bool desk){
    publicIsland(M,desk,false);
    publicIslandCloth(M,desk,Porcelain,Glass);
}
"""
    truck=author("reserved-21","tram.inl","7e31b0e68d13ccb4b6ea7d2415af7fe75c2e3567e64731b74b6e2612498823cd")
    # The tank travels independently only when picked up at a terminal.
    assert truck.count("if(p.Cargo&&!payload)continue;")==1
    truck=truck.replace("bool payload){","int section){").replace(
        "if(p.Cargo&&!payload)continue;","if(section!=int(p.Cargo))continue;")
    hoist=author("reserved-21","spreader.inl","f62a2601d0affc5bfb6616dfd67f055aa3b0b36fedb2e84973d264a06008134f")
    # The lift has no independent pin state. Omit four fixed lock flags.
    assert hoist.count("if(p.Part!=part)continue;")==1 and '13440,96,9648,48,1' in hoist
    hoist=hoist.replace("if(p.Part!=part)continue;","if(p.Part!=part||p.Vert0==13440)continue;")
    return unit("promenade.inl")+"\n"+island+"\n"+truck+"\n"+hoist
