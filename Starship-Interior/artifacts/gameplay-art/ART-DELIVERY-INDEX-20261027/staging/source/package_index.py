# ART-DELIVERY-INDEX (Claude), 2026-10-27 snapshot: seal the read-only index - index.md / index.json from build_delivery_index.py, editable
# sources, README, manifest, FILELIST, SHA256SUMS. The 20261026 snapshot stays frozen in its own folder. Usage: python package_index.py <index batch dir>
import sys, os, json, glob, shutil, hashlib, datetime
B = sys.argv[1]; ST = os.path.join(B, "staging"); SELF = os.path.basename(os.path.normpath(B))
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, ST).replace("\\", "/")
assert not os.path.exists(os.path.join(ST, "SHA256SUMS.txt")), "index staging sealed - make a new index folder instead"
os.makedirs(os.path.join(ST, "source"), exist_ok=True)
for f in glob.glob(os.path.join(B, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", os.path.basename(f)))
I = json.load(open(os.path.join(ST, "index.json"), encoding="utf-8")); S = I["summary"]; P = I["packages"]
groups = {}
for p in P: groups.setdefault(p["statusGroup"], []).append(p["rel"])
prev = os.path.join(I["gameplayArtRoot"], "ART-DELIVERY-INDEX-20261026", "staging", "SHA256SUMS.txt")
readme = ["# 交付索引与未来美术就绪表（`%s`）" % SELF, "",
 "- **性质**：只读索引。逐包重算哈希，汇总路径、清单哈希、日志提交号、Codex 状态和取代关系，并给出未来美术就绪表。没有改动任何已交付包，也不代表任何包已通过验收。",
 "- **与上一份的关系**：`ART-DELIVERY-INDEX-20261026` 原样冻结（SHA256SUMS `%s`）。本快照沿用它的复核方法，重写了状态表（只取 Codex 到 MAIN-202 为止的原话），并补入之后的交付。" % sha(prev),
 "- **先看**：`index.md`。开头是复核结果和“未来美术就绪表”，然后是总表和逐包的状态说明。机器可读的数据在 `index.json`。",
 "- **生成时刻**：%s，HEAD %s（%s）。这是快照，之后新交或返修的包不在其中。" % (I["generated"], I["head"], I["branch"]), "",
 "## 结果", "",
 "- **复核**：%d 个包，通过 %d 个，失败 %d 个；共重算 %d 个文件。" % (S["packages"], S["verifyPass"], len(S["verifyFail"]), S["filesHashed"]),
 "- **日志提交号**：%d 个包都查到了；交接时记下的 27 个提交号%s。" % (S["packages"] - len(S["noLogCommit"]), "全部一致" if not S["handoffDisagree"] else "有 %d 个不一致" % len(S["handoffDisagree"])),
 "- **未列入清单的文件**：%s。这三个是非 staging 目录，它们的清单本来只覆盖其中的交付子集，与 10-26 快照相同。" % "、".join("`%s`（%d 个）" % (p["rel"], len(p["unlistedFiles"])) for p in P if p["unlistedFiles"]),
 "- **未来美术**：" + I["futureArt"]["now"], "",
 "## 状态分组（只按 Codex 原话）", ""]
for g in sorted(groups): readme.append("- **%s**（%d）：%s" % (g, len(groups[g]), "、".join("`%s`" % r for r in groups[g]) if g[0] != "G" else "见 `index.md` 总表"))
readme += ["", "## 未验证", "",
 "- 只核对了文件字节与清单是否一致，不判断任何包的内容质量、工程可用性或验收结论。",
 "- G 组包的状态没有逐条对照共享日志。`ART-FUT-SHIP-7A-layout` 也在 G 组：没有查到 Codex 对它的评审。",
 "- `artifacts/gameplay-art-b0/` 下的 ART-GP-001–004 图标不在本索引根目录内，没有逐包重算哈希，只在就绪表中注明。",
 "- 只靠路径匹配到的提交号没有引用清单哈希，可能是后续条目，而不是交付条目。封包时间取 SHA256SUMS.txt 的修改时间。",
 "- r3 的 GPU 验收（MAIN-202）在生成时仍在进行，B 组状态以 Codex 之后的结论为准。",
 "", "## 失败记录", "",
 "- 第一次封包误用了从 10-26 快照复制来的旧封包脚本，它要复制 10-26 才有的 history 文件，找不到就退出了，没有封包。只在 staging 里留下空的 history 目录和 source 副本，已删除后改用本脚本重新封包。"]
open(os.path.join(ST, "README.md"), "w", encoding="utf-8").write("\n".join(readme) + "\n")
man = {"schema": "claude-delivery-index-manifest/1", "deliveryId": SELF, "readOnlyIndex": True, "installable": False,
       "note": "只读索引，不改任何包；不代表任何包已通过验收", "previousSnapshot": {"folder": "ART-DELIVERY-INDEX-20261026", "sha256sums": sha(prev), "frozen": True},
       "generated": I["generated"], "head": I["head"], "branch": I["branch"],
       "indexed": {"packages": S["packages"], "verifyPass": S["verifyPass"], "verifyFail": S["verifyFail"], "filesHashed": S["filesHashed"], "handoffDisagree": S["handoffDisagree"]},
       "indexedSums": {p["rel"]: p["sumsSha256"] for p in P}, "futureArtNow": I["futureArt"]["now"],
       "dependencies": {"Starship-Interior/docs/并行开发.md (read, working tree)": sha(os.path.join(I["gameplayArtRoot"], "..", "..", "docs", "并行开发.md")),
                        "Starship-Unreal-Lab/Docs/ArtRequests.md (read)": sha(os.path.join(I["gameplayArtRoot"], "..", "..", "..", "Starship-Unreal-Lab", "Docs", "ArtRequests.md"))},
       "failures": ["first packaging run used the copied 20261026 package script, which looks for 20261026-only history files; it stopped before sealing, its empty history dir and source copies were removed"],
       "notVerified": ["content quality, engineering use or acceptance of any package", "status of group G packages against the shared log",
                       "gameplay-art-b0 packages (outside the indexed root)", "path-only commit matches may be a later entry; seal time is the SHA256SUMS.txt mtime"]}
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f)
json.dump({"delivery": SELF, "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "count": len(files),
           "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf))
print("PACKAGE_INDEX_OK", len(allf), sha(os.path.join(ST, "SHA256SUMS.txt")))
