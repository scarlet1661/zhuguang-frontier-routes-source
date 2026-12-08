"""Author the right fore leg and two recessed exterior leaves in ship centimetres."""
from pathlib import Path
import sys,json,math,hashlib
import numpy as np
import bpy
HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS))
from K01ForeShoe893.model.build import io
OUT=TOOLS.parent/'Automation/Evidence/K01ForeFootBay900'
SLOTS={'Metal':'SkirtMetal','Frame':'Graphite','Paint':'Sage'}
rows={}; triangle_sets={}
def face(m,pts,normal,slot):
    io.stern.facet(m,np.asarray(pts,float),np.asarray(normal,float),slot)
def prism(m,outline,z0,z1,slot):
    a=np.asarray([(x,y,z0) for x,y in outline]);b=a.copy();b[:,2]=z1
    face(m,a,[0,0,-1],slot);face(m,b,[0,0,1],slot)
    for i in range(len(a)):
        j=(i+1)%len(a);q=np.array([a[i],a[j],b[j],b[i]])
        face(m,q,q.mean(0)-(a.mean(0)+b.mean(0))/2,slot)
def slab(m,x0,x1,y0,y1,z0,z1,slot,c=.45):
    prism(m,[(x0+c,y0),(x1-c,y0),(x1,y0+c),(x1,y1-c),(x1-c,y1),(x0+c,y1),(x0,y1-c),(x0,y0+c)],z0,z1,slot)
def tube(m,start,end,r,bore,slot,lip=None):
    a,b=np.array(start),np.array(end)
    d=(b-a)/np.linalg.norm(b-a)
    u=np.cross(d,[0.,0.,1.]);u/=np.linalg.norm(u)
    v=np.cross(d,u);n=32
    basis=np.array([u*math.cos(t)+v*math.sin(t) for t in np.arange(n)*math.tau/n])
    pts=[a+(.96*r)*basis,a+d*.20+r*basis,b-d*.55+r*basis,b+(.96*r)*basis,b+bore*basis,a+bore*basis]
    for i in range(6):
        k=(i+1)%6
        for j in range(n):
            h=(j+1)%n;q=np.array([pts[i][j],pts[i][h],pts[k][h],pts[k][j]])
            outward=-d if i==5 else d if i==3 else -(basis[j]+basis[h]) if i==4 else basis[j]+basis[h]
            face(m,q,outward,lip if lip is not None and i in (2,3) else slot)
def register(name,m,materials):
    key='SM_K01_Bay_'+name
    io.ORIGINS[key]=np.zeros(3)
    io.ASSET='/Game/K01ForeFoot900';io.HERE=HERE
    rows[key]=io.register(key,m,materials,['UVMap','UV1'],tag,{'sourcePivotCm':[0,0,0]})
    raw=io.source.batch_models(HERE/(key+'.fbx'),{key})[key]
    triangle_sets[name]=(raw['V']*[100,-100,100])[raw['corners'][io.source.triangles(raw)]]
def main():
    global tag
    assert 'K01-A3-downlock-finish' in bpy.data.filepath
    tag=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
    bpy.context.scene.frame_set(1)
    allm={k:'/Game/K01ShellMatch830/Materials/MI_K01_'+v for k,v in SLOTS.items()}
    def save(name,m):
        used=sorted(set(m.slots));m.slots=[used.index(i) for i in m.slots]
        register(name,m,{list(allm)[i]:list(allm.values())[i] for i in used})
    m=io.Surface()
    slab(m,-8,10,-28,28,5.5,7.1,1)
    for y in (-15.,15.):
        for off in (-7.,7.):
            slab(m,-4.5,4.5,y+off-.75,y+off+.75,-1.5,5.6,1)
        for side in (-1,1):
            tube(m,(0,y+side*5.02,0),(0,y+side*8,0),3.25,.7,0)
    save('Mount',m)
    for i,r in enumerate([5.15,4.41,3.68,2.96,2.23,1.50]):
        m=io.Surface()
        for y in (-15.,15.):
            tube(m,(0.,y,0.),(-38.5 if i==5 else -35.,y,0.),r,r-.36,i%2,0)
        save('Stage'+str(i),m)
    m=io.Surface()
    for obname,slot in [('Original sole rubber',1),('Slotted shoe crown',0)]:
        o=bpy.data.objects[obname].evaluated_get(bpy.context.evaluated_depsgraph_get())
        src=o.to_mesh();src.calc_loop_triangles()
        pos=np.asarray([tuple(o.matrix_world@v.co) for v in src.vertices])*[81.,-85.,27.]+[0,0,-11.5]
        for tri in src.loop_triangles:
            q=pos[list(tri.vertices)][[0,2,1]]
            n=np.cross(q[1]-q[0],q[2]-q[0])
            if np.linalg.norm(n)>1e-6:face(m,q,n,slot)
        o.to_mesh_clear()
    for sign in (-1,1):
        y=15*sign
        tube(m,(0.,y-7.8,0.),(0.,y+7.8,0.),1.7,.45,0)
        for off in (-7.,7.):
            slab(m,-3.25,3.25,y+off-.7,y+off+.7,-8.8,1.9,1)
    save('Shoe',m)
    for s,name in [(1,'DoorIn'),(-1,'DoorOut')]:
        m=io.Surface()
        # Chamfer clears the radiused corners in the original machined recess.
        poly=[(-47.7,.1),(-46.8,-.35),(46.8,-.35),(47.7,.1),(47.7,39.1),(46.9,39.85),(-46.9,39.85),(-47.7,39.1)]
        prism(m,[(x,y*s) for x,y in poly],-.78,.47,0)
        for x in (-36,36):
            slab(m,x-1.2,x+1.2,min(s*3,s*36),max(s*3,s*36),.46,1.12,1)
        save(name,m)
    OUT.mkdir(exist_ok=True,parents=True)
    np.savez_compressed(OUT/'groups.npz',**triangle_sets)
    (HERE/'manifest.json').write_text(json.dumps({'parts':rows},indent=2))
main()

