"""K01 cabin 1031. Model from measured window, worktop and coaming sections in ship cm."""
from pathlib import Path
import sys,json,math
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder))
from surface1030 import load_meshes,transforms
# Share exactly the previous published loft, tube, tangent and bevel operators.
source=(folder/"model_h03.py").read_text(encoding='utf8')
exec(source.split("zone='Mess trusses'")[0].replace("K01-HAB-H02","K01-HAB-H03R2").replace("H03 | ","H05 | "))
# Original bezel parts 183..192 share a tilt of 0.12 rad. +D goes into the wall.
zone='Route repeater';support='part_00183/184/185/188/191, measured ship frame'
rot=Matrix.Rotation(-.12,3,'X')
def xyz(u,d,v):return Vector((242,286.6604227,125.0055868))+rot@Vector((u,d,v))
def pad(label,m,u,d,v,w,depth,h,r=.09):
    block(label,m,xyz(u,d,v),(w,depth,h),r,-.12)
def pivot(label,m,u,d,v,L,R,n=32):
    pin(label,m,xyz(u,d,v),xyz(u,d-L,v),R,n)
def brushed(name,u,d,v,w,t,h,r):
    pad(name,'wear1031',u,d,v,w,t,h,r)
    mesh=coll.objects[-1].data
    tex=mesh.uv_layers.new(name="Finish")
    for f in mesh.polygons:
        for i in f.loop_indices:
            a,b,c=mesh.vertices[mesh.loops[i].vertex_index].co
            x,y,z=rot.transposed()@(Vector((a,-b,c))-xyz(u,d,v))
            tex.data[i].uv=(.5+.987*x/w,.5+.987*z/h)
# Tapered ends terminate on the original fastener seats. Outer seal touches glass outside the active pixels.
r2=out.stem.endswith("R2")
for side in (-1,1):
    pad("glass rebate",seal,side*35.60,.047,0,1.39 if r2 else .72,.49,35.92,.15)
    pad("lip return",steel,side*36.63,.45,0,1.05,1.38,35.94,.23)
    pad("keyed retainer",rail,side*40.20,-.79,0,2.37,.46,18.85,.22)
    for z in (-7.72,7.72):
        pivot("swaged collar",metal,side*40.2,-1.01,z,.13,.73)
        pivot("hex well",seal,side*40.2,-1.14,z,.03,.35,6)
    pad("keeper grip",steel,side*40.2,-1.30,0,1.76,.58,11.43,.28)
    for v in (-3.3,-1.1,1.1,3.3):
        pad("grip channel",seal,side*40.2,-1.61,v,1.14,.04,.39,.019)
    for z in (-18,18):
        pivot("driver recess",rail,side*39.5,1.69,z,.08,.63,6)
for side in (-1,1):
    pad("top and bottom seal",seal,0,.047,side*17.62 if r2 else side*17.76,70.46,.49,.74 if r2 else .45,.11)
    pad("screen land",rail,0,.45,side*18.46,71.95,1.38,.85,.17)
# Sheet metal underside and machined edge of the existing sun hood.
pad("anti-glare undercut",rail,0,-4.91,20.73,73,8.31,.42,.2)
brushed("rolled eyebrow",0,-9.77,22.07,76.5,.32,1.44,.145)
# Display service strip. Raised tactile key in the centre, guarded recess, knurled dimmer.
zone='Repeater lower rail'
pad("rear tray",seal,0,1.96,-22.30,71,3.36,3.07,.37)
brushed("sill",0,-.44,-21.4,70.38,1.42,4.28,.37)
for side in (-1,1):
    pivot("clamp",steel,side*33.39,-1.15,-21.45,.13,.8)
    pivot("tool socket",seal,side*33.39,-1.28,-21.45,.02,.4,6)
for center in (-10.5,2.5):
    for j in range(7):
        pad("convection slot",seal,center+(j-3)*1.38,-1.18,-21.43,.61,.06,1.85,.029)
for j,x in enumerate((-28.2,-24.55,-20.9)):
    pad("button boot",seal,x,-1.46,-21.45,3.22,.62,2.74,.29)
    pad("rocker",steel if j==1 else rail,x,-1.97,-21.45,2.8,.40,2.21,.19)
    pad("indicator",amber if j==1 else metal,x,-2.20,-21.03,1.11,.06,.24,.028)
for x in [15.5,26.9]:
    pivot("dial bezel",seal,x,-1.15,-21.45,.32,1.85,48)
    pivot("brass spacer",'mat_0012',x,-1.47,-21.45,.35,1.58,48)
    pivot("wheel",rail,x,-1.82,-21.45,1.38,1.36,48)
    pivot("wheel face",steel,x,-3.20,-21.45,.13,1.19,48)
    pad("dial line",seal,x,-3.38,-20.77,.16,.1,.75,.04)
    for i in range(24):
        t=i*math.pi/12
        pivot("knurl",rail,x+1.36*math.cos(t),-1.94,-21.45+1.36*math.sin(t),1.16,.075,8)
# Locked dry-goods canisters. No shelves over the cooktop, no loose objects.
zone='Galley dry dock';support='part_00167 worktop at 108.19 cm, inboard of induction hob'
x0,y0=-119,-275
for x in (-138,-100):
    for y in (-282,-268):
        pin("silicone foot",seal,(x,y,108.196),(x,y,108.74),1.75,32)
block("carrier pan",rail,(x0,y0,109.4),(49,20.4,1.32),.64)
block("drip liner",'weave',(x0,y0,110.19),(46.5,18,.26),.11)
for x in (-142.7,-95.3):
    cheek("spring end",x,1.46,[(-284.8,110.06),(-284.8,118.52),(-281.4,121.32),(-270,121.32),(-265.1,118.82),(-265.1,110.06)],metal,.52)
    for y in (-282.8,-267.15):
        pin("swage",rail,(x-.94,y,116.85),(x+.94,y,116.85),1.18,28)
for y in (-282.8,-267.15):
    pin("safety rail",steel,(-141.97,y,116.85),(-96.03,y,116.85),.69,36)
    pin("protected grip",rail,(-129.4,y,116.85),(-108.6,y,116.85),.86,32)
for idx,(x,h,m) in enumerate([(-134.2,23,blue),(-119,19,'fine'),(-103.8,15,'mat_0012')]):
    sleeve("retaining cup",steel,x,y0,110.32,2.31,7.32,6.90,56)
    sleeve("cup seal",seal,x,y0,112.63,.54,7.28,6.86,56)
    top=110.32+h
    def lathe(name,mat,profile):
        pipe(name,mat,[(x,y0,z)for z,r in profile],[r for z,r in profile],64)
    lathe("drawn vessel",m,[(110.32,5.54),(110.57,6.11),(111.28,6.72),(top-2.2,6.72),(top-1.56,6.6),(top-.56,5.65),(top,5.56)])
    lathe("neck seal",seal,[(top,5.6),(top+.48,5.6)])
    lathe("bayonet lid",steel,[(top+.48,5.86),(top+.75,6.22),(top+2,6.22),(top+2.3,5.96),(top+2.41,5.48)])
    lathe("lid insert",rail,[(top+2.41,5.01),(top+2.51,4.95)])
    block("lid tab",metal,(x,y0,top+2.97),(8.5,1.55,.92),.44)
    lathe("band",['mat_0012',blue,rail][idx],[(top-3.72,6.75),(top-2.52,6.75)])
    for j in range(idx+1):
        block("fill index",trim if idx!=1 else rail,(x+(j-.5*idx)*1.13,y0+6.72,top-5.4),(.55,.17,1.57),.08)
# Removable half-width drainer, seated between the board and the tap, leaving the drain accessible.
zone='Basin roll mat';support='part_00167 Y -222..-235, X -50.2..0.55'
offset=10.2 if r2 else 0.
left=-49.69 if r2 else -50.25
for x,z in [(left,108.196),(.55,108.087)]:
    if x<0:block('soft runner',seal,(x,-228.56-offset,z+.55),(2.54,14.8,1.1),.51)
    else:
        # One drain rib crosses this support from Y -233.47 to -230.73.
        for a,b in ([(-242.30,-233.8)] if r2 else [(-235.96,-233.8),(-230.4,-221.16)]):
            block('relieved runner',seal,(x,(a+b)/2,z+.55),(2.54,b-a,1.10),.37)
        if r2:block('rear relief',seal,(x,-244.18,z+.91),(2.54,3.76,.38),.16)
        block('rib saddle',seal,(x,-232.1,z+.91),(2.54,3.4,.38),.16)
    block('rail socket',rail,(x,-228.56-offset,(110.86+z+1.1)/2),(2.48,14.4,110.86-z-1.1),.44)
for j in range(6):
    y=-234.36-offset+2.32*j
    pin('drain bar',metal,(left+1.24,y,110.05),(-.69,y,110.05),.55,28)
    for x in (left,.55):
        pin('end button',steel,(x-1.28,y,110.05),(x+1.28,y,110.05),.64,24)
if r2:
    # Working face of the original board, on its measured Z109.54 laminate.
    # Seven glued strips surround a continuous shallow, radiused juice channel.
    zone="Galley dry dock";support="part_01346 horizontal cutting board"
    bm=bmesh.new();rings=[]
    for r,h in ((2.03,109.545),(2.18,109.69),(2.18,109.98),(2.12,110.12),(1.99,110.18),
                (1.52,110.18),(1.40,110.15),(1.31,110.04),(1.24,110.01),(1.16,110.04),(1.08,110.15),(.99,110.18)):
        loop=[]
        for k,(xx,yy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            for j in range(13):
                t=math.pi*.5*(k+j/12)
                loop.append(bm.verts.new((-68.05+xx*12.23+r*math.cos(t),-216.2+yy*14.32+r*math.sin(t),h)))
        rings.append(loop)
    bm.faces.new(rings[0][::-1]);bm.faces.new(rings[-1])
    for a,b in zip(rings,rings[1:]):
        for i in range(len(a)):bm.faces.new([a[i-1],a[i],b[i],b[i-1]])
    emit("renewable cutting surface","wood1031",bm,0,True)
    mesh=coll.objects[-1].data
    tex=mesh.uv_layers.new(name="Board grain")
    for f in mesh.polygons:
        for i in f.loop_indices:
            x,y,z=mesh.vertices[mesh.loops[i].vertex_index].co
            tex.data[i].uv=(.5+(x+68.05)/29.21,.5+(y-216.20)/33.38)
    # Follow the measured contours and the hanging hole. Stop above the retaining jaws.
    item=next(q for q in json.loads((out.parents[1].with_name('K01Interior1030')/'mesh-M02R2-H02R1/geometry.json').read_bytes())['items'] if q['queryId']=='part_01346')
    tri=transforms(item)[np.array(item['lod0Indices']).reshape(-1,3)]
    face=tri[(abs(tri[:,:,1]+298.95)<.006).all(axis=1)]
    bm=bmesh.new()
    for p in face:bm.faces.new([bm.verts.new((x,-298.94,z)) for x,y,z in p])
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0003)
    bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),plane_co=(0,0,116.92),plane_no=(0,0,1),dist=.0001,clear_inner=True)
    result=bmesh.ops.extrude_face_region(bm,geom=list(bm.faces))
    bmesh.ops.translate(bm,verts=[v for v in result['geom'] if isinstance(v,bmesh.types.BMVert)],vec=(0,.116,0))
    support='part_01346 vertical board, front face outside clip'
    emit('hanging board grain','wood1031',bm)
    mesh=coll.objects[-1].data
    tex=mesh.uv_layers.new(name='Veneer')
    for l in mesh.loops:
        x,y,z=mesh.vertices[l.vertex_index].co
        tex.data[l.index].uv=(.49-(x+67.55)/24,.49+(z-127.7)/29)
# Test the new additions against current measurements, not only the earlier 116 surfaces.
def measured():
    base=out.parents[1]
    result=load_meshes(base.with_name('K01Interior1030'))
    for item in json.loads((base/'probe-M02R2-H03R2-C02/geometry.json').read_bytes())['items']:
        if item.get('visible') and item.get('lod0Indices'):
            result[item['queryId']]=(transforms(item),np.array(item['lod0Indices']).reshape(-1,3))
    print("Reference meshes",len(result))
    return result
exec(source[source.index('bpy.context.view_layer.update()'):].replace('load_meshes(out.parents[1])','measured()').replace("print('H03'","print('H05'"))
