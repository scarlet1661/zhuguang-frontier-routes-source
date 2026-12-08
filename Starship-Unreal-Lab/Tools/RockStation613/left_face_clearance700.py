"""Locate the authorised cliff sample against installed query triangles and recorded ship tracks."""
import hashlib
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from left_face699 import evidence, out, read, unpack, xyz, ue_basis
from check_views import write


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def mesh_triangles(path):
    return unpack(path)['tris'][:,:,[1,0,2]]*.01


def key(triangle):
    return tuple(sorted(tuple(p) for p in triangle))


def clearance(track, field, low, high, radius):
    # The box encloses the entire scope, and each leg's box encloses the continuous
    # centreline interpolant. Subtract the sphere enclosing any rotated ship pose.
    points=np.array([xyz(row[field]) for row in track])*.01
    start,end=points[:-1],points[1:]
    delta=np.maximum(0,np.maximum(low-np.maximum(start,end),np.minimum(start,end)-high))
    separation=np.linalg.norm(delta,axis=1)-radius
    best=int(np.argmin(separation))
    return dict(lowerBoundM=float(separation[best]),segments=len(start),
                limitingSegmentEndsM=np.round([start[best],end[best]],3).tolist())


def view(sample, triangles, photo):
    with Image.open(photo) as im:
        w,h=im.size
    basis=ue_basis(xyz(sample['rotation']))@ue_basis(xyz(sample['siteRoot'].split('|')[1])).T
    camera=(triangles-xyz(sample['siteCameraCm'])/100)@basis.T
    z=camera[:,:,0]
    row=dict(image=sample['file'],eye=sample['siteCameraCm'],depthM=np.round([z.min(),z.max()],2).tolist())
    if np.all(z<0):
        return dict(row,coverage='behind camera')
    if np.any(z<=0):
        return dict(row,coverage='straddles camera plane')
    f=(w/2)/np.tan(np.deg2rad(sample['fov']/2))
    x=w/2+f*camera[:,:,1]/z
    y=h/2-f*camera[:,:,2]/z
    bounds=np.array([x.min(),y.min(),x.max(),y.max()])
    overlaps=x.max()>=0 and x.min()<w and y.max()>=0 and y.min()<h
    return dict(row,coverage='projects into frame' if overlaps else 'offscreen',
                projectedBoundsPx=np.round(bounds,1).tolist())


def run():
    scope=read(out/'face-scope.json')
    src=Path(scope['source'])
    assert digest(src)==scope['sha256']
    selected=mesh_triangles(src)[scope['editableFaces']]
    directory=evidence/'RockStation613/author-p0/launch-channel'
    query=directory/'SM_W14_MotherRock.fbx'
    reopened=read(directory/'launch-reopen.json')
    assert reopened['complexQuery'] and scope['siteRow']['asset']==reopened['asset'] and digest(query)==reopened['fbxSHA']
    lookup=Counter(map(key,mesh_triangles(query)))
    assert all(lookup[key(tri)]==1 for tri in selected)
    assert len(selected)==len(set(map(key,selected)))==107
    low,high=selected.min((0,1)),selected.max((0,1))
    results={}
    plane_chart={}
    archive=evidence/'Access698/normal'
    snow=evidence/'RockStation614/snowowl'
    for name,folder,expected in [
            ('MAIN698 K01 720',archive/'shipping/720/mine',read(archive/'client720.json')['runs'][1]['run']['sha256']),
            ('MAIN698 K01 1080',archive/'shipping/1080/mine',read(archive/'client1080.json')['runs'][1]['run']['sha256']),
            ('MAIN614 C03 720',snow/'720',read(snow/'review.json')['reportSHA'])]:
        source=folder/'phase-108.json'
        metrics=read(source)['presentationMetrics']
        assert digest(source)==expected and metrics['passed'] and metrics['arrived'] and metrics['outboundStarted']
        radius=np.linalg.norm(np.maximum(np.abs(xyz(metrics['hullMin'])),np.abs(xyz(metrics['hullMax']))))*.01
        entry=dict(receipt=str(source),sha256=expected,radiusM=radius,legs={},views={})
        for leaving in (False,True):
            track=[v for v in metrics['track'] if v['outbound']==leaving]
            assert len(track)>1 and all(b['s']>=a['s'] for a,b in zip(track,track[1:]))
            label='outbound' if leaving else 'inbound'
            entry['legs'][label]=dict(hull=clearance(track,'body',low,high,radius),
                                      camera=clearance(track,'camera',low,high,0))
            if name=='MAIN698 K01 720':
                plane_chart[label]=np.array([xyz(v['body'])[:2]*.01 for v in track])
        for s in metrics['samples']:
            entry['views'][s['file']]=view(s,selected,folder/s['file'])
        results[name]=entry
    report=dict(geometrySourceSHA=scope['sha256'],querySourceSHA=digest(query),identicalTriangles=len(selected),
        stationBoundsM=np.round([low,high],5).tolist(),traces=results,
        scope='Lower bounds to the original 107 faces along recorded curve segments only. The C03 trace is historical. Test inbound/outbound separately; no interpolated teleport. Future cut depth and free flight must be assessed against the actual candidate.')
    write(out/'installed-query-and-tracks.json',report)
    canvas=Image.new('RGB',(840,530),'#182127')
    draw=ImageDraw.Draw(canvas)
    def screen(x,y):return (round(66+x*.97),round(439-y*1.28))
    for tri in selected:
        draw.polygon([screen(x,y) for x,y,z in tri],fill='#c69356',outline='#e7b779')
    for label,points in plane_chart.items():
        # Clip the presentation to the near station instead of compressing the
        # two-kilometre flight into a thin strip. The calculation uses all rows.
        draw.line([screen(*p) for p in points],fill='#82d0d9' if label=='inbound' else '#d8b3dc',width=3)
    for x in range(0,701,100):
        px,py=screen(x,0)
        draw.line((px,py+6,px,py+12),fill='white')
        draw.text((px-8,py+18),str(x),fill='white')
    draw.text((32,23),'MAIN698  |  mine approach, station plan (metres)',fill='white')
    draw.text((32,47),'Gold: original 107 faces    Blue/purple: K01 recorded in/out    X: approach axis',fill='white')
    draw.text((32,490),'Distance calculation uses the full tracks and the ship bounding radius.',fill='white')
    canvas.save(out/'approach-plan.png')
    print({k:{leg:round(r['hull']['lowerBoundM'],2) for leg,r in v['legs'].items()} for k,v in results.items()})


if __name__=='__main__':run()
