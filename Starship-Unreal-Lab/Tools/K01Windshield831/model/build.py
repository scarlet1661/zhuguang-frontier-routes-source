"""Replace the three surround regions on the approved K-01 shell, in ship centimetres."""
import importlib.util
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]/"K01ShellMatch830"/"forward"
sys.path.insert(0, str(BASE))
import skin
from model import export_surface, norm, source

spec = importlib.util.spec_from_file_location("forward830", BASE/"model.py")
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
PRESS, SEAL = len(base.SLOTS), len(base.SLOTS) + 1
SLOTS = [*base.SLOTS, "K01_PressFrame", "K01_WindowSeal"]
MATERIALS = [*base.MATERIALS, "/Game/K01Windshield831/Materials/MI_K01_PressFrame",
             "/Game/K01Windshield831/Materials/MI_K01_WindowSeal"]


class Windshield(base.Forward):
    def formed_sweep(self,rings,slots,side,*,span_slots=None):
        # Concave profiles need the orientation of the boundary, not a vector
        # drawn from the middle of the section: the latter reverses both faces
        # inside the seal channel and lets the white roof show through.
        rings=np.array(rings,float)
        for i,(a,b) in enumerate(zip(rings,rings[1:])):
            palette=slots if span_slots is None else span_slots[i]
            for j in range(len(a)):
                k=(j+1)%len(a)
                pts=[a[j],a[k],b[k],b[j]]
                for ids in ((0,1,2),(0,2,3)):
                    tri=np.array([pts[i] for i in ids])
                    n=np.cross(tri[1]-tri[0],tri[2]-tri[0])*side
                    self.facet(tri,palette[j],n)
        for ring,other in ((rings[0],rings[1]),(rings[-1],rings[-2])):
            # Both ends are fully bedded in the cowling.
            axis=int(np.argmax(abs(ring.mean(0)-other.mean(0))))
            from mathutils import Vector
            from mathutils.geometry import tessellate_polygon
            p=np.delete(ring,axis,axis=1)
            for ids in tessellate_polygon([[Vector((a,b,0)) for a,b in p]]):
                self.facet(ring[list(ids)],slots[-1],ring.mean(0)-other.mean(0))

    @staticmethod
    def sill_z(x):
        return np.interp(x, [742,765,792,799.5,908,918],
                         [191.2,188.0,184.0,183.8,92.1,89.4])

    def rear_pad(self,x,q,depth):
        # At each X the top first follows the actual roof. It then turns down
        # the side cheek to meet the sloping sill, including the broad aft jamb.
        a = abs(q)
        side = 1 if q>=0 else -1
        if a <= 275:
            y = q
            z = self.roof.outer(x,y,1)
        else:
            z0 = self.roof.outer(x,side*275,1)
            z = np.interp(a,[275,315,323],[z0,self.sill_z(x)-3.,self.sill_z(x)-10.])
            y = side*self.y(x,z,side)
        assert z is not None,(q,x)
        theta = np.deg2rad(np.interp(a,[0,170,197,252,275,315,323],[0.,0.,19.,29.,35.,74.,90.]))
        return np.array([x,y,z])+depth*norm(np.array([.12,side*np.sin(theta),np.cos(theta)]))

    def brow(self):
        rings=[]
        for q in (-323,-319,-315,-307,-296,-287,-275,-260,-242,-218,-205,-196,-188,-181,
                  -165,-110,-55,0,55,110,165,181,188,196,205,218,242,260,275,287,296,307,315,319,323):
            a=abs(q)
            # The forward edge mates to the original cutout. The OML return is
            # raked to follow the *outer* skin, producing a short almost upright
            # rear jamb when viewed from the boarding side.
            tail=float(np.interp(a,[0,165,192,275,315,323],[742,742,744,752,765,769]))
            front=float(np.interp(a,[0,190,275,315],[796,796,796,796.5]))
            h=float(np.interp(a,[0,157,185,207,253,275,301,315,319,323],
                              [1.,1.,.87,.52,.70,.80,.68,.42,.18,0.]))
            burial=float(np.interp(a,[301,315,319,323],[0.,0.,1.2,3.2]))
            profile=[(tail-21,-1.2),(tail-18,.5),(tail-9,4.),(tail-3,6.5),
                     (tail+1,6.9),(tail+2.6,5.5),(tail+4.,1.6),(tail+9.5,1.55),
                     (tail+13.9,1.85),(tail+15.5,4.9),(tail+17.8,6.25),
                     (front-8.7,6.8),(front-4.6,5.2),(front-2.7,2.1),
                     (front-.75,1.5),(front,.55),(front,-.45),(tail-20,-1.7)]
            rings.append([self.rear_pad(x,q,d*h-burial) for x,d in profile])
        self.formed_sweep(rings,[base.PAINT]*4+[base.GRAPHITE,SEAL,SEAL,SEAL,SEAL,PRESS,PRESS,
                                                PRESS,PRESS,SEAL,SEAL,SEAL,SEAL,base.PAINT],1.)

    def glass_reveal(self,s):
        # Wide, quiet lower gasket carrier on the opaque cheek. Both ends turn
        # under the adjacent jamb and forward cowling; no overlaid white bead.
        rings=[]
        for x in [758,763,768,777,791,799.5,803,810,820,838,854,872,889,896,900,903,905,906.5,908]:
            top=self.sill_z(x)-np.interp(x,[896,903,908],[0.,1.2,5.0])
            band=np.interp(x,[758,768,779,799,825,885,901,908],[10.,13.,14.5,16.8,17.6,16.7,16.,14.2])
            h=np.interp(x,[758,768,794,900,905,908],[.2,.86,1.,1.,.50,.10])
            burial=np.interp(x,[758,766,899.,904.5,908],[4.2,0.,0.,1.3,4.2])
            profile=[(1.,-.6),(.88,1.25),(.80,1.3),(.74,2.9),(.64,4.9),
                     (.55,5.6),(.25,5.9),(.18,5.15),(.135,3.2),(.075,1.95),
                     (.015,1.45),(0,-.65),(.92,-1.2)]
            ring=[]
            for f,offset in profile:
                z=top-band*f-.8
                y=self.y(x,z,s)
                ring.append((x,s*(y+offset*h-burial),z))
            rings.append(ring)
        self.formed_sweep(rings,[base.PAINT,PRESS,PRESS,PRESS,PRESS,PRESS,
                                 PRESS,PRESS,SEAL,SEAL,SEAL,SEAL,base.PAINT],s)
        self.seam_cap(s)

    def seam_cap(self,s):
        # The existing opaque division between front and side panes is retained.
        # Only its exterior crown receives the satin insert. A thin painted
        # edge stays on the outboard side, like the single highlight in the art.
        rings=[]
        for x in (800.5,803.,812.,836.,860.,885.,899.,904.):
            inner=182.4-(x-800.)*.147+(0 if s>0 else .85)
            width=15.1
            shape=[(0.,-.40),(.09,.12),(.15,.65),(.24,1.08),(.71,1.08),
                   (.78,.78),(.91,.78),(.97,.48),(1.,-.38),(.04,-.45)]
            ring=[]
            for f,o in shape:
                y=s*(inner+width*f)
                z=self.roof.outer(x,y,1)
                assert z is not None,(x,y)
                ring.append((x,y,z+o))
            rings.append(ring)
        self.sweep(rings,[SEAL,SEAL,PRESS,PRESS,PRESS,base.FOOT,base.FOOT,
                          PRESS,SEAL,SEAL],(1,2),PRESS)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    old=base.Forward()
    old.create()
    new=Windshield()
    new.create()
    changed={name for name in old.features if "window_reveal" in name or name=="windshield_eyebrow"}
    for name,(i,n) in old.features.items():
        if name in changed:continue
        j,m=new.features[name]
        assert n==m and np.array_equal(old.mesh.faces[i:i+n],new.mesh.faces[j:j+m]),name
        assert old.mesh.slots[i:i+n]==new.mesh.slots[j:j+m],name
    base.bvh_check(new)
    path=HERE/(base.KEY+".fbx")
    data=export_surface(base.KEY,new.mesh,np.zeros(3),SLOTS,["UVMap","UVMap.001"],path)
    out=source.batch_models(path)[base.KEY]
    assert out["slots"]==SLOTS and len(out["starts"])==len(new.mesh.faces)
    old_meta=json.loads((BASE/"manifest.json").read_bytes())
    data.update(part=base.KEY,fbx=path.name,origin=[0,0,0],rotation=[0,0,0],scale=[1,1,1],
        collision="NoCollision",units="UE centimetres",base="MAIN830 "+old_meta["sha256"],materialAssets=MATERIALS,
        hideVisualIds=old_meta["hideVisualIds"],
        features={name:dict(firstTriangle=i,triangles=n) for name,(i,n) in new.features.items()},
        protectedUnchangedTriangles=sum(n for k,(i,n) in old.features.items() if k not in changed),
        isolatedChange=sorted(changed))
    assert np.allclose(data["boundsLocalCm"],old_meta["boundsLocalCm"],atol=.001)
    data["parts"]={base.KEY:{k:data[k] for k in ("fbx","triangles","boundsLocalCm","sha256")}}
    data["parts"][base.KEY]["slotAssets"]=dict(zip(SLOTS,MATERIALS))
    # Use the actual exported mesh in the same three-pane visibility calculation as MAIN830.
    import sightlines
    sightlines.HERE=HERE
    sightlines.main()
    (HERE/"manifest.json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf8")
    print("WINDSHIELD831",data["triangles"],data["sha256"],data["protectedUnchangedTriangles"])

if __name__=="__main__":main()
