"""Check the kitchen variant in the same isolated 1032 client, with no desktop or save access."""
import sys
import json
from pathlib import Path
import numpy as np
import check1031
from surface1030 import transforms
root=check1031.ROOT=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01Interior1032'
read=check1031.read
sha=check1031.sha
def measure(here,m,occupied):
    import galley_fit_h07_validator as g
    glb=g.load_glb_meshes(here/'K01-helm.glb')
    basin=g.find_glb_module(glb,g.EXPECTED_MODULE_PREFIXES['scullery'])
    rack=g.find_glb_module(glb,g.EXPECTED_MODULE_PREFIXES['basin_roll_mat'])
    tip=next(q for q in m['changes'] if q['object'].endswith('serviceable aerator'))
    x,y=(np.array(tip['boundsMin'])+np.array(tip['boundsMax']))[:2]/2
    def hit(offset,mesh):return g.vertical_down_ray_hit_z(x,y+offset,129.17,mesh)
    def edge(y_sign,mesh,threshold):
        lo=0.;hi=24.
        for _ in range(16):
            mid=(lo+hi)/2
            z=hit(y_sign*mid,mesh)
            if z is not None and z>=threshold:hi=mid
            else:lo=mid
        assert hi<24
        return round(hi,3)
    spoon=next(q for q in m['changes'] if q['object'].endswith('deep spoon'))
    near=[]
    for k in ['part_00199','part_00200']:
        pos=transforms(occupied[k])
        tri=pos[np.reshape(occupied[k]['lod0Indices'],(-1,3))]
        a=np.array(spoon['boundsMin']);b=np.array(spoon['boundsMax'])
        use=tri[((tri.min(1)[:,[0,2]]<=b[[0,2]]) & (tri.max(1)[:,[0,2]]>=a[[0,2]])).all(1)]
        if len(use):near.append(float(a[1]-use[:,:,1].max()))
    return dict(wallBoundsGapCm=round(min(near),3), basinBottomZcm=round(hit(0,basin),3),backLip107cm=edge(-1,basin,107),matStartCm=edge(1,rack,109.2),actualTipXY=[round(float(i),4) for i in (x,y)])
def verify(zone):
    reports={}
    here=root/zone
    old='H06R3'
    for take,n in [('utensil',12),('fitting',6)]:
        pair=[]
        for z in (old,zone):
            sample,summary=check1031.evidence(take+'-M02R2-'+z+'-C02',{k:read(root/k/'cooked.json')['modules'] for k in ('M02R2',z,'C02')},n)
            pair.append([[s[k] for k in ('view','eye','rotation','fov','seated')] for s in sample])
            reports[take+'-'+z]=summary
        assert pair[0]==pair[1] and len(set(v[0] for v in pair[0]))==n
    def mesh(z):
        return {x['queryId']:x for x in read(root/('utensil-M02R2-'+z+'-C02')/'geometry.json')['items']}
    a,b=mesh(old),mesh(zone)
    delta={'part_%05d'%i for i in (179,1332,1333,1343,1344,1348)}
    assert a.keys()==b.keys()
    assert {k for k in a if a[k].get('visible')!=b[k].get('visible')}==delta
    for k in delta:
        assert a[k]['visible'] and b[k]['status']=='found' and not b[k]['visible']
    keep=[]
    for k in b:
        if not b[k].get('visible'):continue
        assert b[k]['lod0Indices']==a[k]['lod0Indices'] and np.allclose(transforms(a[k]),transforms(b[k]),rtol=0,atol=.0001),k
        keep.append(k)
    assert {'part_00178','part_00172','part_01331','part_00199'}<=set(keep)
    m=read(here/'changes.json')
    base=read(root/old/'changes.json')
    assert m['previousSHA256']==base['modelSHA256'] and sha(here/m['model'])==m['modelSHA256']
    assert set(m['retire'])-set(base['retire'])==delta
    assert m['changes'][:m['retained']]==[q for q in base['changes'] if q['object'] not in m['superseded']]
    assert read(here/'contacts.json')==[]
    fit=read(here/'fit.json')
    assert fit['allChecksPassed'] and not fit['dataGaps'] and fit['targetPack']==zone
    for k,v in fit['baselineInputs'].items():assert sha(root/k)==v
    for k in ('cookwareVsBurnerCenter','mixerSpoutVerticalDrop','canisterRackToPotHandle'):assert k in fit['checks']
    assert fit['checks']['mixerSpoutVerticalDrop']['landsInBasinFloor']
    assert fit['checks']['canisterRackToPotHandle']['fullPotVsDryDock']['crossingTriPairs']==0
    spoon=next(x for x in m['changes'] if x['object']=='H07 | Utensils | deep spoon')
    gap=min(q['boundsMin'][1] for q in m['changes'] if q['zone']=='Galley dry dock' and 'board' not in q['object'])-spoon['boundsMax'][1]
    assert gap>6,gap
    margins=measure(here,m,b)
    assert margins['wallBoundsGapCm']>0 and margins['basinBottomZcm']<100
    assert min(margins['backLip107cm'],margins['matStartCm'])>0
    reports['spoutAndSpoon']=margins
    reports['spoonToRackMinimumYcm']=round(gap,3)
    if (root/('clearances-M02R2-'+zone+'-C02')).is_dir():
        _,reports['additional']=check1031.evidence('clearances-M02R2-'+zone+'-C02',{k:read(root/k/'cooked.json')['modules'] for k in ('M02R2',zone,'C02')},3)
    reports.update(zone=zone,model=m['modelSHA256'],sameCameraPairs=18,oldPiecesHidden=sorted(delta),sameVisibleMeasuredNeighbors=keep,
                   retained=m['retained'],superseded=len(m['superseded']),new=m['parts']-m['retained'],triangles=m['triangleDelta'],
                   deltaTriangles=m['triangleDelta']-base['triangleDelta'],fitReportHash=sha(here/'fit.json'))
    (here/'acceptance.json').write_text(json.dumps(reports,indent=2))
    print('Matched 18 shots, old parts hidden',len(delta),'retained live neighbors',len(keep), 'new',reports['new'],'triangle delta',reports['deltaTriangles'])
if __name__=='__main__':verify(sys.argv[1])
