"""Cargo tracks in the author's unchanged C03 geometry; seconds are engineering pacing."""
import json
from pathlib import Path
HERE=Path(__file__).parent;LAB=HERE.parents[1];E=LAB/'Automation/Evidence/Vessel455'
rows=[]
for slot,x in enumerate([-200,-460,-720,-980]):
 keys=[]
 def key(t,rover,case=None,lift=0,deck=0,ground=0,door=1):
  keys.append(dict(time=t,roverCm=rover,caseCm=case if case else [rover[0],rover[1],rover[2]+12],platform=lift,deck=deck,ground=ground,door=door))
 # Separate four received pallets by 180 cm; all jobs share the same parked rover.
 key(-7,[-1030+slot*180,-1250,-260],[-1030+slot*180,-1250,-260],door=0)
 key(-6,[-1030+slot*180,-1250,-260],door=0)
 key(-3,[-1030+slot*180,-960,-260],door=0)
 key(0,[-760,-960,-260],door=0)
 key(2,[-760,-960,-260])
 key(5,[-760,-960,-260],lift=.5)
 key(8,[-760,-960,-260],lift=1)
 key(9,[-760,-960,-260],lift=1,ground=1)
 key(12,[-760,-810,-260],lift=1,ground=1)
 key(16,[-760,-600,-252],lift=1,ground=1)
 key(17,[-760,-600,-252],lift=1)
 key(20,[-760,-600,-22],lift=.5)
 key(23,[-760,-340,-22])
 key(24,[-760,-340,-22],deck=1)
 # Bay 3 lies over the stowed platform. Other bays exit across the fore/aft flap.
 if slot!=2:
  exit_x=-500 if slot<2 else -1000
  key(29,[exit_x,-340,-30],deck=1)
  key(29+abs(x-exit_x)/70,[x,-340,-30],deck=1)
 else:key(25,[x,-340,-22],deck=1)
 t=keys[-1]['time'];base=keys[-1]['roverCm']
 key(t+4,base,[x,-16,-15],deck=1)
 key(t+5,base,[x,-16,-27],deck=1)
 rows.append(dict(slot=slot,keys=keys))
E.mkdir(exist_ok=True,parents=True)
(E/'routes.json').write_text(json.dumps(dict(schema='c03-cargo-tracks/1',prototypeOnly=True,units='ship-local UE centimetres',source='staging-p0/data/markers.json and candidate-p1-mechanisms/data/mechanisms-p1.json',routes=rows),indent=2),encoding='utf8')
print('four unchanged marker routes prepared')
