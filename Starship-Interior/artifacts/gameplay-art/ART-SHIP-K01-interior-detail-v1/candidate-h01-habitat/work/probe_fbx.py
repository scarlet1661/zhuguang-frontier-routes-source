import json, sys, collections
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[2])
import fbx_raw
lab = Path(sys.argv[1])
top = fbx_raw.parse_fbx(str(lab / "SourceData/FBX/batch_000.fbx"))
print([n[0] for n in top])
objs = fbx_raw.find(top, "Objects")[0][2]
print(collections.Counter(n[0] for n in objs))
g = fbx_raw.find(objs, "Geometry")[0]
print(g[1][:3], [(k[0], [ (c[0], (c[1][0] if c[1] and not isinstance(c[1][0], list) else len(c[1][0]) if c[1] else None)) for c in k[2]][:8]) for k in g[2]])
m = fbx_raw.find(objs, "Model")[0]
print(m[1], fbx_raw.props70(m))
mat = fbx_raw.find(objs, "Material")
print(len(mat), mat[0][1])
print(fbx_raw.props70(fbx_raw.find(top, "GlobalSettings")[0]))
names = [x[1][1].split(b"\0")[0].decode() for x in fbx_raw.find(objs, "Geometry")]
print(len(names), names[:5])
mi = collections.Counter()
for x in fbx_raw.find(objs, "Geometry"):
    I = fbx_raw.find(x[2], "PolygonVertexIndex")[0][1][0]
    sizes = collections.Counter(); c = 0
    for k in I:
        c += 1
        if k < 0: sizes[c] += 1; c = 0
    mi.update(sizes)
    L = fbx_raw.find(x[2], "LayerElementMaterial")
    for l in L:
        mi[(fbx_raw.find(l[2], "MappingInformationType")[0][1][0], len(set(fbx_raw.find(l[2], "Materials")[0][1][0])))] += 1
print(mi)
man = json.loads((lab / "SourceData/import-manifest.json").read_text(encoding="utf8"))
print(collections.Counter(len(p["slots"]) for p in man["parts"]))
rc = json.loads((lab / "SourceData/RuntimeCabin/import-manifest.json").read_text(encoding="utf8"))
print({k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in rc.items()})
print(json.dumps(rc["parts"][0], ensure_ascii=False)[:600])
print(collections.Counter(p["sourcePath"].split("/")[0] + "/" + p["sourcePath"].split("/")[1] for p in rc["parts"]).most_common(20))
ids = {p["id"] for p in man["parts"]}
print("rc ids in main", sum(p["id"] in ids for p in rc["parts"]), "of", len(rc["parts"]))