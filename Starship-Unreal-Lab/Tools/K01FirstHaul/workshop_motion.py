"""Geometric regression on the production rest meshes. cm. Samples are not a
continuous-time proof, and hidden internal joints are not re-certified here.
An intersection with a moving neighbour is always evaluated in the SAME pose.
"""
import json, hashlib, sys
from pathlib import Path
from collections import defaultdict
import numpy as np
from hull_trial import tri, hazards, gasses, frusta, visible
from cladding import fixed, foundation, still, raw_frames, shared
from apertures import upgrades
from fittings import located, legs, flights, phase
from rib_loft import collect,catalog,CACHE

def spin(axis,deg):
    x,y,z=axis/np.linalg.norm(axis)
    K=np.array([[0,-z,y],[z,0,-x],[-y,x,0.]])
    a=np.radians(deg)
    return np.eye(3)+K*np.sin(a)+(K@K)*(1.-np.cos(a))

def vents():
    """WayfarerMechanisms, roof vent. Latch retracts before the cover turns.
    Exercise the test stroke only after the lid is out of the working space."""
    d=catalog()
    kit={s.name:s for s in collect(d,[k for k in d if 'Vent936' in k])}
    kit.update((s.name,s)for s in shared()if '935' in s.name)
    points={k:v.pivot for k,v in kit.items()}
    L=np.array([.99989,0.,-.01455]);R=np.array([.99802,0.,-.06288])
    pivot=points['SM_K01_Roof935Cover']
    O=points['SM_K01_Vent936Rotor']
    P=points['SM_K01_Vent936Motor']
    B=points['SM_K01_Vent936Rod']
    data=defaultdict(list)
    for t in np.r_[np.linspace(0,.16,6),np.linspace(.16,1.,23)[1:]]:
        grip=50.*phase(t,0.,.16)
        swing=spin(L,-78.*phase(t,.16,1.))
        for k,s in kit.items():
            if k.endswith(('Cover','Latch','Pinion','Guides','Dogs','Cam')):
                v=s.xyz
                if k.endswith(('Latch','Pinion','Cam')):
                    v=(v-s.pivot)@spin(L,grip if k.endswith('Cam')else -grip).T+s.pivot
                if k.endswith('Dogs'):v=v+np.array([0.,7.2*np.sin(np.radians(grip)),0.])
                data[k].append((v-pivot)@swing.T+pivot)
    for t in np.linspace(0.,1.,19):
        twist=spin(R,-14.5*phase(t,0,1.))
        pin=twist@(B-O)+O
        cross=np.cross(B-P,pin-P)
        align=spin(cross,np.degrees(np.arctan2(np.linalg.norm(cross),(B-P)@(pin-P)))) if t>0 else np.eye(3)
        for k,s in kit.items():
            if k.endswith(('Blade','Rotor')):data[k].append((s.xyz-O)@twist.T+O)
            if k.endswith(('Motor','Rod')):
                anchor=pin if k.endswith('Rod') else P
                data[k].append((s.xyz-s.pivot)@align.T+anchor)
    if len(data)!=10: raise ValueError(sorted(data))
    return data

def trial():
    from cladding import press_glass
    a,skin,c,*_=press_glass()
    structure=a+skin+c
    fitted=upgrades()
    moving={}; failures=[]
    def sample(key,geom,parts):
        r=hazards(geom,parts)
        moving[key]=moving.get(key,0)+1
        if r:
            fail=(key,moving[key],r)
            if moving[key]<3 or len(failures)<4:print(fail,flush=True)
            failures.append(fail)
    if not cases or 'vent' in cases:
        sample('cooler',skin,vents())
        sample('jets',skin,{'full':list(gasses())})
    if not cases or 'entry' in cases:
        for key,sg in [('PortSkinFwd84',1),('PortSkinAft84',-1)]:
            sample(key,structure,{'sweep':[fitted[key].xyz+[x*sg,0,0]for x in np.linspace(0,95,39)]})
    if not cases or 'ladder' in cases:
        well=[p for p in skin if p.name.startswith('Well')]
        neighbours=[p for p in structure if not p.name.startswith('Well')]
        assert len(well)==4 and any(p.name=='SM_K01_FlushBay' for p in neighbours)
        # A successful stroke says nothing about the cuts around fixed pin
        # seats. Test the fully seated sleeve against its actual foundation.
        sample('pinSeats',well,{'surround':[tri(neighbours)]})
        for t in np.unique(np.r_[np.linspace(0,1,27),.09,.38,.40,.62,.69,.77,.82,.84,.85,.92]):
            seq=list(flights(t,phase(t,.74,1.)))
            upd=[e for e in seq if e[1] in fitted]
            older=list(located(seq))
            fresh=list(located(upd,fitted))
            sample('stair',structure,{'new_ladder':[tri(fresh)]})
            sample('well',well,{'orig_ladder':[tri(older)]})
            for g in fresh:
                sample(g.name,[g],{'neighbours':[s.xyz for s in older+fresh if s.name!=g.name]})
    if not cases or 'gear' in cases:
        foot=[s for s in skin if s.p[:,2].min()<-20]
        for t in np.unique(np.r_[np.linspace(0,.365,24),.032,.335,.38,np.linspace(.38,1.,17)]):
            seq=list(legs(t))
            org=list(located(seq))
            panels=list(located([u for u in seq if u[1] in fitted],fitted))
            sample('gear',foot,{'linkage':[s.xyz for s in org if 'Cassette' not in s.name]})
            if t<=.365:sample('gear_lid',panels,{'body':[tri(structure)]})
            for a in panels:
                sample(a.name,[a],{'strut':[s.xyz for s in org+panels if s.name!=a.name and s.name[:2]==a.name[:2]]})
    if not cases or 'eye' in cases:
        eyes=list(frusta(raw_frames(),still(),[0,49,-49,76,-76],1920))
        rows=visible(skin,eyes)
        print('1080p aperture',rows,flush=True)
        if any(hit for _,_,hit in rows):failures.append(('aperture',rows))
    print(moving,len(failures),'failed poses',flush=True)
    return {'samples':moving,'failures':failures,'source':{f.name:hashlib.sha256(f.read_bytes()).hexdigest()
          for f in (Path(__file__).parent/n for n in ('workshop_motion.py','liner_seat.py','mullion50.py','sternpost49.py','pressform48.py','hotliner.py','brow.py','canopy.py','cladding.py','sill.py','afterdeck.py',
          'trunnions.py','apertures.py','loft_deck.py','foils.py','crowns.py','haunch44.py','chine45.py','well46.py','cowling43.py','fittings.py','pumps41.py'))}}

if __name__=='__main__':
    cases=set(sys.argv[1:])
    if cases-{'vent','gear','eye','ladder','entry'}:raise SystemExit(str(cases))
    record=trial()
    if not cases:(CACHE/'kinematics.json').write_text(json.dumps(record,indent=2))
    if record['failures']:raise SystemExit(1)
