import json
from pathlib import Path
E=Path(__file__).resolve().parents[2]/'Automation/Evidence/Review388'
p=E/'attempts.json';r=json.loads(p.read_bytes())
for row in r['attempts']:
 if row['evidence'].endswith('normal/cook-194646.log') or row['evidence'].endswith('normal\\cook-194646.log'):
  row['evidence']=str(E/'normal-attempt1/cook-194646.log')
r['attempts'].append(dict(evidence=str(E/'terminal/shipping/720-attempt1/phase-112.json'),
 failure='Fresh fixture required: independent phase112 followed timing phase113 using the same synthetic save',
 fix='Capture driver clears only its own synthetic campaign before phase112; original safety guard unchanged. phase113 had passed. No client source or binary changed.',retained=True))
p.write_text(json.dumps(r,ensure_ascii=False,indent=2),'utf8')
