"""Read-only FBX check for the protected corridor and first contacts at the two mouths."""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
from shoulder_transit import scene, evidence
from notch680_paths import swept_box, xyz


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(folder):
    binding = read(folder/'data/binding.json')['proposed']
    exported = read(folder/'data/fbx-report.json')
    fbx = folder/binding['fbx']
    actual = sha(fbx)
    model = scene.loadfbx(fbx, actual) * 100
    launch = evidence/'RockStation613/author-p0/launch-channel'
    old = scene.loadfbx(launch/'SM_W14_MotherRock.fbx', read(launch/'change.json')['localFBX']) * 100
    stock_path = evidence/'Foreground660/SM_MineRock_Foreground.fbx'
    stock = scene.loadfbx(stock_path, exported['template']['sha256']) * 100
    def volume(mesh):
        a,b,c = (mesh/100).transpose(1,0,2)
        return float(np.einsum('ij,ij->',a,np.cross(b,c))/6)
    result = dict(fbxSHA=actual, expectedByBinding=binding['sha256'], expectedByExport=exported['sha256'],
                  sourceName=fbx.name, triangles=len(model), provisional=folder.name.endswith('.building'),
                  volumeSiteM3=dict(stock=volume(stock), candidate=volume(model)), shipSweeps={},
                  units='First contact is metres travelled from the stated start, null means clear over the full sweep.')
    assert len(model)==exported['triangles']
    result['corridorFirstHitM']=swept_box(model,[-49999,0,1500],[49999,0,1500],np.array([1.,4500.,2000.]))
    for ship, path in [('K01','DriftCut719/whole-motherrock/single-component/shipping720/phase-108.json'),
                       ('C03','RockStation614/snowowl/720/phase-108.json')]:
        metrics=read(evidence/path)['presentationMetrics']
        half=(xyz(metrics['hullMax'])-xyz(metrics['hullMin']))/2
        rows={}
        for name,start,end in [('channel',[-500,0,15],[500,0,15]),
                               ('rear-lip',[-500,101,29.1],[0,101,29.1]),
                               ('front-buttress',[500,183,-24],[0,183,-24]),
                               ('front-underface',[500,-198.3,-125.3],[0,-198.3,-125.3])]:
            a,b=np.array(start)*100,np.array(end)*100
            rows[name]=dict(startM=start,endM=end,oldQuery=swept_box(old,a,b,half),
                            stockDisplay=swept_box(stock,a,b,half),candidate=swept_box(model,a,b,half))
        result['shipSweeps'][ship]=dict(hullSource=path,halfCm=half.tolist(),cases=rows)
    assert sha(fbx)==actual
    out=evidence/'DriftCut719/whole-motherrock/fbx-clearance'/actual
    out.mkdir(exist_ok=True,parents=True)
    (out/'comparison.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps(result))


if __name__=='__main__': check(Path(sys.argv[1]))
