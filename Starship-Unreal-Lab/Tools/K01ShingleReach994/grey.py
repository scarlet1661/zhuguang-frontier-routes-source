import json
from pathlib import Path
import runpy

here=Path(__file__).resolve().parent
fit=json.loads((here.parents[1]/'Automation/Evidence'/here.name/'model/fit.json').read_bytes())
n=fit['unchangedTriangles']
runpy.run_path(str(here.parent/'K01ShoulderKeeper991/grey.py'),init_globals={
    'evidence_name':here.name,
    'review_groups':[('Ship skin',0,27505),('Installed fittings',27505,n),
                     ('Extended tiles',n,n+fit['replacedTileTriangles'])],
    'review_views':[('grey-fitted',(1.78,-3.85,.95),(.30,.12,0),2.50,False),
                    ('grey-cut',(-.3,-4.1,.70),(.38,.12,0),2.50,True)]})
