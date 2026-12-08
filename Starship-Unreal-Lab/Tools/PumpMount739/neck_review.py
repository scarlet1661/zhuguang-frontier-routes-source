"""Compare the isolated right cast-neck revision against the photographed author C2 assembly."""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import casing
import review as mount

OUT = casing.OUT.parent/'PumpCasing739r1'


def lod_files():
    import json
    rows = json.loads((OUT/'geometry.json').read_bytes())['lods']
    return [(Path(row['file']),row['triangles']) for row in rows]


def compare(game):
    import numpy as np
    from PIL import Image
    from casing_compare import compare_run, region
    from compare import pair
    source = game.read(OUT/'geometry.json')
    asset = game.read(OUT/'reopen.json')
    original = game.read(casing.OUT/'reopen.json')
    assert asset==game.read(OUT/'import.json')
    for field in ('localBoundsCm','slot','material','simpleCollisionShapes','renderUVChannels','screenSizes'):
        assert asset[field]==original[field], field
    assert asset['lodTriangles']==[n for _,n in lod_files()]
    assert game.digest(lod_files()[2][0])==game.digest(casing.lod_files()[2][0])
    restore = game.read(OUT/'host-restored.json')
    assert game.digest(casing.LAB/restore['relative'])==game.digest(game.host/restore['relative'])==restore['sha256']
    labels = ['改前 · C2 右管根', '改后 · 铸造圆角过渡']
    runs = {str(h):compare_run(h,baseline=casing.OUT,out=OUT,labels=labels) for h in (720,1080)}
    for h in (720,1080):
        images = [Image.open(folder/str(h)/'pump-withdraw.png').convert('RGB') for folder in (casing.OUT,OUT)]
        # Crop around the old upright crease, below the shoulder and above the clamp.
        roi = region((860,460,920,513),h)
        step = round(2*h/720)
        contrast = []
        for img in images:
            luma = np.asarray(img.crop(roi),dtype=float) @ [.2126,.7152,.0722]
            row_max = np.abs(luma[:,step:]-luma[:,:-step]).max(axis=1)
            contrast.append(round(float(np.median(row_max)),1))
        runs[str(h)]['oldVerticalCrease'] = dict(rect=roi,stepPx=step,medianOfPeakRowLumaDelta=contrast)
        if h==1080:
            pair([img.crop(region((737,399,1029,548),h)) for img in images],labels,OUT/'junction-detail-1080.png')
    base_group = game.read(casing.OUT/'admission.json')['groupWithC2Lower']
    group = [total+new-old for total,new,old in zip(base_group,asset['lodTriangles'],original['lodTriangles'])]
    game.write(OUT/'review.json',dict(baseline=str(casing.OUT.relative_to(casing.LAB)), geometry=source,
               native=asset, shots=runs, groupTrianglesWithC2Lower=group,
               previousMAIN590GroupBudget=game.read(casing.OUT/'admission.json')['previousMAIN590Budget'],
               visualReview=dict(outcome='Accepted in isolated MAIN738 Shipping at 720p and 1080p.',
                   service='A single green shoulder slopes into the right outlet above the recessed clamp.',
                   withdraw='The former bright point and upright dark facet disappear. A narrow shade remains above the clamp at the foot of the neck.',
                   comparison='Same C2 upper before correction, C2 saddle, installed material, camera and cartridge pose.',
                   triangleBudget='Existing C2 assembly exceeds the prior MAIN590 group budget; no timing claim.'),
               installedToDesktop=False, hostRestored=restore))


if os.environ.get('WF739_NECK_PASS'):
    mount.native(os.environ['WF739_NECK_PASS'],out=OUT,mesh_path=casing.MESH,lod_files=lod_files())
elif __name__=='__main__':
    sys.path[:0] = [str(casing.LAB/'Tools/RockStation613'),str(casing.LAB/'Tools')]
    from candidate_review import game,observe_stop_request
    observe_stop_request()
    command = sys.argv[1]
    if command=='prepare':
        for pathrow,(fbx,num) in zip(game.read(OUT/'geometry.json')['lods'],lod_files()):
            assert game.digest(fbx)==pathrow['sha256'] and num>0
        mount.prepare(game,out=OUT,mesh_path=casing.MESH,editor_script=Path(__file__),
                      phase_key='WF739_NECK_PASS',container_name='zzzPumpNeck739_28_P')
    elif command in ('720','1080'):
        mount.photo(game,int(command),out=OUT,bundle_dir=casing.combined_bundle(game,OUT))
    elif command=='compare':
        compare(game)
    else:
        sys.exit('Use prepare, 720, 1080 or compare')
