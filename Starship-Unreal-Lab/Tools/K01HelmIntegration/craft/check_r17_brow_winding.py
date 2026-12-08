"""Check the first *rendered frontface* of the chrome-adjacent elastomer in the native 1080p view."""
from pathlib import Path
import sys,collections,json,bisect
import numpy as np
import bpy
from mathutils import Vector

here=Path(__file__).resolve().parent;ev=here.parents[2]/'Automation/Evidence/K01HelmIntegration'
sys.path.insert(0,str(ev/'craft-r15/inspection'))
import check_casting_dark_marks as s
sys.path.insert(0,str(here));from r17_brow_winding import NAME
dst=ev/'craft-r17/inspection';dst.mkdir(exist_ok=True)
q=bpy.data.objects[NAME].evaluated_get(bpy.context.evaluated_depsgraph_get());m=q.to_mesh();m.calc_loop_triangles();p=np.asarray([tuple(q.matrix_world@v.co) for v in m.vertices])*[1,-1,1]
replacement=p[[tuple(t.vertices) for t in m.loop_triangles]];q.to_mesh_clear()
native_run='--native-r17' in sys.argv
if native_run:
    s.fit.NATIVE=ev/'native-r17'
    replacement=next(t for o,t in s.fit.candidate_triangles() if o['object']==NAME)
def pixels(tris,names,ends,include_values):
    nn=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]);front=np.flatnonzero(np.einsum('ij,ij->i',tris[:,0]-s.eye,nn)>0);tree=s.fit.tree(tris[front]); mask=np.zeros((111,141),dtype=np.uint8);depth={}
    for j,y in enumerate(range(909,1020)):
        for i,x in enumerate(range(1635,1776)):
            pt,_,k,d=tree.ray_cast(Vector(s.eye),Vector(s.ray(x,y)),350)
            if k is None:continue
            index=front[k];on=bisect.bisect_right(ends,index);name=names[on]; local=int(index-(ends[on-1] if on else 0));mask[j,i]=name==NAME
            if (x,y) in include_values:depth[f'{x},{y}']=[name,local,round(d,4)]
    components=[];todo=set(zip(*np.where(mask==1)))
    while todo:
        seed=todo.pop();stack=[seed];component=[seed]
        while stack:
            r,c=stack.pop()
            for step in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
                if step in todo:todo.remove(step);component.append(step);stack.append(step)
        a=np.asarray(component);points=a[:,::-1]+[1635,909];components.append({'pixels':len(component),'box':[points.min(0).tolist(),points.max(0).tolist()]})
    return {'components':sorted(components,key=lambda x:-x['pixels']),'frontAtPixels':depth,'spanAt1717':[909+int(j) for j in np.flatnonzero(mask[:,1717-1635])]},mask
def triple_key(t):return sorted(tuple(sorted(tuple(x) for x in z.round(3))) for z in t)
old=s.geom[NAME];assert triple_key(old)==triple_key(replacement)
vol=lambda t:np.einsum('ij,ij->i',t[:,0]-t.mean((0,1)),np.cross(t[:,1]-t.mean((0,1)),t[:,2]-t.mean((0,1)))).sum()/6
if vol(old)*vol(replacement)>=0:raise ValueError('The candidate has not flipped the native triangles')
report={'source':'native-r17/K01-helm.glb' if native_run else 'source R17; unchanged hardware from native R15','triangles':len(old),'positionsAndTriangulationPreservedAtMm':True,'volumeUE':[float(vol(old)),float(vol(replacement))],'camera':{'eye':s.eye.tolist(),'pitch':-29.623655,'yaw':-2.642539,'hfov':66},'rois':s.coords}
pts=set(point for group in s.coords.values() for point in group)
for label,tris in [('before',old),('after',replacement)]:
    s.geom[NAME]=tris;names=list(s.geom);ends=np.cumsum([len(s.geom[k]) for k in names]);joined=np.concatenate(list(s.geom.values()));report[label],mask=pixels(joined,names,ends,pts)
    (dst/('frontface-'+label+'.pgm')).write_bytes(b'P5\n141 111\n255\n'+(mask*255).tobytes())
report['allSingleBody']=len(report['after']['components'])==1
out=dst/('frontface-native.json' if native_run else 'frontface-source.json');out.write_text(json.dumps(report,indent=2));print('FRONTFACES',[(k,report[k]['components']) for k in ('before','after')],report['allSingleBody'])
