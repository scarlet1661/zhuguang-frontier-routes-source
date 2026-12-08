"""Build the full-scale geometry reference sheet for the belt mine artist."""
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from shoulder_transit import evidence, lab, scene


def main():
    key = 'foundation574/rock00'
    source = json.loads((evidence/'Bench706/north-wall710-review.json').read_bytes())['basis'][key]
    row, = [p for p in json.loads((lab/'Content/World428/Data/assembly.json').read_bytes())['pieces']
            if p['id'] == 'belt_mine/' + key]
    assert row['visualAsset'] == source['asset']
    triangles = scene.loadfbx(source['file'], source['sha256'])
    low, high = triangles.min(axis=(0,1)), triangles.max(axis=(0,1))
    center = (low + high) / 2
    normals = np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
    normals /= np.maximum(1e-10, np.linalg.norm(normals, axis=1, keepdims=True))
    out = evidence/'DriftCut719/whole-motherrock'
    out.mkdir(exist_ok=True)
    labels = [('进港侧', [1,0,.09]), ('洞口侧上方', [.80,-.70,.70]),
              ('背面', [-1,.20,.15]), ('底面与侧腹', [-.18,.43,-1])]
    board = Image.new('RGB',(1180,780),'#192127')
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
    draw.text((22,10),'砾环母岩全貌   ·   现装显示网格，单灰几何参考',font=font,fill='white')
    draw.text((22,745),'四个视角只画同一块母岩。明暗用于读形，游戏内设备、碎岩与光照另见进港和泊位实拍。',font=font,fill='#c9d4d6')
    for i,(label,offset) in enumerate(labels):
        backward = np.array(offset)/np.linalg.norm(offset)
        forward = -backward
        right = np.cross([0,0,1],forward)
        right /= np.linalg.norm(right)
        up = np.cross(forward,right)
        # Match pixels per metre at the centre; all four cameras share distance and FOV.
        eye = center + backward * 1900
        camera=dict(eye=eye,basis=np.stack((forward,right,up)),fov=46)
        _,owner,face = scene.raster(camera,[triangles])
        mask = owner == 0
        facing = normals.copy()
        facing[np.sum(facing*(eye-triangles[:,0]),axis=1)<0] *= -1
        light = .55*backward - .55*right + .78*up
        tones = np.uint8(52 + 157*np.maximum(0, facing @ (light / np.linalg.norm(light))))
        frame = np.full((720,1280),32,np.uint8)
        frame[mask] = tones[face[mask]]
        assert mask.any() and not any(np.any(edge) for edge in (mask[0],mask[-1],mask[:,0],mask[:,-1]))
        tile = Image.fromarray(frame).resize((578,325),Image.Resampling.LANCZOS)
        x,y=10+(i%2)*582,48+(i//2)*344
        board.paste(tile,(x,y))
        draw.text((x+12,y+7),label,font=font,fill='white')
    board.save(out/'current-four-views.png')
    record=dict(source=source,instance=row['id'],visual=row['visualAsset'],collisionQueryAsset=row['asset'],
                triangles=len(triangles),boundsSiteMetres=[low.tolist(),high.tolist()],
                sizeMetres=(high-low).round(2).tolist(),views=labels,
                note='Current visual mesh only. Per-view modelling light and two-sided faces. No proposed shape or in-game lighting.')
    (out/'basis.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
    print(record['triangles'], record['sizeMetres'])


if __name__=='__main__':
    main()
