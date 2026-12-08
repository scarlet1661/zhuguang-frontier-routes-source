# ART-FUT-DETAIL-01 console-shell-v1 (Claude): assemble and seal the staging package. Reads the Unreal lab only to hash the contract's
# reference files; writes nothing outside <staging>.
#   python make_package.py assemble <work out dir> <staging> <batch dir> <unreal lab dir>   (refuses an existing staging)
#   python make_package.py seal <staging> <unreal lab dir>                                   (writes manifest.json, FILELIST.txt, SHA256SUMS.txt)
import sys, os, json, shutil, hashlib, glob, datetime
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
CONTRACT = "Automation/Evidence/Release-20261027/console-shell-art-contract.json"
mode = sys.argv[1]
if mode == "assemble":
    WORK, ST, BATCH, LAB = sys.argv[2:6]
    if os.path.exists(ST) and os.listdir(ST): sys.exit("staging exists and is not empty, refusing to overwrite: " + ST)
    def cp(src, rel): dst = os.path.join(ST, rel); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst)
    for f in ("fbx_raw.py", "build_shell.py", "render_shell.py", "check_shell.py", "compose_previews.py", "list_blend_contents.py", "make_package.py"):
        cp(os.path.join(BATCH, "source", f), "source/" + f)
    cp(os.path.join(WORK, "blend", "ConsoleShell_v1.blend"), "blend/ConsoleShell_v1.blend")
    for f in sorted(glob.glob(os.path.join(WORK, "fbx", "*.fbx"))): cp(f, "fbx/" + os.path.basename(f))
    for f in sorted(glob.glob(os.path.join(WORK, "textures", "*.png"))): cp(f, "textures/" + os.path.basename(f))
    for f in ("build-report.json", "export-check.json"): cp(os.path.join(WORK, "data", f), "data/" + f)
    cp(os.path.join(WORK, "previews", "render-log.json"), "data/render-log.json")
    for f in sorted(glob.glob(os.path.join(WORK, "previews", "*.png"))): cp(f, "previews/raw/" + os.path.basename(f))
    for f in sorted(glob.glob(os.path.join(WORK, "boards", "*.png"))): cp(f, "previews/" + os.path.basename(f))
    for f in ("full7.log", "full7-render.log", "full7-blend-contents.log"): cp(os.path.join(BATCH, "work", "logs", f), "data/logs/" + f)
    br = json.load(open(os.path.join(WORK, "data", "build-report.json"), encoding="utf-8"))
    ec = json.load(open(os.path.join(WORK, "data", "export-check.json"), encoding="utf-8"))
    slots = {"note": "one material slot per variant, one 2048 texture set per variant; UV0 UVMap = texture atlas, UV1 SourceProjection = original channel",
             "variants": {
                 "A": {"fbx": ["fbx/SM_ConsoleShell_A.fbx"], "slot0": "MI_ConsoleShell_A", "triangles": ec["files"]["SM_ConsoleShell_A"]["triangles"],
                       "geometry": "batch_000 part_00076 vertices, triangles and normals unchanged (bit-identical, see export-check.json)",
                       "uv1SourceProjection": "copied from batch_000 value for value"},
                 "B": {"fbx": ["fbx/SM_ConsoleShell_B_LOD0.fbx", "fbx/SM_ConsoleShell_B_LOD1.fbx", "fbx/SM_ConsoleShell_B_LOD2.fbx"], "slot0": "MI_ConsoleShell_B",
                       "triangles": {k: ec["files"]["SM_ConsoleShell_B_" + k]["triangles"] for k in ("LOD0", "LOD1", "LOD2")},
                       "uv1SourceProjection": "recomputed with the convert_meshes.py rule from face normals (bevel / groove faces did not exist); unused by the new material"}},
             "textures": {"T_ConsoleShell_<V>_BaseColor.png": {"colorSpace": "sRGB", "ueCompression": "Default (DXT1/BC1)"},
                          "T_ConsoleShell_<V>_Normal.png": {"colorSpace": "linear", "space": "tangent, DirectX (green = -Y, baked with normal_g NEG_Y)", "ueCompression": "Normalmap (BC5)", "flipGreen": False},
                          "T_ConsoleShell_<V>_ORM.png": {"colorSpace": "linear (sRGB off)", "channels": "R AO / G roughness / B metallic", "ueCompression": "Masks"}},
             "paint": {"baseLinear": "mat_0005 colour 0.278/0.341/0.369 sRGB -> linear 0.063/0.095/0.112, +-14 % large-scale variation",
                       "roughness": "0.64 +-0.05 paint, 0.34 on worn edges, +0.10 in cavities", "metallic": "0 paint, up to 1 on worn edge steel (front-top zone only)",
                       "aoBake": "Cycles CPU, local AO 3 cm from the high-poly source", "texelDensity": {k: v["texelsPerCm"] for k, v in ec["files"].items()}},
             "lod": {"LOD0": "2-segment 0.25 cm bevel + 9 grooves", "LOD1": "1-segment bevel + grooves", "LOD2": "original 112-triangle shape, B textures",
                     "screenSizes": "not set here (no Unreal measurement); Codex decides"},
             "collision": "none in the candidate FBX; existing four contacts untouched", "lightmapUV": "not generated (import_ship.py uses generate_lightmap_uvs False)"}
    json.dump(slots, open(os.path.join(ST, "data", "slots-params.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("ASSEMBLED", ST)
elif mode == "seal":
    ST, LAB = sys.argv[2:4]
    con = json.load(open(os.path.join(LAB, CONTRACT), encoding="utf-8"))
    ref = {k: {"expected": v, "actual": sha(os.path.join(LAB, k)), "match": sha(os.path.join(LAB, k)) == v} for k, v in con["referenceHashes"].items()}
    ec = json.load(open(os.path.join(ST, "data", "export-check.json"), encoding="utf-8"))
    files = sorted(os.path.relpath(p, ST).replace("\\", "/") for p in glob.glob(os.path.join(ST, "**", "*"), recursive=True)
                   if os.path.isfile(p) and os.path.basename(p) not in ("manifest.json", "FILELIST.txt", "SHA256SUMS.txt"))
    man = {"task": "ART-FUT-DETAIL-01-console-shell-v1", "part": "part_00076 ConsoleBridge (n00076)", "author": "Claude", "createdAt": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
           "status": "isolated art candidate, waiting for Codex acceptance", "unrealVerified": False, "installed": False, "nativeInstallAllowed": False,
           "performanceMeasured": False, "naniteRequired": False, "noGpu": True, "collisionInCandidate": "none",
           "contract": {"path": "Starship-Unreal-Lab/" + CONTRACT, "sha256": sha(os.path.join(LAB, CONTRACT))}, "referenceHashes": ref,
           "checks": {"pass": ec["pass"], "failures": ec["failures"], "file": "data/export-check.json"},
           "variants": {"A": ["fbx/SM_ConsoleShell_A.fbx"], "B": ["fbx/SM_ConsoleShell_B_LOD0.fbx", "fbx/SM_ConsoleShell_B_LOD1.fbx", "fbx/SM_ConsoleShell_B_LOD2.fbx"]},
           "triangles": {k: v["triangles"] for k, v in ec["files"].items()}, "items": len(files) + 2, "files": files + ["FILELIST.txt", "manifest.json"]}
    json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    allf = files + ["manifest.json"]
    open(os.path.join(ST, "FILELIST.txt"), "w", encoding="utf-8", newline="\n").write("".join("%s\t%d\n" % (f, os.path.getsize(os.path.join(ST, f))) for f in allf))
    allf = sorted(allf + ["FILELIST.txt"])
    open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n").write("".join("%s  %s\n" % (sha(os.path.join(ST, f)), f) for f in allf))
    print("SEALED", len(allf), "files +SHA256SUMS", sha(os.path.join(ST, "SHA256SUMS.txt")), "refs match", all(r["match"] for r in ref.values()))
