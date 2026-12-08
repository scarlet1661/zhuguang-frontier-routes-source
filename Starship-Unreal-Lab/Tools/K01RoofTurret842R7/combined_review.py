"""Check the full silhouette against the capture frame, then encode without interpolation."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image
from combined import HERE,OUT,STEPS,game
from K01Nozzle832 import review as pictures

TOOLS=HERE.parent
sys.path.insert(0,str(TOOLS.parent.parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/candidate-port-section-p0/source'))
import k1_fbx


def local_meshes():
    result={}
    for part in ('base_T2','yaw','arm','carrier','barrels'):
        key='SM_K01Def_'+part
        if part=='barrels':
            old=game.read(OUT.parent/'Turret250-20261030/native-run.json')
            raw=game.read(Path(old['evidence'])/('reload-'+key+'_LOD0-render.json'))
            verts=np.asarray(raw['verticesCm'])
        else:
            model=(HERE if part in ('base_T2','yaw') else TOOLS/'K01RoofTurret842R6')/'model'
            verts=k1_fbx.batch_models(model/(key+'.fbx'),{key})[key]['V']*[100.,-100.,100.]
        result[key]=np.unique(verts,axis=0)
    return result


def vector(value):
    return np.asarray([float(v) for v in re.findall(r'=([-\d.]+)',value)])


def basis(rotation):
    pitch,yaw,roll=np.deg2rad(vector(rotation))
    assert abs(roll)<.00001
    c,s=np.cos(yaw),np.sin(yaw)
    f=np.array([np.cos(pitch)*c,np.cos(pitch)*s,np.sin(pitch)])
    r=np.array([-s,c,0.])
    return np.stack((f,r,np.cross(f,r)))


def bounds(samples):
    meshes=local_meshes()
    extent=[]
    for row in samples:
        eye=vector(row['camera'])
        cam=basis(row['rotation'])
        focal=960./np.tan(np.deg2rad(row['fov'])/2)
        for node in row['turret']:
            key=node['asset'].split('.')[-1]
            world=meshes[key]@basis(node['rotation'])+vector(node['world'])
            depth,side,up=(world-eye).dot(cam.T).T
            assert np.all(depth>0)
            uv=np.column_stack((960.+focal*side/depth,540.-focal*up/depth))
            extent.extend((uv.min(0),uv.max(0)))
    return np.min(extent,axis=0),np.max(extent,axis=0)


def main():
    mount=Path(game.read(OUT/'selected-assets.json')['directory'])
    src=OUT/'shipping'/mount.name/'combined/1080'
    dest=OUT/'review/combined'
    dest.mkdir(parents=True,exist_ok=True)
    captures=game.read(src/'captures.json')
    samples=captures['samples']
    lo,hi=bounds(samples)
    crop=(256,0,1664,1056)
    assert np.all(lo>np.array(crop[:2])+50) and np.all(hi<np.array(crop[2:])-50),(lo,hi)
    frames=[]
    for row in samples:
        path=src/row['file']
        assert game.digest(path)==captures['images'][row['file']]
        frames.append(pictures.picture(path).crop(crop).resize((800,600),Image.Resampling.LANCZOS))
    palette_image=Image.new('RGB',(400,300*6))
    for j,i in enumerate((0,12,24,44,66,80)):
        palette_image.paste(frames[i].resize((400,300)),(0,j*300))
    palette=palette_image.quantize(256)
    gif=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in frames[:-1]]
    gif[0].save(dest/'combined.gif',save_all=True,append_images=gif[1:],loop=0,duration=50,optimize=False)
    pictures.OUT=dest
    pictures.board('three-poses.jpg',[(label,frames[i]) for i,label in
                   ((0,'居中起步'),(24,'向左回转、抬高'),(72,'向右回转、压低'))],400,300,3)
    video=dest/'combined-1080p.mp4'
    subprocess.run([shutil.which('ffmpeg'),'-hide_banner','-loglevel','error','-y','-framerate','20',
                    '-i',str(src/'combined-%03d.png'),'-an','-c:v','libx264','-crf','16','-pix_fmt','yuv420p',
                    '-movflags','+faststart',str(video)],check=True)
    stream=json.loads(subprocess.check_output([shutil.which('ffprobe'),'-v','error','-select_streams','v:0',
                   '-show_entries','stream=width,height,nb_frames','-of','json',str(video)]))['streams'][0]
    assert (stream['width'],stream['height'],int(stream['nb_frames']))==(1920,1080,STEPS+1)
    with Image.open(dest/'combined.gif') as check:
        assert check.n_frames==STEPS
    game.write(dest/'review.json',dict(source=str(src),fullFrameSize=[1920,1080],frames=len(frames),
               projectedBoundsPixels=[lo.round(2).tolist(),hi.round(2).tolist()],gifCrop=crop,
               presentation='combined yaw and pitch review poses in isolated Shipping client',
               mount=mount.name,camera=samples[0]['camera'],rotation=samples[0]['rotation'],fov=samples[0]['fov']))


if __name__=='__main__':
    main()
