"""Engineering admission of the two separate rear-drift slabs; distances in site metres."""
import os
import sys
from pathlib import Path

import numpy as np

from candidate_review import game, observe_stop_request
from drift_lamp_study import E, W, scene
from forecourt_edge_review import distances
from forecourt_camera_clearance import xyz
from left_face_clearance700 import clearance
from Workflow.resource_budget import reserve

package=W/'candidate-drift-cut-p0'
out=E/'DriftCut719'
sha,read,write=game.digest,game.read,game.write


def admit():
    out.mkdir(exist_ok=True)
    manifest=package/'SHA256SUMS.txt'
    assert sha(manifest)==read(W/'handoff-main717-drift-cut-model.json')['deliver']['sha256sums']
    checked=set()
    for line in manifest.read_text('utf-8-sig').splitlines():
        digest,name=line.split(maxsplit=1)
        file=(package/name).resolve()
        assert file.is_relative_to(package) and file not in checked and sha(file)==digest
        checked.add(file)
    assert len(checked|{manifest})==28 and checked|{manifest}==set(p for p in package.rglob('*') if p.is_file())
    info=read(package/'data/fbx-report.json')
    tris=scene.loadfbx(package/info['fbx'],info['sha256'])
    assert len(tris)==88
    parts={label:tris[mask] for label,mask in [('shoulder',tris[:,:,0].min(1)>-300),('back',tris[:,:,0].max(1)<-300)]}
    assert all(len(v)==44 for v in parts.values())
    proposal=read(package/'data/design-params.json')['lamp']
    lamp=np.array(proposal['mount']); axis=np.array(proposal['target'])-lamp
    axis/=np.linalg.norm(axis)
    bounds=read(E/'Bench706/north-wall710-review.json')['basis']
    with np.load(E/'Mouth620/bench/site.npz') as old:
        obstacles=[old[k] for k in old if k!='foundation574/rock00']
    obstacles.extend(scene.loadfbx(bounds[k]['file'],bounds[k]['sha256']) for k in ('foundation574/rock00','north-wall624'))
    all_tri=np.concatenate(obstacles+[tris])
    # Filter by the AABB enclosing all lamp rays and both slabs; do not omit intervening equipment.
    lo=np.minimum(lamp,tris.min((0,1)))-.1;hi=np.maximum(lamp,tris.max((0,1)))+.1
    blockers=all_tri[((all_tri.max(1)>=lo)&(all_tri.min(1)<=hi)).all(1)]
    cameras=scene.cameras()
    near=cameras['approach-near']
    depth,owner,ids=scene.raster(near,[*obstacles,*parts.values()])
    illumination={}
    for i,label in enumerate(parts):
        ys,xs=np.where(owner==len(obstacles)+i)
        keep=np.arange(0,len(ys),16)
        ys,xs=ys[keep],xs[keep]
        f=640/np.tan(np.radians(near['fov']/2))
        forward,right,up=near['basis']
        points=near['eye']+depth[ys,xs,None]*(forward+((xs+.5-640)/f)[:,None]*right-((ys+.5-360)/f)[:,None]*up)
        vec=points-lamp
        length=np.linalg.norm(vec,axis=1)
        direction=vec/length[:,None]
        clear=distances(blockers,np.broadcast_to(lamp,points.shape),direction)>=length-.02
        in_cone=(direction@axis>=np.cos(np.radians(proposal['outer'])))&(length<proposal['radiusCm']/100)
        illumination[label]=dict(sampledVisiblePixels=len(points),reachableFromLight=int((clear&in_cone).sum()))
    tracks={}
    for ship,folder in [('K01',E/'BinFold715/normal/shipping/720'),('C03',E/'RockStation614/snowowl/720')]:
        receipt=folder/'phase-108.json'
        m=read(receipt)['presentationMetrics']
        assert m['passed'] and m['arrived'] and m['outboundStarted']
        radius=np.linalg.norm(np.maximum(abs(xyz(m['hullMin'])),abs(xyz(m['hullMax']))))
        legs={}
        for leaving in (False,True):
            track=[r for r in m['track'] if r['outbound']==leaving]
            legs['out' if leaving else 'in']={}
            for k,t in parts.items():
                low,high=t.min((0,1)),t.max((0,1))
                # Camera-to-body segments include only sampled external views; hull lower bound also covers interpolation between samples.
                ext=[r for r in track if r['external']]
                body=np.array([xyz(r['body']) for r in ext]);cam=np.array([xyz(r['camera']) for r in ext])
                delta=np.maximum(0,np.maximum(low-np.maximum(body,cam),np.minimum(body,cam)-high))
                legs['out' if leaving else 'in'][k]=dict(hullLowerBoundM=clearance(track,'body',low,high,radius)['lowerBoundM'],
                        exteriorSightlineLowerBoundM=float(np.linalg.norm(delta,axis=1).min()))
        tracks[ship]=dict(sourceSHA=sha(receipt),legs=legs)
    write(out/'admission.json',dict(manifest=sha(manifest),filesIncludingManifest=28,fbxSHA=info['sha256'],
            lightVisibleSamples=illumination,clearance=tracks,scope='Geometric beam reach only, archived local scene plus Foreground660 and NorthWall624. C03 track is historical. No GPU or free-flight collision claim.'))
    print(illumination,tracks)


def native():
    identity=read(out/'admission.json')['fbxSHA']
    tris=scene.loadfbx(package/'fbx/SM_MineDriftCut717.fbx',identity)
    write(out/'source-bounds.json',dict(fbxSHA=identity,boundsCm=[
        (bound((0,1))*100).tolist() for bound in (tris.min,tris.max)]))
    game.guard.idle(game.host)
    for phase in ('create','reopen'):
        if (out/(phase+'.json')).exists():continue
        with reserve('texture'):
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                  '-script='+str(Path(__file__).with_name('drift_cut_native.py')),*game.guard.FLAGS],game.host,phase,out,
                  dict(os.environ,WF496_OUT=str(out),WF496_LAB=str(game.lab),WF496_PHASE=phase,WAYFARER_COMMANDLET='1'))
    assert read(out/'create.json')==read(out/'reopen.json')


def cook():
    reopened=read(out/'reopen.json')
    assert reopened==read(out/'create.json')
    asset=reopened['asset'].split('.')[0]
    table=read(game.lab/'Content/World428/Data/assembly.json')
    assert table==read(E/'BinFold715/bundle/assembly.json')
    row=read(package/'data/binding.json')['newRow'].copy()
    assert row.pop('frame') and row['asset'].split()[0]==asset
    row['asset']=asset
    row['boundsUeCm']=reopened['siteBoundsCm']
    assert all(p['id']!=row['id'] for p in table['pieces'])
    table['pieces'].append(row)
    table['instances']=len(table['pieces'])
    write(out/'asset.json',dict(asset=asset,meshInput=read(out/'admission.json')['fbxSHA']))
    if not (out/'bundle/files.json').exists():
        game.bundle(out,Path(asset[6:]),'DriftCut719Cook',assembly=table)
    assert read(out/'bundle/assembly.json')==table
    saved=read(out/'bundle/files.json')
    assert len(saved)==3 and all(sha(out/'bundle'/file)==digest for file,digest in saved.items())


if __name__=='__main__':
    observe_stop_request()
    {'admit':admit,'native':native,'cook':cook}[sys.argv[1]]()
