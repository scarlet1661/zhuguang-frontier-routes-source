from pathlib import Path
import json
L=Path(__file__).resolve().parents[2];O=L/'Automation/Evidence/Review388'
d=dict(task='MAIN388',baseBranch='codex/exterior-seams-v78',baseHEAD='2529c53440d647dad32037ce29c2da9d0bc79557',
 attempts=[dict(evidence=str(O/'native-client/193741-401977'),failure='restartStops native probe checked clock rewind before TickDrill388 ran',
 fix='Probe now advances the same zero-delta lifecycle Tick as the real client; production behavior unchanged',retained=True)],
 packageFiles=42,playerDataAccessed=False,unityModified=False,frozenPackagesModified=False)
(O/'attempts.json').write_text(json.dumps(d,ensure_ascii=False,indent=2),'utf8')
