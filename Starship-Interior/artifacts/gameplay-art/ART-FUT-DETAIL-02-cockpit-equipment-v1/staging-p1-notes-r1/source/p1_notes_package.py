# ART-FUT-DETAIL-02 P1 notes r1 (Claude): build the small correction package staging-p1-notes-r1 next to the frozen staging-p1.
# Re-hashes every file of staging-p1 against its SHA256SUMS first (nothing in staging-p1 is touched), composes the readable wire board,
# fills the notes README (proposal classification, wire evidence, LOD texel shares from p1-check.json), writes exact references to the
# frozen package, manifest, FILELIST and SHA256SUMS. Refuses to touch an existing staging-p1-notes-r1.
# Usage: python p1_notes_package.py <kit dir> <wire render dir>
import sys, os, json, shutil, hashlib, glob
from PIL import Image, ImageDraw, ImageFont
KIT, WIRE = sys.argv[1:3]; P1 = os.path.join(KIT, "staging-p1"); ST = os.path.join(KIT, "staging-p1-notes-r1"); P1SUMS = "d7a1dc69c084db404db97d308b091af835a9deef469468eb3b75ca0e58f7c301"
if os.path.exists(ST): raise SystemExit("staging-p1-notes-r1 exists already: frozen, not touched")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
if sha(os.path.join(P1, "SHA256SUMS.txt")) != P1SUMS: raise SystemExit("staging-p1 SHA256SUMS changed")
bad = [l.split("  ", 1)[1].strip() for l in open(os.path.join(P1, "SHA256SUMS.txt"), encoding="utf-8") if sha(os.path.join(P1, l.split("  ", 1)[1].strip())) != l.split("  ", 1)[0]]
n_p1 = sum(1 for _ in open(os.path.join(P1, "SHA256SUMS.txt"), encoding="utf-8"))
if bad: raise SystemExit("staging-p1 files changed: %s" % bad)
os.makedirs(os.path.join(ST, "previews", "wire")); os.makedirs(os.path.join(ST, "source")); os.makedirs(os.path.join(ST, "data"))
for f in sorted(glob.glob(os.path.join(WIRE, "*.png"))) + [os.path.join(WIRE, "render-log.json")]: shutil.copy2(f, os.path.join(ST, "previews", "wire", os.path.basename(f)))
for f in ("p1_wire_notes.py", "p1_notes_package.py"): shutil.copy2(os.path.join(KIT, "source", f), os.path.join(ST, "source", f))
FONT = ImageFont.truetype("arial.ttf", 20)
def tile(f, lab, w=960):
    im = Image.open(os.path.join(WIRE, f)).convert("RGB"); im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, 30], fill=(0, 0, 0)); d.text((8, 4), lab, fill=(255, 255, 255), font=FONT); return im
rows = [[tile("wire_near_clip_handle_original.png", "clip + handle foot | original 9 parts"), tile("wire_near_clip_handle_LOD0.png", "clip + handle foot | new P1 LOD0")],
        [tile("wire_near_hood_original.png", "hood end + upper-right clip | original", 640), tile("wire_near_hood_LOD0.png", "hood end + gusset | new LOD0", 640), tile("wire_near_hood_LOD2.png", "hood end + gusset | new LOD2", 640)]]
W = max(sum(t.width for t in r) + 6 * (len(r) - 1) for r in rows); H = sum(max(t.height for t in r) for r in rows) + 6; out = Image.new("RGB", (W, H), (24, 24, 24)); y = 0
for r in rows:
    x = 0
    for t in r: out.paste(t, (x, y)); x += t.width + 6
    y += max(t.height for t in r) + 6
out.save(os.path.join(ST, "previews", "board_wire_r1.png"))
CHK = json.load(open(os.path.join(P1, "data", "p1-check.json"), encoding="utf-8"))
tx = ["  - %s：缩色 %.2f%%，0.5–2 倍内 %.2f%%，超出 %.2f%%" % (n.replace("SM_K01_", ""), 100 * f["lodTexelRatio"]["areaShareShrunk"], 100 * f["lodTexelRatio"]["areaShareWithin0.5to2"], 100 * f["lodTexelRatio"]["areaShareOutside"])
      for n, f in sorted(CHK["files"].items()) if f["lod"] > 0 and (f["lodTexelRatio"]["areaShareShrunk"] > 0 or f["lodTexelRatio"]["areaShareOutside"] > 0)]
txt = open(os.path.join(KIT, "work", "notes-p1-r1.md"), encoding="utf-8").read().replace("@@P1SUMS@@", P1SUMS).replace("@@P1VERIFY@@", "%d/%d 一致" % (n_p1, n_p1)).replace("@@TEXEL@@", "\n".join(tx))
if "@@" in txt: raise SystemExit("placeholder left")
open(os.path.join(ST, "README.md"), "w", encoding="utf-8", newline="\n").write(txt)
REFS = {"frozenPackage": "Starship-Interior/artifacts/gameplay-art/ART-FUT-DETAIL-02-cockpit-equipment-v1/staging-p1", "frozenSha256SumsSha256": P1SUMS, "frozenFilesVerified": n_p1,
        "corrects": {"staging-p1/README.md": {"sha256": sha(os.path.join(P1, "README.md")), "section": "lines 93-98 '提案（未实施，data/proposals-p1.json）'", "by": "README.md 更正 1"},
                     "staging-p1/data/proposals-p1.json": {"sha256": sha(os.path.join(P1, "data", "proposals-p1.json")), "note": "P1-PR-03 / PR-04 are implemented inside the boxes; PR-01 / PR-02 stay unapproved"},
                     "staging-p1/previews/boards/board_wire_normal.png": {"sha256": sha(os.path.join(P1, "previews", "boards", "board_wire_normal.png")), "section": "wire rows (normal rows stay valid)", "by": "previews/board_wire_r1.png"}},
        "texelSource": {"staging-p1/data/p1-check.json": sha(os.path.join(P1, "data", "p1-check.json"))},
        "lodTexelShrunk": {n: f["lodTexelRatio"] for n, f in sorted(CHK["files"].items()) if f["lod"] > 0}}
json.dump(REFS, open(os.path.join(ST, "data", "references.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
MAN = {"request": "ART-FUT-DETAIL-02 P1 notes r1 (Codex MAIN203: proposal classification + readable wire evidence)", "author": "Claude", "date": "2026-10-27",
       "status": "correction package beside the frozen staging-p1; no P1 source, texture, FBX or manifest changed; not installed", "engineTested": False,
       "renders": "Blender Cycles CPU, not Unreal / GPU", "references": "data/references.json"}
json.dump(MAN, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(os.path.relpath(os.path.join(dp, f), ST).replace("\\", "/") for dp, _, fs in os.walk(ST) for f in fs)
with open(os.path.join(ST, "FILELIST.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for r in files: fh.write("%s\t%d\n" % (r, os.path.getsize(os.path.join(ST, r))))
files = sorted(files + ["FILELIST.txt"])
with open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n") as fh:
    for r in files: fh.write("%s  %s\n" % (sha(os.path.join(ST, r)), r))
print("P1_NOTES_OK", len(files) + 1, "files", sha(os.path.join(ST, "SHA256SUMS.txt")))
