"""Measure one approved change in release timing against the already staged guard geometry."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from feeder711_splash import out,game,feeder,triangles_from_obj
from feeder711_stream_gaps import hits,ue_basis,xyz


def separate_meshes(tris,groups,spec,dest):
    # Use the corrected rotating-rig frame; the static splash study contains the older arm.
    fixed=feeder.out/'uv/split/fixed-fit'
    data=game.read(fixed/'input.json')
    obj=Path(data['obj']['path'])
    assert game.digest(obj)==data['obj']['sha256']
    ft,fg=triangles_from_obj(obj)
    fuv=game.read(Path(data['uv0']['path']))['uv0PerFace']
    sdata=game.read(out/'input.json')
    suv=np.asarray(game.read(Path(sdata['uv0']['path']))['uv0PerFace'])
    np.testing.assert_array_equal(ft[fg=='stream'],tris[groups=='stream'])
    keep=fg!='stream'; shield=groups=='splash'
    frame=np.concatenate([ft[keep],tris[shield]])
    tags=fg[keep].tolist()+['splash']*int(shield.sum())
    uvs=np.concatenate([np.asarray(fuv)[keep],suv[shield]])
    assert len(frame)==1636 and 'stream' not in tags
    lines=[]
    for j,(tri,tag) in enumerate(zip(frame,tags,strict=True)):
        if not j or tag!=tags[j-1]:lines.append('g '+tag)
        lines.extend('v %.8f %.8f %.8f'%tuple(v) for v in tri)
        lines.append('f %d %d %d'%(3*j+1,3*j+2,3*j+3))
    file=dest/'fixed-guard-no-stream.obj'
    file.write_bytes(('\n'.join(lines)+'\n').encode('ascii'))
    loaded,names=triangles_from_obj(file)
    np.testing.assert_allclose(loaded,frame,atol=1e-8,rtol=0)
    assert list(names)==tags
    game.write(dest/'fixed-uv.json',dict(objSHA=game.digest(file),groups=sdata['groups'],
        slots=sdata['slots'],materials=sdata['materials'],uv0PerFace=uvs.tolist()))
    stones=[]
    for rec,stone,uv in zip(spec['lumps'],tris[groups=='stream'].reshape(-1,8,3,3),
                            suv[groups=='stream'].reshape(-1,8,2),strict=True):
        pivot=np.array(rec['restCentreUeCm'])
        relative=(stone*100-pivot).round(7)
        np.testing.assert_allclose((relative+pivot)/100,stone,atol=1e-8,rtol=0)
        stones.append(dict(id=rec['lump'],verticesByTriangleCm=relative.tolist(),uv0PerFace=uv.tolist(),
            startUeCm=rec['startUeCm']))
    game.write(dest/'ore-local.json',dict(material=sdata['materials'][sdata['groups']['stream']],
        basis='parent-relative axes of the source feeder before its station root transform; cm',
        trajectory=spec['trajectory'],hideAfterSec=spec['cycle']['tauEndSec'],lumps=stones))


def main():
    spec=game.read(feeder.family/'motion-stream-fall-p0/data/unreal-stream-fall.json')
    mesh=out/'splash.obj'
    assert game.digest(mesh)==game.read(out/'input.json')['obj']['sha256']
    tris,groups=triangles_from_obj(mesh)
    stones=tris[groups=='stream'].reshape(-1,8,3,3)
    trajectory=spec['trajectory']
    vel=np.asarray(trajectory['dirUnit'])*trajectory['v0CmPerSec']/100
    acc=np.array([0,0,-trajectory['gravityCmPerSec2']/100])
    lip=np.array(trajectory['lipUeCm'])/100
    t=np.arange(83)/100
    track=lip+t[:,None]*vel+.5*t[:,None]**2*acc
    shot=next(s for s in game.read(out/'720/captures.json')['samples'] if s['file']=='berth-wide.png')
    eye=xyz(shot['siteCameraCm'])/100
    rays=track-eye
    ranges=np.linalg.norm(rays,axis=1)
    rays/=ranges[:,None]
    fixed=hits(tris[(groups!='stream')&(groups!='splash')],eye,rays)
    plate=hits(tris[groups=='splash'],eye,rays)
    records=spec['lumps']
    assert len(stones)==len(records)==38
    # Integer release frames let the last pair wrap exactly to the first.
    schedule=[18*(i//2)+3*(i%2) for i in range(len(records))]
    period=342
    rows=[];counts=[]
    for frame in range(period):
        depth=np.full(len(t),np.inf);count=0
        for stone,rec,start in zip(stones,records,schedule,strict=True):
            tau=((frame-start)%period)/30
            if tau>spec['cycle']['tauEndSec']:continue
            count+=1
            offset=(np.array(rec['startUeCm'])-rec['restCentreUeCm'])/100+tau*vel+.5*tau*tau*acc
            depth=np.minimum(depth,hits(stone+offset,eye,rays))
        rows.append(np.where(depth<np.minimum(plate,fixed),2,np.where(fixed<np.minimum(plate,ranges),0,1)))
        counts.append(count)
    matrix=np.array(rows)
    seg=matrix[:,t<.30]
    gaps=np.count_nonzero(seg==2,axis=1)==0
    # Count runs across the cycle boundary as one interval.
    starts=np.flatnonzero(gaps & ~np.roll(gaps,1))
    lengths=[next(i for i in range(1,period) if not gaps[(s+i)%period]) for s in starts]
    dest=out/'batch';dest.mkdir(exist_ok=True)
    separate_meshes(tris,groups,spec,dest)
    result=dict(periodFrames30=period,releaseFrames30=schedule,sourceMeshSHA=game.digest(mesh),
        maxSimultaneous=int(max(counts)),upperOpenFraction=float(np.mean(seg==1)),
        upperOreFraction=float(np.mean(seg==2)),upperNoOreFrames=int(gaps.sum()),
        noOreRunLengthsFrames=lengths,method='CPU rays along visible fall centreline, equally spaced in flight time. Open represents the space between stones; background can be the guard. No lighting or material simulation.')
    game.write(dest/'timing.json',result)
    img=Image.fromarray(np.array([[37,43,50],[175,192,199],[180,115,48]],dtype=np.uint8)[matrix[:54]])
    sheet=Image.new('RGB',(465,210),'#182027')
    sheet.paste(img.resize((415,135),Image.Resampling.NEAREST),(16,29))
    d=ImageDraw.Draw(sheet)
    d.text((16,8),'Lip                     centreline rays                     bin',fill='white')
    d.text((16,172),'First 1.8 s | ore: ochre | gaps: pale | equipment: dark',fill='white')
    d.text((16,189),'CPU geometry only; rows run forwards in simulation time',fill='white')
    sheet.save(dest/'batch-occupancy.png')
    print(result)


if __name__=='__main__':main()
