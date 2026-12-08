"""B7's one private FBX over the 49-mesh B6-R1 assembly."""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from TL26Survey.batch03.scope import ART, LAB, ORIGINAL, read, sha, write

EV=LAB/'Automation/Evidence'
BASE=EV/'TL26Batch06SuitDrapeR1'
OUT=EV/'TL26HelmSeatB7'
HOST=LAB/'Automation/Work/TL26HelmSeatB7Host'
PRIVATE='/Game/Wayfarer/InspectionTL26HelmSeatB7'
PART='SM_TL26_HelmSeat'
PACK='candidate-b7-helm-seat-shell'


def prepare():
    prev=read(BASE/'selection.json')
    before=prev['after']
    h=read(ART/'handoff-b7-helm-seat-shell.json')
    row,=read(ART/PACK/'data/replacement.json')['replace']
    candidate,base=row['candidate'],row['base']
    assert sha(ART/PACK/'SHA256SUMS.txt')==h['deliver']['sha256sums']=='4b3fac195ff995392ca0e19b993280473d920dba029b8bc0a2513d0e71c2d5d3'
    assert h['replace'][0]['part']==row['part']==PART and not h['add']
    assert before[PART]['sha256']==base['sha256']==sha(ART/before[PART]['file'])
    assert len(before)==49 and base['triangles']==before[PART]['triangles']==80
    assert candidate['triangles']==1598 and sha(ART/PACK/candidate['file'])==candidate['sha256']=='282fc4f4841f6cb08a113223f6f4b3c96be283350ec001da8d994066a84586f5'
    new=dict(before[PART],pack=PACK,file=PACK+'/'+candidate['file'],asset=PRIVATE+'/Meshes/'+PART,
             sha256=candidate['sha256'],triangles=candidate['triangles'])
    after=dict(before,**{PART:new})
    assert [name for name in before if after[name]!=before[name]]==[PART]
    write(OUT/'selection.json',dict(before=before,after=after,imports=[new],
          baselineSelectionSHA256=sha(BASE/'selection.json'),collisionSHA256=prev['collisionSHA256']))
