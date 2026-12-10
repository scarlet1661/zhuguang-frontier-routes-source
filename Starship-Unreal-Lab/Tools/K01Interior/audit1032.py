"""Verify actual exported triangles and the signed private player's capture records."""
from pathlib import Path
import sys,json,struct,hashlib
import numpy as np
from surface1030 import transforms
import check1031
root=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01Interior1032'
check1031.ROOT=root
read=check1031.read
def shape(zone):
    p=root/zone
    raw=(p/'K01-helm.glb').read_bytes()
    n=struct.unpack_from('<I',raw,12)[0]
    gl=json.loads(raw[20:20+n])
    def array(i):
        a=gl['accessors'][i];b=gl['bufferViews'][a['bufferView']]
        return np.frombuffer(raw,offset=28+n+b.get('byteOffset',0)+a.get('byteOffset',0),
            count=a['count']*(3 if a['type']=='VEC3' else 1),dtype={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']])
    def faces(prim):
        v=array(prim['attributes']['POSITION']).reshape(-1,3)[:,[0,2,1]]*[100,100,100]
        # glTF depth is -Blender Y, which is +ship Y.
        return v[array(prim['indices']).reshape(-1,3)]
    bymat={}
    for m in gl['meshes']:
        for prim in m['primitives']:
            key=gl['materials'][prim['material']]['name'].split('_')[1]
            if key in ('Linen1032','Basin1032','Enamel1032'):bymat[key]=faces(prim)
    ref=root.parent/'K01Interior1031/proberail-M02R2-H05R2-C02/geometry.json'
    loaded={i['queryId']:i for i in read(ref)['items']}
    delta={}
    for o in read(p/'source-map.json')['objects']:
        if o['module']!='Scullery':continue
        name='part_00167' if o['object'].endswith('drainboard') else o['object'].split()[-1]
        r=loaded[name]
        a=transforms(r)[np.array(r['lod0Indices']).reshape(-1,3)]
        [(m,i,count)]=o['primitiveRanges']
        b=bymat[m][i:i+count]
        # Compare every triangle, independently of vertex splitting and winding.
        assert a.shape==b.shape
        err=np.max(np.linalg.norm(a[:,:,None,:]-b[:,None,:,:],axis=-1).min(2))
        assert err<.001,(name,err)
        delta[name]=float(err)
    assert len(delta)==4
    q=bymat['Linen1032']
    samples=np.vstack((q.reshape(-1,3),q.mean(1),((q+np.roll(q,1,axis=1))/2).reshape(-1,3)))
    clearance=np.min(np.hypot(samples[:,0]-27,samples[:,2]-91))-1.60
    assert clearance>0 and clearance<.06,clearance
    contacts=read(p/'contacts.json')
    assert all(k[1].startswith('H06 | Scullery |') for k in contacts),contacts
    sel=read(p/'selection.json')
    assert not sel['openSections'] and not sel['excludedForMotion']
    report=dict(maxCornerErrorCm=delta,retainedContactPairs=len(contacts),newVsPriorPairs=0,
                sampledRailMarginCm=float(clearance),towelTriangles=len(q),objects=sel['selected'],triangles=sel['triangles'])
    print(report);return report
def joints(meta):
    # Conservative axis gaps for two apparent overlaps from the aisle.
    groups=meta['changes']
    pump=[r for r in groups if r['zone']=='Wash station']
    rack=[r for r in groups if r['zone']=='Galley dry dock' and not r['object'].endswith(('renewable cutting surface','hanging board grain'))]
    assert len(pump)==22 and len(rack)==46
    raw={}
    for shot in ('probe-M02R2-H03R2-C02','proberail-M02R2-H05R2-C02'):
        for item in read(root.parent/'K01Interior1031'/shot/'geometry.json')['items']:
            if item.get('visible') and item.get('lod0Indices'):
                raw[item['queryId']]=item
    gaps={}
    for key,axis,part,group in [('overPump',2,'part_00172',pump),('panToRack',1,'part_00179',rack)]:
        gap=float(transforms(raw[part])[:,axis].min())-max(r['boundsMax'][axis] for r in group)
        assert gap>0,(key,gap)
        gaps[key]=round(gap,3)
    return gaps

if __name__=='__main__':
    z=sys.argv[1]
    result=shape(z)
    p=root/z
    sel=read(p/'selection.json')
    meta=read(p/'changes.json')
    assert sel['model']==check1031.sha(p/meta['model'])==meta['modelSHA256']
    if '--geometry' not in sys.argv:
        assert check1031.sha(p/'K01-helm.glb')==read(p/'cooked.json')['glb']
        expected={k:read(root/k/'cooked.json')['modules'] for k in ('M02R2',z,'C02')}
        for mode,count in [('trim',11),('controls',8)]:
            take=mode+'-M02R2-'+z+'-C02'
            samples,result[mode]=check1031.evidence(take,expected,count)
            if mode=='trim':
                previous={}
                for f in ('trim','proberail'):
                    records=read(root.parent/'K01Interior1031'/(f+'-M02R2-H05R2-C02')/'haven/1080/phase-108.json')
                    previous.update({r['view']:r for r in records['presentationMetrics']['samples']})
                matching=[r for r in samples if r['view'] in previous]
                assert len(matching)>=10
                assert all(r[k]==previous[r['view']][k] for r in matching for k in ['eye','rotation','fov','seated'])
                result['matchedViews']=[r['view'] for r in matching]
            else:
                assert [r['view'] for r in samples]==['dial-home','dial-page','dial-gap','dial-dim','dial-night','dial-up','dial-full','dial-reset']
                assert all('18 / 24 U' in r['cargo'] for r in samples)
                result['rayFixture']=True
        if z=='H06R3':
            result['axisGapLowerBoundsCm']=joints(meta)
            extra,result['joints']=check1031.evidence('joints-M02R2-'+z+'-C02',expected,5)
            assert [r['view'] for r in extra]==['valance','soap-end','soap-under','collector','pan-side']
        result['desktopInstalled']=False
    (root/z/'acceptance.json').write_text(json.dumps(result,indent=2))
