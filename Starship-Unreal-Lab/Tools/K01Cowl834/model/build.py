"""Make a deep formed arch and socket joints from the installed engine, sill and canopy sections."""
import json
from pathlib import Path
import sys
import numpy as np
import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import survey
cowl=survey.cowl
builder=cowl.previous
Surface=cowl.Surface
face=cowl.face
KEY='part_02484'
spec=survey.SPECS[KEY]
MATS=dict(spec['slotAssets'])
MATS['K01_SocketMatte']='/Game/K01Cowl833/Materials/MI_K01_SocketMatte'
GRAPHITE=tuple(MATS).index('K01_Graphite')
MATTE=tuple(MATS).index('K01_SocketMatte')


def loft(mesh, rings, slot, face_slots=None):
    """A closed metal casting. Each ring follows its section in a consistent winding."""
    center=np.concatenate(rings).mean(0)
    centers=np.array([r.mean(0) for r in rings])
    for j,(a,b) in enumerate(zip(rings,rings[1:])):
        mid=(centers[j]+centers[j+1])*.5
        for k in range(len(a)):
            t=(k+1)%len(a)
            loop=[a[k],a[t],b[t],b[k]]
            mat=face_slots[k] if face_slots else slot
            face(mesh,loop,np.asarray(loop).mean(0)-mid,mat)
    for r,i in ((rings[0],0),(rings[-1],-1)):
        # Some formed sections are concave. A general fan can leave a spurious
        # blade across the return even when the upper and lower rails are correct.
        for tri in tessellate_polygon([[Vector(p) for p in r]]):
            face(mesh,r[list(tri)],centers[i]-center,slot)


def radial_liner(mesh,side,cap):
    """Recessed lip, then a raked web down to an unbroken, curved clearance around the sleeve."""
    ds=np.unique(np.r_[np.linspace(-116.,116.,33),[-102.,-57.,57.,102.]])
    sections=[]
    for offset in sorted(ds):
        y=470+offset
        def ceiling(x):
            p=survey.ray(cap,(x,y,120),(0,0,1))
            assert p is not None,(x,y)
            return float(p[2])
        # The outer end terminates inside the stock socket side. Following it
        # farther out puts the longitudinal end cap above the visible pressed cheek.
        end=np.clip((abs(offset)-94.)/22.,0,1)
        x=-1134.+14.*end
        # Driven from the underside so the liner has underlap through the full rear sweep.
        ao=ceiling(x)+1.8
        xo=x+7
        zo=ceiling(xo)-5.2
        inner_offset=offset*.982
        zi=78+np.sqrt(165.5**2-inner_offset**2)
        forward=-981.5
        base_offsets=np.array([-155,-151,-132,-57,-29,29,57,132,151,155])
        bottom_offsets=base_offsets-np.sign(base_offsets)*2.5
        # Follow both longitudinal crease lines on the actual pressed lid. A long
        # straight chord between aft and forward would leave the rising roof unsupported.
        ridge1=np.interp(offset,bottom_offsets,
                         [-1102,-1102.048,-1102.38,-1104,-1105,-1105,-1104,-1102.38,-1102.048,-1102])
        ridge2=np.interp(offset,bottom_offsets,
                         [-1001,-1001.552,-1005.37,-1024,-1019,-1019,-1024,-1005.37,-1001.552,-1001])
        xyz=[[x,y,ao],[x+2.2,y,ao-5],[xo,y,zo],
             [x+15.,470+inner_offset,zi+5.0],[x+20.,470+inner_offset,zi+1.3],
             [x+24.,470+inner_offset,zi],
             [forward,470+inner_offset,zi],[forward,y,ceiling(forward)+1.8]]
        for station in ((forward+ridge2)*.5,ridge2,(ridge1+ridge2)*.5,ridge1,(ridge1+x)*.5):
            xyz.append([station,y,ceiling(station)+1.8])
        sections.append(np.array(xyz)*[1,side,1])
    # Conceptually this is a wall with a round opening. Orient the arch faces by the
    # local longitudinal/radial section, not a world-axis normal on a rectangular box.
    loft(mesh,sections,MATTE,[GRAPHITE,MATTE,MATTE,MATTE,GRAPHITE]+[MATTE]*(len(sections[0])-5))


def receiver(mesh,side):
    # The taper keys into the EXISTING ivory rail below its closed end and into the
    # old angled shoe. The outside cast land stays set back from the rail's pale bend.
    stations=[
        (-1040,603,631,-29,14),(-1020,604,633,-32,16),
        (-996,606,635,-29,18),(-975,614,637,-25,12),
        (-959,621,641,-22,11),(-947,629,645,-21,10),(-929,635.5,649,-17,5)]
    rings=[]
    for x,a,b,base,top in stations:
        sec=[(a,base+3),(a+2,base),(b-6,base),(b,base+5),
             (b,top-4),(b-4,top),(a+1.4,top),(a,top-2)]
        rings.append(np.array([(x,side*y,z) for y,z in sec]))
    loft(mesh,rings,GRAPHITE)


def cheek_foot_return(mesh,side):
    # Replace the original short triangular patch on the top of the shoe with
    # one load-bearing land. Its outside edge follows the casting; its inboard
    # brake line meets the dark upright above the lowest point of its contour.
    rings=[]
    for x,z,lip,top in [(-1081.,15.9,26.4,29.8),(-1066.,17.5,33.2,41.6),
                (-1056.,18.6,40.2,45.),(-1028.,21.2,40.5,45.3),
                (-1007.,23.1,40.7,45.6),(-984.,36.7,42.,45.8),
                (-980.7,37.3,42.,45.5)]:
        sec=[(604.,z-2.4),(636.,z-2.4),(637.1,z-.3),(637.1,z+.4),
             (635.3,z+2.1),(628.2,lip-1.1),(626.2,lip+1.25),
             (622.4,top),(608.,top-1.2),(604.,top-3.1)]
        rings.append(np.array([(x,side*v,h) for v,h in sec]))
    loft(mesh,rings,GRAPHITE)


def jamb_return(mesh,side):
    # Stepped, recessed flange between the existing outer corner post and the inner
    # socket cheek. Forward edge keys into the actual green folded section.
    rings=[]
    for z,x0,x1,y0,y1 in [
        (7,-979,-949,615,640),(22,-978,-947,616,638),
        (40,-970,-946,619,636),(115,-975,-945,620,636),
        (163,-983,-944,622,636),(177,-978,-941,622,636),
        (203,-959,-938,615,630),(208,-957,-939,612,627)]:
        d=x1-x0
        sec=[(x0,y0-8.),(x0,y0),(x0+.36*d,y0-.7),
             (x1-1.4,y1),(x1,y1-.9),(x1,y1-7.),(x0+.36*d,y0-7.6)]
        rings.append(np.array([(x,side*y,z) for x,y in sec]))
    loft(mesh,rings,MATTE)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rows,parts=survey.scene()
    cap=survey.bvh(survey.zones(rows,parts)['cap'])
    data=parts[KEY]
    source=survey.OLD/spec['fbx']
    hull=builder.read_surface(data,100,builder.ORIGINS[KEY])
    assert len(hull.faces)==spec['triangles']
    removed=[]
    for name in ('starboardShoe','portShoe'):
        old=spec['features'][name]
        end=old['firstTriangle']+old['triangles']
        removed.extend(range(end-12,end))
    keep=[i for i in range(len(hull.faces)) if i not in removed]
    hull.faces=[hull.faces[i] for i in keep]
    hull.slots=[hull.slots[i] for i in keep]
    features={}
    witness=[]
    for side,prefix in ((1,'starboard'),(-1,'port')):
        for label,fn in [('arch',radial_liner),('shoeReceiver',receiver),
                         ('cheekFoot',cheek_foot_return),('jambReturn',jamb_return)]:
            idx=len(hull.faces)
            if fn is radial_liner:fn(hull,side,cap)
            else:fn(hull,side)
            features[prefix+'-'+label]=dict(firstTriangle=idx,triangles=len(hull.faces)-idx)
            verts=np.array(hull.faces[idx:])[:,:,:3].reshape(-1,3)
            q=verts[np.argmin(verts@np.array([1.,-.12*side,.18]))]
            witness.append((q-builder.ORIGINS[KEY]).round(5).tolist())
    builder.HERE=HERE;builder.ASSET='/Game/K01Cowl834'
    row=builder.register(KEY,hull,MATS,list(data['UV']),spec['sha256'],
                        dict(protectedTriangles=len(keep),removedSourceTriangles=removed,features=features))
    row['orientationWitnessesLocalCm']+=witness
    (HERE/'hull-row.json').write_text(json.dumps(row,indent=2)+'\n',encoding='utf8')
    print('Hull',row['triangles'],row['sha256'],features)

if __name__=='__main__':main()
