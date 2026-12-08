"""Measure the base UV photo periods at the six identified right-wall samples."""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from shoulder_transit import art, evidence, lab, scene
sys.path.insert(0, str(lab/'Tools/Outer561'))
from review import unpack, read, sha, write


def principal_spans(space, uv, repeats):
    # Two edge rows in screen or 3D tangent space for one unit of photo UV.
    return np.sort(np.linalg.svd(np.linalg.solve(uv*repeats, space), compute_uv=False))


def main():
    folder=evidence/'DriftCut719/right-wall'
    cross=read(folder/'cross-view.json')
    reopen=read(evidence/'Foreground660/reopen.json')
    model=Path(cross['sourceRock']['file'])
    assert sha(model)==cross['sourceRock']['sha256']==reopen['fbxSHA']
    assembly=read(lab/'Content/World428/Data/assembly.json')
    row,=[r for r in assembly['pieces'] if r.get('id')=='belt_mine/foundation574/rock00']
    assert row['visualAsset']==reopen['asset'] and row['scale']==1
    mesh=unpack(model)
    recipe=art/'ART-WORLD-14-belt-environment-v1/candidate-material-rebuild-p0/data/material-recipe.json'
    params=read(recipe)['parameters']
    assert 'MI_CavernNaturalPhoto' in reopen['materials'][0]
    report={'displayMeshSHA':sha(model),'recipeSHA':sha(recipe),
            'method':'Principal diameters of a unit UV circle, on the local triangle and at the actual projected sample. Before 190 m macro phase offset, mip selection, compression and lighting. A repeat is one entire photo tile, not one visible grain.',
            'samples':[]}
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
    output=folder/'photo-scale'
    output.mkdir(exist_ok=True)
    for name,cam in scene.cameras().items():
        frame=Path(cam['image'])
        assert sha(frame)==cross['sourceImages'][name]
        picture=Image.open(frame).convert('RGB')
        draw=ImageDraw.Draw(picture)
        draw.rectangle((15,487,414,626),fill=(19,25,32),outline=(178,186,185))
        draw.text((24,495),'岩面 UV 投影测量 · 720p 原机位',font=font)
        draw.text((24,521),'采样点     主层单次重复           次层单次重复',font=font)
        for idx,entry in enumerate(cross['samples'][name]):
            face=entry['triangle']
            assert mesh['slots'][face]==0
            tri=mesh['tris'][face][:,[1,0,2]]*.01
            point=np.array(entry['siteM'])
            pixel,z=scene.proj(cam,point)
            np.testing.assert_allclose(pixel,np.array(entry['pixel'])+.5)
            edges=tri[1:]-tri[0]
            coords=np.linalg.lstsq(edges.T,point-tri[0],rcond=None)[0]
            np.testing.assert_allclose(tri[0]+coords@edges,point,atol=1e-6)
            assert min(coords)>=-1e-7 and coords.sum()<=1.000001
            # Perspective derivative at this sample, not an affine projection of the face.
            x,y,up=(point-cam['eye'])@cam['basis'].T
            assert x>0 and np.isclose(x,z)
            local=edges@cam['basis'].T
            f=640/np.tan(np.deg2rad(cam['fov']/2))
            projection=f/x*(local[:,1:]-local[:,:1]*np.array([y,up])/x)*np.array([1,-1])
            face_uv=mesh['uv'][face]
            delta_uv=face_uv[1:]-face_uv[0]
            label=('F' if name.endswith('far') else 'N')+str(entry['id'])
            rec=dict(id=label,triangle=face,pixel=entry['pixel'])
            for key,tiling in [('primary',params['DetailTiling']),('secondary',params['SecondTiling'])]:
                rec[key]=dict(metres=principal_spans(edges,delta_uv,tiling).tolist(),
                              pixels=principal_spans(projection,delta_uv,tiling).tolist())
            report['samples'].append(rec)
            a,b=entry['pixel']
            draw.ellipse((a-3,b-3,a+3,b+3),outline='#ffc55c',width=2)
            draw.text((a+8,b-10),label,font=font,fill='#ffe6a8',stroke_fill='#181818',stroke_width=1)
            def dimensions(kind):
                s,l=rec[kind]['pixels']
                return f'{s:.1f} × {l:.1f} px'
            line=548+idx*23
            for col,val in [(25,label),(108,dimensions('primary')),(269,dimensions('secondary'))]:
                draw.text((col,line),val,font=font)
        picture.save(output/(name+'-measurement.png'))
    write(output/'scale.json',report)
    print(json.dumps(report['samples']))


if __name__=='__main__':
    main()
