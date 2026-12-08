"""Right fore landing foot A2: a transverse downlock in the near forward link."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01ForeFootA896 import study as a
from K01ForeShoe895 import study as base

OUT = base.LAB / 'Automation/Evidence' / HERE.name
X, Z = 472.8, -100.0
LOCK_TRAVEL = 14.3
TIP_Y = 182.9
PIN_R = 2.20
BORE_R = 2.43
NEAR_ARM = 'arm-459'
NEW = {}
GUIDE_INNER = 185.7
GUIDE_OUTER = 198.5


def tube(name, y0, y1, outside, inside, mat, group):
    # Actual bores, including end faces. Normals are outward in Blender coordinates.
    count = 64
    angles = np.arange(count) * (2 * math.pi / count)
    rings = [np.column_stack((X+r*np.cos(angles), np.full(count, y), Z+r*np.sin(angles)))
             for y,r in [(y0,outside),(y1,outside),(y1,inside),(y0,inside)]]
    faces = [[i*count+j, ((i+1)%4)*count+j, ((i+1)%4)*count+(j+1)%count, i*count+(j+1)%count][::-1]
             for i in range(4) for j in range(count)]
    ob = base.mesh(name, np.vstack(rings), faces, mat, group)
    for f in ob.data.polygons:
        f.use_smooth = f.index//count in (0,2)
    return ob


def shaft(name, y0, y1, radius, mat, group):
    return a.pin(name,(X,y0,Z),(X,y1,Z),radius,mat,group,64)


def prepare():
    parts,piv = base.stock.load(base.BASE)
    raw = {k:base.stock.tris(v,piv[k]) for k,v in parts.items()}
    receipt = json.loads((base.OUT.parent/base.BASE.name/'construction.json').read_bytes())
    shell = np.asarray(base.stock.prior.load(base.BASE.name,base.stock.KEY)[0].faces)[:receipt['newFixedFrom'],:,:3]
    a.cap = np.asarray(base.stock.prior.load(base.BASE.name,base.stock.FOOT)[0].faces)[:receipt['newCheekFrom'],:,:3]
    a.pad = raw['part_02219']
    bpy.ops.wm.read_factory_settings(use_empty=True)
    a.scene = bpy.context.scene
    a.green = base.material('K-01 frame paint',(.31,.34,.28),.35)
    a.olive = base.material('Forged arm enamel',(.245,.28,.235),.46,.39)
    a.bronze = base.material('Bronze wear face',(.37,.235,.092),.68)
    a.gun = base.material('Black oxide',(.075,.091,.09),.62)
    a.steel = base.material('Pin and piston steel',(.58,.62,.63),.80,.25)
    a.rubber = base.material('Original rubber',(.028,.030,.028),.02,.72)
    a.shoe = base.material('Foot cast steel',(.245,.258,.238),.53)
    hull = base.material('Shell paint',(.55,.54,.48),.26)
    floor = base.material('Deck',(.17,.195,.21),.16,.65)
    a.body=[]; a.doors={}; a.localtrees={}
    for key,tr in {**raw,base.stock.KEY:shell}.items():
        if key in [f'part_{i:05}' for i in range(2214,2220)]:
            continue
        q=tr[((tr.min(1)<[710,410,115])&(tr.max(1)>[230,45,-181])).all(1)]
        if len(q):
            shutter = key in ['part_02205','part_02206','part_02212']
            ob=base.rawmesh(key,q,a.gun if shutter else hull,a.body)
            if shutter:a.doors[key]=ob
            else:a.localtrees[key]=base.stock.tree(q)
    a.bench=a.box('Cutaway shell strip',(447,249,-62),(194,34,9),hull,[],2)
    a.box('Hangar floor',(445,180,-164.55),(2600,2600,2),floor,[],0)
    a.cam=a.make_studio()
    a.build()
    return raw


def install_lock():
    groups=a.GROUPS
    near=next(ob for ob in groups[NEAR_ARM] if ob.name.startswith('Forging')
              and abs(base.tri_world(ob)[:,:,1].mean()-192)<.05)
    # Put the locking bore on a forged ear ahead of the arm. A bore in the
    # main web puts the fixed receiver in the stowing aft foot lug's envelope.
    for modifier in list(near.modifiers):
        bpy.context.view_layer.objects.active=near
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    shoulder=[(459,-94.7),(462.8,-92.9),(467.1,-94.5),(471.1,-94.7),
              (474.2,-94.9),(477,-97.4),(477.9,-100),(477,-102.7),
              (474.1,-104.8),(468.2,-104.9),(465.9,-107.8),(465.1,-110.7),
              (461,-112.4),(459.5,-109)]
    tab=a.channel('Forged locking ear blank',shoulder,192,5.0,a.olive,[])
    mod=near.modifiers.new('Integral locking ear','BOOLEAN')
    mod.operation='UNION';mod.solver='EXACT';mod.object=tab
    bpy.context.view_layer.objects.active=near
    bpy.ops.object.modifier_apply(modifier=mod.name)
    base.dispose([tab])
    a.eye(near,X,192,Z,3.55,8)
    a.bevel(near,.2)
    fixed=a.F; arm=groups[NEAR_ARM]; bolt=groups['slide bolt']
    before={ob for items in groups.values() for ob in items}
    liner=tube('Moving eye / interference-fit bushing',188.5,195.5,3.565,BORE_R,a.bronze,arm)
    tube('Outer shoulder of moving eye',194.45,195.5,4.10,3.54,a.bronze,arm)
    # Both ears reach the stationary crosshead. The fork is open on the
    # fold-out side, so the link can leave the clevis once the pin withdraws.
    outline=[(461.5,-74.8),(468.0,-74.8),(474.4,-84.6),(479.0,-96.0),
             (478.7,-102.0),(476.3,-104.0),(473.4,-104.7),(470.5,-104.1),
             (468.0,-103.3),(467.2,-100.1),(468.2,-96.2),(469.1,-90.2),
             (467.1,-85.1),(463.1,-80.6)]
    ears=[]
    for name,y in [('Inner',GUIDE_INNER),('Outer',GUIDE_OUTER)]:
        ob=a.channel(name+' stationary fork ear',outline,y,3.4,a.green,fixed)
        a.eye(ob,X,y,Z,3.30,5)
        a.bevel(ob,.35)
        ears.append(ob)
        tube(name+' fixed guide bushing',y-1.7,y+1.7,3.32,BORE_R,a.gun,fixed)
    steel=shaft('Downlock shear pin',TIP_Y,204.9,PIN_R,a.steel,bolt)
    a.bevel(steel,.15)
    amber=base.material('Ochre position collar',(.58,.32,.055),.46,.35)
    shaft('Moving indicator collar',204.3,206.2,3.32,amber,bolt)
    shaft('Release piston rod',205.7,225.6,1.44,a.steel,bolt)
    shaft('Captive piston',225.3,227.4,3.07,a.gun,bolt)
    tube('Release cylinder',222.7,243.0,4.10,3.21,a.olive,fixed)
    tube('Rod guide / gland',221.7,224.6,3.69,1.55,a.gun,fixed)
    shaft('Cylinder blind cap',242.5,244.2,4.22,a.olive,fixed)
    # Two rails fasten the actuator to the outboard ear, leaving a long
    # inspection window through which the travel of the collar is visible.
    for side in (-1,1):
        xx=X+side*4.00
        a.box('Actuator cradle return',(xx,211.7,Z+2.15),(1.45,24.5,2.50),a.olive,fixed,.38)
    tube('Cradle end ring',222.8,225.5,5.05,4.00,a.green,fixed)
    fresh={ob for items in groups.values() for ob in items}-before
    for role,items in groups.items():
        for ob in items:
            if ob in fresh or ob==near: NEW[ob]=role
    return near,liner,steel,ears


def sequence(progress):
    # Leave a positive dwell with the pin fully clear before moving the heavy
    # links. Reverse this exact sequence on deployment, including the dwell.
    def ramp(v):
        v=np.clip(v,0.,1.)
        return float(v*v*(3-2*v))
    return ramp(progress/.24),ramp((progress-.30)/.70)


def pose(progress):
    release,leg=sequence(progress)
    mats,delta,_=a.position(leg)
    mats['slide bolt']=a.trs(np.array([0.,release*LOCK_TRAVEL,0.])*base.SCALE)
    return mats,delta,release,leg


def bounds(tr):
    return tr.min(axis=(0,1)),tr.max(axis=(0,1))


def validate(raw,geometry,near,liner,steel,ears):
    # Only pairs involving a newly made/altered piece need fresh coverage.
    role={ob:k for k,items in a.GROUPS.items() for ob in items}
    fixed='fixed'
    crossings={}
    linked=set()
    for ear in ears:
        ear_tree=base.stock.tree(geometry[ear])
        for ob in a.F:
            if ob.name.startswith('Crossbeam') and ear_tree.overlap(base.stock.tree(geometry[ob])):linked.add(ear.name)
    floor=float(a.pad[:,:,2].min())
    pad_obj=next(ob for ob in a.P if ob.name=='Original sole rubber')
    readings=[]
    for idx in range(101):
        u=idx/100
        mats,_,release,leg=pose(u)
        geo={ob:(a.transformed(tr,mats[role[ob]]) if role[ob]!=fixed else tr) for ob,tr in geometry.items()}
        trees={}
        def tree(ob):
            if ob not in trees:trees[ob]=base.stock.tree(geo[ob])
            return trees[ob]
        boxes={ob:bounds(g) for ob,g in geo.items()}
        def note(key):
            crossings.setdefault(key,[]).append(idx)
        panels={k:base.stock.tree(raw[k]+base.stock.panel_shift(k,base.stock.params(1-u)[2])) for k in a.doors}
        for ob in NEW:
            lo,hi=boxes[ob]
            if role[ob]==fixed and idx>0:
                casing=panels
            else:casing={**a.localtrees,**panels}
            for key,ref in casing.items():
                if ref.overlap(tree(ob)):note(ob.name+' / '+key)
            for other in geometry:
                if role[other]==role[ob] or (other in NEW and ob.name>=other.name):continue
                low,high=boxes[other]
                if np.all(hi>=low) and np.all(high>=lo) and tree(ob).overlap(tree(other)):
                    note(ob.name+' / '+other.name)
        tip=boxes[steel][0][1]
        inner_lo,inner_hi=boxes[ears[0]]
        ring_lo,ring_hi=boxes[liner]
        readings.append(dict(progress=u,release=release,leg=leg,liftCm=round(float(boxes[pad_obj][0][2]-floor),4),
                             tipY=round(float(tip),4), movingEyeOverlap=max(0,min(ring_hi[1],boxes[steel][1][1])-max(tip,ring_lo[1])),
                             innerBearingOverlap=max(0,min(inner_hi[1],boxes[steel][1][1])-max(tip,inner_lo[1])),
                             clearanceCm=round(float(tip-ring_hi[1]),4)))
    # Negative control: hold the bolt engaged, then force the linkage to
    # fold. The first intersection must occur in the actual pin and moving eye.
    forced=None
    for deg in np.arange(.05,3.01,.05):
        rot=a.around([459.,180.,-87.],math.radians(deg))
        ring=base.stock.tree(a.transformed(geometry[liner],rot))
        if ring.overlap(base.stock.tree(geometry[steel])):
            forced=round(float(deg),2);break
    first=next(r for r in readings if r['leg']>0)
    deployed=readings[0]
    report=dict(sampleCount=len(readings),scope='isolated CPU mesh study, new and modified part pairs',
                intersectingPairs={key:[min(v),max(v)] for key,v in crossings.items()},
                anchoredForkEars=sorted(linked), pinTravelCm=round(readings[-1]['tipY']-deployed['tipY'],3),
                engagedEyeWidthCm=round(deployed['movingEyeOverlap'],3),
                engagedInnerEarWidthCm=round(deployed['innerBearingOverlap'],3),
                firstFoldClearanceCm=first['clearanceCm'],blockedAtForcedFoldDeg=forced,
                liftCm=readings[-1]['liftCm'],fullyWithdrawnAtProgress=.24,
                linkageStartsAfterProgress=.30,returnsToLockAfterLanding=True)
    assert all(not r['leg'] or r['release']==1 for r in readings)
    assert all(r['liftCm']<.001 for r in readings if r['release']<1)
    (OUT/'checks.json').write_text(json.dumps(report,indent=2))
    print('DOWNLOCK',report,flush=True)
    return report


def controllers():
    roots={}
    for role,objects in a.GROUPS.items():
        root=bpy.data.objects.new('Motion / '+role,None)
        a.scene.collection.objects.link(root)
        root.empty_display_size=.07
        for ob in objects:ob.parent=root
        roots[role]=root
    return roots


def animate(roots):
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    a.scene.frame_start=1;a.scene.frame_end=81
    a.scene.render.fps=24
    for i in range(81):
        u=(40-abs(40-i))/40
        mats,_,_,_=pose(u)
        for role,root in roots.items():
            if role=='fixed':continue
            root.rotation_mode='XYZ'
            root.matrix_world=mats[role]
            root.keyframe_insert(data_path='location',frame=i+1)
            root.keyframe_insert(data_path='rotation_euler',frame=i+1)
        for key,ob in a.doors.items():
            ob.location=base.stock.panel_shift(key,base.stock.params(1-u)[2])*base.SCALE
            ob.keyframe_insert(data_path='location',frame=i+1)
    for label,i in [('DOWN / PIN IN',1),('PIN CLEAR',11),('FOLD',13),('STOWED',41),('DOWN / PIN CLEAR',69),('DOWN / PIN IN',81)]:
        a.scene.timeline_markers.new(label,frame=i)
    a.scene.frame_set(1)


def section_views():
    # A real longitudinal cut through the fork and its bushings. Leave the
    # pin intact so its tip is visible relative to the two ends of the eye.
    tool=a.box('Review section plane',(X+25,209,Z),(50,100,70),a.gun,[],0)
    tool.hide_render=True
    mods=[]
    for ob,role in NEW.items():
        if role=='slide bolt':continue
        mod=ob.modifiers.new('Inspection only / through bore','BOOLEAN')
        mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=tool
        mods.append((ob,mod))
    for name,frame in [('bore-engaged',1),('bore-withdrawn',11)]:
        a.scene.frame_set(frame)
        draw(name,[X,203,Z],(1,-.17,.035),.66)
    for ob,mod in mods:ob.modifiers.remove(mod)
    base.dispose([tool])


def draw(name,aim,direction,width,cut=True):
    try:
        original=a.OUT
        a.OUT=OUT
        a.view(name,direction,aim,width,cut)
    finally:
        a.OUT=original


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    raw=prepare()
    near,liner,bolt,ears=install_lock()
    bpy.context.view_layer.update()
    geometry={ob:base.tri_world(ob) for objects in a.GROUPS.values() for ob in objects}
    report=validate(raw,geometry,near,liner,bolt,ears)
    if '--measure' in sys.argv:return
    assert not report['intersectingPairs'],report['intersectingPairs']
    assert len(report['anchoredForkEars'])==2 and 0<report['blockedAtForcedFoldDeg']<1.5
    assert report['firstFoldClearanceCm']>1.5 and report['engagedInnerEarWidthCm']>3.3
    animate(controllers())
    # Same isolated and assembly cameras as A1 for the deployed comparison.
    draw('mounted',[451,180,-110],(.33,-1,.15),3.35,False)
    draw('cut',[451,180,-110],(.79,-.78,.08),2.16)
    # Additional oblique turns the transverse bolt travel into a long visible
    # motion across the frame, while preserving the linkage behind the guides.
    close=[472,208,-99]
    direction=(.88,-.58,.08)
    for name,frame in [('locked',1),('released',11),('arm-away',26)]:
        a.scene.frame_set(frame)
        draw(name,close,direction,1.03)
    section_views()
    a.scene.render.resolution_percentage=70
    for i in range(41):
        a.scene.frame_set(i+1)
        draw(f'cycle-{i:02}',[449,187,-111],(.82,-.72,.06),2.25)
    a.scene.frame_set(1)
    a.scene.render.resolution_percentage=100
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'K01-A2-downlock.blend'),compress=True)
    print('READY',OUT,flush=True)

if __name__=='__main__':main()
