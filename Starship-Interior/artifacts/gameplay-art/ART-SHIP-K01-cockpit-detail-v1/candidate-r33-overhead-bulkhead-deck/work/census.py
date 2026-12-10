import json, sys
from pathlib import Path
lab = Path(r"C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\K01HelmIntegration")
new = json.loads((lab / "native-r32/source-map.json").read_text(encoding="utf8"))
old = {o["module"] for o in json.loads((lab / "native-r25/source-map.json").read_text(encoding="utf8"))["objects"]}
out = {}
for o in new["objects"]:
    row = out.setdefault(o["module"], dict(retained=set(), r32=set(), n=0))
    row["n"] += 1
    row["r32" if o["object"].startswith("R32 |") else "retained"] |= {r[0] for r in o["primitiveRanges"]}
res = {m: dict(inR25=m in old, objects=r["n"], retained=sorted(r["retained"]), r32Only=sorted(r["r32"] - r["retained"])) for m, r in out.items()}
Path(sys.argv[1]).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf8")
for m in ("Cabin | lining, side services and window header", "Flight deck | built-in hardware", "K01 | cockpit soft trim and crew equipment"):
    print(m, res[m]["inR25"], res[m]["objects"]); print("  RET", res[m]["retained"]); print("  R32", res[m]["r32Only"])
print(list(new.keys()), {k: v for k, v in new["objects"][0].items() if k != "primitiveRanges"}, new["objects"][0]["primitiveRanges"][:2])