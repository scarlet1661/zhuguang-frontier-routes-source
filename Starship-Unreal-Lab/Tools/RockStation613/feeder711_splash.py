"""One isolated comparison. Add a hanging discharge guard to the far cheek of the lip."""
import os
from pathlib import Path
import shutil
import numpy as np
from PIL import Image,ImageDraw
from feeder711_atlas import feeder,game,mesh,baseline_sha,observe_stop_request,reserve
from feeder711_rotor import triangles_from_obj

base=feeder.out/'uv'
out=base/'splash'


def prepare():
    out.mkdir(exist_ok=True)
    data=game.read(base/'input.json')
    obj=Path(data['obj']['path'])
    assert game.digest(obj)==data['obj']['sha256']
    tris,groups=triangles_from_obj(obj)
    uv=game.read(Path(data['uv0']['path']))['uv0PerFace']
    spec=game.read(feeder.family/'motion-stream-fall-p0/data/unreal-stream-fall.json')['trajectory']
    origin=np.array(spec['lipUeCm'])/100.
    axis=np.asarray(spec['dirUnit'])
    axis/=np.linalg.norm(axis)
    lateral=np.array([-axis[1],axis[0],0])
    basis=np.array([axis,lateral,[0,0,1.]])
    # The near face overlaps the far cheek at the root; the outside edge hangs above the bin wall.
    yz=[(-.23,.33),(1.82,.12),(1.82,-2.08),(-.23,-.32)]
    pts=np.array([[s,b,z] for b in (-.885,-.842) for s,z in yz])@basis+origin
    faces=[]
    for face in [(3,2,1,0),(4,5,6,7),*((i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4))]:
        a,b,c,d=face
        faces.extend([[a,b,c],[a,c,d]])
    # Normalize winding to outward normals, independently of basis handedness.
    face_tris=pts[faces]
    for t in face_tris:
        if np.dot(np.cross(t[1]-t[0],t[2]-t[0]),t.mean(0)-pts.mean(0))<0:
            t[[1,2]]=t[[2,1]]
    vertices=sum(1 for line in obj.read_text('ascii').splitlines() if line.startswith('v '))
    lines=['g splash']
    for i,tri in enumerate(face_tris):
        lines.extend('v %.8f %.8f %.8f'%tuple(p) for p in tri)
        lines.append('f %d %d %d'%tuple(vertices+3*i+j for j in (1,2,3)))
    candidate=out/'splash.obj'
    candidate.write_bytes(obj.read_bytes().rstrip()+b'\n'+('\n'.join(lines)+'\n').encode('ascii'))
    data['obj']=dict(path=str(candidate),sha256=game.digest(candidate))
    data['groups']['splash']=data['groups']['lip']
    data['counts'][data['groups']['lip']]+=len(face_tris)
    swatch=uv[np.flatnonzero(groups=='lip')[0]]
    file=out/'uv0.json'
    game.write(file,dict(obj=data['obj'],uv0PerFace=uv+[swatch]*len(face_tris)))
    data['uv0']=dict(path=str(file),sha256=game.digest(file))
    game.write(out/'input.json',data)
    old,order=triangles_from_obj(candidate)
    np.testing.assert_array_equal(old[:len(tris)],tris)
    assert list(order[-12:])==['splash']*12
    stream=(tris[groups=='stream']-origin)@basis.T
    clearance=stream[:,:,1].min()+.842
    assert clearance>.15
    game.write(out/'geometry.json',dict(faceCount=len(face_tris),thicknessCm=4.3,
        streamSideClearanceM=clearance,minimumHeightAboveBinWallM=float(pts[:,2].min()-tris[groups=='binWall'][:,:,2].max()),
        swatch=swatch,attachment='far side of the existing discharge lip'))


def cook():
    assert mesh.stat().st_nlink==1 and game.digest(mesh)==baseline_sha
    backup=base/'box-uv.uasset'
    assert game.digest(backup)==baseline_sha
    game.guard.idle(game.host)
    try:
        for phase in ('create','reopen'):
            script=Path(feeder.__file__).with_name('bin_bridge_asset.py')
            with reserve('texture'):
                game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'),game.project,'-run=pythonscript',
                    '-script='+str(script),*game.guard.FLAGS],game.host,phase,out,
                    dict(os.environ,WF637_LAB=str(game.lab),WF637_PHASE=phase,WF711_FEEDER='1',
                         WF711_ATLAS='1',WF711_SHIELD='1',WAYFARER_COMMANDLET='1'))
        actual=game.read(out/'reopen.json')
        assert actual==game.read(out/'create.json') and actual['counts']==game.read(out/'input.json')['counts']
        game.write(out/'asset.json',actual)
        game.bundle(out,Path(feeder.asset[6:]),'Feeder711SplashCook',assembly=game.read(feeder.out/'assembly-candidate.json'))
    finally:
        if game.digest(mesh)!=baseline_sha:
            temp=mesh.with_suffix('.restore');shutil.copy2(backup,temp);os.replace(temp,mesh)
        assert game.digest(mesh)==baseline_sha


def capture(h):
    info=game.read(feeder.out/'build.json')
    exe=feeder.out/info['binary']
    assert game.digest(exe)==info['sha256']
    dest=out/str(h)
    if not (dest/'captures.json').exists():
        game.capture('Cavern615',binary=exe,folder=dest,bundle_dir=out/'bundle',height=h,base_version=701)
    receipts=[game.read(d/str(h)/'captures.json') for d in (base,out)]
    assert all(r['clientSha256']==info['sha256'] for r in receipts)
    name='berth-wide.png'
    rows=[next(s for s in r['samples'] if s['file']==name) for r in receipts]
    assert all(rows[0][k]==rows[1][k] for k in ('siteCameraCm','rotation','exposure','siteRoot','fov','phase'))
    box=tuple(round(v*h/720) for v in (741,149,883,222))
    board=Image.new('RGB',(2*(box[2]-box[0]+12),box[3]-box[1]+30),'#182027')
    images=[]
    for i,(d,r,label) in enumerate(zip((base,out),receipts,('Before','With splash guard'))):
        f=d/str(h)/name
        assert game.digest(f)==r['images'][name]
        with Image.open(f) as im:pic=im.convert('RGB').crop(box)
        images.append(np.asarray(pic,dtype=int))
        x=6+i*(pic.width+12);board.paste(pic,(x,22))
        ImageDraw.Draw(board).text((x,4),label,fill='white')
    board.save(dest/'guard-comparison.png')
    delta=np.abs(images[1]-images[0]).max(2)
    return dict(height=h,images=[r['images'][name] for r in receipts],crop=box,
                localPixelsOver6=int((delta>6).sum()),sameCameraExposure=True)


if __name__=='__main__':
    observe_stop_request()
    prepare()
    if not (out/'bundle/files.json').exists():cook()
    game.write(out/'comparison.json',dict(views=[capture(h) for h in (720,1080)]))
