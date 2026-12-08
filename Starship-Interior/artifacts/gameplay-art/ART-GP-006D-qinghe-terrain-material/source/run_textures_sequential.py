# ART-GP-006D (Claude, MAIN-180 memory rule): drive gen_terrain_textures.py strictly one layer per process, one process at a time -
#   1  512 px style check of every layer (style sheet), 2  2048 px set layer by layer, 3  a deliberate over-cap run (0.25 GB) proving the
#   job-object cap stops a runaway with MemoryError instead of taking the machine's memory.
# Then: every 2048 file is compared byte for byte with the delivered r1 textures, the per-layer stats with r1's texture-stats.json, and the
# peak working set / peak commit of every process is written to memory-record.json (with the machine's free memory before and after).
# Usage: python run_textures_sequential.py <work dir> <r1 staging> <out data dir> <font ttf>
import sys, os, json, subprocess, hashlib, time, ctypes
import ctypes.wintypes as wt
from PIL import Image, ImageDraw, ImageFont
W, R1, OUTD, FONT = sys.argv[1:5]; GEN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gen_terrain_textures.py"); os.makedirs(OUTD, exist_ok=True)
PY = sys.executable; LAYERS = ["Base", "Rock", "Field", "Wet", "Macro", "Parcel"]
ENV = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")      # the smoke test committed ~885 MB at 512 px, mostly BLAS
                                                                                                 # per-thread buffers on this many-core machine; the maps need none
class MS(ctypes.Structure): _fields_ = [("dwLength", wt.DWORD), ("dwMemoryLoad", wt.DWORD)] + [(k, ctypes.c_ulonglong) for k in ("TotalPhys", "AvailPhys", "TotalPageFile", "AvailPageFile", "TotalVirtual", "AvailVirtual", "AvailExtendedVirtual")]
def machine():
    m = MS(); m.dwLength = ctypes.sizeof(m); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return {"physTotalGB": round(m.TotalPhys / 2 ** 30, 1), "physAvailGB": round(m.AvailPhys / 2 ** 30, 1), "commitLimitGB": round(m.TotalPageFile / 2 ** 30, 1), "commitAvailGB": round(m.AvailPageFile / 2 ** 30, 1)}
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
runs = []
def run(size, layer, out, cap=4.0):
    st = os.path.join(out, "stats_%s_%d.json" % (layer, size)); t0 = time.time()
    r = subprocess.run([PY, "-u", GEN, "--out", out, "--stats", st, "--size", str(size), "--layers", layer, "--cap-gb", str(cap)], capture_output=True, text=True, env=ENV)
    rec = {"size": size, "layer": layer, "capGB": cap, "exitCode": r.returncode, "wallSeconds": round(time.time() - t0, 1), "machineAfter": machine()}
    if r.returncode == 0: d = json.load(open(st, encoding="utf-8")); rec.update(d["memory"]["processPeak"], capApplied=d["memory"]["capApplied"]); rec["stats"] = d
    else: rec["stderrTail"] = r.stderr.strip().splitlines()[-3:]
    runs.append(rec); print("RUN", size, layer, r.returncode, rec.get("peakCommitMB"), rec.get("peakWorkingSetMB"), flush=True); return rec
before = machine()
for L in LAYERS: run(512, L, os.path.join(W, "tex512"))                                          # 1  style check first
S = 300; im = Image.new("RGB", (5 * (S + 16) + 24, 4 * (S + 40) + 70), (246, 246, 242)); d = ImageDraw.Draw(im); F = lambda s: ImageFont.truetype(FONT, s)
d.text((16, 14), "ART-GP-006D 512 px 风格核对（先于 2K 生成；每层单独进程）· 基础色 / 粗糙度 / 法线 / 高度 / 基础色 3×3 平铺", font=F(18), fill=(20, 30, 34))
for r_, L in enumerate(LAYERS[:4]):
    y = 50 + r_ * (S + 40)
    for k, suf in enumerate(("BC", "R", "N", "H")):
        a = Image.open(os.path.join(W, "tex512", "T_QH_%s_%s_512.png" % (L, suf))); a = a.point(lambda v: v / 257).convert("RGB") if a.mode.startswith("I") else a.convert("RGB")
        im.paste(a.resize((S, S), Image.LANCZOS), (16 + k * (S + 16), y))
    t = Image.new("RGB", (3 * S, 3 * S)); s_ = Image.open(os.path.join(W, "tex512", "T_QH_%s_BC_512.png" % L)).convert("RGB").resize((S, S), Image.LANCZOS)
    for a_ in range(3):
        for b_ in range(3): t.paste(s_, (a_ * S, b_ * S))
    im.paste(t.resize((S, S), Image.LANCZOS), (16 + 4 * (S + 16), y)); d.text((16, y + S + 6), L, font=F(15), fill=(20, 30, 34))
im.save(os.path.join(OUTD, "style-512.png"))
for L in LAYERS: run(2048, L, os.path.join(W, "tex2k"))                                          # 2  the 2K set, layer by layer
cap = run(2048, "Base", os.path.join(W, "captest"), cap=1.0)                                    # 3  the cap must stop an over-limit run (1 GB: above the
                                                                                                 # interpreter baseline, below the 2K Base peak - a 0.25 GB smoke test failed at import)
after = machine()
ident = {}
for rec in runs:
    if rec["size"] != 2048 or rec["capGB"] != 4.0 or rec["exitCode"]: continue
    for name, h in rec["stats"]["files"].items():
        p1 = os.path.join(R1, "textures", name); ident[name] = {"sha256": h, "r1Sha256": sha(p1) if os.path.exists(p1) else None, "identical": os.path.exists(p1) and sha(p1) == h}
T1 = json.load(open(os.path.join(R1, "data", "texture-stats.json"), encoding="utf-8"))
statsSame = {L: rec["stats"]["layers"][L] == T1["layers"][L] for rec in runs if rec["size"] == 2048 and rec["capGB"] == 4.0 and not rec["exitCode"] for L in rec["stats"]["layers"]}
for rec in runs: rec.pop("stats", None)
ok = all(v["identical"] for v in ident.values()) and len(ident) == 18 and all(statsSame.values()) and cap["exitCode"] != 0 and all(r["exitCode"] == 0 for r in runs if r["capGB"] == 4.0)
json.dump({"rule": "one layer per process, processes strictly one after another; each process caps itself with a Windows job object (ProcessMemoryLimit); 512 px style check before 2K",
           "machineBefore": before, "machineAfter": after, "runs": runs,
           "peakCommitMBMax2K": max(r["peakCommitMB"] for r in runs if r["size"] == 2048 and r["capGB"] == 4.0), "peakWorkingSetMBMax2K": max(r["peakWorkingSetMB"] for r in runs if r["size"] == 2048 and r["capGB"] == 4.0),
           "capTest": {"capGB": 1.0, "exitCode": cap["exitCode"], "stderrTail": cap.get("stderrTail"), "stopped": cap["exitCode"] != 0}, "threadEnv": "OPENBLAS / OMP / MKL threads = 1",
           "history": "r1: the first full-set run broadcast (N, N) x (N, N, 1) to N^3 in lerp (PID 48620, about 131 GB private commit per Codex's MAIN-180 log, slowed Codex's compile); stopped by Claude about 8 minutes in; fixed in lerp and now also bounded by the cap"},
          open(os.path.join(OUTD, "memory-record.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump({"method": "the r2 generator (one layer per process) re-made the 2048 set; every PNG compared by SHA-256 with the delivered r1 textures, and the per-layer statistics with r1's texture-stats.json",
           "files": ident, "statsIdentical": statsSame, "allIdentical": ok}, open(os.path.join(OUTD, "regen-identity.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("SEQUENTIAL_DONE", ok, json.dumps({"peakCommitMBMax2K": max(r["peakCommitMB"] for r in runs if r["size"] == 2048 and r["capGB"] == 4.0)}), "capTestExit", cap["exitCode"])
