"""Measure the north extraction drift against the meshes used by the old mine."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

from greybox import LAB, OUT, load, mesh
from site_checks import hits
from views import ART, mesh_delta

sys.path.insert(0, str(LAB / 'Tools/Foundation574'))
from check_views import ue_basis, xyz

WORLD4 = ART/'ART-WORLD-04-outer-belt-v1'
WORLD11 = ART/'ART-WORLD-11-belt-mine-worksite-v1'
WORLD13 = ART/'ART-WORLD-13-belt-mine-rocks-v1'
WORLD14 = ART/'ART-WORLD-14-belt-environment-v1'
EV = LAB/'Automation/Evidence'
DATA = LAB/'Content/World428/Data/assembly.json'


def source_file(row, query=False):
    tag = row['id'].split('/')[-1]
    name = row['asset'].split('/')[-1]
    if '/pad577/' in row['id']:
        return WORLD14/'candidate-pad-supports-p0-r1/fbx'/(name+'.fbx')
    if tag.startswith('reuse'):
        return ART/'ART-WORLD-02-near-stations-v1/staging-p1/fbx'/f"{name}_LOD{row['forcedLod']-1}.fbx"
    i = int(tag)
    if query:
        return WORLD4/'staging-p0/fbx'/(name+'.fbx')
    if i in (1,2): folder = WORLD11/'candidate-connections-p1'
    elif i in (0,3): folder = WORLD11/'candidate-main-p0'
    elif i==4: folder = WORLD11/'candidate-cutface-p0'
    elif 10<=i<=12: folder = WORLD11/'candidate-ore-bin-roof-p0'
    elif i==5: folder = WORLD13/'candidate-rockc-p1'
    elif i==7: folder = WORLD13/'candidate-rockmain-p1'
    elif i in (8,9): folder = WORLD13/'candidate-decks-p0'
    elif i==6 or 13<=i<=19: folder = WORLD13/'candidate-rocks-p0'
    else: folder = WORLD4/'staging-p0'
    return folder/'fbx'/(name+'.fbx')


def triangles(row, path):
    doc = mesh_delta.k.read(path)
    geo = next(n for n in doc['top'] if n.name=='Objects').one('Geometry')
    def data(n): return mesh_delta.k.value(geo.one(n).props[0])
    verts = data('Vertices').reshape(-1,3)
    ix = data('PolygonVertexIndex').reshape(-1,3)
    assert np.all(ix[:,:2]>=0) and np.all(ix[:,2]<0)
    ids = np.where(ix<0,-ix-1,ix)
    axes = np.array([row[a+'AxisUe'] for a in 'xyz'])
    p = (verts[:,[1,0,2]] * row['scale']) @ axes + row['locationUeCm']
    if 'boundsUeCm' in row:
        lo,hi = np.asarray(row['boundsUeCm'])
        assert (p>=lo-.25).all() and (p<=hi+.25).all(), (row['id'],p.min(0),p.max(0),lo,hi)
    return p[ids]/100


def scene():
    sources = {}
    geometry = {}
    for row in load(DATA)['pieces']:
        if not row['id'].startswith('belt_mine/') or '/foundation' in row['id']: continue
        tag=row['id'].split('belt_mine/')[-1]
        p=source_file(row)
        geometry[tag]=triangles(row,p)
        sources[tag]=dict(path=str(p.relative_to(ART)),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    _,v,f,g=mesh()
    geometry['613 shell']=v[f[g!='workingface']]
    return geometry, sources, v[f[g=='workingface']]


def samples(face,nx=17,nz=11):
    a,b,c=face[0]
    d=next(p for p in face[1] if not np.any(np.all(p==face[0],axis=1)))
    # Establish x, z orientation independent of the OBJ triangle winding.
    pts=np.array([a,b,c,d])
    low=pts[np.argsort(pts[:,2])[:2]]
    high=pts[np.argsort(pts[:,2])[2:]]
    a,b=low[np.argsort(low[:,0])]
    d,c=high[np.argsort(high[:,0])]
    u,v=np.meshgrid((np.arange(nx)+.5)/nx,(np.arange(nz)+.5)/nz)
    u=u.ravel()[:,None];v=v.ravel()[:,None]
    return (1-v)*((1-u)*a+u*b)+v*((1-u)*d+u*c)


def cameras():
    phase=load(EV/'Surface577/cut-tile/native-probe/720/phase-108.json')['presentationMetrics']
    rows=[r for r in phase['samples'] if r['file'].endswith('before.png')]
    return {r['file'].split('-before')[0]:r for r in rows}


def project(points, camera):
    eye=xyz(camera['siteCameraCm'])/100
    basis=ue_basis(xyz(camera['rotation'])) @ ue_basis(xyz(camera['siteRoot'].split('|')[1])).T
    q=(points-eye) @ basis.T
    f=640/np.tan(np.deg2rad(camera['fov']/2))
    return np.column_stack((640+f*q[:,1]/q[:,0],360-f*q[:,2]/q[:,0],q[:,0]))


def collisions(eye, targets, geom):
    # Nearest point on each mesh between camera and workface. The terminal
    # workface is bilinear while its surface is triangulated, so omit it.
    out=np.full((len(targets),len(geom)),np.inf)
    for col,tris in enumerate(geom.values()):
        lo,hi=tris.min((0,1)),tris.max((0,1))
        for i,target in enumerate(targets):
            if (np.maximum(eye,target)<lo).any() or (np.minimum(eye,target)>hi).any():continue
            t=hits(tris,eye,target-eye)
            valid=t[(t>1.e-6)&(t<1-1.e-6)]
            if valid.size:out[i,col]=valid.min()
    return out


def cutting_solid():
    # Local cross-section uses X offset from the oblique drift centreline and
    # height above its floor. A clipped haunch keeps each wall out of the roof.
    section=np.array([[-14,0],[15,0],[15,21],[9,30],[-8,28],[-14,22]],float)
    def ring(y):
        return np.column_stack((-78.-.7*(y-150)+section[:,0],
                                np.full(len(section),y),
                                -2.05+.025*(y-139.)+section[:,1]))
    front,rear=ring(138.5),ring(194.)
    sides=[]
    for i in range(len(front)):
        j=(i+1)%len(front)
        sides.extend(([front[i],front[j],rear[j]],[front[i],rear[j],rear[i]]))
    triangles=sides+[[front[0],front[i+1],front[i]] for i in range(1,len(front)-1)]
    triangles += [[rear[0],rear[i],rear[i+1]] for i in range(1,len(rear)-1)]
    return np.asarray(triangles),rear


def closed_shell():
    _,v,f,g=mesh()
    mouth=np.intersect1d(f[g=='cutwall'],f[g=='adit'])
    assert len(mouth)==4
    lower,upper=np.split(mouth[np.argsort(v[mouth,2])],2)
    a,b=lower[np.argsort(v[lower,0])]
    d,c=upper[np.argsort(v[upper,0])]
    cap=np.array([[a,b,c],[a,c,d]])
    return np.concatenate((v[f[(g!='workingface')&(g!='adit')]],v[cap]))


def rock_apron():
    # The installed deck ends at Y 139. Extend an eight-metre-wide load
    # surface to the natural rock, on a skew bench keyed into the hall floor.
    rings=[]
    for y in (139.,180.):
        x=-78.-.7*(y-150)
        level=-2.05+.025*(y-139.)
        rings.append(np.array([[x-4,y,level+.20],[x+4,y,level+.20],
                               [x+10,y,-10.5],[x-8,y,-10.5]]))
    a,b=rings
    faces=[[a[0],a[1],a[2]],[a[0],a[2],a[3]],[b[0],b[2],b[1]],[b[0],b[3],b[2]]]
    for i in range(4):
        j=(i+1)%4
        faces.extend(([a[i],b[i],b[j]],[a[i],b[j],a[j]]))
    return np.asarray(faces)


def save_obj(path,tri):
    verts,indices=np.unique(tri.reshape(-1,3),axis=0,return_inverse=True)
    lines=['# MAIN613 north drift cutting guide; site-local UE XYZ in metres.']
    lines+=['v %.7f %.7f %.7f'%tuple(v) for v in verts]
    centre=verts.mean(0)
    for f in indices.reshape(-1,3):
        a,b,c=verts[f]
        if np.dot(np.cross(b-a,c-a),a-centre)<0:f=f[::-1]
        lines.append('f %d %d %d'%tuple(f+1))
    path.write_bytes(('\n'.join(lines)+'\n').encode('ascii'))


def compile_study(work, geom):
    import subprocess
    import os
    src=next(r for r in load(DATA)['pieces'] if r['id']=='belt_mine/007')
    query=triangles(src,source_file(src,True))
    cutter,rear=cutting_solid()
    np.savez_compressed(work/'operands.npz',shell=closed_shell(),rock=geom['007'],query=query,cutter=cutter,apron=rock_apron())
    blender=Path(os.environ.get('ProgramFiles','C:/Program Files'))/'Blender Foundation/Blender 5.2/blender.exe'
    cmd=[str(blender),'-b','--factory-startup','-t','2','--python-exit-code','1','-P',
         str(Path(__file__).with_name('drift_boolean.py').resolve()),'--',str(work)]
    run=subprocess.run(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                       creationflags=subprocess.CREATE_NO_WINDOW,text=True,errors='replace')
    if run.returncode:raise RuntimeError(run.stdout[-3000:])
    result=np.load(work/'result.npz')
    return result['combined'],result['fullQuery'],rear,query,load(work/'boolean.json')


def main():
    import tempfile
    from drift_views import present,plan_view
    from views import equipment
    geom,sources,old_face=scene()
    geom['berth']=next(t for name,t,c in equipment() if name=='berth')
    with tempfile.TemporaryDirectory(prefix='wf613-drift-') as scratch:
        cut,query,rear,old_query,boolean=compile_study(Path(scratch),geom)
    after={k:v for k,v in geom.items() if k not in ('613 shell','007')}
    after['combined']=cut
    before=dict(geom,workingface=old_face)
    # Samples represent equal fractions of the local width and height.
    u,v=np.meshgrid((np.arange(17)+.5)/17,(np.arange(11)+.5)/11)
    xs=rear[0,0]+u.ravel()*(rear[1,0]-rear[0,0])
    ceil=np.interp(xs,rear[[5,4,3,2],0],rear[[5,4,3,2],2])
    pts=np.column_stack((xs,np.full(len(xs),194.),rear[0,2]+v.ravel()*(ceil-rear[0,2])))
    views={}
    for name,cam in cameras().items():
        eye=xyz(cam['siteCameraCm'])/100
        results={}
        for desc,t,g in [('original',samples(old_face),geom),('proposed',pts,after)]:
            pix=project(t,cam)
            framed=((pix[:,:2]>=0)&(pix[:,:2]<[1280,720])).all(1)&(pix[:,2]>0)
            rays=collisions(eye,t,g)
            free=~np.isfinite(rays.min(1))
            tags=np.array(list(g))
            first=np.where(free,'visible',tags[rays.argmin(1)])
            names,counts=np.unique(first[framed],return_counts=True)
            row=dict(total=len(t),inFrame=int(framed.sum()),visibleInFrame=int((framed&free).sum()),
                     firstHitInFrame={str(k):int(c) for k,c in zip(names,counts)})
            if desc=='original':
                row['oldRock007Intersections']=int(np.isfinite(rays[:,list(g).index('007')]).sum())
                ignore7=np.delete(rays,list(g).index('007'),axis=1)
                row['visibleInFrameIfOnly007Hidden']=int((framed&~np.isfinite(ignore7.min(1))).sum())
            results[desc]=row
        views[name]=results
    # Separately measure the gallery centre band against render geometry and
    # the old native-query source. Preserve a no-cut control for ghost blocking.
    path_checks=[]
    for off in (-3,0,3):
        for height in (1.,4.,7.):
            start=np.array([-78-.7*(138-150)+off,138.,height]);end=np.array([-78-.7*(193-150)+off,193.,height+1.375])
            delta=end-start
            def on_segment(tri):return bool((hits(tri,start,delta)<1).any())
            blockers=[k for k,t in after.items() if on_segment(t)]
            assert not blockers and not on_segment(query) and on_segment(old_query), (off,height,blockers)
            path_checks.append(dict(offsetM=off,startHeightM=height,oldRockQueryBlocked=True,newVisualAndQueryClear=True))
    floor=[]
    for y in (138.95,139.05,145,155,165,175,184,193.5):
        for off in (-3,0,3):
            top=np.array([-78-.7*(y-150)+off,y,1.2]);direction=np.array([0.,0.,-1.])
            ideal=-2.05+max(y-139,0)*.025
            heights=[]
            for rock in (cut,query):
                ts=np.concatenate((hits(rock,top,direction),hits(geom['009'],top,direction)))
                actual=top[2]-min(ts)
                assert abs(actual-ideal)<.015,(off,y,actual,ideal)
                heights.append(round(actual,4))
            floor.append(dict(yM=y,offsetM=off,visualZ=heights[0],queryZ=heights[1]))
    assert views['berth-wide']['proposed']['visibleInFrame']>views['berth-wide']['original']['visibleInFrame']
    count0,count1=present(before,after)
    assert count0==0 and count1>0,(count0,count1)
    plan_view(geom,cut,rear)
    save_obj(OUT/'north-drift-cutter-metres.obj',cutting_solid()[0])
    save_obj(OUT/'north-drift-apron-metres.obj',rock_apron())
    physics={}
    for name,tris in [('old',old_query),('replacement',query),('deck',geom['009'])]:
        vertices,indices=np.unique(np.round(tris*100,4).reshape(-1,3),axis=0,return_inverse=True)
        faces=indices.reshape(-1,3)
        volume6=np.einsum('ij,ij->i',tris[:,0],np.cross(tris[:,1],tris[:,2])).sum()
        # Raw UE reference meshes use clockwise front faces. Blender's outward
        # Boolean result has the opposite winding in these same numeric axes.
        assert (volume6>0)==(name=='replacement'),name
        if name=='replacement':faces=faces[:,::-1]
        unique_tris=vertices[faces]
        lengths=np.linalg.norm(np.cross(unique_tris[:,1]-unique_tris[:,0],unique_tris[:,2]-unique_tris[:,0]),axis=1)
        assert np.all(lengths>0),name
        edges=np.sort(np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]]),axis=1)
        assert (np.unique(edges,axis=0,return_counts=True)[1]==2).all(),name
        physics[name]=dict(vertices=vertices.tolist(),triangles=faces.tolist())
    (OUT/'north-query-study-cm.json').write_bytes(json.dumps(physics,separators=(',',':')).encode())
    src=next(r for r in load(DATA)['pieces'] if r['id']=='belt_mine/007')
    query_path=source_file(src,True)
    report=dict(task='MAIN613',case='north extraction drift, engineering alternative',unit='site-local UE metres',
                authorPackageObserved=False,installed=False,gpuVerified=False,unrealVerified=False,
                originalVisualSource=sources['007'],originalQuerySource=dict(path=str(query_path.relative_to(ART)),
                sha256=hashlib.sha256(query_path.read_bytes()).hexdigest()),
                measuredSources=sources,greyboxSHA256=hashlib.sha256((OUT/'belt-mine-cavern-metres.obj').read_bytes()).hexdigest(),
                cameraSourceSHA256=hashlib.sha256((EV/'Surface577/cut-tile/native-probe/720/phase-108.json').read_bytes()).hexdigest(),
                subtraction=boolean,cameras=views,loadPathSamples=path_checks,transitionFloorSamples=floor,
                visibleDiagnosticPixels720=dict(original=count0,proposed=count1),
                scope='CPU geometry; same recorded poses, no ship, HUD, native exposure, continuous sweep or playability claim.',
                integration='Retain old main rock outside the excavation. Close the superseded blind shaft. Blend or group old 007 with the new shell, join the short apron to the deck edge and subtract the supplied solid. Apply the cut also to the old 007 query source or its replacement, then verify in Unreal. Cutter is an operand, not a visible placed mesh.',
                registration={s:hashlib.sha256((OUT/s).read_bytes()).hexdigest() for s in ('north-drift-cutter-metres.obj','north-drift-apron-metres.obj','north-drift-berth-comparison.png','north-drift-plan.png')})
    (OUT/'north-drift-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf8')
    print(views,boolean,(count0,count1),len(floor))


if __name__=='__main__':main()
