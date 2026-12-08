"""Author one replaceable bridge cassette in metres. No project imports or installs."""
import hashlib
import json
import math
import struct
from pathlib import Path

import numpy as np


LAB = Path(__file__).resolve().parents[2]
OUT = LAB / 'Automation/Evidence/BridgeTreadArt'
HALF = .996
WIDTH = .85
triangles = []
material = []


def face(a, b, c, slot=0):
    triangles.append([a, b, c])
    material.append(slot)


def band(outside, inside, slot=0):
    for i in range(len(outside)):
        j = (i + 1) % len(outside)
        face(outside[i], outside[j], inside[j], slot)
        face(outside[i], inside[j], inside[i], slot)


def rect(x0, x1, y0, y1, z):
    return [(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)]


def flat(x0, x1, y0, y1):
    a,b,c,d = rect(x0,x1,y0,y1,0)
    face(a,b,c)
    face(a,c,d)


def pocket(x0, x1, y0, y1, kind, tilt=0):
    # Include the four rectangle corners so adjacent top faces meet exactly.
    cx,cy = (x0+x1)/2, (y0+y1)/2
    hw,hh = (x1-x0)/2,(y1-y0)/2
    if kind == 'press':
        contour = [(-.030,-.23),(-.018,-.254),(.018,-.254),(.030,-.23),
                   (.030,.23),(.018,.254),(-.018,.254),(-.030,.23)]
    else:
        contour = [(.030*math.cos(i*math.pi/4),.030*math.sin(i*math.pi/4)) for i in range(8)]
    co,si = math.cos(tilt), math.sin(tilt)
    polygon = np.array([(co*x-si*y,si*x+co*y) for x,y in contour])
    angles = {round(math.atan2(y,x),10) for x,y in polygon}
    angles.update(round(math.atan2(y,x),10) for x in (-hw,hw) for y in (-hh,hh))
    outer, lip, bottom = [],[],[]
    for angle in sorted(angles):
        dx,dy = math.cos(angle),math.sin(angle)
        edge = min(hw/max(abs(dx),1e-12),hh/max(abs(dy),1e-12))
        outer.append((cx+dx*edge,cy+dy*edge,0))
        hits = []
        for a,b in zip(polygon,np.roll(polygon,-1,axis=0)):
            ex,ey = b-a
            den = dx*ey-dy*ex
            if abs(den)<1e-12: continue
            r = (a[0]*ey-a[1]*ex)/den
            t = (a[0]*dy-a[1]*dx)/den
            if r>0 and -1e-7<=t<=1+1e-7: hits.append(r)
        r = min(hits)
        lip.append((cx+dx*r,cy+dy*r,0))
        inset = .72 if kind=='press' else .86
        bottom.append((cx+dx*r*inset,cy+dy*r*inset,-(.021 if kind=='press' else .012)))
    band(outer,lip)
    band(lip,bottom,0)
    for i,p in enumerate(bottom):
        face(p,bottom[(i+1)%len(bottom)],(cx,cy,p[2]),1)
    if kind == 'bolt':
        # The hex head sits on the seat with its top just below the walking plane.
        hexagon = [(cx+.019*math.cos(i*math.pi/3),cy+.019*math.sin(i*math.pi/3)) for i in range(6)]
        lower = [(x,y,-.012) for x,y in hexagon]
        upper = [(cx+(x-cx)*.92,cy+(y-cy)*.92,-.002) for x,y in hexagon]
        band(lower,upper)
        for i,p in enumerate(upper): face(p,upper[(i+1)%6],(cx,cy,-.002))


def build():
    # All eight units fit inside the existing 16 x 1.70 x .12 m walking slab.
    xs = np.linspace(-HALF,HALF,5)
    for x0,x1 in zip(xs,xs[1:]):
        for side in (-1,1):
            y0,y1=sorted((side*.036, side*.710))
            pocket(x0,x1,y0,y1,'press',side*.42)
    flat(-HALF,HALF,-.036,.036)
    for side in (-1,1):
        y0,y1=sorted((side*.710,side*WIDTH))
        for x0,x1 in [(-HALF,-.81),(.81,HALF)]:
            pocket(x0,x1,y0,y1,'bolt')
        flat(-.81,.81,y0,y1)
    top = rect(-HALF,HALF,-WIDTH,WIDTH,0)
    rim = rect(-HALF,HALF,-WIDTH,WIDTH,-.024)
    fold = rect(-HALF+.012,HALF-.012,-WIDTH+.012,WIDTH-.012,-.035)
    base = rect(-HALF+.012,HALF-.012,-WIDTH+.012,WIDTH-.012,-.12)
    for a,b in [(rim,top),(fold,rim),(base,fold)]: band(a,b)
    a,b,c,d=base
    face(c,b,a,1)
    face(d,c,a,1)


def write_glb():
    verts=np.asarray(triangles)
    # Right-handed author XYZ (+Z up) to glTF (+Y up).
    verts=verts[:,:,[0,2,1]].copy()
    verts[:,:,2]*=-1
    raw=bytearray()
    views,accessors,primitives=[],[],[]
    def add(arr, kind, extent=False):
        arr=np.asarray(arr,dtype='<f4')
        i=len(views)
        views.append(dict(buffer=0,byteOffset=len(raw),byteLength=arr.nbytes,target=34962))
        raw.extend(arr.tobytes())
        acc=dict(bufferView=i,componentType=5126,count=len(arr),type=kind)
        if extent: acc.update(min=arr.min(axis=0).tolist(),max=arr.max(axis=0).tolist())
        accessors.append(acc)
        return i
    for slot in (0,1):
        t=verts[np.asarray(material)==slot]
        n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        lengths=np.linalg.norm(n,axis=1)
        assert min(lengths)>1e-9
        pos=add(t.reshape(-1,3),'VEC3',True)
        norm=add(np.repeat(n/lengths[:,None],3,axis=0),'VEC3')
        # Planar- or side-projected metric UVs for the two existing steel slots.
        uv=[]
        for poly,normal in zip(t,n):
            uv.extend(np.delete(poly,np.argmax(abs(normal)),axis=1))
        tex=add(uv,'VEC2')
        primitives.append(dict(attributes=dict(POSITION=pos,NORMAL=norm,TEXCOORD_0=tex),material=slot))
    doc=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0])],
        nodes=[dict(mesh=0,name='SM_MineBridge_TreadCassette')],meshes=[dict(primitives=primitives)],
        materials=[dict(name=name,pbrMetallicRoughness=dict(baseColorFactor=tint,metallicFactor=.6,roughnessFactor=.66))
                   for name,tint in [('Deck',[.26,.28,.27,1]),('Supports',[.13,.14,.14,1])]],
        buffers=[dict(byteLength=len(raw))],bufferViews=views,accessors=accessors)
    js=json.dumps(doc,separators=(',',':')).encode()
    js+=b' '*(-len(js)%4)
    glb=struct.pack('<4sII',b'glTF',2,28+len(js)+len(raw))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(raw),b'BIN\0')+raw
    p=OUT/'SM_MineBridge_TreadCassette.glb'
    p.write_bytes(glb)
    return p


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True,parents=True)
    build()
    asset=write_glb()
    pos=np.array(triangles)
    assert np.allclose(pos.min(axis=(0,1)),[-HALF,-WIDTH,-.12])
    assert np.allclose(pos.max(axis=(0,1)),[HALF,WIDTH,0])
    layout=dict(asset=asset.name,sha256=hashlib.sha256(asset.read_bytes()).hexdigest(),trianglesPerUnit=len(triangles),
       placementsSiteMetres=[[x,-87,27.25] for x in range(78,93,2)],yawDegrees=0,
       replaces='Only the one 16 m central walking slab of BinBridge637. Keep both end ramps, feet, girders and all rails.',
       slots={'Deck':'MI_mat_0238','Supports':'MI_mat_0237'},instanceSpacingM=2,edgeGapM=.008,
       collision='Visual only; retain the original walking collision.',installed=False)
    (OUT/'layout.json').write_text(json.dumps(layout,indent=2),encoding='utf8')
    print(asset, len(triangles))
