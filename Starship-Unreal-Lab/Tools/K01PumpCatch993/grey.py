from pathlib import Path
import runpy

here=Path(__file__).resolve().parent
runpy.run_path(str(here.parent/'K01ShoulderKeeper991/grey.py'),init_globals={
    'evidence_name':here.name,
    'review_views':[
        ('grey-attachment',(1.78,-3.85,.95),(.28,.115,.03),2.50,False),
        ('grey-receiver',(-1.05,-3.35,.68),(.23,.115,0),2.33,True)]})
