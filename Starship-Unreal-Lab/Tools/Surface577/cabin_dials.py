"""One in-envelope K01 rotary grip, projected at the recorded left-console camera."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from berth_panels653 import L, family, module, read, ref, write
from hatch_review655 import project, zbuffer

out = L/'Automation/Evidence/Cluster714/cabin-dials'
ids = ('part_01194','part_01196')


def grip(vertices):
    """Reuse the six source rings. The untouched white pointers sit on the original top plane."""
    xyz = vertices.copy()
    radial = np.linalg.norm(vertices[:,:2],axis=1)
    angle = np.arctan2(vertices[:,1],vertices[:,0])
    # Five broad finger rests, with a circular foot and top. Units are centimetres.
    levels = np.unique(vertices[:,2].round(3))
    assert len(levels)==6 and np.allclose(levels,[-3.5,-2.1,-.7,.7,2.1,3.5])
    for z,height,radius,indent in zip(levels,[-3.5,-2.8,-2.15,1.8,2.65,3.5],
                                      [4.6,4.6,4.2,4.6,4.45,3.85],[0,0,.64,.85,.72,0]):
        ring = np.isclose(vertices[:,2],z,atol=.001)
        xyz[ring,2] = height
        edge = ring & (radial>0.1)
        r = radius-indent*(1-np.cos(5*angle[edge]))/2
        xyz[edge,:2] *= (r/radial[edge])[:,None]
    return xyz


def shade(tris,cam,box,width,height,occluder):
    uv = project(tris,cam,width,height)
    nearest = zbuffer(uv,box)
    mask = (nearest>0)&(nearest>occluder)
    # Soft, fixed inspection light. Both forms use the same light and albedo.
    edge = np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
    edge /= np.maximum(np.linalg.norm(edge,axis=1)[:,None],1e-10)
    # Orient faces outwards using the centre of each knob.
    local = tris.mean(1)
    vertical = np.abs(edge[:,2])>.999
    toward = local.copy()
    toward[:,0] -= 830
    toward[:,1] -= np.where(local[:,1]<-119,-130,-108)
    toward[:,2] = np.where(vertical,local[:,2]-110,0)
    edge[(edge*toward).sum(1)<0] *= -1
    light = np.array([-.65,-.30,.70]); light /= np.linalg.norm(light)
    values = (77+99*np.maximum(0,edge@light)).astype(np.uint8)
    frame = np.full(nearest.shape,40,np.uint8)
    for i,face in enumerate(uv):
        depth = zbuffer(face[None],box)
        frame[mask & (depth>0) & (depth==nearest)] = values[i]
    return frame,mask


def main():
    out.mkdir(exist_ok=True)
    rows = {p['id']:p for p in read(L/'SourceData/import-manifest.json')['parts']}
    reader = module('dial_fbx',family/'candidate-port-section-p0/source/k1_fbx.py')
    source = L/'SourceData/FBX'/rows[ids[0]]['fbx']
    marks = ('part_01195','part_01197')
    raw = reader.batch_models(source,wanted=set(ids+marks))
    bodies,trial,static = [],[],[]
    for key in ids+marks:
        m = raw[key]
        local = m['V']*[100,-100,100]
        faces = m['corners'].reshape(-1,3)
        tri = (local+rows[key]['origin'])[faces]
        if key in marks:
            static.append(tri)
            continue
        candidate = grip(local)
        assert m['slots']==['mat_0009'] and len(faces)==240
        assert np.all(np.linalg.norm(candidate[:,:2],axis=1)<=4.601)
        bodies.append(tri)
        trial.append((candidate+rows[key]['origin'])[faces])
        if key==ids[0]:
            # Local UE cm converted back to a standard right-handed OBJ frame.
            obj = ['# centimetres, X forward, Y port, Z up; local origin','o K01_RotaryGrip','usemtl mat_0009']
            obj.extend('v %.7f %.7f %.7f'%tuple(v) for v in candidate*[1,-1,1])
            obj.extend('f %d %d %d'%tuple(t+1) for t in faces)
            (out/'grip-study.obj').write_text('\n'.join(obj)+'\n',encoding='ascii')
    with np.load(L/'Automation/Evidence/Cockpit600/expected.npz') as f:
        for k in ('part_00112','part_00113'):
            static.append(f[k+'_0_p']+rows[k]['origin'])
    baseline = L/'Automation/Evidence/Cabin633/current712/720'
    rec = read(baseline/'captures.json')
    photo = baseline/'left-current.png'
    assert ref(photo)['sha256']==rec['images'][photo.name]
    shot = next(s for s in rec['samples'] if s['file']==photo.name)
    cam = dict(eye=shot['camera'],rot=shot['rotation'],fov=shot['fov'])
    original = Image.open(photo).convert('RGB')
    box = (677,320,824,417)
    assert original.size==(1280,720)
    occluder = zbuffer(project(np.concatenate(static),cam,*original.size),box)
    stock,old = shade(np.concatenate(bodies),cam,box,*original.size,occluder)
    new,present = shade(np.concatenate(trial),cam,box,*original.size,occluder)
    board = Image.new('RGB',(3*(box[2]-box[0])+8,box[3]-box[1]+19),'#22262a')
    pen=ImageDraw.Draw(board)
    for i,(panel,title) in enumerate(zip([original.crop(box),Image.fromarray(stock),Image.fromarray(new)],
                                        ['Shipping 720p','Stock grey','Grip grey'])):
        x=i*(panel.width+4)
        board.paste(panel,(x,19));pen.text((x+2,2),title)
    board.save(out/'original-size.png')
    overlay = original.copy()
    ImageDraw.Draw(overlay).rectangle(box,outline='#edba65',width=1)
    overlay.save(out/'location-720.png')
    stats=dict(stockVisible=int(old.sum()),candidateVisible=int(present.sum()),
               silhouettePixelsChanged=int((old^present).sum()))
    coverage={}
    for h in (720,1080):
        folder=L/f'Automation/Evidence/Cockpit600/terminal/shipping/{h}'
        samples=read(folder/'phase-108.json')['presentationMetrics']['samples']
        for state in ('front-after.png','centre-after.png','left-after.png'):
            saved=next(s for s in samples if s['file']==state)
            camera=dict(eye=saved['camera'],rot=saved['rotation'],fov=saved['fov'])
            size=(h*16//9,h)
            pts=project(np.concatenate(bodies),camera,*size)
            lo=np.maximum(0,np.floor(pts[:,:,:2].min((0,1))).astype(int))
            hi=np.minimum(size,np.ceil(pts[:,:,:2].max((0,1))).astype(int)+1)
            count=changed=0
            if (hi>lo).all():
                crop=(*lo,*hi)
                blocked=zbuffer(project(np.concatenate(static),camera,*size),crop)
                a=zbuffer(pts,crop)>blocked
                b=zbuffer(project(np.concatenate(trial),camera,*size),crop)>blocked
                count=int(a.sum());changed=int((a^b).sum())
            coverage[f'{h}/{state}']=dict(source=ref(folder/state),projectedVisibleUpperBound=count,
                                            silhouetteDeltaUpperBound=changed)
    write(out/'study.json',dict(source=ref(source),photo=ref(photo),ids=ids,markers=marks,
          trianglesPerKnob=240,screen720=stats,normalViewCoverage=coverage,mesh=ref(out/'grip-study.obj'),
          scope='CPU flat grey face lighting; mask excludes screen housing, bezel and two pointers. '
                'The OBJ is an editable shape study, without UVs, native materials or collision.'))
    print(stats,{k:v['projectedVisibleUpperBound'] for k,v in coverage.items()})


if __name__=='__main__':
    main()
