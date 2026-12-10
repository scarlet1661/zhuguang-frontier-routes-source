import json, sys, collections
from pathlib import Path
lab = Path(sys.argv[1])
m = json.loads((lab / "SourceData/import-manifest.json").read_text(encoding="utf8"))
print({k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in m.items()})
for k, v in m.items():
    if k != "parts":
        s = json.dumps(v, ensure_ascii=False)
        print(k, s[:1500])
parts = m["parts"]
print(collections.Counter(p["kind"] for p in parts))
print(collections.Counter(p["sourcePath"].split("/")[1] if "/" in p["sourcePath"] else p["sourcePath"] for p in parts).most_common(40))
keys = collections.Counter(k for p in parts for k in p)
print(keys)
hab = [p for p in parts if p["boundsMax"][0] > -300 and p["boundsMin"][0] < 600]
print("hab", len(hab), sum(p["triangles"] for p in hab))
print(collections.Counter(p["sourcePath"].split("/")[1] for p in hab).most_common(40))
import re
print(collections.Counter(re.sub(r"[_\d]+$", "", p["name"]) for p in hab).most_common(80))