"""Evaluate shader displacement against the editable assembly, plus retained measured cabin pieces."""
from pathlib import Path
import json,sys,math
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent))
from surface1030 import transforms,load_meshes
folder=Path(bpy.data.filepath).parent
stream='--series53' in sys.argv
torsion='--torsion55' in sys.argv
recorded=folder.name
if '--reuse-55b-motion' in sys.argv:
    if not torsion or '54A55B' not in folder.name:raise ValueError(folder)
    recorded=folder.name.split('54A55B',1)[0]+'54A55B'
preserve_warp=torsion and recorded.endswith('55B')
if torsion:
    stream=True
meta=json.loads((folder/'changes.json').read_bytes())
def local(name):
    ob=bpy.data.objects[name]
    ob.data.calc_loop_triangles()
    return np.array([tuple(ob.matrix_world@v.co) for v in ob.data.vertices])*[1,-1,1],np.array([tuple(t.vertices) for t in ob.data.loop_triangles])
def tree(p,f):return BVHTree.FromPolygons(p.tolist(),f.tolist(),all_triangles=True)
name='H22 | Sleep curtain | tied curtain'
p,faces=local(name)
pivot=np.array([318.47,-175.405,152.3])
arm=p-pivot
weights=np.clip(-arm[:,2:]/63.749,0,1)**1.5
assert np.count_nonzero(weights)==9026
low=p.min(0)-[8,8,4]
high=np.array([p[:,0].max()+8,p[:,1].max()+8,153.])
def nearby(a,b):return (low<b).all() and (high>a).all()
others={}
for row in meta['changes']:
    if row['object']!=name and nearby(np.array(row['boundsMin']),np.array(row['boundsMax'])):
        others[row['object']]=tree(*local(row['object']))
root=folder.parent
refs=load_meshes(root.with_name('K01Interior1030'))
for path in [root/'probe37-M02R2-H08R3DHab14F-C02/geometry.json',root/'utensil-M02R2-H07R2-C02/geometry.json']:
    for it in json.loads(path.read_bytes())['items']:
        if it.get('visible') and it.get('lod0Indices'):
            refs[it['queryId']]=(transforms(it),np.array(it['lod0Indices']).reshape(-1,3))
for k,(v,f) in refs.items():
    if k not in meta['retire'] and nearby(v.min(0),v.max(0)):others[k]=tree(v,f)
duvet=others['H18 | Sleep | duvet']
hits={}
deflected=[]
def poses():
    for degrees in [0,3,6]:
        for az in range(0,360,30 if degrees else 360):
            a=math.radians(az)
            yield degrees,az,np.array([math.cos(a),math.sin(a)])*math.radians(degrees),np.zeros(2)
    if '48B3' in folder.name:
        trial='sway53' if stream else 'fabric48full'
        phase=root/(trial+'-M02R2-'+recorded+'-C02/haven/1080/phase-108.json')
        sampled=json.loads(phase.read_bytes())['presentationMetrics']['samples']
        for q in sampled:
            if q['view'].startswith('pleats-' if stream else 'whole-'):
                yield 'live',q['view'],np.array([q['swingX'],q['swingY']]),np.array([q['rateX'],q['rateY']])
if torsion:
    from fabric_check1055 import SectionMeasurements,curve
    sections=SectionMeasurements(p)
    phase=root/('sway53-M02R2-'+recorded+'-C02/haven/1080/phase-108.json')
    if recorded!=folder.name:
        import hashlib
        assert hashlib.sha256(phase.read_bytes()).hexdigest()=='5892dc525079376310d748a49ebdb69e076979d88115f4c62fdeefdac28ff025'
    telemetry={v['view']:v for v in json.loads(phase.read_bytes())['presentationMetrics']['samples']}
for degrees,az,angles,rate in poses():
        bend=np.broadcast_to(angles,(len(arm),2))
        if '48B3' in folder.name:
            valley=np.clip(arm[:,1:2]/5.,-1.,1.)
            edge=np.clip(arm[:,:1]/23.,-1.,1.)
            w=np.clip(-arm[:,2:]/63.749,0,1)
            bend=angles*(1.-.042*valley*w)-rate*w*(.050-.026*valley+.015*edge)
            if preserve_warp:bend=angles-rate*w*.05
        theta=np.linalg.norm(bend,axis=1,keepdims=True)
        axis=np.column_stack((bend/np.maximum(theta,1.e-8),np.zeros(len(arm))))
        t=np.minimum(theta,math.radians(6))*weights
        deformed=arm
        if torsion:
            if degrees=='live':
                q=telemetry[az]
                twist,fan=q['fabricTwist'],q['fabricFan']
            else:
                twist=2.*angles[0]
                fan=1.6*angles[1]
            deformed=curve(arm,w,twist,fan,fan_scale=.8 if preserve_warp else 1)
        shifted=p+(deformed-arm)+np.cross(axis,deformed)*np.sin(t)+(deformed-axis*(deformed*axis).sum(1,keepdims=True))*(np.cos(t)-1)
        if preserve_warp:
            # Subtract the changing horizontal component of length from each anchored strip.
            radial=arm[:,:2]*np.column_stack((.58*w[:,0]**.75,.38*w[:,0]**.7))
            displaced=radial+(shifted-p)[:,:2]
            depth=np.maximum(0,-arm[:,2:])
            shifted[:,2:]=p[:,2:]+depth-np.sqrt(np.maximum(0,depth**2+np.sum(radial**2-displaced**2,axis=1,keepdims=True)))
        assert np.array_equal(shifted[weights[:,0]==0],p[weights[:,0]==0])
        b=tree(shifted,faces)
        issues={k:len(pairs) for k,other in others.items() if (pairs:=b.overlap(other))}
        if any(a<bidx and not set(faces[a]).intersection(faces[bidx]) for a,bidx in b.overlap(b)):issues['self']=True
        if issues:hits[str((degrees,az))]=issues
        minimum=min(duvet.find_nearest(v)[3] for v in shifted[shifted[:,2]<98])
        hem=shifted[p[:,2]<91]-p[p[:,2]<91]
        deflected.append(dict(tilt=degrees,axis=az,vertexToDuvetCm=minimum,travelCm=float(np.linalg.norm(shifted-p,axis=1).max()),
                              hemSpreadCm=np.ptp(hem[:,:2],axis=0).tolist(),rate=rate.tolist()))
        if torsion:
            deflected[-1].update(sections.measure(shifted),fabricTwist=twist,fabricFan=fan)
result=dict(model=meta['modelSHA256'],motionSource=recorded,peers=list(others),poses=deflected,hits=hits)
if stream:assert sum(r['tilt']=='live' for r in deflected)==122
(folder/('swing55.json' if torsion else 'swing53.json' if stream else 'swing-check.json')).write_text(json.dumps(result,indent=1))
print('SWING',len(others),len(deflected),min(r['vertexToDuvetCm'] for r in deflected),str(hits)[:300])
assert not hits

