"""Measure clearances on the exported geometry at the native sequence's fully deployed pose."""
from pathlib import Path
import json,sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Transom920.model.inspect import prior
src=prior.io.source
out=HERE.parents[1]/'Automation/Evidence/K01ServiceLadder930'
rows=json.loads((out/'model/manifest.json').read_bytes())['parts']
def vertices(suffix):
    key='SM_K01_Service'+suffix
    mesh=src.batch_models(out/'model'/rows[key]['fbx'],{key})[key]
    return mesh['V']*[100.,-100.,100.]
def main():
    a=np.deg2rad(-110.)
    rot=np.array([[1.,0.,0.],[0.,np.cos(a),-np.sin(a)],[0.,np.sin(a),np.cos(a)]])
    feet=(vertices('Flight2')+[0.,2.*79.64,-2.*6.9])@rot.T+[373.,-485.,60.]
    sole=feet[feet[:,2]<feet[:,2].min()+.15]
    platform=vertices('Platform')+[250.,-388.,72.]
    box=(platform.min(0),platform.max(0));pilot=np.array([144.,-437.,73.45])
    margins=np.r_[pilot[:2]-box[0][:2],box[1][:2]-pilot[:2]]-32.
    shelf=vertices('Platform')*[.405,.34,.48]+[179.5,-365.,141.2]
    unit=vertices('Controller')+[144.,-393.,160.]
    check={'ladderFloorClearanceCm':float(sole[:,2].min()+163.5),'groundDatumCm':-163.5,
           'ladderSoleSpanCm':float(sole[:,0].max()-sole[:,0].min()),
           'platformSizeCm':(box[1][:2]-box[0][:2]).tolist(),'minCapsuleEdgeMarginCm':float(margins.min()),
           'shelfToFrontOfCapsuleCm':float(shelf[:,1].min()-(pilot[1]+32)),
           'drawnHandleToFrontOfCapsuleCm':float(unit[:,1].min()-(pilot[1]+32)),
           'removedUnitToShelfCm':float(unit[:,2].min()-shelf[:,2].max())}
    print('Standing geometry',check,flush=True)
    assert abs(check['ladderFloorClearanceCm'])<1 and check['ladderSoleSpanCm']>45
    assert check['minCapsuleEdgeMarginCm']>=16.99 and check['shelfToFrontOfCapsuleCm']>5 and check['drawnHandleToFrontOfCapsuleCm']>1
    assert abs(check['removedUnitToShelfCm'])<.1
    (out/'standing-geometry.json').write_text(json.dumps(check,indent=2))
if __name__=='__main__':main()

