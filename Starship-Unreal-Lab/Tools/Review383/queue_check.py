"""CPU regression: failed or incomplete patrol runs must never be reused as passed."""
import json
import shutil
import sys
import tempfile
from pathlib import Path
LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools/Workflow'))
from gpu_queue import patrol_receipt_complete
from builds import load,write

root=LAB/'Automation/Evidence/Review383/comparison'
sha=load(root/'build.json')['sha']
for height in (720,1080):assert patrol_receipt_complete(root/str(height)/'measured.json',sha,height)
with tempfile.TemporaryDirectory() as temporary:
    folder=Path(temporary)
    r=load(root/'720/measured.json');p=load(root/'720/phase-80.json')
    receipt=folder/'measured.json';phase=folder/'phase-80.json'
    write(receipt,r);write(phase,p)
    assert not patrol_receipt_complete(receipt,sha,720)  # count, but no images
    for sample in p['presentationMetrics']['samples']:(folder/sample['file']).touch()
    assert not patrol_receipt_complete(receipt,sha,720)  # empty placeholders are not evidence
    for sample in p['presentationMetrics']['samples']:shutil.copy2(root/'720'/sample['file'],folder/sample['file'])
    assert patrol_receipt_complete(receipt,sha,720)  # real image files and synthetic receipt structure
    p['passed']=False;write(phase,p)
    assert not patrol_receipt_complete(receipt,sha,720)
    p['passed']=True;write(phase,p)
    assert not patrol_receipt_complete(receipt,'wrong-build',720)
    assert not patrol_receipt_complete(receipt,sha,1080)
    p['presentationMetrics']['samples'][1]=p['presentationMetrics']['samples'][0];write(phase,p)
    assert not patrol_receipt_complete(receipt,sha,720)
write(root.parent/'queue-regression.json',dict(passed=True,realReceipts=[720,1080],
    negatives=['all images missing','zero-byte image placeholders','final save-and-exit failure','wrong client hash',
               'wrong resolution','duplicate sample hides missing sample'],
    launches=0,scope='CPU receipt validation, not a simulated visual pass'))
print('Both real receipts accepted; incomplete/failed/wrong-build synthetic receipts rejected.')
