"""Build the selected folded shelf A in ship centimetres, reusing the live log artwork."""
from pathlib import Path
import sys, json
from math import sin, cos, pi
from importlib import reload
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import sliding_fronts as geo
import berth_books as books
import model as bed

OUT=geo.STUDY/"berth-shelf-fold-a"
MOVE=np.array([80.,-88.,0.])
LENS=np.array([308.,-272.7,194.7])
TARGET=np.array([216.297011,-233.424209,254.99998])
SHELF="mat_0020"
EDGE="mat_0002"

def ease(x):
    t=max(0.,min(1.,x))
    return t*t*(3.-2.*t)

def height(x):
    return 156.65+6.35*ease((x-134.)/42.)-1.28*ease((x-282.5)/5.)

def front(x):
    return -303.9-2.65*ease((x-132.)/6.)+41.35*ease((x-166.)/72.)

def make_shelf():
    part=geo.Part("part_00155")
    sections=[]
    xs=np.unique(np.r_[np.arange(96.8,332.05,2.0),[134.,138.,166.,176.,238.,282.5,287.5,332.2]])
    for x in xs:
        top=height(x)
        near=front(x)
        depth=ease((x-168.)/54.)
        hem=.93+1.15*depth
        # A single swept sheet includes its rear fixing flange, nose radius and folded hollow underside.
        yz=[(-309.04,top+1.24),(-308.73,top+1.24),(-308.73,top+.22),(-308.55,top),
            (near-.37,top),(near-.14,top-.07),(near,top-.27),(near,top-hem+.28),
            (near-.09,top-hem+.10),(near-.29,top-hem),(near-1.14,top-hem),
            (near-1.14,top-hem+.24),(near-.35,top-hem+.24),(near-.28,top-hem+.35),
            (near-.28,top-.34),(near-.40,top-.27),(-308.59,top-.27),(-308.86,top-.18),
            (-309.04,top+.03)]
        sections.append([(float(x),y,z) for y,z in yz])
    rings=[part.loop(section) for section in sections]
    for a,b in zip(rings,rings[1:]):
        for j in range(len(a)):
            k=(j+1)%len(a)
            part.face([a[j],a[k],b[k],b[j]],EDGE if j in (5,6,7,8) else SHELF)
    part.face(rings[0][::-1],SHELF)
    part.face(rings[-1],SHELF)
    return part.object()

def guard():
    part=geo.Part("part_01311")
    pts=[(194.,front(194.)-1.4,163.0),(194.,front(194.)-1.4,164.7)]
    # A continuous bent rod follows the front of the shelf; the two ends return into the tray.
    for x in np.linspace(194.2,201.,15):
        t=(x-194.)/7.
        pts.append((x,front(x)-1.4,164.7+5.30*(1-(1-t)**2)**.5))
    for x in np.linspace(201.4,283.7,50):
        pts.append((x,front(x)-1.4,170.+.28*ease((x-204.)/70.)))
    for a in np.linspace(0,pi/2,10)[1:]:
        pts.append((283.7+2.1*sin(a),front(284.)-1.4,170.28-2.1*(1-cos(a))))
    pts.extend([(285.8,front(284.)-1.4,164.15),(285.8,front(284.)-1.4,height(285.8)-.08)])
    pts=np.asarray(pts)
    rings=[]
    for i,p in enumerate(pts):
        tangent=pts[min(len(pts)-1,i+1)]-pts[max(i-1,0)]
        tangent/=np.linalg.norm(tangent)
        across=np.cross(tangent,[0.,1.,0.])
        across/=np.linalg.norm(across)
        other=np.cross(tangent,across)
        rings.append([tuple(p+.56*(across*cos(a)+other*sin(a))) for a in np.arange(12)*2*pi/12.])
    part.loft(rings,geo.rows["part_01311"]["slots"][0],False,True)
    return part.object()

def offset(obj,delta):
    vector=np.array(delta)*geo.MIRROR
    for v in obj.data.vertices:
        v.co=np.array(v.co)+vector
    obj.data.update()
    return obj

def terminal():
    old,bezel=books.terminal({"lens":[228.,-184.7,194.7],"centre":TARGET})
    bpy.data.objects.remove(old,do_unlink=True)
    offset(bezel,MOVE)
    shell="mat_0247"
    part=geo.Part("part_02638")
    books.profile_y(part,[
        ((287.65,332.35,162.9,189.55),1.34,-269.02),
        ((287.34,332.66,162.6,189.82),1.55,-269.48),
        ((287.4,332.6,162.65,189.74),1.62,-271.47),
        ((288.22,331.78,163.3,189.05),1.66,-274.60),
        ((289.21,330.79,164.23,188.15),1.36,-275.08)],shell)
    # Only the far side returns into the lining; the shelf top itself forms the bottom web.
    shape=[(-308.74,162.1),(-308.74,168.7),(-308.46,169.22),(-292.,172.65),
           (-282.1,179.65),(-275.14,187.67),(-274.23,187.99),(-273.75,187.35),
           (-273.75,163.64),(-275.06,162.96),(-278.26,161.79),(-307.9,161.79)]
    part.loft([[(x,y,z) for y,z in shape] for x in (330.08,330.99)],shell,False,True)
    part.slab((303.55,312.15,188.85,193.17),-269.5,-275.55,.6,.25,shell)
    axis=TARGET-LENS
    axis/=np.linalg.norm(axis)
    books.optical_ring(part,LENS,axis,[(-3.,2.03),(-2.5,2.21),(-.23,2.05),(.12,1.78),(.12,1.35),(-.10,1.32)],
            ["mat_0000","mat_0000",shell,"mat_0000","mat_0000"])
    books.optical_ring(part,LENS,axis,[(-.155,1.29),(-.06,1.29),(0.,.98)],["mat_0256","mat_0256"])
    return part.object(),bezel

def original_shifted(name):
    row=geo.rows[name]
    # Parsing resets the FBX parser's per-file endian/record configuration.
    src,_=reload(bed.fbx2json).parse(str(geo.LAB/"SourceData/FBX"/row["fbx"]),use_namedtuple=True)
    things=next(x for x in src.elems if x.id==b'Objects')
    gt=next(x for x in things.elems if x.id==b'Geometry' and x.props[1].split(b'\0')[0]==name.encode())
    vals={e.id:e.props[0] for e in gt.elems if e.id in (b'Vertices',b'PolygonVertexIndex')}
    pos=np.asarray(vals[b'Vertices']).reshape(-1,3)*100+(np.array(row["origin"])+MOVE)*geo.MIRROR
    ix=np.array(vals[b'PolygonVertexIndex'])
    assert (ix[2::3]<0).all() and (ix[0::3]>=0).all()
    tris=np.where(ix<0,-ix-1,ix).reshape(-1,3)
    me=bpy.data.meshes.new(name)
    me.from_pydata(pos.tolist(),[],tris.tolist())
    me.update()
    for m in row["slots"]:
        me.materials.append(geo.material(m))
    quantities=[(e,{child.id:child.props[0] for child in e.elems if child.props}) for e in gt.elems if e.id in (b'LayerElementUV',b'LayerElementNormal')]
    for e,data in quantities:
        if e.id==b'LayerElementUV':
            uv=me.uv_layers.new(name=data.get(b'Name',b'UVMap').decode())
            values=np.asarray(data[b'UV']).reshape(-1,2)
            order=np.asarray(data.get(b'UVIndex',np.arange(len(me.loops))))
            uv.uv.foreach_set("vector",values[order].flatten())
        else:
            values=np.asarray(data[b'Normals']).reshape(-1,3)
            order=np.asarray(data.get(b'NormalsIndex',np.arange(len(me.loops))))
            me.normals_split_custom_set(values[order].tolist())
    assert len(me.uv_layers)==2,(name,len(me.uv_layers))
    obj=bpy.data.objects.new(name,me)
    bpy.context.scene.collection.objects.link(obj)
    return obj

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    labels=json.loads((geo.LAB/'SourceData/import-manifest.json').read_bytes())['labels']
    geo.rows.update({r['id']:r for r in labels if r['id']=='text_part_02642'})
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    objects=[make_shelf(),guard()]
    manuals=[offset(books.book(b,i),[-14.,0.,-23.69]) for i,b in enumerate(books.BOOKS)]
    objects+=manuals+list(terminal())+[original_shifted("part_02640"),original_shifted("text_part_02642")]
    output=OUT/"K01-Berth-Fold-A.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(output))
    geo.OUT=OUT
    assets=geo.export(objects)
    for name,row in assets.items():
        row["sha256"]=geo.digest(OUT/"fbx"/(Path(row["asset"]).name+".fbx"))
    report=dict(assets=assets,blendSha256=geo.digest(output),newLensCm=LENS.tolist(),newScreenOffsetCm=MOVE.tolist(),
         ceilingTargetCm=TARGET.tolist(),lensAxis=((TARGET-LENS)/np.linalg.norm(TARGET-LENS)).tolist(),
         bookShelfTopCm=163.,bookBottomCm=163.016,bookOffsetCm=[-14.,0.,-23.69],
         testOnly=True,desktopInstalled=False)
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("Folded shelf:",[(k,v["triangles"]) for k,v in assets.items()],flush=True)

if __name__=="__main__": main()

