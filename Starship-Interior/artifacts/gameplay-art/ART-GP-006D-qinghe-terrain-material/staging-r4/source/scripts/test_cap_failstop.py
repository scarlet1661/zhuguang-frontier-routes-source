# ART-GP-006D (Claude, MAIN-181 tool fix): prove both generators STOP when the memory cap cannot be applied. Cases per generator:
#   normal (cap applied)             -> exit 0, writes its map
#   cap failure simulated            -> exit 3, "CAP_NOT_APPLIED", writes nothing
#   cap failure + --allow-uncapped   -> exit 0 (deliberate override only)
# Usage: python test_cap_failstop.py <work dir> <out json>
import sys, os, json, subprocess
W, OUTJ = sys.argv[1:3]; S = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable
ENV = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
GENS = {"gen_terrain_textures.py": ["--size", "512", "--layers", "Macro"], "gen_water_normals.py": ["--size", "512", "--maps", "Swell"]}
res = []
for g, extra in GENS.items():
    for case, env, flags in (("normal", {}, []), ("capFailSimulated", {"QH_SIMULATE_CAP_FAIL": "1"}, []), ("capFailWithOverride", {"QH_SIMULATE_CAP_FAIL": "1"}, ["--allow-uncapped"])):
        out = os.path.join(W, "capfs", g[:-3], case); os.makedirs(out, exist_ok=True)
        r = subprocess.run([PY, os.path.join(S, g), "--out", out, "--stats", os.path.join(out, "s.json")] + extra + flags, capture_output=True, text=True, env=dict(ENV, **env))
        res.append({"generator": g, "case": case, "exitCode": r.returncode, "stderrTail": r.stderr.strip().splitlines()[-1:] if r.stderr.strip() else [], "filesWritten": sorted(f for f in os.listdir(out) if f.endswith(".png"))})
ok = all((x["exitCode"] == 3 and not x["filesWritten"] and "CAP_NOT_APPLIED" in "".join(x["stderrTail"])) if x["case"] == "capFailSimulated" else (x["exitCode"] == 0 and x["filesWritten"]) for x in res)
json.dump({"rule": "a generator that cannot apply its job-object memory cap exits 3 before allocating anything, unless --allow-uncapped is given on purpose", "cases": res, "passed": ok},
          open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("CAP_FAILSTOP", ok, [(x["generator"][:8], x["case"], x["exitCode"], len(x["filesWritten"])) for x in res])
