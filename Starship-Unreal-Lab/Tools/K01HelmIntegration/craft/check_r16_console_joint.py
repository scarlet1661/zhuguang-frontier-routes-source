"""Test the two actual 1080p cameras separately against the pre/post assembled skin."""
from pathlib import Path
import bisect, collections, hashlib, itertools, json, math, re, sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import intersect_line_line

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'fit'))
import door_glass_clearance as fit
sys.path.insert(0,str(here))
from r16_console_joint import JOINTS
ev=here.parents[2]/'Automation/Evidence/K01HelmIntegration'
fit.NATIVE=ev/'native-r15'
src=ev/'craft-r14/r14/haven/1080'
views={x['view']:x for x in json.loads((src/'phase-108.json').read_bytes())['presentationMetrics']['samples']}
retired=set(json.loads((fit.NATIVE/'shipping-flightdeck.json').read_bytes())['retire'])
rows=json.loads((fit.SOURCE/'import-manifest.json').read_bytes())['parts']
cached=json.loads((fit.EVIDENCE.parents[1]/'Cabin608/native/reopen.json').read_bytes())
after={}
def mesh_triangles(name):
    o=bpy.data.objects[name].evaluated_get(bpy.context.evaluated_depsgraph_get());m=o.to_mesh();m.calc_loop_triangles()
    points=np.array([tuple(o.matrix_world@v.co) for v in m.vertices])*[1,-1,1]
    tris=points[[tuple(t.vertices) for t in m.loop_triangles]];o.to_mesh_clear();return tris
for _,k,_ in JOINTS:after[k]=mesh_triangles(k)
native16='--native-r16' in sys.argv
if native16:
    fit.NATIVE=ev/'native-r16'
    expected={name:len(tris) for name,tris in after.items()}
    after={o['object']:t for o,t in fit.candidate_triangles() if o['object'] in expected}
    if expected!={name:len(tris) for name,tris in after.items()}:
        raise ValueError('Native R16 still stages earlier joint geometry')
    fit.NATIVE=ev/'native-r15'
native={o['object']:t for o,t in fit.candidate_triangles()}
dest=ev/'craft-r16/inspection';dest.mkdir(parents=True,exist_ok=True)
def closest_features(ta,tb):
    a,b=fit.tree(ta),fit.tree(tb)
    best=min([b.find_nearest(Vector(p))[3] for p in np.unique(ta.reshape(-1,3),axis=0)]+
             [a.find_nearest(Vector(p))[3] for p in np.unique(tb.reshape(-1,3),axis=0)])
    def edges(t):
        q=np.concatenate((t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]));sel=q[:,0,0]>q[:,1,0];q[sel]=q[sel,::-1,:];return np.unique(q,axis=0)
    ea,eb=edges(ta),edges(tb);blo,bhi=eb.min(1),eb.max(1)
    for u,v in ea:
        lo=np.minimum(u,v);hi=np.maximum(u,v)
        near=eb[np.all((blo<=hi+best)&(bhi>=lo-best),axis=1)]
        for s,t in near:
            close=intersect_line_line(Vector(u),Vector(v),Vector(s),Vector(t))
            if not close:continue
            p,q=map(np.asarray,close)
            if (p-u)@(p-v)>.00001 or (q-s)@(q-t)>.00001:continue
            best=min(best,float(np.linalg.norm(p-q)))
    return best
def triplet(text):return np.array(list(map(float,re.findall(r'=([-+.\d]+)',text))))
def closed_solid(t):
    pts,remap=np.unique(t.reshape(-1,3).round(5),axis=0,return_inverse=True);faces=remap.reshape(-1,3)
    edges=np.concatenate((faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]))
    hist=collections.defaultdict(list)
    for a,b in edges:hist[min(a,b),max(a,b)].append(1 if a<b else -1)
    area=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2
    centered=t-t.reshape(-1,3).mean(0)
    vol=np.einsum('ij,ij->i',centered[:,0],np.cross(centered[:,1],centered[:,2])).sum()/6
    return {'weldPrecisionCm':1e-5,'vertices':len(pts),'edges':len(hist),'boundaryEdges':sum(len(v)==1 for v in hist.values()),'nonTwoIncidence':sum(len(v)!=2 for v in hist.values()),'windingMismatch':sum(sum(v)!=0 for v in hist.values()),'zeroAreaTriangles':int(np.count_nonzero(area<1.e-8)),'smallestFaceAreaCm2':float(area.min()),'signedVolumeCm3':float(vol)}
def evaluate(cam,k,shell,x0,x1):
    meta=views[cam];eye=triplet(meta['eye']);pitch,yaw,_=np.deg2rad(triplet(meta['rotation']));scale=960/math.tan(math.radians(meta['fov'])/2)
    f=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)]);r=np.array([-np.sin(yaw),np.cos(yaw),0]);u=np.cross(f,r)
    def project(p):
        d=p-eye;return np.column_stack([960+scale*(d@r)/(d@f),540-scale*(d@u)/(d@f)])
    def interesting(bb):
        corners=np.array(list(itertools.product(*zip(*bb))))-eye;front=corners@f;h=corners@r;v=corners@u
        return front.max()>0 and front.min()<480 and np.max(h-front*(x0-16-960)/scale)>=0 and np.min(h-front*(x1+16-960)/scale)<=0 and np.min(v-front*(540-510)/scale)<=0 and np.max(v-front*(540-780)/scale)>=0
    # Keep all retained old meshes in front of or behind the photographed seam.
    stock=[row for row in rows if row['id'] not in retired and interesting((row['boundsMin'],row['boundsMax']))]
    allparts=fit.native_triangles([row for row in stock if row['id'] not in cached])
    for row in stock:
        if row['id'] in cached:
            obj=cached[row['id']]['lods'][0];allparts[row['id']]=np.asarray(obj['positions'])[np.asarray(obj['indices']).reshape(-1,3)]+row['origin']
    allparts.update({name:t for name,t in native.items() if interesting(fit.bounds(t))})
    bounds=[];witnesses={};depths={}
    for version,tris in [('r15',native[k]),('r16',after[k])]:
        allparts[k]=tris; names=list(allparts);ends=np.cumsum([len(allparts[n]) for n in names]);full=fit.tree(np.concatenate([allparts[n] for n in names]));host=native[shell];host_tree=fit.tree(host)
        pairs=fit.tree(tris).overlap(host_tree);segs=[fit.intersection(tris[a],host[b]) for a,b in pairs];segs=[s for s in segs if s]
        visible=[];sampled=0;coverage=collections.Counter(); depths[version]=[]
        for seg in segs:
            for w in np.linspace(0.,1.,51):
                q=seg[0]+w*(seg[-1]-seg[0]);uv=project(q[None,:])[0]
                if not (x0<=uv[0]<=x1 and 530<=uv[1]<=760):continue
                sampled+=1
                _,_,_,dist=full.ray_cast(Vector(eye),Vector(fit.unit(q-eye)))
                if np.linalg.norm(q-eye)-dist<.04:visible.append(uv)
        for y in range(530,761):
            for x in range(x0,x1+1):
                ray=f+(x+.5-960)/scale*r+(540-y-.5)/scale*u
                hit,_,i,dist=full.ray_cast(Vector(eye),Vector(fit.unit(ray)),480.)
                key=names[bisect.bisect_right(ends,i)] if i is not None else 'empty'
                coverage[key]+=1;depths[version].append(dist if hit else 480.)
        gap=min(host_tree.find_nearest(Vector(p))[3] for p in np.unique(tris.reshape(-1,3),axis=0))
        neighbor=native['Sidewall | folded deck return.006' if k.endswith('.005') else 'Sidewall | folded deck return.001']
        witnesses[version]={'triangles':len(tris),'contactSegments':len(segs),'intersectionSamplesInCrop':sampled,'firstSurfaceIntersectionSamples':len(visible),'intersectionProjectionAABB':np.round([np.min(visible,axis=0),np.max(visible,axis=0)],3).tolist() if visible else [],'minimumVertexToHostCm':round(gap,5),'minimumSurfaceToHostCm':round(0 if segs else closest_features(tris,host),5),'minNextSegmentMountCm':round(closest_features(tris,neighbor),5),'firstSurfaceOwners':dict(coverage),'originalHullOrOutside':sum(n for o,n in coverage.items() if o=='empty' or o.startswith('part_'))}
        witnesses[version]['topology']=closed_solid(tris)
    diff=np.asarray(depths['r16'])-depths['r15'];witnesses['depthDifferenceCm']={k:round(float(v),5) for k,v in [('minimum',diff.min()),('median',np.median(diff)),('p99',np.percentile(diff,99)),('maximum',diff.max())]}
    return {'camera':meta['view'],'eye':meta['eye'],'rotation':meta['rotation'],'hfov':meta['fov'],'pixels':(x1-x0+1)*231,'pixelXY':[x0,530,x1,760],'parts':[k,shell],'result':witnesses}
result={'base':'native-r15/K01-helm.glb','candidate':'native-r16/K01-helm.glb' if native16 else 'evaluated final R16 editable geometry with native R15 for all unchanged meshes','sides':{}}
for s,k,shell in JOINTS:
    port=s>0;side='port' if port else 'starboard';result['sides'][side]=evaluate(side+'-screen-pillar',k,shell,1180 if port else 704,1215 if port else 739)
for side,data in result['sides'].items():
    a=data['result']['r15'];b=data['result']['r16']
    if a['firstSurfaceIntersectionSamples']<1 or b['contactSegments'] or b['originalHullOrOutside']:
        raise ValueError(f'{side} joint fit failed: {a} / {b}')
outfile=dest/('native-both-joints.json' if native16 else 'both-joints.json')
outfile.write_text(json.dumps(result,indent=2));print('BOTH',result,flush=True)
