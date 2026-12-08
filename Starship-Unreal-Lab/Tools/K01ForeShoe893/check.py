"""Read back both FBXs. Sweep the installed K-01 landing transforms and photograph the assemblies in clay."""
import sys,json
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ForeShoe893.model.build import FOOT,KEY,BASE,OUT,GEAR,io,prior
from K01RailTurn891.check_turn import site,assembly,clay

def tris(raw,origin):
    return (raw['V']*[100,-100,100]+origin)[raw['corners'][site.fbx.triangles(raw)]]
def tree(p):
    v=p.reshape(-1,3);return BVHTree.FromPolygons(v.tolist(),np.arange(len(v)).reshape(-1,3).tolist(),all_triangles=True)
def nearby(p):
    return p[((p.min(1)<[650,365,40])&(p.max(1)>[335,80,-165])).all(1)]
def load(case=HERE):
    scene,piv=assembly()
    rows={r['id']:r for r in json.loads((HERE.parents[1]/'SourceData/import-manifest.json').read_bytes())['parts']}
    ids={f'part_{i:05}' for i in [2205,2206,2212,2214,2215,2216,2217,2219]}
    scene.update(site.fbx.batch_models(HERE.parents[1]/'SourceData/FBX/batch_010.fbx',ids))
    for k in ids:piv[k]=rows[k]['origin']
    for k in (FOOT,KEY):
        scene[k]=site.fbx.batch_models(case/'model'/(k+'.fbx'),{k})[k]
    return scene,piv
def params(land):
    def smooth(v):
        t=np.clip(v,0,1);return t*t*(3-2*t)
    t=1-smooth((land-.15)/.8);a=-t*np.pi*.46
    c,s=np.cos(a),np.sin(a)
    return np.array([[c,0,s],[0,1,0],[-s,0,c]]),28*t,smooth(land/.18)
HINGE=np.array([500,150,-55])
def pose(p,r,lift):return (p-HINGE)@r.T+HINGE+[0,0,lift]
def panel_shift(id,opening):return np.array([0,-(54 if id=='part_02205' else 106)*opening,0 if id=='part_02205' else 3*opening])
def main(case=HERE):
    out=OUT.parent/case.name
    scene,piv=load(case)
    parts={k:tris(s,piv[k]) for k,s in scene.items()}
    fixed,_,_=prior.load(case.name,KEY);f=np.asarray(fixed.faces)
    receipt=json.loads((out/'construction.json').read_bytes())
    fixed_new=f[receipt['newFixedFrom']:,:,:3]
    raw,_,_=prior.load(case.name,FOOT);foot=np.asarray(raw.faces)[:,:,:3]
    shank=foot[receipt['newCheekFrom']:]
    original=site.fbx.batch_models(GEAR/(FOOT+'.fbx'),{FOOT})[FOOT]
    original=tris(original,piv[FOOT]); pad=parts['part_02219']
    assert abs(foot[:,:,2].min()-original[:,:,2].min())<.005
    assert abs(foot[:,:,2].min()-pad[:,:,2].max())<.005
    old_hull=nearby(f[:receipt['newFixedFrom'],:,:3])
    mov=['part_%05d'%k for k in (2214,2215,2216,2217,2218,2219)]
    doors=['part_%05d'%k for k in (2205,2206,2212)]
    fixed_groups={KEY:tree(np.concatenate([fixed_new,old_hull]))}
    for k,p in parts.items():
        if k in [KEY,*mov,*doors]:continue
        a=nearby(p)
        if len(a):fixed_groups[k]=tree(a)
    shell=tree(fixed_new)
    leg_attached={k:len(tree(shank).overlap(tree(parts[k]))) for k in mov if k not in (FOOT,'part_02219')}
    hits={};baseline_shutter_contacts=[];new_shank_contacts=[];samples=[]
    for t in np.linspace(0,1,201):
        rot,lift,op=params(t);toe=tree(pose(foot,rot,lift))
        old_toe=tree(pose(original,rot,lift));new_shank=tree(pose(shank,rot,lift))
        panels={k:tree(parts[k]+panel_shift(k,op)) for k in doors}
        notes={}
        for k,ob in {**fixed_groups,**panels}.items():
            count=len(toe.overlap(ob))
            if count:notes['shoe vs '+k]=count
            if new_shank.overlap(ob):new_shank_contacts.append((float(t),k))
            if k in panels and old_toe.overlap(ob):baseline_shutter_contacts.append((round(float(t),3),k))
        for k in [*mov,*doors]:
            ob=panels[k] if k in panels else tree(pose(parts[k],rot,lift))
            n=len(shell.overlap(ob))
            if n:notes['cowl vs '+k]=n
        if notes:
            for k,v in notes.items():
                hits.setdefault(k,[]).append([round(float(t),3),v])
        if round(t*200)%25==0:samples.append(dict(landing=float(t),angleDeg=float(np.degrees(np.arctan2(rot[0,2],rot[0,0]))),hidden=bool(t<=.15)))
    report=dict(samples=201,mechanism='WayfarerMechanisms::LandingPose',poses=samples,
        collisions={k:dict(first=v[0],last=v[-1],maxPairs=max(n for _,n in v)) for k,v in hits.items()},
        neighbourCount=len(fixed_groups),shankVsOriginalRods=leg_attached,soleJointErrorCm=float(abs(foot[:,:,2].min()-pad[:,:,2].max())),
        newShankContacts=new_shank_contacts,oldPadShutterContacts=baseline_shutter_contacts,
        toePivot=piv[FOOT],fixedCowlToMovingShoeLateralCm=float(fixed_new[:,:,1].min()-foot[:,:,1].max()))
    (out/'sweep.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report['collisions']),leg_attached,flush=True)
    assert not new_shank_contacts and not any(leg_attached.values())
    for pair,intersections in hits.items():
        assert pair.startswith('shoe vs ') and all(t<=.15 and (t,pair[8:]) in baseline_shutter_contacts for t,n in intersections),pair
    # Use deployed door positions for the assembled grey shots, as in the client.
    for k in doors:
        scene[k]=dict(scene[k]);scene[k]['V']=scene[k]['V']+panel_shift(k,1)*[.01,-.01,.01]
    dest=out/'review';dest.mkdir(exist_ok=True)
    clay.main((scene,piv),dest,solid=True,views=[('deployed',(4.54,-2.27,-.86),(.29,-1,.12),3.55),
        ('heel',(4.54,-2.27,-.86),(-.70,-1,-.045),3.65)])
    # Unobstructed view of just the fixed and moving subassemblies in the deployed
    # and last visible retracted poses. The runtime hides the leg at Landing <= .15.
    if '--poses' in sys.argv:
        for t,label in [(1.,'down'),(.155,'folded')]:
            r,lift,op=params(t)
            chosen={};origin={}
            for k in [*mov,*doors]:
                raw=dict(scene[k]);v=raw['V']*[100,-100,100]+piv[k]
                if k in mov:
                    v=pose(v,r,lift);raw['N']=(raw['N']*[1,-1,1])@r.T*[1,-1,1]
                else:v=v+panel_shift(k,op)-panel_shift(k,1)
                raw['V']=v*[.01,-.01,.01];chosen[k]=raw;origin[k]=[0,0,0]
            # Stand-alone moving parts make the path and the retained rubber pad visible.
            clay.main((chosen,origin),dest,solid=True,views=[(label,(4.9,-1.8,-.88),(.35,-1,.06),2.80)])
if __name__=='__main__':main()
