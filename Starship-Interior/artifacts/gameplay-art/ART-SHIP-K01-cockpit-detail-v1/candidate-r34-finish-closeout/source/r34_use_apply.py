"""Rewrite finishUseByModule in changes-r34.json with r34_use.finish_use (the function r34_cabin.py calls).

python r34_use_apply.py <package> <delivered changes-r33.json>

Used once on 2026-12-09: the scene had been built with an earlier wording of this table (before/after
counts without the R33 keys). The scene, its hash and every other field are untouched.
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import r34_use

package = Path(sys.argv[1])
path = package / "changes-r34.json"
changes = json.loads(path.read_text(encoding="utf8"))
previous = json.loads(Path(sys.argv[2]).read_text(encoding="utf8"))
changes["finishUseByModule"] = r34_use.finish_use(previous, changes["finishesByModule"])
path.write_text(json.dumps(changes, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
print("KEYS ONLY IN ONE", sorted(set(changes) ^ set(previous)))
for module, row in changes["finishUseByModule"].items():
    print(module, json.dumps(row["r34"], ensure_ascii=False))
