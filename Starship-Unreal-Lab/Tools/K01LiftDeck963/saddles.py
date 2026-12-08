"""Fit the two lift arms to the side webs of the MAIN962 deck. All stations below are UE cm."""
from pathlib import Path
import sys, json, hashlib
import numpy as np
import bpy

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Mast955 import model as mast

io=mast.io
out=mast.OUT.parents[1]/"K01LiftDeck963/model"
deck_top=-162.5

def make():
    out.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    io.HERE,io.ASSET=out,"/Game/Wayfarer"
    old=json.loads((mast.OUT/"manifest.json").read_bytes())["parts"]
    rows,notes={},[]
    for side,num in [(1,534),(-1,540)]:
        key=f"batch_002_part_{num:05d}"
        r=old[key]; file=mast.OUT/r["fbx"]
        assert hashlib.sha256(file.read_bytes()).hexdigest()==r["sha256"]
        raw=io.source.batch_models(file,{key})[key]
        pivot=np.array(r["pivotCm"]);io.ORIGINS[key]=pivot
        orig=io.read_surface(raw,100,pivot);m=io.Surface()
        splice=pivot[0]*side+10.2
        for f,s in zip(orig.faces,orig.slots):
            if min(v[0]*side for v in f)>=splice-.0005:
                m.faces.append(f);m.slots.append(s)
        original_tip=len(m.faces)
        base=mast.frame(m,np.array([0.,pivot[1],deck_top]),side*mast.X,side*mast.Y)
        def profile(w,lo,hi,relief):
            return np.array([[-w+.65,lo],[w-.65,lo],[w,lo+.62],[w,lo+1.1],
                [w-relief,lo+1.54],[w-relief,hi-1.65],[w,hi-1.25],[w,hi-.58],
                [w-.65,hi],[-w+.65,hi],[-w,hi-.58],[-w,hi-1.25],
                [-w+relief,hi-1.65],[-w+relief,lo+1.54],[-w,lo+1.1],[-w,lo+.62]])
        # A shallow folded web climbs outside the platform and meets the original pin casting.
        stations=[(96.0,4.70,-7.2,-2.2,.28),(98.4,4.70,-7.2,-1.5,.28),
                  (102.,4.15,-5.8,1.4,.52),(109.,4.55,.7,7.0,.75),
                  (splice,5.35,pivot[2]-deck_top-1.92,pivot[2]-deck_top+3.4,1.20)]
        base.loft([r[0] for r in stations],[profile(*r[1:]) for r in stations],[0]*4)
        # Drop the end caps at the splice and the flange; the first is continuous with
        # the original casting and the second terminates inside its side flange.
        cut=[]
        for i,f in enumerate(m.faces[original_tip:],original_tip):
            xs=np.array(f)[:,0]*side
            if min(abs(xs-splice).max(),abs(xs-96.).max())<.001: cut.append(i)
        m.faces=[f for i,f in enumerate(m.faces) if i not in cut]
        m.slots=[s for i,s in enumerate(m.slots) if i not in cut]
        p=mast.frame(m,np.array([0,pivot[1],deck_top-4.8]),side*mast.X,side*mast.Y)
        p.loft([94.75,95.20,96.12,96.40],
               [mast.stair.section(w,h,.75) for w,h in [(9.5,3.8),(9.6,3.9),(9.6,3.9),(9.3,3.6)]],[0]*3)
        for dy in (-6.9,6.9):
            bolt=mast.frame(m,np.array([0,pivot[1]+dy,deck_top-4.8]),side*mast.X,side*mast.Y)
            ring=np.column_stack((np.cos(np.arange(6)*np.pi/3),np.sin(np.arange(6)*np.pi/3)))
            bolt.loft([96.32,96.55,96.87],[ring*1.18,ring*1.25,ring*1.12],[1,1])
        # Check both halves of the splice share the full cross section.
        def rim(fs):
            return {tuple(np.round(v[:3],3)) for f in fs for v in f if abs(side*v[0]-splice)<.0005}
        assert rim(m.faces[:original_tip])==rim(m.faces[original_tip:]) and len(rim(m.faces[:original_tip]))==16
        # Clip triangle edges against the load plane to find the actual innermost metal above it.
        exposed=[]
        for f in np.asarray(m.faces)[:,:,:3]:
            for a,b in zip(f,np.roll(f,-1,axis=0)):
                if a[2]>=deck_top:exposed.append(a[0]*side)
                if (a[2]>deck_top)!=(b[2]>deck_top):
                    exposed.append(side*(a+(b-a)*(deck_top-a[2])/(b[2]-a[2]))[0])
        assert min(exposed)>95. and np.max(np.abs(np.asarray(m.faces)[:,:,0]))<=135
        rows[key]=io.register(key,m,r["slotAssets"],list(raw["UV"]),r["sha256"],
                             dict(sourcePivotCm=pivot.tolist()))
        notes.append(dict(id=key,innerAboveDeckCm=min(exposed),originalTipTriangles=original_tip,
                          spliceVertices=16,pinCenterAbsXcm=130.0,sideFlangeEmbedCm=.25))
    (out/"manifest.json").write_text(json.dumps({"parts":rows},indent=2))
    (out.parent/"fit.json").write_text(json.dumps(dict(sides=notes,aboveDeckClearWidthCm=sum(n["innerAboveDeckCm"] for n in notes)),indent=2))

if __name__=="__main__": make()
