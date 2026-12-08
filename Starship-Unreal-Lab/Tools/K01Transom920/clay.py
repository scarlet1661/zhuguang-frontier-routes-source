from pathlib import Path
import json
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01HullJoints866 import clay
from K01CowlCrease875.scene import site

def main():
    model=HERE/'model'
    row=json.loads((model/'manifest.json').read_bytes())['parts']['part_02484']
    raw=site.fbx.batch_models(model/row['fbx'],{'part_02484'})
    out=HERE.parents[1]/'Automation/Evidence'/HERE.name/'review'
    out.mkdir(parents=True,exist_ok=True)
    clay.main((raw,{'part_02484':row['pivotCm']}),out,solid=True,views=[
        ('aft',(-11.38,0,.99),(-1.,-.42,.14),6.85),
        ('underside',(-11.25,0,.83),(-1.,.48,-.47),7.4)])

if __name__=='__main__':main()
