from pathlib import Path
import sys,json
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Nozzle832.model import build as io
KEY='SM_K01_Box_Carrier'
OUT=HERE.parents[1]/'Automation/Evidence'/HERE.name
if __name__ == '__main__':
    data=np.load(OUT/'carrier.npz')
    rows={}
    for part,baseline in [('Carrier','K01Carrier911'),('Mount','K01ForeFootYoke903')]:
        KEY='SM_K01_Box_'+part
        tris,slots=data[part],data[part+'_slots']
        old = json.loads((HERE.parent/baseline/'model/manifest.json').read_bytes())['parts'][KEY]
        io.HERE = HERE/'model'
        io.HERE.mkdir(exist_ok=True)
        io.ASSET = old['asset'].split('/Meshes/')[0]
        io.ORIGINS[KEY] = np.zeros(3)
        surf = io.Surface()
        for face, slot in zip(tris, slots):
            io.stern.facet(surf,face,np.cross(face[1]-face[0],face[2]-face[0]),int(slot)-1)
        row = io.register(KEY,surf,old['slotAssets'],['UVMap','UV1'],old['sha256'],{'sourcePivotCm':[0.,0.,0.]})
        raw = io.source.batch_models(io.HERE/(KEY+'.fbx'),{KEY})[KEY]
        exported = (raw['V']*[100.,-100.,100.])[raw['corners'][io.source.triangles(raw)]]
        assert len(exported) == len(tris)
        from mathutils.kdtree import KDTree
        tree = KDTree(exported.size//3)
        for idx, pt in enumerate(exported.reshape(-1,3)):
            tree.insert(pt,idx)
        tree.balance()
        assert max(tree.find(pt)[2] for pt in tris.reshape(-1,3)) < .003
        rows[KEY]=row
    (io.HERE/'manifest.json').write_text(json.dumps({'parts':rows},indent=2))
