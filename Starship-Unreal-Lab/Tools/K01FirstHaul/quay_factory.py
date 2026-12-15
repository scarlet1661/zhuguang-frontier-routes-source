"""Actual fabrication stock for both the auxiliary slips and the transfer hall.
No proxy rooms, independently scaled doors or copied author geometry.
"""
from pathlib import Path
import hashlib
import numpy as np
from cradles import author
from orbit_verify import cut

HALL='fef1bc7b74489843216829044a32ec6b2387c526307506f08652059cf313bc3d'

TENDER='19aab0799983bc0b78d0eb093360dd30f3bfd33095ba6f66a167b049b2ecef39'
# World's up is the local normal to the rail head. Maintain the tender and
# the stationary capture channels as separate nodes on one shared datum.
TRACK_ZERO=np.array([1170.,336.,-89.])
def rail_plant():
    module={'__name__':'firsthaul_tender'}
    src=author('tender-27','source/tender.py',TENDER)
    exec(compile(src,'tender-27/tender.py','exec'),module)
    rows=module['build']()
    assert len(rows)==14336
    steel=module['_Model']()
    car=module['build'].model
    # A wheel sitting on a rail is insufficient in orbit. Inboard cheeks
    # engage the return channels on the two rails. The supporting knees
    # slope towards the outboard faces. Leave their complete footprint free.
    for sx in (-1.,1.):
        def extrude(M,k,points,y0,y1):
            M.prism_y(k,[(sx*(16.-x),z) for x,z in points],y0,y1,tag='keeper')
        extrude(steel,1,[(2.7,-3.8),(5.72,-3.8),(6.57,-2.95),(6.57,-2.36),(2.7,-2.36)],-85.,85.)
        extrude(steel,2,[(5.99,-2.36),(6.57,-2.36),(6.57,.16),(5.99,.16)],-85.,85.)
        extrude(steel,4,[(4.71,-.34),(5.99,-.34),(5.99,.16),(4.91,.16),(4.71,-.04)],-85.,85.)
        for y in (-29.,29.):
            extrude(car,4,[(4.30,-1.10),(5.76,-1.10),(5.76,-.68),(4.30,-.68)],y-3.4,y+3.4)
            extrude(car,1,[(5.05,-.68),(5.70,-.68),(5.70,-.43),(5.05,-.43)],y-3.35,y+3.35)
        for y in (-76.,76.):
            # End blocks lie beyond the +/-48 m service range of the car's
            # centre. Terminate the return channel below both buffers.
            extrude(steel,5,[(4.80,.16),(6.56,.16),(6.56,.55),(4.80,.55)],y-2.,y+2.)
    # Width of the inboard opening and the lateral stop cannot be inferred
    # from the overall bounding box. Check every vertex for inward travel.
    out={}
    for name,model in (('traveller',car),('retainer',steel)):
        prims,local=cast(model.triangles())
        out[name]=(prims,local+TRACK_ZERO)
    pt=out['traveller'][1]-TRACK_ZERO
    assert abs(pt[:,:,1]).max()+48.<85.
    assert pt[:,:,2].max()<96.
    for x in (-16.,16.):
        assert not cut(pt,[x-2.699,-85.,-8.],[x+2.699,85.,-.0001]).any()
        # Positive contact with both running rails at all four feet.
        for y in (-29.,29.):
            for w in (-3.2,3.2):
                assert cut(pt,[x-1.19,y+w-.59,-.001],[x+1.19,y+w+.59,.001]).any()
        def zone(x0,x1,z0,z1):
            low,high=sorted(np.sign(x)*(16.-np.array([x0,x1])))
            return cut(pt,[low,-85.,z0],[high,85.,z1]).any()
        assert not zone(4.71,6.57,-.34,.16)
        assert not zone(5.99,6.57,-2.36,-.34)
        assert zone(5.05,5.70,-.55,-.40)
    return out

def cast(rows):
    prims=[];parts=[]
    for k in range(9):
        lot=[p for p in rows if p[0]==k]
        if not lot:continue
        verts=np.array([p for _,p,n in lot],float)
        n=np.array([n for _,p,n in lot],float)
        assert np.max(np.abs(np.linalg.norm(n,axis=-1)-1.))<1.e-5
        co=np.cross(verts[:,1]-verts[:,0],verts[:,2]-verts[:,0])
        assert (np.sum(co*n[:,0],-1)>1.e-8).all()
        parts.append(verts)
        # Coordinates are metres. Preserve metre scale on the 1.30 m tile.
        z=np.abs(n[:,:,2])>.77
        uv=np.stack([np.where(np.abs(n[:,:,0])>.77,verts[:,:,1],verts[:,:,0]),
                     np.where(z,verts[:,:,1],verts[:,:,2])],-1)/1.30
        a=np.concatenate([verts[:,:,[1,2,0]],n[:,:,[1,2,0]],uv],axis=-1).reshape(-1,8)
        a[:,[2,5]]*=-1.
        ids=np.arange(len(a),dtype='<u4').reshape(-1,3)[:,[0,2,1]].ravel()
        prims.append((k,a.astype('<f4'),ids))
    deck=np.concatenate(parts)
    assert np.isfinite(deck).all()
    return prims,deck

def hall():
    scope={'__name__':'firsthaul_hall'}
    source=author('bridge-26','source/bridge.py',HALL)
    exec(compile(source,'bridge-26/bridge.py','exec'),scope)
    rows=scope['build']()
    assert len(rows)==24672
    prims,deck=cast(rows)
    assert abs(deck[:,:,2].min()-41.)<.00001 and abs(deck[:,:,2].max()-69.)<.00001
    assert not cut(deck,[-48.,-85.995,64.001],[-12.,-72.005,68.399]).any()
    # Actual contact patches of the three cross-heads on the terminal.
    for x in [-42.,-33.,-24.]:
        assert cut(deck,[x-.2,-79.5,68.998],[x+.2,-78.5,69.002]).any()
    return prims,deck

KIT_LOT='recovery-29'
KIT='35d9127ee73134d27a73d6bf9770d80ae4d45ee60f64e0d0808c9050f596928f'

def issue_desk():
    # This point is surveyed on both sides of the gangway. Keep the wall
    # backing at x=-131 and the walking surface at 8.4 m. No pilot presence
    # or operational light is inferred from being docked.
    scope={'__name__':'firsthaul_gear'}
    src=author(KIT_LOT,'source/steward.py',KIT)
    exec(compile(src,KIT_LOT+'/steward.py','exec'),scope)
    rows=scope['build'](lit=False)
    assert len(rows)==37776 and not any(k>=7 for k,t,n in rows)
    for _,t,n in rows:
        normal=np.cross(np.subtract(t[1],t[0]),np.subtract(t[2],t[0]))
        assert min(n@normal)>0.
    prims,deck=cast(rows)
    bound=deck.reshape(-1,3)
    assert np.all(bound.min(0)>=[-2.781,-.001,-.001]) and np.all(bound.max(0)<=[2.781,.881,2.401])
    return prims,deck

def prepared():
    # The same sealed pattern gets stamped into each unassigned district.
    from sunrise import geometry
    _,n,_,_,_,_,_=geometry('crossing130',template=True)
    return dict(chamber=n['closed'],exchange=hall()[0],kit=issue_desk()[0],**{name:mesh for name,(mesh,pts) in rail_plant().items()})

def rotate(axis,a):
    return (np.eye(3)*np.cos(a)+np.cross(axis,np.eye(3))*np.sin(a)
            + np.outer(axis,axis)*(1-np.cos(a)))

def sectors(centre,axis,count):
    assert count==4 and abs(np.linalg.norm(axis)-1.)<1.e-8
    for k in range(count):
        angle=-k*2*np.pi/count
        r=rotate(axis,angle)
        assert abs(np.linalg.det(r)-1.)<1.e-10
        yield k,centre-centre@r,r,angle

def gate_checks(soups,centre,axis,groups,count):
    from interchange_check import real_faces
    v=[real_faces(groups[k]) for k in ('entryL','entryR','exitL','exitR','machining')]
    q=np.concatenate(v[-1:])
    wire=np.concatenate(v[:2])
    # Measure the two leaves on the exported pressings, including the
    # physical relief. The shutter back, not the handles, is the datum.
    pts=wire.reshape(-1,3)
    station=np.concatenate([soups[x] for x in ('yard','ways','struts','track','shore','hall','traveller','retainer')])
    locations=list(sectors(centre,axis,count))
    output=[];errors=0
    for k,origin,r,a in locations:
        # Check each bay in its actual local basis. Hold the y and z
        # clearance fixed across the ship's length; a sheared bore fails.
        def fore(t):return t@r+origin
        def back(t):return (t-origin)@r.T
        base=back(station)
        shell=soups['closed'] if k else soups['shore']
        frame=np.concatenate([base,shell]) if k else base
        pins=[];geoms=[]
        for j in range(-2,1):
            off=np.array([0.,88.*j,0.]);pins.append(fore(off+np.array([48.,0.,6.32])))
            latch=fore(pts+off)
            geoms.append(latch)
            hole=int(cut(frame,[-46.8,88.*j-11.,-.74],[46.8,88.*j+11.,11.]).sum())
            jaw=int(cut(q,[44.,-11.,-.74],[65.,11.,11.]).sum())
            # An approach ledge ending inside the portal is an obstruction.
            mouth=int(cut(frame,[55.,88.*j-11.,-.74],[142.,88.*j+11.,11.]).sum())
            blocked=int(cut(wire,[44.,-10.,1.],[54.,10.,10.]).sum())
            errors+=hole+jaw+mouth+int(not blocked)
            output.append(dict(sector=k,bay=j,centre=pins[-1].round(4).tolist(),
               sweptHits=hole,openFrameHits=jaw,mouthHits=mouth,closedFaces=blocked,
               gapToPrevious=None if j==-2 else round(float(np.linalg.norm(pins[-1]-pins[-2])),7)))
        # Absolute plane and rigid clone check using every corresponding vertex.
        delta=np.array(geoms)-np.array(pins)[:,None,:]
        maxerr=float(np.abs(delta-delta[0]).max())
        assert maxerr<.00001
        assert np.max(np.abs(np.diff(np.array(pins),axis=0)@r.T-[0.,88.,0.]))<.00001
    return dict(doors=output,errors=errors)
