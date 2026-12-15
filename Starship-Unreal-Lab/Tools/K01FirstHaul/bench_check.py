"""Export both Meadow approaches from the same fixtures as the client."""
from lookout import (HERE,SITE,CACHE,OUT,data,pbr,pos,File,package,write,tag,js,library,SLOTS,lib)
from orbit_verify import compile_dump,cpp,cut,extent
from darkroom import source_set
from flux import body
import io,sys,struct,json,math,numpy as np
def unit(n):return (HERE/n).read_text('utf8')

from seedwalk import growing_parts
def tray_clearance(deck,harvest,heads=None):
    # Recover the floor from the actual slats, not from a copy of the
    # placement code. The lower face of a second nested crate is 250 mm
    # above the first base at the feet. The transfer lines need both grabs.
    delta=deck.max(1)-deck.min(1)
    floors=deck[(delta[:,2]<2.e-5)&(delta[:,0]>.361)&(delta[:,0]<.371)&
                (delta[:,1]>.563)&(delta[:,1]<.572)]
    plants=harvest.reshape(-1,3)
    cuts=np.flatnonzero(np.diff(np.sort(plants[:,1]))>.25)
    assert len(cuts)==3,'missing packed carrier'
    counts=[]
    for sample in np.split(plants[np.argsort(plants[:,1])],cuts+1):
        lo,hi=sample.min(0),sample.max(0)
        lower,upper=floors.min(1),floors.max(1)
        center=.5*(lower+upper)
        near=center[(np.abs(center[:,2]-lo[2])<.0001)&
                    (np.abs(center[:,:2]-(lo+hi)[:2]*.5).max(1)<.04)]
        assert len(near)>=2,'stalks not seated on crate floor'
        foot=near.mean(0)
        assert np.max(abs(near-foot))<.00003,'ambiguous carrier'
        extent=np.max(abs(sample[:,:2]-foot[:2]),0)
        margin=np.array([.17,.27])-extent
        assert margin.min()>.005 and hi[2]-foot[2]<.25-.042,('crate interference',lo,hi,foot)
        if heads is None:
            # Count distinct stem end caps at the floor on both files, not leaves
            # crossing a particular height in the rest of the bed.
            base=sample[np.abs(sample[:,2]-foot[2])<.00005,:2]
            for x in (-1.,1.):
                for y in (-1.,0.,1.):
                    assert (np.linalg.norm(base-foot[:2]-[x*.08,y*.17],axis=1)<.03).sum()>6,'empty place'
        else:
            # Cut crowns lie on their sides. Recover the six actual loads by
            # vertex range. Every crown (not just one vertex per crate) must
            # bear on the floor with nothing below it, within 0.05 mm.
            centers=heads.mean(axis=1)
            here=heads[(abs(centers[:,1]-foot[1])<.27)&(abs(centers[:,0]-foot[0])<.17)]
            assert len(here)==6 and here.size==sample.size,('cut heads',foot,len(here))
            gaps=here[:,:,2].min(axis=1)-foot[2]
            assert (gaps>=0).all() and (gaps<=.00005).all(),('untethered produce',foot,gaps)
            for x in (-1.,1.):
                for y in (-1.,0.,1.):
                    # Check that each pocket contains exactly one head.
                    delta=abs(here.mean(axis=1)[:,:2]-foot[:2]-[x*.08,y*.17])
                    assert np.count_nonzero((delta[:,0]<.08)&(delta[:,1]<.085))==1,('vacant pocket',foot,delta)
        counts.append(np.round(np.r_[margin,foot[2]+.25-.042-hi[2]]*1000,2).tolist())
    print('Transfer: 4 trays, clearance at sides, ends and stacking plane (mm)',counts)

def chamber_source(cupped=True):
    s=body(source_set('crossing160'))
    s=s[:s.index('struct ShipmentArm')]+s[s.index('struct Keel : OrbitPier'):]
    # Keep the same frame definitions as the current assembly, including
    # the cut through the slab for the live production hall.
    first=s.index('struct RangePort : Crown')
    last=s.index('struct GrainLock:Crown',first)
    s=s[:first]+unit('fields.inl')+'\n'+s[last:]
    s+=unit('promenade.inl').split('    void stairs(')[0]+'};\n'+growing_parts(unit,transfer=True,cupped=cupped)
    return s

def aisle_lights():
    # Assemble only the lighting portion of the room from its own generator.
    # Tag the biological circuit separately from the always-powered walk.
    s=unit('seedroom.inl')
    p=s.index('    for(double x:{-51.4,')
    q=s.index('    return Owner.FarmNotice',p)
    lamps=s[p:q]
    old='Owner.GrowCircuit.Add(houseLamp(Owner,Room,source,target,66.,range));'
    assert lamps.count(old)==1
    lamps=lamps.replace(old,'fixture(source,target,66.,range,2);').replace('houseLamp(Owner,Room,','fixture(')
    assert 'Owner' not in lamps
    return """
    {
        using A=Harvest;
        constexpr double y=A::p,f=A::f;
        auto fixture=[](V3 source,V3 target,double cd,double range,int kind=0){
            const double spot[]={source.Y,source.Z,-source.X,target.Y,target.Z,-target.X,cd,range,double(kind)};
            number(1);block(spot,sizeof(spot));
        };
    """+lamps+"""
        number(0);
    }
"""

def geometry(*,cupped=True,lights=None):
    s=chamber_source(cupped)
    s+=unit('lookout_dump.inl').split('static void build()')[0]+"""
int main(){
    if(fopen_s(&rows,"scan.bin","wb")!=0)return 1;
"""+(aisle_lights() if lights is not None else '')+"""
    {Metal m,pack;Harvest a(m),b(pack);a.Picking=&b;
     a.install();a.grate();wire("wetdeck",m);wire("picking",pack);}
    {Metal m;Harvest a(m);a.living();wire("lettuce",m);}
    {Metal m;Harvest a(m);a.replaceable(0);wire("sealed",m);}
    {Metal m;Harvest a(m);a.replaceable(1);wire("installing",m);}
    {Metal m;Harvest a(m);a.replaceable(2);wire("running",m);}
    number(0);
    Harvest::bodies([](V3 c,V3 half){
        double q[]={c.X,c.Y,c.Z,half.X,half.Y,half.Z};
        fwrite(q,sizeof(double),6,rows);
    });
    return fclose(rows);
}"""
    stamp=tag(s,cpp())
    form=io.BytesIO(compile_dump(s,seconds=128))
    def u():return struct.unpack('<I',form.read(4))[0]
    if lights is not None:
        while u():
            row=struct.unpack('<9d',form.read(72))
            lights.append([row[:3],row[3:6],row[6:]])
        assert len(lights)>50 and {c[-1] for a,b,c in lights}=={0.,1.,2.}
    nodes={};soups={}
    while n:=u():
        name=form.read(n).decode()
        nodes[name]=parts=[]
        tri=[]
        for k in range(9):
            nv,ni=u(),u()
            v=np.frombuffer(form.read(32*nv),'<f4').reshape(-1,8);idx=np.frombuffer(form.read(4*ni),'<u4')
            if ni:
                assert ni%3==0 and idx.max()<nv and np.isfinite(v).all()
                assert np.linalg.norm(v[:,3:6],axis=1).min()>.999,(name,k,'invalid vertex normal')
                parts.append((k,v,idx))
                world=v[:,[2,0,1]].astype(float);world[:,0]*=-1.
                tri.append(world[idx].reshape(-1,3,3))
        if name=='picking' and cupped:
            # Each packed head draws the same topology in each section.
            # Read them back after pressure/rotation in the shipping source.
            assert sum(map(len,tri))==24*(60+14*15*8*2)
            assert all(len(section)%24==0 for section in tri)
            heads=np.concatenate([a.reshape(24,-1,3) for a in tri],axis=1)
        a=soups[name]=np.concatenate(tri)
        ar=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)*.5
        assert ar.min()>=1e-7,(name,float(ar.min()),a[ar.argmin()])
        print(name,len(a),extent(a),int((ar<1e-7).sum()))
    volumes=np.frombuffer(form.read(),'<f8').reshape(-1,6)
    for name,arr in soups.items():
        for label,mn,mx in [('neck',(-78.93,-11.85,-1.49),(-49.01,-10.95,.51)),
                ('spine',(-74.95,-165.45,-1.48),(-74.05,-11.4,.51)),
                ('wet',(-74.5,-165.45,-1.48),(26.71,-164.55,.51))]:
            xx=arr[cut(arr,mn,mx)]
            if len(xx):raise ValueError(('obstruction',name,label,len(xx),extent(xx),xx[0].mean(0)))
        for h,n in [(1.,3),(-1.,5)]:
            x=9.-(8-n-.5)*81.5/11.
            y=-165.+h*5.07
            lift=x-h*81.5/11.
            rail=-165.+h*3.071
            for q,a,b,c,d in [('lift',min(lift,x)-.39,rail-.375,max(lift,x)+.39,rail+.375),('entry',x-.47,min(y,-165.)-.346,x+.47,max(y,-165.)+.346),
                           ('turn',x-3.11,y-.336,x+3.11,y+.336)]:
                xx=arr[cut(arr,(a,b,-1.509),(c,d,.379))]
                if len(xx):raise ValueError(('footbridge',h,q,name,len(xx),extent(xx),xx[0].mean(0)))
    tray_clearance(soups['wetdeck'],soups['picking'],heads if cupped else None)
    print(len(volumes),'bodies')
    return stamp,nodes,volumes


def proof(volumes,checker):
    # Character radius / standing half-height in WayfarerCharacter.cpp = 32 / 89 cm.
    floors=[];walls=[]
    for i,v in enumerate(volumes):
        lo,hi=v[:3]-v[3:],v[:3]+v[3:]
        if hi[2]<-1.54:
            floors.append(dict(id='floor'+str(i),min_xy=lo[:2].tolist(),max_xy=hi[:2].tolist(),z=float(hi[2])))
        else:walls.append(dict(id='wall'+str(i),min=lo.tolist(),max=hi.tolist()))
    def check(route,open_at):
        gates=[]
        for i,x in enumerate((-56.1,-62.25)):
            gates.append(dict(id='slide'+str(i),slide_axis='y',slide_stroke=.99,open_fraction=float(i==open_at),
                           leaves=[dict(min=[x-.084,-11.4+.472*j-.473,-1.566],max=[x+.084,-11.4+.472*j+.473,1.046]) for j in (-1,1)]))
        return checker(route,.32,1.78,walls,floors,gates)
    path=[(-50.,-11.4,-1.56),(-59.,-11.4,-1.56),(-74.5,-11.4,-1.56),(-74.5,-165.,-1.56),(26.4,-165.,-1.56)]
    scans=[]
    for i,route in enumerate((path[:2],path[1:])):
        opened=check(route,i);closed=check(route,None)
        assert opened['passed'] and not closed['passed'] and any(f['kind']=='door' for f in closed['collisions']),str((opened['collisions'],opened['support_gaps']))[:720]
        scans.append(dict(open={k:opened[k] for k in ('passed','segment_count','min_left_clearance_m','min_right_clearance_m')},closed_hits=closed['collisions']))
    for h,n in [(1.,3),(-1.,5)]:
        x=9.-(8-n-.5)*81.5/11.
        y=-165.+h*5.07
        # Walk to both limits of the new inspection landing, then return.
        tour=[(x,-165.,-1.56),(x,y,-1.56),(x-2.776,y,-1.56),
            (x+2.776,y,-1.56),(x,y,-1.56),(x,-165.,-1.56)]
        lift=x-h*81.5/11.
        rail=-165.+h*3.071
        tour.extend([(x,rail,-1.56),(lift,rail,-1.56),(lift-h*1.271,rail,-1.56),
            (x,rail,-1.56),(x,-165.,-1.56)])
        result=check(tour,None)
        assert result['passed'],(result['collisions'][:2],result['support_gaps'][:2])
        scans.append({k:result[k] for k in ('passed','segment_count','min_left_clearance_m','min_right_clearance_m')})
    print(scans)
    write(OUT/'lookout'/'crop-walk.json',js(dict(route=path,scans=scans,radius=.32,height=1.78,source='seedbeds.inl',count=len(volumes))))

if __name__=='__main__':
    stamp,nodes,volumes=geometry()
    if '--gemini' in sys.argv:
        from pathlib import Path
        import hashlib
        g=Path(__file__).resolve().parents[3]/'交付包/Antigravity-逐光美术/K01-FIRSTHAUL-HARVEST-CLEAR'
        assert hashlib.sha256((g/'harvest_clear_checks.py').read_bytes()).hexdigest()=='a3de9d41e479476225d0cec54f9b95c55016d9c2c12ec66d09e389a9813519e6'
        sys.path.insert(0,str(g))
        from harvest_clear_checks import check_greenhouse_walk_route
        proof(volumes,check_greenhouse_walk_route)
