"""Mount ventilated formed ends on the real forward liners. No change to door throat or passage."""
import bpy,bmesh,math,sys
from pathlib import Path
from math import sin,cos,pi
sys.path.insert(0,str(Path(__file__).resolve().parent))
from hab1072 import load,measure,save
src,meta,rows=load()
out=Path(sys.argv[-1])
assert src.parent.name.endswith('84B') and out.name==src.parent.name+out.name[-3:] and out.name[-3:-1]=='85'
ends=meta['cove85']={'made':[],'mountX':407.5,'supports':['part_01009','part_01031']}
def rect(c,z,w,h,r,d,n=12):
    assert w>2*r and h>2*r
    pts=[]
    for i,(sy,sz) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
        for j in range(n+1):
            a=(i+j/n)*pi/2
            pts.append((407.5-d,-side*(c+sy*(w*.5-r)+r*cos(a)),z+sz*(h*.5-r)+r*sin(a)))
    return pts
def mould(tag,mat,profile,seat,ring=False,scale=46):
    name='H24 | '+bay+' | '+tag
    assert len(name.encode())<63
    bm=bmesh.new()
    uv=bm.loops.layers.uv.new('Fold')
    strips=[[bm.verts.new(v)for v in line]for line in profile]
    if not ring:
        bm.faces.new(strips[0])
        bm.faces.new(strips[-1][::-1])
    for left,right in zip(strips,strips[1:]+(strips[:1] if ring else [])):
        for j in range(len(left)):
            bm.faces.new((left[j-1],left[j],right[j],right[j-1]))
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.normal_update()
    for edge in bm.edges:edge.smooth=edge.calc_face_angle(0.)<.83
    for face in bm.faces:
        face.smooth=len(face.verts)==4
        for loop in face.loops:
            x,y,z=loop.vert.co
            loop[uv].uv=((y+(.45*(x-407.5) if abs(face.normal.y)>.6 else 0))/scale,
                         (z+(.5*(x-407.5) if abs(face.normal.z)>.6 else 0))/scale)
    mesh=bpy.data.meshes.new(name)
    bm.to_mesh(mesh);bm.free()
    mesh.materials.append(bpy.data.materials[mat])
    ob=bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(ob)
    r=dict(zone='forward bulkhead',action='add',support=seat)
    measure(ob,r)
    rows[name]=r
    ends['made'].append(name)
def panel(tag,m,cz,stack,foot,ring=False,scale=46):
    mould(tag,m,[rect(253.,cz,*s)for s in stack],foot,ring,scale)
for side,bay,mount in [(-1,'Berth end','part_01009'),(1,'Mess end','part_01031')]:
    # Edge reveals are formed returns, no flat overlay filling the wall.
    panel('isolating trim','mat_0027',151.,[(101.6,116.6,4.,0.),(101.9,116.9,4.15,.08),
        (101.88,116.88,4.14,.19),(101.69,116.69,4.045,.26)],mount)
    panel('return','Liner1037',151.,[(100.88,115.88,3.56,.26),(101.1,116.1,3.67,.40),
        (101.10,116.10,3.67,.65),(100.99,115.99,3.61,.79),(100.67,115.67,3.46,.93),
        (100.2,115.2,3.23,.989),(94.33,109.33,2.43,.989),(93.80,108.80,2.17,.933),
        (93.46,108.46,2.,.81),(93.29,108.29,1.95,.67),(93.29,108.29,1.95,.26)],'isolating trim',True)
    if side<0:
        panel('backing','Twill1036',151.,[(92.95,107.95,1.97,.26),(92.95,107.95,1.97,.82),
            (92.75,107.75,1.97,1.04),(92.38,107.38,2.,1.14),(91.9,106.9,2.17,1.18)],
            'isolating trim',scale=31.)
        # Soft end cap in three horizontal quilt cells. The curtain remains clear of the edge welts.
        for i in range(3):
            panel('soft acoustic course %d'%i,'Twill1036',151+(i-1)*35.30,[
                (90.95,34.90,1.75,1.18),(91.12,35.03,1.85,1.46),
                (91.04,34.80,2.06,1.71),(90.34,34.12,2.35,1.97),
                (89.97,33.76,2.46,2.03),(89.10,32.90,2.67,2.031),(88.61,32.45,2.67,2.16),
                (87.45,31.32,3.09,2.33),(83.10,27.52,3.35,2.49),(74.15,16.20,3.38,2.63),
                (69.85,7.72,3.22,2.67)],'acoustic backing',scale=31.)
    else:
        # A shallow continuous drawn splash shield: no hardware over the food.
        panel('wipe clean pressed sheet','Ivory1036',151.,[
            (92.98,107.98,1.99,.26),(93.,108.,1.99,.42),(92.93,107.93,2.,.63),
            (92.74,107.74,2.08,.77),(92.43,107.43,2.19,.847),(91.98,106.98,2.32,.88),
            (90.61,105.61,2.54,.88),(89.91,104.91,2.8,.81),(88.84,103.84,3.28,.66),
            (87.96,102.96,3.68,.588),(86.72,101.72,4.17,.565)],'isolating trim',scale=63.)
    # Horizontal diffuser meets the height of the existing end joint. Slot is recessed.
    panel('lined header','Liner1037',225.,[(101.5,28.5,2.3,0.),(101.9,28.9,2.5,.12),
        (101.9,28.9,2.5,.61),(101.76,28.76,2.43,.81),(101.42,28.42,2.3,.948),
        (100.8,27.8,2.08,.99),(85.82,14.22,1.6,.99),(85.1,13.5,1.28,.92),
        (84.8,13.2,1.16,.767),(84.69,13.09,1.11,.55),(84.69,13.09,1.11,0.)],mount,True)
    panel('attenuation mat','mat_0027',225.,[(84.46,12.86,1.22,0.),(84.43,12.83,1.21,.11)],mount)
    for i in range(5):
        z=225.+(i-2)*2.38
        mould('air foil %d'%i,'Anodic1036',[
            rect(253,z+t,w,h,r,d)for t,w,h,r,d in [(0,82.8,.93,.33,.11),(.02,82.89,.97,.36,.18),
                 (-.23,82.77,.66,.31,.70),(-.29,82.56,.54,.26,.777),(-.29,82.39,.45,.21,.80)]],
            'lined header over recessed mat')
save(src,meta,rows,out,'K01-HAB-cove'+out.name[-3:]+'.blend')
