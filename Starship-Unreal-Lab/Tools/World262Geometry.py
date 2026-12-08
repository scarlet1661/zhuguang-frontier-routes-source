"""Independent native-map -> station-frame interface and conservative envelope review."""
from pathlib import Path
import hashlib,json,math,sys
import numpy as np
LAB=Path(__file__).resolve().parents[1];ROOT=LAB.parent
E=LAB/'Automation/Evidence/World262-20261031'
KIT=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-02-near-stations-v1/staging-p0'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def site(v):return (np.asarray(v,dtype=float)[[1,0,2]]/100).tolist()
def obj(p):
    vs=[];parts={};name=''
    for line in p.read_text().splitlines():
        t=line.split()
        if not t:continue
        if t[0]=='v':vs.append([float(x) for x in t[1:4]])
        elif t[0]=='o':name=t[1];parts.setdefault(name,[])
        elif t[0]=='f':
            f=[int(x.split('/')[0])-1 for x in t[1:]]
            for i in range(1,len(f)-1):parts[name].append([vs[f[0]],vs[f[i]],vs[f[i+1]]])
    return {k:np.asarray(v) for k,v in parts.items()}
def hits(tris,lo,hi):
    lo=np.asarray(lo);hi=np.asarray(hi);center=(lo+hi)*.5;extent=(hi-lo)*.5
    t=tris[np.all(tris.max(axis=1)>=lo,axis=1)&np.all(tris.min(axis=1)<=hi,axis=1)]-center
    if not len(t):return 0
    edges=np.roll(t,-1,axis=1)-t
    axes=[np.broadcast_to(a,(len(t),3)) for a in np.eye(3)]
    axes += [np.cross(edges[:,0],edges[:,1])]
    axes += [np.cross(edges[:,i],a) for i in range(3) for a in np.eye(3)]
    ok=np.ones(len(t),dtype=bool)
    for a in axes:
        p=np.einsum('tvc,tc->tv',t,a);r=np.abs(a)@extent
        ok&=(p.min(axis=1)<=r+1e-8)&(p.max(axis=1)>=-r-1e-8)
    return int(ok.sum())
def main():
    run=Path(sys.argv[1]).resolve();assert run.parent==E.resolve()
    state=read(run/'status.json');assert state['passed'] and state['productionUnchanged']
    native=read(run/'world262-native.json');assert native['passed']
    # Confirm algorithm against both a true crossing and a broadphase-only false positive.
    assert hits(np.array([[[0,0,-2],[0,0,2],[2,0,0]]]),[-1]*3,[1]*3)==1
    assert hits(np.array([[[.9,2,0],[2,.9,0],[2,2,0]]]),[-1]*3,[1]*3)==0
    b=native['shipStowedBoundsUEcm'];r=max(math.hypot(x,y) for x in (b['min'][0],b['max'][0]) for y in (b['min'][1],b['max'][1]))/100
    mech={k:site(v) for k,v in native['mechanismEnvelopeUEcm'].items()}
    # Continuous all-yaw superset, including sampled boarding/landing envelope,
    # plus 0.5 m fabrication/numerical clearance and measured lateral drift.
    r=max(r,max(math.hypot(x,y) for x in (mech['min'][0],mech['max'][0]) for y in (mech['min'][1],mech['max'][1])))
    drift=max(abs(f['positionUEcm'][1])/100 for s in native['stations'] for f in s['arrivalFrames'])
    hull={'min':[-r-drift-.5,-r-.5,min(b['min'][2]/100,mech['min'][2])-.5],'max':[r+drift+.5,50000+r+.5,max(b['max'][2]/100,mech['max'][2])+.5]}
    manifest=read(LAB/'SourceData/RuntimeWorld/import-manifest.json');meta={p['id']:p for p in manifest['parts']+manifest['colliders']}
    report={'task':'MAIN262','cpuOnly':True,'nativeEvidence':run.relative_to(LAB).as_posix(),'nativeSha256':sha(run/'world262-native.json'),'shipRadialM':r,'continuousYawFlightEnvelopeSiteM':hull,'sampledMechanismsEnvelopeSiteM':mech,'stations':[],'limits':['Level station arrival/departure and all yaw at the frozen corridor; arbitrary pitch/roll/manual detours still need candidate collision sweeps.','Mechanism union is a 161-pose installed-code diagnostic, not every independent mechanism combination.','Actor bounds measured in a native NullRHI copy; no candidate asset import or GPU acceptance.']}
    for st in native['stations']:
        sid=st['id'];groups=obj(KIT/f'obj/W02_{sid}_greybox.obj');intersections=[]
        for name,t in groups.items():
            intersections.append({'piece':name,'flight':hits(t,hull['min'],hull['max']),'mechanisms':hits(t,mech['min'],mech['max'])})
        selected=[]
        for p in st['componentsAtBerth']:
            m=meta.get(p['id']);bb=p['boundsUEcm'];low=site(bb['min']);high=site(bb['max'])
            if m and m['sourceId'].startswith(f'world/{sid}/FreightHangar/') and p['visible'] and 'mesh' in p:
                span=np.asarray(high)-low
                if high[2]>17 and max(span)>30:
                    selected.append({'id':p['id'],'source':m['sourceId'],'mesh':p['mesh'],'boundsSiteM':{'min':low,'max':high},'triangles':m['triangles'],'cameraResponse':p['camera']})
        roofs=[p for p in selected if p['triangles']==12 and abs(p['boundsSiteM']['min'][0]+18)<.01 and abs(p['boundsSiteM']['max'][0]-18)<.01 and p['boundsSiteM']['max'][2]>23]
        headers=[p for p in selected if p['triangles']==12 and abs(p['boundsSiteM']['min'][1]-47.3)<.01]
        assert len(roofs)==len(headers)==1,(sid,roofs,headers)
        roof=roofs[0];header=headers[0];rz=roof['boundsSiteM']['max'][2];hy=header['boundsSiteM']['max'][1]
        anchors=[dict(id='sign.front',positionSiteM=[0,hy+.05,18.3],normalSite=[0,1,0],upSite=[0,0,1],maxFaceM=[20,3],support=header['id'])]
        for side,x in [('left',-20),('right',20)]:anchors.append(dict(id='beacon.front.'+side,positionSiteM=[x,hy+.05,20.5],normalSite=[0,1,0],upSite=[0,0,1],maxFaceM=[.4,.8],support=header['id']))
        for side,x in [('left',-16),('right',16)]:
            for end,y in [('aft',38.5),('front',41)]:anchors.append(dict(id=f'crown.foot.{side}.{end}',positionSiteM=[x,y,rz],normalSite=[0,0,1],upSite=[0,1,0],maxFaceM=[1,1],support=roof['id']))
        frames=st['arrivalFrames'];g2=next(f for f in frames if f.get('firstAtOrBelow95m'));assert max(abs(f['pitchRadians']) for f in frames)<1e-6
        for a in anchors:a['positionUEcm']=[100*a['positionSiteM'][1],100*a['positionSiteM'][0],100*a['positionSiteM'][2]]
        report['stations'].append(dict(id=sid,geometryIntersections=intersections,passed=not any(p['flight'] or p['mechanisms'] for p in intersections),nativeReferencePieces=selected,mounts=anchors,actualArrival=dict(frames=len(frames),durationSeconds=frames[-1]['time'],g2=g2,cameraClampFrames=st['cameraClampFrames'],minimumBoomCm=st['minimumBoomCm']),hypotheticalInboundG2=st['authorG2WithNativeCamera']))
    report['passed']=all(s['passed'] for s in report['stations'])
    write(E/'engineering-review.json',report)
    print(json.dumps(dict(passed=report['passed'],radiusM=r,ports=[dict(id=s['id'],g2Yaw=s['actualArrival']['g2']['yawRadians'],g2CameraSiteM=site(s['actualArrival']['g2']['cameraSiteUEcm']),clamps=s['actualArrival']['cameraClampFrames'],minBoomCm=s['actualArrival']['minimumBoomCm'],mounts=len(s['mounts'])) for s in report['stations']]),ensure_ascii=False))
    assert report['passed']
if __name__=='__main__':main()
