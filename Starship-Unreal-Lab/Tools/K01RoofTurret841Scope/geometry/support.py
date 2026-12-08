"""Is there a separate, documented solid visible part beneath the T2 plinth?"""
import json
import numpy as np
from fit import EV, LAB, OUT, TOOLS, digest, k1_fbx, native_function, read, turret


def main():
    meshes,_,_=turret(); base=meshes['base_T2'];lo,hi=base.min((0,1)),base.max((0,1));distance=native_function()
    def lower(a,b):
        return float(np.linalg.norm(np.maximum(0,np.maximum(np.asarray(a)-hi,lo-np.asarray(b)))))
    scene=LAB/'SourceData'; docs={}; manifest_rows={}
    for name,filename,group in [('base','import-manifest.json','parts'),('cabin','runtime-cabin-bindings.json','items')]:
        rows=[r for r in read(scene/filename)[group] if r['kind']=='visual'];values=sorted((lower(r['boundsMin'],r['boundsMax']),r['id'],r['sourcePath']) for r in rows)
        docs[name]=dict(input=filename,visualRows=len(rows),touchingAabb=[p for p in values if p[0]<.001],nextClosest=[p for p in values if p[0]>.001][:3]);manifest_rows.update({r['id']:r for r in rows})
    fixture=read(EV/'K01Roof839/review/fixture-clearance.json')
    fixtures={k:dict(boundsCm=fixture[k]['boundsCm'],lowerBoundCm=lower(*fixture[k]['boundsCm'])) for k in ['spineRail','aerial']}
    photos=read(EV/'K01Roof840r1/shipping/after/1080/captures.json')['samples'][0]['meshParts']
    revised={}; folders=('K01ShellMatch830/gear','K01Windshield831/model','K01Nozzle832/model','K01Cowl835/model','K01Service838/model','K01Roof840r1/model')
    for rel in folders:
        folder=TOOLS/rel
        for name,r in read(folder/'manifest.json')['parts'].items():
            revised[name]=(folder,r)
    overrides={}
    for name,(folder,r) in revised.items():
        if name=='part_02484':continue
        path=folder/r['fbx'];assert digest(path)==r['sha256'];model=k1_fbx.batch_models(path,{name})[name]
        pos=model['V']*[100.,-100.,100.]+r.get('pivot',manifest_rows.get(name,{}).get('origin',[0.,0.,0.]))
        tri=pos[model['corners'][k1_fbx.triangles(model)]];photo=photos.get(name) if name in manifest_rows else photos.get('forward')
        if photo:
            assert photo['triangles']==len(tri) and photo['visible']; shift=[float(axis.split('=')[1]) for axis in photo['location'].split()];assert np.allclose(shift,r.get('pivot',manifest_rows.get(name,{}).get('origin',[0.,0.,0.])),atol=.005)
        bound=lower(pos.min(0),pos.max(0));overrides[name]=dict(triangles=len(tri),boundsLowerCm=bound,nativeSameLocationAndCount=bool(photo))
        if bound<10:
            actual=distance(base,np.ascontiguousarray(tri));overrides[name]['minimumSurfaceCm']=actual[0]
    # Resolve the cockpit glazing (not one of the 830..840 overrides) and the rail as independent fixtures.
    root=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1'
    path=root/'candidate-hood-surface-p6/fbx/part_02463.fbx';key='part_02463';r=manifest_rows[key]
    geometry=k1_fbx.batch_models(path,{key})[key]; p=geometry['V']*[100.,-100.,100.]+r['origin']; overrides[key]=dict(triangles=len(k1_fbx.triangles(geometry)),boundsLowerCm=lower(p.min(0),p.max(0)))
    result=dict(plinthBoundsShipCm=[lo.tolist(),hi.tolist()],sourceSurveys=docs,knownPrivateOuterGeometry=overrides,previouslyMeasuredFixedFixtures=fixtures,
        observation='Only Hull_Main occurs inside the T2 base bounds in the fixed original and cabin assembly lists. The separately mounted forward-shell AABB itself clears the base by 33.75 cm, excluding it as a support.',
        limitations='The Shipping observer reads the five T2 components and selected exterior meshes. It does not enumerate arbitrary spawned scene actors or all potential VFX. These distances characterize known vessel geometry in the ordinary docked pose.',
        owner='WayfarerExteriorPresentation411.h in K01Cowl834/observer, containing the effective exterior replacements and the separate forward shell; WayfarerInterceptor317.inl creates only the five T2 components.')
    (OUT/'support-scope.json').write_text(json.dumps(result,indent=2),encoding='utf8');print(docs,fixtures,overrides)


if __name__=='__main__':main()
