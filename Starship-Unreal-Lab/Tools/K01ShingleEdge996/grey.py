import json
from pathlib import Path
import runpy

here=Path(__file__).resolve().parent
stage=globals().get('stage',here.name)
fit=json.loads((here.parents[1]/'Automation/Evidence'/stage/'model/fit.json').read_bytes())
n=fit['kept']
runpy.run_path(str(here.parent/'K01ShoulderKeeper991/grey.py'),init_globals={
    'evidence_name':stage,
    'review_groups':[('Shell',0,27505),('Pump and catch',27505,n),('Formed plates',n,n+fit['added'])],
    'review_views':[('grey-mounted',(1.78,-3.85,.95),(.18,.07,-.02),4.9,False),
                    ('grey-edge',(-1.40,-4.1,.40),(.09,.04,-.02),3.6,False)]})
