"""Isolated west-bay route definitions and a Shipping transfer-model probe."""
import copy
import sys
import math
from pathlib import Path
from hangar646 import L, family, flight_audit, probe, seed, read, write, ref, sha

out = L/'Automation/Evidence/WestLoading654'
pkg = family/'analysis-west-hangar-loading-p0'
binding = L/'Content/Vessels/C03/bindings.json'
normal = out.parent/'Tank650/normal/static.json'
observer = Path(__file__).with_suffix('.inl')

def admit():
    header = read(family/'handoff-main651-west-hangar-loading.json')['deliver']
    manifest = pkg/'SHA256SUMS.txt'
    assert sha(manifest) == header['sha256sums'] == 'd60cb70df985d89deb0691ecf62b2306d8f75af3d648fbd6e2c176788b07b041'
    rows = {n:h for h,n in (s.split(maxsplit=1) for s in manifest.read_text('utf-8-sig').splitlines())}
    assert len(rows)+1 == header['files'] == 9
    assert set(rows) == {f.relative_to(pkg).as_posix() for f in pkg.rglob('*') if f.is_file() and f!=manifest}
    assert all(sha(pkg/p)==h for p,h in rows.items())
    layout = read(pkg/'data/loading-plan.json')
    for s in layout['sources'].values(): assert sha(L.parent/s['path'])==s['sha256'],s
    return layout

def key(time, rover, case=None, **motion):
    return dict(time=round(time,5),roverCm=rover,caseCm=rover if case is None else case,
                **(dict(door=0,platform=0,ground=0,deck=0,liftCm=0,gateCm=0)|motion))

def tracks():
    layout=admit()
    installed=read(binding)
    data=copy.deepcopy(installed['routes'])
    slots=read(L/'SourceData/runtime-cargo-bindings.json')['motion']['cargoSlots']
    sets={}
    for ship in ('C03','K01'):
        origin=layout['geometry'][ship.lower()+'Origin']
        height=-260 if ship=='C03' else -163.5
        result=[]
        for i,route in enumerate(layout['routes'][ship]['loaded']):
            # Last point is the ramp/platform, penultimate is park.
            xy=route['path'][:-1]
            points=[[round((x-origin[0])*100,3),round((y-origin[1])*100,3),height] for x,y in xy]
            dest=next(r for r in layout['points'] if ship in r['ship'] and r['what']==f'新收货点 {i}')
            if ship=='C03': assert points[0][:2]==dest['shipLocalCm']
            else:
                u=dest['unityShipM']
                assert max(abs(a-b) for a,b in zip(points[0],[u[2]*100,u[0]*100,u[1]*100]))<.001
            # Time is prototype travel time at 1 m/s; turns use authored vertices.
            times=[0.]*len(points)
            for j in reversed(range(len(points)-1)):times[j]=times[j+1]-math.dist(points[j],points[j+1])/100
            base=dict(liftCm=height)
            keys=[key(times[0]-1,points[0],**base)]
            for t,p in zip(times,points):
                keys.append(key(t,p,[p[0],p[1],p[2]+12],**base))
            if ship=='C03':
                for old in data['routes'][i]['keys']:
                    if old['time']<=0:continue
                    row=copy.deepcopy(old)
                    if row['time']<=9:
                        for field in ('caseCm','roverCm'):row[field][:2]=points[-1][:2]
                    keys.append(row)
            else:
                home=slots[i]['home']['position']
                h=[-home[2]*100,home[0]*100,home[1]*100]
                # Preserve the existing vertical lift, entry and lateral fork reach.
                for t,x,y,z in [(.7,0,860,height),(4.9,0,644,height),(6.1,0,644,0),(6.7,0,644,0),
                                 (7.4,0,455,0),(8,0,200,0),(8.5,0,0,0),(9.5,h[0],0,0),
                                 (9.8,h[0],0,h[2]),(10.9,*h)]:
                    p=[x,y,z] if t<8.5 else [x,0,0]
                    keys.append(key(t,p,[x,y,z+12*min(1,max(0,(10.9-t)/.5))],**base))
            assert all(a['time']<b['time'] for a,b in zip(keys,keys[1:]))
            result.append(dict(slot=i,keys=keys))
        sets[ship]=result
    data['routes']=sets['C03']
    write(out/'C03-west-routes.json',data)
    write(out/'K01-west-routes.json',dict(units='ship-local UE cm',routes=sets['K01']))
    return sets

def inject(name,raw):
    s=raw.decode('utf-8-sig')
    def replace(a,b):
        nonlocal s
        assert s.count(a)==1,(name,a)
        s=s.replace(a,b)
    if name=='WayfarerConsole603Audit.inl':
        s=observer.read_text('utf8')
        code=[]
        for ship in ('C03','K01'):
            for r in read(out/(ship+'-west-routes.json'))['routes']:
                code.append(f'if (Snow=={str(ship=="C03").lower()}) {{ FWayfarerCargoTrack Track;')
                for k in r['keys']:
                    def vec(field): return 'FVector3f('+','.join(map(str,k[field]))+')'
                    vals=','.join(['float('+str(k['time'])+')',vec('caseCm'),vec('roverCm')]+['float('+str(k.get(p,0))+')' for p in ('liftCm','gateCm','door','platform','deck','ground')])
                    code.append('Track.Keys.Add(FWayfarerCargoKey{'+vals+'});')
                code.append('Tracks.Add(MoveTemp(Track)); }')
        replace('/* WEST_TRACKS */','\n'.join(code))
        geom=read(out/'geometry.json')
        replace('/* FLAP_VERTICES */',','.join('FVector('+','.join(map(str,v))+')' for v in geom['flapLocalCm']))
        replace('/* BOARD_IDS */',','.join('FName(TEXT("'+v+'"))' for v in geom['boardingIds']))
    elif name=='WayfarerPackageAudit.cpp':
        replace('#include "WayfarerPackageAudit.h"','#include "WayfarerPackageAudit.h"\n#include "WayfarerVesselInterior.h"')
    elif name=='WayfarerCargo.h':
        replace('bool UsesCustomRig() const{return CustomRig;}','bool WestBay=false, WestKestrel=false;\n    bool UsesCustomRig() const{return CustomRig&&!WestKestrel;}')
        replace(',OriginPending=false;', ',OriginPending=false, WestFetch=false;')
    elif name=='WayfarerCargo.cpp':
        replace('CarrierPosition=At(Outbound?TripEnd():0);','WestFetch=WestBay&&!Outbound;CarrierPosition=At(Outbound?TripEnd():WestFetch?ReceiptTime():0);')
        replace('if(!CustomRig&&Crew&&','if(!UsesCustomRig()&&Crew&&')
        replace('void FWayfarerCargo::Machinery(float T){if(CustomRig)', 'void FWayfarerCargo::Machinery(float T){if(UsesCustomRig())')
        replace('    if(Gripping){','''    if(WestFetch){
        const float Next=FMath::Max(ReceiptTime(),-ReturnClock-Dt*1.7f);
        const auto Position=Base(Next);
        if(Occupied(RoverPosition,Position,Crew)){Waiting=true;return;}
        RoverPose(Position,Position,false,1);ReturnClock+=Dt*1.7f;
        if(Next==ReceiptTime()){WestFetch=false;ReturnClock=0;Elapsed=ReceiptTime();}
        return;
    }
    if(Gripping){''')
    return s.encode()

def identity():
    return {k:ref(p) for k,p in dict(author=pkg/'SHA256SUMS.txt',driver=Path(__file__),observer=observer,
                   geometry=out/'geometry.json',
                   C03=out/'C03-west-routes.json',K01=out/'K01-west-routes.json',normal=normal,seed=seed).items()}

def validate(r):
    m=r['presentationMetrics']
    assert r['passed'] and m['passed'] and not any(r[k] for k in ('personalSaveAccessed','nativeWindow','osInput')),m
    assert len(m['trips'])==4 and m['rampSamples']==181 and m['rampClearCm']>0
    for run in m['trips']:
        assert run['baysChecked']==(4 if run['snow'] else 5) and run['crewWait'] and run['units']==32,run

if __name__=='__main__':
    out.mkdir(exist_ok=True)
    action=sys.argv[1]
    if action=='prepare':
        tracks()
        from berth_panels653 import surfaces, A
        import numpy as np
        sys.path.insert(0,str(L/'Tools/Detail509'))
        from check_candidate import load_mesh
        flap=A/'ART-SHIP-C03-playable-v1/candidate-p19-boarding-loading-detail/fbx/SM_C03_CargoLift_RampGround.fbx'
        checked=read(out.parent/'Detail513/cpu-review.json')
        assert any(p['candidateSHA256']==sha(flap) for p in checked['parts'])
        points=np.unique(np.concatenate([f['position'] for f in load_mesh(flap)['faces']]),axis=0)
        tri,ids,_,_=surfaces()
        # Actual triangle-plane intersection along the northbound traverse.
        sections=[]
        for y in range(-650,651,25):
            faces=tri[(tri[:,:,1].min(1)<=y)&(tri[:,:,1].max(1)>=y)]
            intersections=[]
            for a,b in zip(faces.transpose(1,0,2),np.roll(faces,-1,axis=1).transpose(1,0,2)):
                take=((a[:,1]<=y)&(y<=b[:,1])|(b[:,1]<=y)&(y<=a[:,1]))&(np.abs(a[:,1]-b[:,1])>1e-8)
                intersections.extend(a[take,0]+(y-a[take,1])*(b[take,0]-a[take,0])/(b[take,1]-a[take,1]))
            if intersections:sections.append([y,round(max(intersections),3)])
        tip=float(tri[:,:,0].max());tipIndex=int(tri[:,:,0].max(1).argmax())
        m=read(L/'SourceData/import-manifest.json')
        write(out/'geometry.json',dict(flapSource=ref(flap),flapLocalCm=points.round(5).tolist(),
              noseSectionsLocalYXcm=sections,maxNoseXcm=tip,nosePart=str(ids[tipIndex]),
              noseClearM=round(-113.025-.6225-(-124.678+tip/100),4),
              boardingIds=[r['id'] for r in m['parts']+m['colliders'] if 'ShipBoarding/' in r['sourcePath']]))
    elif action=='build':
        write(out/'inputs.json',identity());flight_audit.OUT=out/'build';flight_audit.OUT.mkdir(exist_ok=True)
        flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
            edit_names={'WayfarerConsole603Audit.inl','WayfarerCargo.cpp','WayfarerCargo.h','WayfarerPackageAudit.cpp'},
            edit_source=inject,marker='west654 isolated transfers')
    elif action=='run':probe.capture(out,normal,identity,validate,'MAIN654 transfer geometry',seed=seed)
