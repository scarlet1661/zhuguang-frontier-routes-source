"""Finish use per installed module, before (R33 as delivered) and after the three R34 finish changes.

No Blender needed. Used by r34_cabin.py when it writes changes-r34.json.

  retained  = finishes on the parts of the module in native-r32/source-map.json other than the R32 parts
              (the same definition as r33_detail.module_finishes)
  round     = finishes on the R32 + R33 parts of the module (finishesByModule of the change list)
  module    = retained | round: what the module carries once the whole group is installed
"""
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
LAB = Path(os.environ.get("K01_LAB", HERE.parents[5] / "Starship-Unreal-Lab"))
SOURCE_MAP = LAB / "Automation/Evidence/K01HelmIntegration/native-r32/source-map.json"


def retained_finishes():
    retained = {}
    for row in json.loads(SOURCE_MAP.read_text(encoding="utf8"))["objects"]:
        if not row["object"].startswith("R32 |"):
            retained.setdefault(row["module"], set()).update(r[0] for r in row["primitiveRanges"])
    return retained


def finish_use(previous, by_module):
    """previous: changes-r33.json as delivered; by_module: finishesByModule of the R34 build."""
    retained = retained_finishes()
    use = {}
    for module, now in by_module.items():
        was, kept = set(previous["finishesByModule"][module]), retained.get(module, set())
        row = dict(previous["finishUseByModule"].get(module, {}))   # the R33 keys: its R33 parts are unchanged
        row["r34"] = dict(
            retainedPartFinishes=len(kept),
            r32r33PartFinishesBefore=len(was), r32r33PartFinishesAfter=len(now),
            noLongerUsedByR32R33Parts=sorted(was - set(now)), newlyUsedByR32R33Parts=sorted(set(now) - was),
            moduleFinishesBefore=len(kept | was), moduleFinishesAfter=len(kept | set(now)),
            addedToModule=sorted((kept | set(now)) - (kept | was)),
            removedFromModule=sorted((kept | was) - (kept | set(now))),
            notUsedByRetainedPartsBefore=sorted(was - kept), notUsedByRetainedPartsAfter=sorted(set(now) - kept))
        use[module] = row
    return use


if __name__ == "__main__":      # print the table for a package: python r34_use.py <package> <changes-r33.json>
    package = Path(sys.argv[1])
    changes = json.loads((package / "changes-r34.json").read_text(encoding="utf8"))
    print(json.dumps(finish_use(json.loads(Path(sys.argv[2]).read_text(encoding="utf8")), changes["finishesByModule"]),
                     ensure_ascii=False, indent=1))
