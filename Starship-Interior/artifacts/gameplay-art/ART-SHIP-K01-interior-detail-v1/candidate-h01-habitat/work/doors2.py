import json, sys
from pathlib import Path
lab = Path(sys.argv[1])
rb = json.loads((lab / "SourceData/runtime-bindings.json").read_text(encoding="utf8"))
print(json.dumps(rb["motion"]["doors"], ensure_ascii=False))
ids = {p for d in rb["motion"]["doors"] for p in d["panels"]}
for n in rb["nodes"]:
    if n.get("id") in ids or n.get("sourceId") in ids: print(json.dumps(n, ensure_ascii=False)[:500])
print(json.dumps(rb["nodes"][0], ensure_ascii=False)[:400])