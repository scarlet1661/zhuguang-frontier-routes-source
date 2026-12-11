"""Let a few folds carry over the real rail. Solve separately for weft and warp slack."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector
src=Path(bpy.data.filepath)
meta=json.loads((src.parent/'changes.json').read_bytes())
assert hashlib.sha256(src.read_bytes()).hexdigest()==meta['modelSHA256']=='ecde1e605adad021dac0f5d79ca7ad82d2069fd6583041d34d86e68329d34c2c'
out=Path(sys.argv[-1])
soft_left='--soft-left' in sys.argv
assert out.is_absolute() and out.parent==src.parent.parent
assert out.name in ([src.parent.name+'58-towel'] if soft_left else [src.parent.name+k for k in ('53A','53B')])
bias=soft_left or out.name.endswith('53B')
rows=[r for r in meta['changes'] if r['zone']=='Rail towel']
panel,seam=[bpy.data.objects[r['object']] for r in rows]
def skin(ob):
    pts=np.array([tuple(ob.matrix_world@v.co) for v in ob.data.vertices])
    vt=np.zeros(len(pts))
    for lp in ob.data.loops:vt[lp.vertex_index]=ob.data.uv_layers.active.data[lp.index].uv.y
    return pts,vt
def apply(ob,pos,rec):
    inverse=ob.matrix_world.inverted()
    for v,q in zip(ob.data.vertices,pos.reshape(-1,3),strict=True):v.co=inverse@Vector(q)
    ob.data.update()
    real=skin(ob)[0]*[1,-1,1]
    rec['boundsMin']=real.min(axis=0).tolist()
    rec['boundsMax']=real.max(axis=0).tolist()
def ease(t):
    x=np.clip(t,0.,1.)
    return x*x*(3-2*x)
def lengths(mid,axis):
    return np.linalg.norm(np.diff(mid,axis=axis),axis=-1)
raw,v=skin(panel)
n,c=214,41
both=raw.reshape(2,n,c,3)
old=both.mean(axis=0)
mid=old.copy()
top=mid[:,0,2].argmax()
x,y,z=old.transpose(2,0,1)
depth=np.maximum(0.,91.-z)
u=(y-255.925)/18.355
arc=np.arctan2(np.maximum(z-91.,0.),x-27.)
# Two raised ridges and a smaller bias fold on the far side. Let the lower
# portions die out in the previous hanging folds. The bar supports the valleys.
w=u+.033*np.cos(arc)+.045*np.sin(.27*depth+.32)*ease(depth/7)
def lump(t,a,b):return np.exp(-((t-a)/b)**2)
rise=(.37*lump(w,-.67,.096)+.29*lump(w,.036,.10)+.18*lump(w,.67,.09)
      +.26*lump(u,-1.025,.09)+.15*lump(u,.99,.08))
rise*=.79+.21*np.cos(arc+.32)
if bias:
    # Gather only the leading corner. The other selvedge bears directly
    # on the rail; a diagonal tension line drops toward the main valley.
    rise*=1.-ease((u-.77)/.18)
    rise+=.12*lump(w,-.72,.122)+.14*lump(u,-1.035,.125)
    rise+=.185*lump(u-.024*depth,-.42,.095)*ease(depth/2.6)
if soft_left:
    # Cut the extra slack at the left end back to two thirds. Keep the middle and right supported valleys.
    left=1.-ease((u+.88)/.20)
    old_rise=rise[top].copy()
    rise*=1.-left/3.
    edge_zone=u[top]<-.88
    crown_cm=[float(values[edge_zone].max()) for values in (old_rise,rise[top])]
    assert abs(crown_cm[1]/crown_cm[0]-2./3.)<1.e-6
rise*=1.-ease((depth-.75)/11.)
mid[:,:,0]+=rise*np.cos(arc)
mid[:,:,2]+=rise*np.sin(arc)
# End kicks turn slightly out of the plane, while the bias falls on a diagonal.
mid[:,:,0]+=(.26*lump(u,-1.,.105)-.16*lump(u,.98,.132))*ease(depth/4)*(1-ease((depth-5)/7))
if bias:
    flare=(.44*lump(u,-1.01,.104)-.19*lump(u,-.832,.10)+.22*lump(u,.96,.14))
    mid[:,:,0]+=flare*ease(depth/4.)*(1.-ease((depth-5.)/9.))
# Take up the width in the ridges, centered on the existing hanger. Each
# interval uses the original distance as its rest length, including each arc row.
ab=lengths(old,1)
orientation=np.sign(y[0,-1]-y[0,0])
# A longer arc consumes material from both hanging ends. Integrate the
# length excess from the crown over the shoulder and release below the turn.
before=lengths(old,0)
for _ in range(8):
    d=np.diff(mid[:,:,[0,2]],axis=1)
    sq=ab**2-(d*d).sum(2)
    assert sq.min()>0
    centers=np.cumsum(np.pad(np.sqrt(sq),((0,0),(1,0))),axis=1)
    mid[:,:,1]=y.mean(1,keepdims=True)+orientation*(centers-centers.mean(1,keepdims=True))
    for ids in (np.arange(top,-1,-1),np.arange(top,n)):
        target=before[np.minimum(ids[:-1],ids[1:])].sum(0)
        blend=ease(depth[ids]/14.)
        residual=lengths(mid[ids],0).sum(0)-target
        mid[ids,:,2]+=residual[None,:]*blend
diff=mid-old
warp=np.abs(lengths(mid,0).sum(0)-before.sum(0))
across=lengths(mid,1).sum(1)-ab.sum(1)
cloth=dict(peakRiseCm=float(rise.max()),maxWarpErrorCm=float(warp.max()),
           maxWidthChangeCm=float(abs(across).max()),restCrownSamples=int((rise[top]<.03).sum()),
           changedVertices=int((np.linalg.norm(diff,axis=2)>.001).sum()*2))
print(cloth)
assert warp.max()<.001 and abs(across).max()<.12 and cloth['restCrownSamples']>10
# Rotate the skin separation with the surface normal around the ridge.
def normals(p):
    a=np.cross(np.gradient(p,axis=1),np.gradient(p,axis=0))
    return a/np.linalg.norm(a,axis=2,keepdims=True)
na,nb=normals(old),normals(mid)
rot=np.cross(na,nb)
offset=both-old
turn=np.cross(rot,offset)
final=mid+offset+turn+np.cross(rot,turn)/(1+(na*nb).sum(2,keepdims=True))
apply(panel,final,rows[0])
p,s=skin(seam)
uv=v.reshape(2,n,c)[0]
for mask in [p[:,1]<255.925,p[:,1]>255.925]:
    i=min((0,-1),key=lambda j:abs(old[0,j,1]-p[mask,1].mean()))
    stations=s[mask][::6]
    roots=np.stack([np.column_stack([np.interp(stations,uv[::-1,i],a) for a in side[::-1,i].T]) for side in final],axis=1)
    ring=p[mask].reshape(-1,6,3).copy()
    ring+=(roots.mean(1)-ring[:,[0,5]].mean(1))[:,None]
    ring[:,[0,5]]=roots
    p[mask]=ring.reshape(-1,3)
apply(seam,p,rows[1])
meta['railGather']=cloth
if soft_left:
    import runpy
    sys.argv.append('--test-only53')
    fit=runpy.run_path(str(Path(__file__).with_name('clearance1047.py')))['out']
    out.mkdir(exist_ok=True)
    file=out/'K01-left-selvedge.blend'
    assert not file.exists()
    bpy.data.libraries.write(str(file),{panel,seam},compress=True)
    receipt=dict(baseline=meta['modelSHA256'],model=file.name,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                 beforeAfterCrownCm=crown_cm,changes=rows,railGather=cloth,measured=fit)
    (out/'towel.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=1),encoding='utf8')
elif '--trial' in sys.argv:
    import runpy
    sys.argv.append('--test-only53')
    runpy.run_path(str(Path(__file__).with_name('clearance1047.py')))
else:
    out.mkdir(exist_ok=True)
    file=out/('K01-HAB-'+out.name+'.blend')
    assert not file.exists()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True)
    meta.update(ticket=file.stem,model=file.name,previous=src.name,previousSHA256=meta['modelSHA256'],
                modelSHA256=hashlib.sha256(file.read_bytes()).hexdigest())
    (out/'changes.json').write_text(json.dumps(meta,ensure_ascii=False,indent=1),encoding='utf8')
