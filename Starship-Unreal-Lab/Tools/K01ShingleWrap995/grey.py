import json
from pathlib import Path
import runpy

here=Path(__file__).resolve().parent
fit=json.loads((here.parents[1]/'Automation/Evidence'/here.name/'model/fit.json').read_bytes())
n=fit['kept']
runpy.run_path(str(here.parent/'K01ShoulderKeeper991/grey.py'),init_globals={
    'evidence_name':here.name,
    'review_groups':[('Ship skin',0,27505),('Pump and installed fittings',27505,n),
                     ('Existing extended blanks',n,n+fit['added'])],
    'review_views':[('grey-mounted',(1.78,-3.85,.95),(.18,.07,-.02),2.45,False),
                    ('grey-edge',(-1.40,-4.1,.40),(.09,.04,-.02),2.15,True)]})
