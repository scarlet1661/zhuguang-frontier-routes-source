"""Index ordinary same-camera tank comparisons; the neighbour sample is hidden in these frames."""
import numpy as np
from PIL import Image

from tank_feet647 import out as feet,hangar,ref,read,write

def main():
    out=feet.parent
    records=[]
    for size in (720,1080):
        for name in ('arrival-before.png','berth-before.png'):
            frames={}
            pose=None
            for title,source in [('baseline',hangar),('fineMesh',out),('supportsOnly',feet)]:
                folder=source/str(size)
                assert read(folder/'status.json')['passed']
                r,=[i for i in read(folder/'phase-108.json')['presentationMetrics']['samples'] if i['file']==name]
                camera={k:r[k] for k in ('eye','rot','fov','exposure','port')}
                assert pose is None or pose==camera
                pose=camera
                frames[title]=ref(folder/name)
                assert not r['visible'] and frames[title]['sha256']==read(folder/'originals.json')[name]
            images={k:np.asarray(Image.open(v['path']).convert('RGB'),dtype=int) for k,v in frames.items()}
            changes={k:int(np.sum(np.max(abs(v-images['baseline']),axis=2)>12)) for k,v in images.items() if k!='baseline'}
            records.append(dict(height=size,view=name,pose=pose,photos=frames,changedPixelsAbove12=changes))
    write(out/'review.json',dict(scope='Isolated fixed views. LOD and support changes tested individually. No gallery in the indexed photos.',
                                records=records,supportSource=ref(feet/'geometry.json'),supportNative=ref(feet/'asset.json')))

if __name__=='__main__':
    main()
