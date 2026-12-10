"""K01: use actual GPU readback surfaces. No stacked overlay or painted-in contact shadow."""
from pathlib import Path
import sys,json,math,bpy,bmesh,numpy as np
from mathutils import Vector,Matrix
folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder))
from surface1030 import transforms,load_meshes
source=(folder/'model_h03.py').read_text(encoding='utf8')
exec(source.split("zone='Mess trusses'")[0].replace('K01-HAB-H02','K01-HAB-H05R2').replace('H03 | ','H06 | '))
for row in parts:
    if row['zone']=='Repeater lower rail' and row['object'].split(' | ')[-1].startswith(('wheel','dial line','knurl')):
        row['zone']='WheelPage' if row['boundsMin'][0]<263 else 'WheelLight'
assert [sum(r['zone']==k for r in parts) for k in ('WheelPage','WheelLight')]==[27,27]
root=out.parents[1].with_name('K01Interior1031')
refs=load_meshes(root.with_name('K01Interior1030'))
for stamp in ('probe-M02R2-H03R2-C02','proberail-M02R2-H05R2-C02'):
    for it in json.loads((root/stamp/'geometry.json').read_bytes())['items']:
        if it.get('visible') and it.get('lod0Indices'):
            refs[it['queryId']]=(transforms(it),np.array(it['lod0Indices']).reshape(-1,3))
retire=['part_%05d'%i for i in (167,169,174,176,201,1416,1417)]
assert all(k in refs for k in retire)
old['retire']=retire
def measured():return {k:v for k,v in refs.items() if k not in retire}
zone='Scullery'
def unwrap(fn):
    mesh=coll.objects[-1].data
    tex=mesh.uv_layers.new(name='Wet fit')
    for l in mesh.loops:
        a,b,c=mesh.vertices[l.vertex_index].co
        tex.data[l.index].uv=fn(a,-b,c,l.vertex_index)
# Reconstitute just the four complete, closed, static skins at their original vertices.
# Round only the weld keys. Positions are from the first raw game corner.
for support in retire[:4]:
    v,ix=refs[support]
    _,ids,inv=np.unique(v.round(4),axis=0,return_inverse=True,return_index=True)
    bm=bmesh.new()
    vs=[bm.verts.new(p) for p in v[ids]]
    for tri in inv.flatten()[ix]:bm.faces.new([vs[i] for i in tri])
    assert all(e.is_manifold for e in bm.edges)
    sink=support=='part_00167'
    emit('drainboard' if sink else 'return skin '+support,'Basin1032' if sink else 'Enamel1032',bm)
    m=coll.objects[-1].data
    for f in m.polygons:f.use_smooth=True
    m.set_sharp_from_angle(angle=.47)
    # Broad coplanar triangles must not inherit normals from the peripheral fillet.
    if not sink:
        for f in m.polygons:
            if abs(f.normal.y)>.999995:f.use_smooth=False
    if sink:unwrap(lambda x,y,z,i:((x+154)/178,(-y-181+(108.19-z)*.12)/140))
    else:unwrap(lambda x,y,z,i:((x+143)/156,(z-17)/195))
# Double-faced towel in developed coordinates. The wrap is tangential to both free ends.
zone='Roll towel';support='part_01415 32mm side rail'
N=72
rows=[(-1,t/42) for t in range(42,0,-1)]+[(0,j/32) for j in range(33)]+[(1,t/80) for t in range(1,81)]
bm=bmesh.new();layers=[];uv={}
for side in (-1,1):
    grid=[];layers.append(grid)
    for j,(end,t) in enumerate(rows):
        line=[];grid.append(line)
        for i in range(N+1):
            u=i/N; w=2*u-1
            ease=t*t*(3-2*t) if end else 0
            rip=math.sin(16*u+.36*t)+.54*math.sin(32*u-1.4*t)+.23*math.sin(45*u+.73)
            edge=.5+.5*math.cos(math.pi*min(1,min(u,1-u)*35))
            band=.5+.5*math.cos(math.pi*min(1,(1-t)*32)) if end else 0
            r=1.804+side*(.183+.057*max(edge,band))+.062*edge
            y=-256+17.35*w+ease*(.65*w+.95*end+.33*math.cos(u*8))+.13*math.sin(u*11)
            if end:
                amp=.72 if end>0 else .42
                x=27+end*(r+ease*(1.14+amp*rip)+.60*math.sin(6*t+u*5)*t*t)
                z=91-t*(42.7 if end>0 else 32.1)+ease*(1.6*w+.81*math.sin(9*u+.16)+.30*rip+.24*math.sin(u*23+t*2))
                progress=(32.1*(1-t) if end<0 else 37.77+t*42.7)
            else:
                x=27-r*math.cos(t*math.pi);z=91+r*math.sin(t*math.pi)
                progress=32.1+5.67*t
            vert=bm.verts.new((x,y,z));line.append(vert);uv[vert]=(u,1-progress/80.47)
            if i and j:bm.faces.new([grid[j-1][i-1],grid[j-1][i],line[i],line[i-1]])
for strip in ([g[0] for g in layers],[g[-1] for g in layers],[[l[0] for l in g] for g in layers],[[l[-1] for l in g] for g in layers]):
    a,b=strip
    for i in range(len(a)-1):bm.faces.new((a[i],a[i+1],b[i+1],b[i]))
bm.verts.index_update()
coords=[uv[v] for v in bm.verts]
emit('double hem over rail','Linen1032',bm,0,True)
unwrap(lambda x,y,z,i:coords[i])
# Duct connects the two pre-existing recessed pickups to the ceiling. Compliant neck,
# folded sheet, removable cover and channels following the existing liner breaks.
zone='Duct return';support='H03 upper returns at 232.3 to H02 outboard ceiling 254.38'
def transition(name,mat,sections):
    bm=bmesh.new();rings=[]
    for z,cx,cy,w,d,r in sections:
        ring=[]
        for sx,sy,start in ((1,1,0),(-1,1,1),(-1,-1,2),(1,-1,3)):
            for j in range(7):
                q=(start+j/6)*math.pi*.5
                ring.append(bm.verts.new((cx+sx*(w*.5-r)+r*math.cos(q),cy+sy*(d*.5-r)+r*math.sin(q),z)))
        if rings:
            for j in range(len(ring)):bm.faces.new((rings[-1][j-1],rings[-1][j],ring[j],ring[j-1]))
        rings.append(ring)
    bm.faces.new(rings[0][::-1]);bm.faces.new(rings[-1]);emit(name,mat,bm,0,True)
for x in (-95.5,-34.5):
    block('throat',seal,(x,-231,232.8),(56.4,11.8,1.0),.4)
# One folded transition widens over the pickups then turns back into the upper boot.
transition('common exhaust shoe',steel,[(233.3,-65,-231,124,14,1.9),(233.66,-65,-231,124.9,14.9,2.35),
 (234.65,-65,-231,124.9,14.9,2.35),(235.1,-65,-231,124,14,1.9)])
transition('rolled collector',trim,[(235.1,-65,-231,122,13.8,2.4),(236.9,-65,-231.2,122,14.2,2.6),
 (238.7,-65,-232,120.8,15,3.1),(240.45,-65,-233.25,118.2,16.3,3.5),
 (248.15,-65,-242.1,96,22,4.9),(249.8,-65,-243.3,93.7,23,5.25),(251,-65,-243.7,93.1,23.2,5.3)])
transition('smoke seal',seal,[(251,-65,-243.7,93,23.1,5.3),(253.1,-65,-243.7,93,23.1,5.3)])
transition('rolled ceiling flange',steel,[(253.1,-65,-243.7,98,28.8,6.2),(253.45,-65,-243.7,99,29.8,6.7),(254.38,-65,-243.7,99,29.8,6.7)])
for xx in (-106,-87,-43,-24):
    pin('retained head',metal,(xx,-223.94,234.16),(xx,-223.48,234.16),.49,16)
    pin('centre drive',seal,(xx,-223.48,234.16),(xx,-223.45,234.16),.24,6)
# End shoes mate to the galley wall at X17.5. Centreline of the unchanged bar exits at X18.
zone='Rail anchors';support='side panel part_00162 and ends of part_01415'
for y in (-287,-225):
    def socket(label,mat,sections):
        bm=bmesh.new()
        rings=[]
        for x,r in sections:
            rings.append([bm.verts.new((x,y+r*math.cos(t*math.tau/48),86+(x-18)*5/9+r*math.sin(t*math.tau/48)*1.146)) for t in range(48)])
        for a,b in zip(rings,rings[1:]+rings[:1]):
            for j in range(48):bm.faces.new((a[j-1],a[j],b[j],b[j-1]))
        emit(label,mat,bm,0,True)
    socket('insulator',seal,[(17.5,3.46),(17.8,3.46),(17.86,3.4),(17.86,1.64),(17.5,1.64)])
    socket('backing washer',metal,[(17.86,3.18),(18.18,3.18),(18.39,2.96),(18.39,1.64),(17.86,1.64)])
    socket('retaining ferrule',steel,[(18.39,2.67),(18.56,2.44),(19.62,2.25),(19.88,2.01),(19.88,1.64),(18.39,1.64)])
for xx in (-42,43):
    for lo,hi in ((-268,-191.85),(-188.15,-107.05)):
        block('liner joint',rail,(xx,(lo+hi)/2,254.51),(1.12,hi-lo,.98),.19)
    block('seal cap',trim,(xx,-187.55,253.855),(2.8,160.9,.33),.16)
    for y in (-250,-201,-167,-115):
        pin('captive fixing',metal,(xx,y,253.695),(xx,y,253.515),.63,24)
        pin('hex drive',seal,(xx,y,253.515),(xx,y,253.483),.27,6)
# Narrow backsplash upstand. It sits on the worktop and carries the splash seal into the jamb.
zone='Splash return';support='worktop behind the sink and base of original faucet'
block('deck seal',seal,(-15,-306.88,108.55),(59,2.5,.72),.29)
block('wipe return',metal,(-15,-307.10,111.10),(59,1.72,4.38),.46)
block('rolled splash lip',steel,(-15,-307.10,113.58),(59,1.92,.58),.27)
# A secured dosing bottle. The mount meets the existing rail above the upstand.
zone='Wash station';support='part_00199 splash wall; returned rail above part_00167'
cx,cy=5.,-300.
block('isolator',seal,(cx,-307.865,123),(10.4,.55,17.9),.245)
block('folded saddle',steel,(cx,-307.22,123),(10.22,.74,17.72),.35)
block('turned shelf',steel,(cx,-300.50,114.60),(10.22,12.7,.92),.43)
block('retained pad',seal,(cx,-300,115.26),(9.4,10.7,.4),.195)
for sign in (-1,1):
    for z in (116.5,129.6):
        x=cx+sign*4.15
        pin('saddle fastener',metal,(x,-306.85,z),(x,-306.61,z),.52,20)
        pin('drive',seal,(x,-306.61,z),(x,-306.58,z),.19,6)
def lathe(name,mat,rz):
    pipe(name,mat,[(cx,cy,z) for r,z in rz],[r for r,z in rz],48)
lathe('refill',blue,[(3.15,115.46),(3.59,115.63),(3.76,115.94),(3.82,116.42),(3.82,128.56),(3.72,129.04),(3.44,129.52),(2.54,130.25),(1.86,130.54),(1.80,131.51)])
sleeve('rubber liner',seal,cx,cy,119.92,2.61,4.08,3.826)
sleeve('spring clip',metal,cx,cy,120.14,2.17,4.32,4.08)
# Keyed attachment between the band and back plate, ends stop tangent to the band.
block('slide',rail,(cx,-305.585,121.225),(3.9,2.53,2.17),.19)
lathe('collar',metal,[(2,131.51),(2.23,131.62),(2.23,132.72),(2.07,132.92)])
lathe('seal',seal,[(1.9,132.92),(1.9,133.22)])
lathe('piston',steel,[(.8,133.22),(.8,135.64)])
lathe('push button',trim,[(1.65,135.64),(1.89,135.89),(1.89,137.01),(1.74,137.23)])
# Spout aimed over the drainboard, with a separate small return at its tip.
pipe('bent outlet',trim,[(cx-1.82,cy,136.44),(cx-4,cy,136.44),(cx-6.52,cy,136.37),(cx-7.09,cy,136.24),(cx-7.48,cy,135.91),(cx-7.67,cy,135.38)],[.68,.65,.55,.52,.49,.46],24)
pin('nozzle recess',seal,(cx-7.67,cy,135.38),(cx-7.7,cy,135.29),.29,24)
# Existing mount points and retained additions are checked independently of the retired skins.
exec(source[source.index('bpy.context.view_layer.update()'):].replace('load_meshes(out.parents[1])','measured()').replace("print('H03'","print('H06'"))
