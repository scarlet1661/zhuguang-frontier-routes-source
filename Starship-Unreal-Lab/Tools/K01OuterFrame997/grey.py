from pathlib import Path
import json
import runpy

here=Path(__file__).resolve().parent
model=here.parents[1]/'Automation/Evidence'/here.name/'model'
fit=json.loads((model/'fit.json').read_bytes())
n=fit['kept']
runpy.run_path(str(here.parent/'K01ShoulderKeeper991/grey.py'),init_globals={
    'evidence_name':here.name,
    'review_groups':[('Retained shell',0,3000),('Retained shoulder',3000,n),('Upper rail',n,n+fit['added'])],
    'review_views':[('grey-a',(.9,-2.6,.65),(.15,-.05,-.03),1.48,False),
                    ('grey-b',(-1.25,-3.3,.3),(.15,-.05,-.03),1.70,False)]})
