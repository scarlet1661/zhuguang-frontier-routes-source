from pathlib import Path
import sys, json
import numpy as np
from mathutils.kdtree import KDTree

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from K01Nozzle832.model import build as io

def export(here,baseline):
    key='SM_K01_Box_Shoe'
    old=json.loads((baseline/'model/manifest.json').read_bytes())['parts'][key]
    g=np.load(here.parents[1]/'Automation/Evidence'/here.name/'plate.npz')
    io.HERE=here/'model'
    io.HERE.mkdir(exist_ok=True)
    io.ASSET=old['asset'].split('/Meshes/')[0]
    io.ORIGINS[key]=np.zeros(3)
    surf=io.Surface()
    for tri,slot in zip(g['Shoe'],g['Shoe_slots']):
        normal=np.cross(tri[1]-tri[0],tri[2]-tri[0])
        if np.linalg.norm(normal)>1.e-7:
            io.stern.facet(surf,tri,normal,int(slot))
    row=io.register(key,surf,old['slotAssets'],['UVMap','UV1'],old['sha256'],{'sourcePivotCm':[0.,0.,0.]})
    raw=io.source.batch_models(io.HERE/(key+'.fbx'),{key})[key]
    actual=(raw['V']*[100,-100,100])[raw['corners'][io.source.triangles(raw)]]
    for source,target in ((g['Shoe'],actual),(actual,g['Shoe'])):
        pts=target.reshape(-1,3)
        tree=KDTree(len(pts))
        for j,v in enumerate(pts):tree.insert(v,j)
        tree.balance()
        assert max(tree.find(v)[2] for v in source.reshape(-1,3))<.003
    (io.HERE/'manifest.json').write_text(json.dumps({'parts':{key:row}},indent=2))
    print('Exported:',row['triangles'],row['sectionTriangles'])

if __name__=='__main__':
    here=Path(__file__).resolve().parent
    export(here,here.parent/'K01ForeFoot908')
