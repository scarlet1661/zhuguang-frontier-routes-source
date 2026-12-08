import sys, json, numpy as np
r1 = sys.argv[1]; sys.path.insert(0, r1 + r"\staging\source"); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
ind = json.load(open(r"C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\TradeRelease-20261027\console-shell-independent.json", encoding="utf-8"))["meshes"]
for k in ("LOD0", "LOD1"):
    m = model_mesh(r1 + r"\staging\fbx\SM_ConsoleShell_B_%s.fbx" % k, "SM_ConsoleShell_B_" + k); V = np.array(m["vertices"]); TR = V[np.array(m["polygons"])]
    e = np.linalg.norm(TR - np.roll(TR, -1, axis=1), axis=2); a = np.linalg.norm(np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]), axis=1) / 2
    asp = e.max(1) ** 2 / (2 * np.maximum(a, 1e-300)); cen = TR.mean(1)
    for w in ind["SM_ConsoleShell_B_" + k]["worstTriangles"]:
        c = np.array(w["rawFbxCentroidMetres"]); near = np.where(np.linalg.norm(cen - c, axis=1) < 0.01)[0]   # r1 triangles within 1 cm of the reported centroid
        bad = [(int(i), round(float(asp[i]), 0)) for i in near if asp[i] > 1000 or a[i] * 1e6 < 0.01]
        print(k, "v1 idx", w["index"], "aspect", round(w["aspect"]), "-> r1 flagged within 1 cm:", bad)
