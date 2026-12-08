"""Check the delivered encoded video and independently verify drum motion against the OBJ."""
import json
import subprocess
import sys

import numpy as np

from feeder711 import family, out
from playable_study import digest, read, write


def review(decoder):
    hand=read(family/'handoff-feeder711-drum-spin.json')
    package=family/hand['deliver']['package'].split('/')[-1]
    manifest=package/'SHA256SUMS.txt'
    assert digest(manifest)==hand['deliver']['sha256sums']
    files={manifest}
    for line in manifest.read_text('utf8').splitlines():
        sha,name=line.split(maxsplit=1)
        path=(package/name).resolve()
        assert path.is_relative_to(package) and path not in files and digest(path)==sha
        files.add(path)
    assert files=={p for p in package.rglob('*') if p.is_file()} and len(files)==hand['deliver']['files']
    p=read(package/'data/unreal-drum-spin.json')
    obj=out/'north-wall-feeder.obj'
    assert digest(obj)==read(out/'input.json')['obj']['sha256']
    groups=[];points=[];tri=[]
    for line in obj.read_text('ascii').splitlines():
        op,*args=line.split()
        if op=='g':group=args[0]
        elif op=='v':points.append(list(map(float,args)))
        elif op=='f':groups.append(group);tri.append([int(i)-1 for i in args])
    moving=np.flatnonzero(np.array(groups)=='drum')
    assert moving.tolist()==p['rotatingFaces']['indices'] and len(moving)==144
    axis=np.array(p['axisUnitUe']);axis/=np.linalg.norm(axis)
    pivot=np.array(p['pivotUeCm'])*.01
    delta=np.array(points)[np.array(tri)[moving]].reshape(-1,3)-pivot
    radial=delta-np.outer(delta@axis,axis)
    radii=np.linalg.norm(radial,axis=1)
    assert np.max(np.min(abs(radii[:,None]-[0,2.1,2.5]),axis=1))<.0002
    wall=-np.array(read(package/'data/params.json')['wallNormal'])
    tip_velocity=np.cross(axis,wall/np.linalg.norm(wall))*radii.max()*np.deg2rad(p['degPerSec'])
    assert tip_velocity[2]<-7.85 and p['rpm']==30
    # Compare the decoded near-side teeth against neighbouring rows in the NEXT frame.
    video=package/'views/drum-spin-720.mp4'
    cmd=[decoder,'-v','error','-i',str(video),'-vf','crop=30:30:756:166,format=gray','-f','rawvideo','-']
    raw=subprocess.run(cmd,check=True,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW).stdout
    clip=np.frombuffer(raw,np.uint8).reshape(-1,30,30).astype(float)
    assert len(clip)==120
    drift=[]
    for a,b in zip(clip[30:-1],clip[31:]):
        errors=[np.mean(abs(a[9:24,11:22]-b[9+dy:24+dy,11:22])) for dy in (-2,-1,0,1,2)]
        drift.append(int(np.argmin(errors))-2)
    still=abs(clip[1:30]-clip[:29]); moving_diff=abs(clip[31:]-clip[30:-1])
    result=dict(manifestSHA=digest(manifest),videoSHA=digest(video),verifiedFiles=len(files),
        frames=len(clip),testedRegions='decoded 720p H.264 in place, neighbouring-frame vertical translation on the near side only',
        meanAbsDeltaStill=float(still.mean()),meanAbsDeltaMoving=float(moving_diff.mean()),
        verticalDisplacement={str(d):drift.count(d) for d in range(-2,3)},rotatingTriangles=len(moving),
        fixedTriangles=len(tri)-len(moving),tipRadiusMetres=float(radii.max()),contactVelocityMps=tip_velocity.tolist(),
        toothTipSpeedMps=float(radii.max()*np.deg2rad(p['degPerSec'])),engineAnimationVerified=False)
    write(out/'drum-motion-review.json',result)
    print(json.dumps(result))


if __name__=='__main__':review(sys.argv[1])
