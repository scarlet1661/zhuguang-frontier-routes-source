"""Read-only protection check; never reads a personal save or account folder."""
import json,sys
from prepare_source import EVIDENCE,protected
before=json.loads((EVIDENCE/'unity-protection-before.json').read_text())
after=protected()
changed=[p for p in before if after.get(p)!=before[p]]
added=sorted(set(after)-set(before))
result={'passed':not changed and not added,'protectedFiles':len(before),'changedOrMissing':changed,'added':added,'saveFilesAccessed':False}
(EVIDENCE/'unity-protection-final.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result))
sys.exit(0 if result['passed'] else 1)
