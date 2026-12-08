"""Compare the selected cover against the earlier, identical Shipping camera run."""
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from review import LAB, NAMES, OUT, PREVIOUS, digest, read, write

spec=importlib.util.spec_from_file_location('photo_boards',LAB/'Tools/PumpMount739/compare.py')
boards=importlib.util.module_from_spec(spec)
spec.loader.exec_module(boards)
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art'


def triangles(path):
    # Only geometry is needed here. Blender's normal layer may be per corner
    # or per vertex; neither affects the rays below.
    sys.path.insert(0,str(ART/'ART-K01-03-service-tools-v1/source-p0'))
    from fbx_raw import find,parse_fbx
    objects=find(parse_fbx(str(path)),'Objects')[0][2]
    (geometry,)=find(objects,'Geometry')
    pos=np.asarray(find(geometry[2],'Vertices')[0][1][0]).reshape(-1,3)*[100.,-100.,100.]
    indices=np.asarray(find(geometry[2],'PolygonVertexIndex')[0][1][0]).reshape(-1,3)
    assert (indices[:,2]<0).all() and (indices[:,:2]>=0).all()
    indices[:,2]=-1-indices[:,2]
    return pos[indices]


def heights(tris,x,y):
    a,b,c=tris.transpose(1,0,2)
    u,v=b-a,c-a
    det=u[:,0]*v[:,1]-u[:,1]*v[:,0]
    good=abs(det)>1.e-8
    det=det[good]
    u,v,a=u[good],v[good],a[good]
    dx,dy=x-a[:,0],y-a[:,1]
    ku=(dx*v[:,1]-dy*v[:,0])/det
    kv=(u[:,0]*dy-u[:,1]*dx)/det
    inside=(ku>=-1.e-7)&(kv>=-1.e-7)&(ku+kv<=1.0000001)
    return (a[:,2]+ku*u[:,2]+kv*v[:,2])[inside]


def physical_fit():
    cover=triangles(OUT/(NAMES[0]+'.fbx'))
    lid_path=ART/'ART-FUT-DETAIL-03-workbay-cargo-equipment-v1/staging-p1/fbx/SM_D03_ServiceMesh_1582_Collar_LOD0.fbx'
    lid=triangles(lid_path)
    parts={p['id']:p for p in read(LAB/'SourceData/import-manifest.json')['parts']}
    center=np.array(parts['part_01570']['origin'])
    lid_center=np.array(parts['part_01568']['origin'])
    contacts=[]
    for n in range(1572,1578):
        post=parts[f'part_{n:05d}']
        p=np.array(post['origin'])
        # A tiny off-axis offset avoids a ray running exactly along a triangle edge.
        dx,dy=p[:2]-center[:2]+[.035,.017]
        cast=heights(cover,dx,dy)+center[2]
        tank=heights(lid,dx+center[0]-lid_center[0],dy+center[1]-lid_center[1])+lid_center[2]
        seat=tank.max()
        post_top=post['boundsMax'][2]
        shaft_start=max(z for z in cast if seat+.5<z<=post_top)
        assert abs(seat-144.75)<.01 and -.05<cast.min()-seat<0.
        assert .1<post_top-shaft_start<.2 and abs(cast.max()-147.91)<.015
        contacts.append(dict(post=post['id'],tankTopCm=round(float(seat),3),
                             gasketBottomCm=round(float(cast.min()),3),
                             studOverlapCm=round(float(post_top-shaft_start),3),
                             hexTopCm=round(float(cast.max()),3)))
    return dict(contacts=contacts,lidFBXSHA=digest(lid_path),coverFBXSHA=digest(OUT/(NAMES[0]+'.fbx')))


def image_pair(height,filename,bounds,board=None):
    paths=[folder/str(height)/filename for folder in (PREVIOUS,OUT)]
    source=[]
    for p in paths:
        with Image.open(p) as im:
            assert im.size==(height*16//9,height)
            source.append(im.convert('RGB'))
    roi=[np.asarray(im.crop(bounds),dtype=np.int16) for im in source]
    changed=int((abs(roi[1]-roi[0]).max(2)>16).sum())
    assert changed, (filename,'filter region did not change in the ordinary frame')
    if board:
        label,rect=board
        boards.pair([im.crop(rect) for im in source],['改前 · 原接头','改后 · 过滤 A 螺栓压盖'],OUT/label)
    return dict(before=paths[0].relative_to(LAB).as_posix(),after=paths[1].relative_to(LAB).as_posix(),
                sha256=[digest(p) for p in paths],filterROI=bounds,pixelsOver16RGB=changed)


def review_photos(height):
    old,new=(p/str(height) for p in (PREVIOUS,OUT))
    a,b=(read(p/'captures.json') for p in (old,new))
    assert a['clientSha256']==b['clientSha256']==read(PREVIOUS/'observer/build.json')['sha256']
    assert a['samples']==b['samples'] and digest(old/'crew-seed.json')==digest(new/'crew-seed.json')
    run=read(new/'phase-110.json')
    safety=read(new/'client-safety.json')
    assert run['passed'] and run['presentationMetrics']['normalEntry'] and safety['exitCode']==0
    assert safety['windows']==safety['endpoints']==0 and not any(run[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
    # The same client already performs the ordinary extraction and refit while
    # positioning the camera. Reuse its results; no additional playthrough.
    def fits(file):
        return [r for r in read(file)['economy']['ledger'] if r.get('kind')=='pump_install']
    final=read(new/'repaired.json')
    assert fits(new/'repaired.json')==fits(old/'repaired.json')
    assert len(fits(new/'repaired.json'))==len(fits(new/'crew-seed.json'))+1 and final['voyage']['resolved']
    factor=height/720
    rect=lambda box:tuple(round(a*factor) for a in box)
    service=image_pair(height,'pump-ready.png',rect((775,250,870,310)),
                       ('service-pair-720.png',(548,155,1008,420)) if height==720 else None)
    close=image_pair(height,'pump-withdraw.png',rect((885,280,1030,382)),
                     ('withdraw-pair-1080.png',(1195,251,1685,624)) if height==1080 else None)
    return dict(clientSHA=b['clientSha256'],seedSHA=digest(new/'crew-seed.json'),photos=[service,close],
                cameras=[s for s in b['samples'] if s['file'] in ('pump-ready.png','pump-withdraw.png')],
                repairCompleted=True,pumpInstallEntriesAdded=1,desktopInstalled=False)


if __name__=='__main__':
    native=read(OUT/'reopen.json')
    assert native==read(OUT/'import.json') and all(r['simpleCollision']==0 for r in native.values())
    result=dict(stage='isolated ordinary Shipping, MAIN738 with the C2 housing and B handwheel',
                native=native,contact=physical_fit(),geometry=read(OUT/'geometry.json'),mounts=read(OUT/'combined/files.json'),
                host=read(OUT/'host-restored.json'),resolutions={str(h):review_photos(h) for h in (720,1080)})
    write(OUT/'review.json',result)
