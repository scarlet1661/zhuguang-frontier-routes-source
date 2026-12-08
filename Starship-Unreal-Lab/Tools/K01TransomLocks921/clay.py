"""One complete aft panel and a grazing view of the actual exported tool recess."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01HullJoints866 import clay
from K01CowlCrease875.scene import site

if __name__ == '__main__':
    key='part_02484'
    row=json.loads((HERE/'model/manifest.json').read_bytes())['parts'][key]
    raw=site.fbx.batch_models(HERE/'model'/row['fbx'],{key})
    out=HERE.parents[1]/'Automation/Evidence'/HERE.name/'review'
    out.mkdir(parents=True,exist_ok=True)
    clay.main((raw,{key:row['pivotCm']}),out,solid=True,views=[
        ('panel',(-11.505,0,1.38),(-1.,-.21,.16),5.3),
        ('hex',(-11.505,-1.69,1.515),(-1.,.27,.31),.24)])
