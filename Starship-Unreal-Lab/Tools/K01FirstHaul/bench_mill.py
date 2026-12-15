"""Interference and metalworking operations. Offline dependency:
python -m pip install --no-deps --only-binary=:all: --target Automation/Work/firsthaul-mill-355 manifold3d==3.5.5
The isolated client and its source/pack checks do not import this module.
"""
import sys
from pathlib import Path
import numpy as np
from collections import OrderedDict
from boarding_press import upright
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'Automation/Work/firsthaul-mill-355'))
from manifold3d import Manifold as M,Mesh64,Error
def solid(t):
    points,indices=np.unique(t.reshape(-1,3),axis=0,return_inverse=True)
    return M(Mesh64(np.ascontiguousarray(points,dtype=np.float64),np.ascontiguousarray(indices.reshape(-1,3),dtype=np.uint64)))
def faces(m):
    assert m.status()==Error.NoError and m.volume()>0
    a=m.to_mesh64()
    return a.vert_properties[a.tri_verts]
def measure(sets):
    tags=list(sets)
    bounds=np.array([v.bounding_box() for v in sets.values()])
    pairs=[]
    for i,key in enumerate(tags):
        b=bounds[i]
        if min(b[3:]-b[:3])<=0:raise ValueError(key)
        share=np.minimum(b[3:],bounds[:,3:])-np.maximum(b[:3],bounds[:,:3])
        for j in np.flatnonzero((share.min(axis=1)>.0003)&(np.arange(len(tags))>i)):
            v=sets[key]^sets[tags[j]]
            assert v.status()==Error.NoError,(key,tags[j])
            if abs(v.volume())>.0005:pairs.append([key,tags[j],round(v.volume(),5)])
    return pairs
def initial(groups):
    sets=OrderedDict()
    for zone,group in groups.items():
        for full,mat,t in group:
            key=full.split(' | ')[-1] if full.startswith('AH') else full
            assert key not in sets,key
            shaped=solid(np.round(upright(t.astype(float))[0],4))
            assert shaped.status()==Error.NoError and shaped.volume()>0,(key,shaped.status())
            sets[key]=shaped
    return sets
def cube(lo,hi):
    d=np.array(hi)-lo
    assert d.min()>.001,(lo,hi)
    return M.cube(d).translate(tuple(lo))
def build(S):
    import re
    def cut(tag,tool):
        body=S[tag]
        v=body-tool
        assert v.status()==Error.NoError and not v.is_empty(),tag
        S[tag]=v
    for name in list(S):
        if re.fullmatch('bin r[12]c[123]',name):
            # Drawn bins: a real mouth, 5 mm wall and a removable base liner.
            body=S[name]
            x,y,z,X,Y,Z=body.bounding_box()
            inner=cube([x+.48,y+.48,z+.53],[X-.48,Y-.48,Z+1])
            # Follow the diagonal bottom return of the bin.
            heel=M.hull_points(np.array([[u,v,w] for u,w in
                [(X-.48,z+6.13),(X-.48,z+.1),(X-3.495,z+.1)] for v in [y-1,Y+1]]))
            cut(name,inner-heel)
            S[name+' mouth']=cube([x+.52,y+.52,z+.53],[X-3.48,Y-.52,z+.83])
        elif re.fullmatch('drawer [1234] finger slot',name):
            x,y,z,X,Y,Z=S[name].bounding_box()
            cut('drawer cassette',cube([x,y,z],[X+1,Y,Z]))
            # Folded grip beneath the upper edge with room for fingertips.
            cut(name,cube([x+.32,y+.48,z+.26],[X+1,Y-.48,Z-.36]))
        elif name.endswith(('vent cavity','louvre cavity')):
            upper=name=='head vent cavity'
            front='head carcass' if upper else 'power bay door'
            x,y,z,X,Y,Z=S[name].bounding_box()
            rear=x-3.65
            well=cube([rear,y,z],[X+1,Y,Z])
            cut(front,well)
            if not upper:cut('power cassette',well)
            S[name]=cube([rear,y,z],[X,Y,Z])-cube([rear+.29,y+.3,z+.3],[X+1,Y-.3,Z-.2])
        elif name=='locker base carcass':
            # Both recessed catches clear the interior. Keep a solid centre mullion.
            for i in (1,2):
                _,y,z,_,Y,Z=S['locker door '+str(i)].bounding_box()
                cut(name,cube([-967,y+.8,z+1.15],[-938,Y-.8,Z-1.12]))
        elif name.startswith('leg foot plate') or name=='locker plinth':
            S[name]=S[name].trim_by_plane((0,0,1),1.65)
        elif name=='ident plate':S[name]=S[name].translate((0,0,.51))
        elif name.startswith('canister ') and name.endswith(' band'):
            cut(name,S[name[:-5]])
        elif re.fullmatch('spares case lid seam 0[12]',name):
            cut(name,S['spares case '+name[-2:]])
        elif name=='rack back':
            cut(name,S['rack cheek 01']+S['rack cheek 02'])
        elif name=='knee back':cut(name,S['wall ledger'])
        elif name=='vise slide':
            cut('vise moving jaw',S[name])
            cut(name,S['vise screw'])
        elif name=='vise screw':cut(name,S['vise handle'])
        elif name=='bus riser':
            cut(name,S['bus riser elbow'])
            cut('bus riser flange',S[name]+cube([-964,-12,225.9],[-950,12,227.3]))
        elif name=='test lead coil':
            cut('lead tie',S[name])
            for i in ('01','02'):cut('lead plug '+i,S[name])
        elif name=='work light body':
            cut('work light grip band',S[name])
    # Only these interfaces have a machining allowance. An unexpected
    # intersection aborts the build; never shrink a whole group to pass.
    seats=[
        ('conduit saddle base','conduit saddle strap'),
        ('conduit saddle strap','conduit to distribution cabinet'),
        ('head carcass','conduit to distribution cabinet'),
        ('conduit gland','conduit to distribution cabinet'),
        ('corner panel','drop conduit'),
        ('head carcass','breaker guard'),
        ('head carcass','breaker field'),
        ('locker base carcass','locker door gap'),
        ('rack cheek','rack bracket'),
        ('rack back','case strap hinge'),
        ('spares case lid seam','case strap'),
        ('tool board panel','tool board edge'),
        ('tool board panel','tool board cap'),
        ('breaker bar clip','breaker bar'),
        ('mat corner clip','wear mat'),
        ('locker door [12]$','locker door [12] hinge'),
        ('case strap 0[12]$','case strap hinge'),
        ('case catch','case strap 0[12]$'),
        ('canister [123] clamp latch','canister [123] clamp$'),
        ('canister [123] clamp latch','canister [123] clamp post'),
    ]
    for a,b,vol in measure(S):
        aa,bb=a.split(' | ')[-1],b.split(' | ')[-1]
        for receiver,stock in seats:
            if re.match(receiver,aa) and re.match(stock,bb):
                cut(a,S[b]);break
            if re.match(stock,aa) and re.match(receiver,bb):
                cut(b,S[a]);break
        else:raise ValueError(('unplanned interference',a,b,vol))
    left=measure(S)
    if left:raise ValueError(('interference after milling',left))
    return S
def outfit(S):
    from bench_folds import tube
    add={}
    def insert(label,finish,m):
        assert label not in S and m.status()==Error.NoError and m.volume()>.001,label
        S[label]=m;add[label]=finish
    def cylinder(a,b,r,axis,at,segments=24,R=None):
        h=M.cylinder(b-a,r,r if R is None else R,segments)
        p=list(at);p[axis]=a
        return h.rotate(((0,90,0),(-90,0,0),(0,0,0))[axis]).translate(p)
    # A wound service lead is kept by the bottom tie. Its rubber tails
    # follow a constant-radius bend into the strain relief on each plug.
    for n,s in enumerate((-1,1),1):
        name=f'lead plug {n:02}'
        x,y=-960.8,-62.+s*5.45
        p=(x,y,0)
        a=np.linspace(0,1,20)
        path=np.array([[x,-62.+s*(.64+4.81*(u*u*(3.-2.*u))),125.72-u*6.7] for u in a])
        lead=solid(upright(tube(path,[1.,0.,0.],.34,12))[0])
        # Socketed tail terminates on the undersurface of the tie.
        lead=lead.trim_by_plane((0.,0.,-1.),-125.60).trim_by_plane((0.,0.,1.),119.12)
        insert(f'test tail {n}','mat_0027',lead)
        insert(f'flex boot {n}','mat_0233',cylinder(117.05,119.12,.74,2,p,16,.46))
        S[name]=cylinder(113.25,117.05,1.14,2,p,20)
        insert(f'polarity {n}','amber' if n==1 else 'graphite',cylinder(112.4,113.25,1.19,2,p))
        insert(f'plug ferrule {n}','mat_0238',cylinder(111.57,112.4,.76,2,p))
        insert(f'plug tip {n}','mat_0012',cylinder(110.37,111.57,.39,2,p,16))
    # Symmetric, keyed two-terminal quick sockets in the DC rail.
    for n in range(1,5):
        y=-100.+20*n
        pos=(0,y,103.5)
        seat=cylinder(-965.56,-962.9,1.47,0,pos)
        S['power rail']-=seat
        key=f'power rail socket {n:02}'
        S[key]=cylinder(-963.8,-963.43,2.03,0,pos,32,1.89)-seat
        mount=cylinder(-965.56,-963.91,1.47,0,pos)
        for dx in (-.59,.59):
            axis=(0,y+dx,103.5)
            mount-=cylinder(-965.7,-963.8,.36,0,axis,16)
            insert(f'flush pin {n} {dx}','mat_0012',cylinder(-965.56,-964.32,.26,0,axis,14))
        insert(f'outlet core {n}','mat_0027',mount)
    # The handle must pass through the hub with a stop at both ends.
    centre=(-936.2,0.,96.2)
    S['vise handle']=cylinder(-94.1,-76.7,.48,1,centre)
    S['vise screw']=cylinder(-940.5,-937.36,.96,0,(0,-84,96.2))
    hub=cylinder(-937.36,-935.04,1.46,0,(0,-84,96.2),32)
    hub-=cylinder(-95.,-72.,.48,1,centre)
    insert('slide hub','mat_0081',hub)
    for i,(y,Y)in enumerate([(-95.55,-94.1),(-76.7,-75.25)]):
        insert(f'keeper {i}','mat_0233',cylinder(y,Y,.98,1,centre))
    # Jaw inserts protect the blue casting. Recessed fasteners enter from
    # the work face and lie behind the plane that actually touches the part.
    for n,x in enumerate((-950.,-946.4),1):
        id=f'vise jaw plate {n:02}'
        for j,y in enumerate((-89.,-79.)):
            p=(0.,y,103.55)
            S[id]-=cylinder(x-.1,x+.51,.58,0,p)
            head=cylinder(x if n==1 else x+.07,x+.33 if n==1 else x+.40,.58,0,p)
            head-=cylinder(x+.17 if n==1 else x-.01,x+.47 if n==1 else x+.23,.27,0,p,6)
            insert(f'jaw countersink {n} {j}','mat_0233',head)
    return add

def machine(groups):
    S=initial(groups)
    added=outfit(S)
    cooked=build(S)
    result={}
    for zone,group in groups.items():
        out=[]
        for name,mat,_ in group:
            key=name.split(' | ')[-1] if name.startswith('AH') else name
            shape=cooked[key].simplify(.0008)
            t=faces(shape)
            out.append((name,mat,t))
        if zone=='tool board starboard':
            for k,mat in added.items():out.append(('HAUL | bench | '+k,mat,faces(cooked[k].simplify(.0008))))
        result[zone]=out
    return result

if __name__=='__main__':
    from bench_press import parts
    groups,_,_=parts()
    sets=initial(groups)
    pairs=measure(sets)
    print('pairs',len(pairs))
    cooked=machine(groups)
    print("triangles",sum(len(t) for batch in cooked.values() for _,_,t in batch))
