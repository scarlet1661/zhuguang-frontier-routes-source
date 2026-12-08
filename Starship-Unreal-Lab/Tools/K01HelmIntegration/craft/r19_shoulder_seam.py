"""Form the two service-cover joints into the existing K01 window shoulders (ship cm)."""
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from r18_console_worktops import ease, sections, width, slot, capture_skin, PAINT, DARK, EDGE
from r13_console_wall import BREAKS
from r18_roof_hatch import Metalwork

GASKET="Cabin | compressed shadow seal"
GAP=.52
F=(0.,.008,.020,.043,.08,.14,.22,.34,.48,.62,.75,.86,.925,.965,.984,.994,1.)


def form_ends(obj, seam_centres, new_coat, inner_land):
    mesh=obj.data
    if mesh.get('r19_wing_joint'):raise ValueError('Shoulder seam already formed')
    mesh['r19_wing_joint']=True
    pslots={m:slot(mesh,m) for m in (PAINT,DARK,EDGE)}
    rows=sections(obj)
    for row,(x,a,b) in enumerate(rows):
        seam=min(seam_centres,key=lambda s:abs(s-x))
        dist=abs(x-seam);d=max(0.,dist-.16);sgn=1 if x>seam else -1
        for j in range(38):
            v=mesh.vertices[38*row+j]
            # The face is joggled into its rolled edge. The reverse of the sheet
            # follows the same tool stroke and bears on the flange underneath.
            v.co.x+=sgn*(GAP/2-.16)*(1.-ease(d/1.2))
            v.co.z+=-.30*(1.-ease(d/2.85))
            if inner_land:
                # A narrow stepped apron runs outside the existing long bright
                # rail. The rail and its actual mounting faces are not altered.
                shoulder=abs(v.co.y)-a
                start=ease((x-739.96)/2.4)*ease((882.2-x)/7.)
                v.co.z-=.56*start*ease((shoulder-.48)/.85)*ease((3.9-shoulder)/1.7)
    mesh.update()
    for p in mesh.polygons:
        if len(p.vertices)!=4:continue
        ix=min(v//38 for v in p.vertices)
        j=min(v%38 for v in p.vertices)
        if ix>=len(rows)-1 or j>=16:continue
        x=(rows[ix][0]+rows[ix+1][0])/2
        d=min(abs(x-s) for s in seam_centres)
        if d<.68:p.material_index=pslots[DARK]
        elif inner_land and j<=1 and 742.<x<880.:p.material_index=pslots[EDGE]
        elif new_coat:p.material_index=pslots[new_coat]
    mesh.update()


def height(obj,x,y,below):
    h=obj.ray_cast(Vector((x,y,30 if below else 180)),Vector((0,0,1 if below else -1)))
    if not h[0]:raise ValueError(f'No bearing in {obj.name} at {x}/{y}')
    return h[1].z


def underlying_joint(obj, side, seam, left, right):
    # Form one understrap reaching both actual undersides. At centre a separate
    # compressed bead sits in its dovetail rebate below the two free rolled lips.
    L,R=capture_skin(left),capture_skin(right)
    secL,secR=sections(left),sections(right)
    spans=[(seam-u,secL) for u in (2.4,.32)]+[(seam+u,secR) for u in (.32,2.4)]
    limits=[width(ss,x) for x,ss in spans]
    lo=max(a for a,b in limits)+.20;hi=min(b for a,b in limits)-.20
    if hi<=lo:raise ValueError(obj.name)
    geo=Metalwork()
    def projection(x,f):
        source=L if x<seam else R
        xx=x if abs(x-seam)>.32 else seam+(-.32 if x<seam else .32)
        yy=side*(lo+(hi-lo)*f)
        return height(source,xx,yy,True),height(source,xx,yy,False)
    # x* is centre-relative. Bent shoulders at either end lightly preload the
    # backing into the real underside, never into the coated upper surface.
    def section(f, bead):
        y=side*(lo+(hi-lo)*f)
        l,z0=projection(seam-.32,f);r,z1=projection(seam+.32,f)
        slot_base=min(l,r)-.33;top=min(z0,z1)-.050
        if bead:
            curve=[(-.235,slot_base+.10),(-.233,top-.15),(-.188,top-.045),(-.102,top),
                   (.102,top),(.188,top-.045),(.233,top-.15),(.235,slot_base+.10),
                   (.18,slot_base+.008),(-.18,slot_base+.008)]
            return [(seam+u,y,z) for u,z in curve]
        lip=[]
        for d,offset in ((-2.35,-.055),(-2.23,.012),(-1.62,.012),(-.74,-.055),(-.46,-.11)):
            b,_=projection(seam+d,f);lip.append((d,b+offset))
        centre=[(-.27,slot_base+.09),(-.22,slot_base),(.22,slot_base),(.27,slot_base+.09)]
        tail=[]
        for d,offset in ((.46,-.11),(.74,-.055),(1.62,.012),(2.23,.012),(2.35,-.055)):
            b,_=projection(seam+d,f);tail.append((d,b+offset))
        profile=lip+centre+tail
        reverse=[(u,z-.31) for u,z in reversed(profile)]
        return [(seam+u,y,z) for u,z in profile+reverse]
    for bead in (False,True):
        material=2 if bead else 3
        rings=[geo.loop(section(t/80,bead)) for t in range(81)]
        geo.face(rings[0],material);geo.face(rings[-1],material)
        for a,b in zip(rings,rings[1:]):geo.join(a,b,material,smooth=False)
    # Keep the same object/module, transform and UV convention as the preceding
    # assembly. Emission uses the closed-mesh and UV generator shared with the crown.
    title='R19 window-splice temporary'
    geo.make(title);temp=bpy.data.objects[title];mesh=temp.data
    mesh.materials[2]=bpy.data.materials[GASKET]
    mesh.materials[3]=bpy.data.materials[DARK]
    obj.data=mesh;bpy.data.objects.remove(temp,do_unlink=True)


def apply():
    changes=[]
    for side,tag in ((1,'Port'),(-1,'Starboard')):
        def get(label):return bpy.data.objects[tag+' | '+label]
        aft,middle,fore=[get(n) for n in ('aft equipment shoulder','pillar service tray','forward sill shoulder')]
        form_ends(aft,[BREAKS[0]],None,False)
        form_ends(middle,BREAKS,PAINT,True)
        form_ends(fore,[BREAKS[1]],DARK,True)
        bpy.context.view_layer.update()
        for joint,left,right in zip(BREAKS,(aft,middle),(middle,fore)):
            piece=get(f'pressed splice and panel gasket {int(joint)}')
            underlying_joint(piece,side,joint,left,right);changes.append(piece.name)
        changes += [aft.name,middle.name,fore.name]
    bpy.context.view_layer.update()
    return changes
