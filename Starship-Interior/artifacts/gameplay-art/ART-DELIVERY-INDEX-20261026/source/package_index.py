# ART-DELIVERY-INDEX (Claude): seal the read-only delivery index - index.md / index.json from build_delivery_index.py, the first hash-only run
# kept as history, editable sources, README, manifest, FILELIST, SHA256SUMS. Usage: python package_index.py <index batch dir>
import sys, os, json, glob, shutil, hashlib, datetime
B = sys.argv[1]; ST = os.path.join(B, "staging"); W = os.path.join(B, "work")
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def rel(p): return os.path.relpath(p, ST).replace("\\", "/")
assert not os.path.exists(os.path.join(ST, "SHA256SUMS.txt")), "index staging sealed - make a new index folder instead"
for sub in ("source", "history"): os.makedirs(os.path.join(ST, sub), exist_ok=True)
for f in glob.glob(os.path.join(B, "source", "*.py")): shutil.copy2(f, os.path.join(ST, "source", os.path.basename(f)))
for f in ("run1-hash-only-index.json", "run1-hash-only-index.md"): shutil.copy2(os.path.join(W, f), os.path.join(ST, "history", f))
I = json.load(open(os.path.join(ST, "index.json"), encoding="utf-8")); S = I["summary"]; P = I["packages"]
groups = {}
for p in P: groups.setdefault(p["statusGroup"], []).append(p["rel"])
fails = S["verifyFail"]
readme = ["# 待验收交付索引（`ART-DELIVERY-INDEX-20261026`）", "",
 "- **性质**：只读索引。逐包重算哈希，汇总路径、清单哈希、日志提交号、Codex 状态和取代关系；没有改动任何已交付包，也不代表任何包已通过验收。",
 "- **先看**：`index.md`（中文总表和逐包说明），机器数据在 `index.json`。",
 "- **生成时刻**：%s，HEAD %s（%s）。这是快照，之后新交或返修的包不在其中。" % (I["generated"], I["head"], I["branch"]), "",
 "## 结果", "",
 "- **复核**：%d 个包，通过 %d 个，失败 %d 个%s；共重算 %d 个文件。" % (S["packages"], S["verifyPass"], len(fails), ("（" + "、".join(fails) + "）") if fails else "", S["filesHashed"]),
 "- **日志提交号**：%d 个包都查到了；与交接时记下的 15 个提交号%s。" % (S["packages"] - len(S["noLogCommit"]), "全部一致" if not S["handoffDisagree"] else "有 %d 个不一致：%s" % (len(S["handoffDisagree"]), "、".join(S["handoffDisagree"]))),
 "- **未列入清单的文件**：%s。" % ("无" if not S["withUnlistedFiles"] else "、".join("`%s`（%s，%d 个）" % (p["rel"], "非 staging 目录，清单只覆盖其中的交付子集" if p["kind"] == "other" else "staging 包", len(p["unlistedFiles"])) for p in P if p["unlistedFiles"])), "",
 "## 状态分组（只按 Codex 原话）", ""]
for g in sorted(groups): readme.append("- **%s**（%d）：%s" % (g, len(groups[g]), "、".join("`%s`" % r for r in groups[g]) if g[0] != "G" else "见 `index.md` 总表"))
readme += ["", "## 方法", "",
 "1. 遍历 `artifacts/gameplay-art` 下所有含 `SHA256SUMS.txt` 的目录（不含 work / source / history 及本索引），按各自清单逐文件重算 SHA-256，并列出实际文件数和未列入清单的文件。",
 "2. deliveryId 取 manifest 的 deliveryId / id / batch / task，或 FILELIST 的 delivery / batch / repair；值是一句描述而不是编号时，改取目录名。",
 "3. 日志提交号：只读 `git log` / `git show`，在 Claude 对共享日志的提交里，取新增行最早引用该包的一次（完整清单哈希、“前8…末4”缩写，或封包后写出精确路径）。只靠路径的在总表标“路径”。",
 "4. 状态只取共享日志 / ArtRequests 中 Codex 的原话（`index.md` 逐包写出处和原话）；没有对应原话的旧包写“本索引未复核，见共享日志对应 MAIN 条目”。",
 "5. 取代关系取各包 README / manifest 的自述，以及 Codex 写明的覆盖关系。", "",
 "## 失败记录", "",
 "- **第一版只按清单哈希查提交号**：006C near r1 的交付日志 da5a76a 只写了路径、没写清单哈希，第一版因此把提交号记成了后来引用它的证据补充 736bf6a；另有 23 个旧包查不到。已改为同时认“封包后首次写出精确路径”，并用封包时间排除认领条目。第一版输出保存在 `history/`。",
 "- **deliveryId 取到描述**：ART-GP-005 / 005B 的 manifest 没有编号字段，第一版把 `task` 的整句描述当成了 deliveryId；已改为取目录名，描述另存 `deliveryLabel`。", "",
 "## 未验证", "",
 "- 只核文件字节与清单一致，不判断内容质量、工程可用性或验收结论。",
 "- G 组旧包的状态没有逐条对照共享日志。",
 "- 标“路径”的提交号没有引用清单哈希，可能是后续条目而非交付条目；封包时间取 SHA256SUMS.txt 的修改时间，文件被复制或触碰过时会不准。",
 "- 生成时没有封包、因此未纳入的目录：" + ("、".join("`%s`（%s）" % (u["rel"], u["note"]) for u in I["unsealedOrNoStaging"] if "已作为" not in u["note"]) or "无") + "。"]
open(os.path.join(ST, "README.md"), "w", encoding="utf-8").write("\n".join(readme) + "\n")
man = {"schema": "claude-delivery-index-manifest/1", "deliveryId": "ART-DELIVERY-INDEX-20261026", "readOnlyIndex": True,
       "note": "只读索引，不改任何包；不代表任何包已通过验收", "conceptOnly": None, "installable": False, "generated": I["generated"],
       "head": I["head"], "branch": I["branch"], "indexed": {"packages": S["packages"], "verifyPass": S["verifyPass"], "verifyFail": fails, "filesHashed": S["filesHashed"]},
       "indexedSums": {p["rel"]: p["sumsSha256"] for p in P},
       "dependencies": {"Starship-Interior/docs/并行开发.md (read, working tree)": sha(os.path.join(I["gameplayArtRoot"], "..", "..", "docs", "并行开发.md")),
                        "Starship-Unreal-Lab/Docs/ArtRequests.md (read)": sha(os.path.join(I["gameplayArtRoot"], "..", "..", "..", "Starship-Unreal-Lab", "Docs", "ArtRequests.md"))},
       "failures": ["first run looked up log commits by manifest hash only: 006C near r1 was attributed to 736bf6a instead of its path-only delivery entry da5a76a, and 23 older packages had none; path-after-seal matching added, first output in history/",
                    "ART-GP-005 / 005B deliveryId first taken from the manifest's descriptive 'task' sentence; now the folder name, sentence kept as deliveryLabel"],
       "notVerified": ["content quality, engineering use or acceptance of any package", "status of group G packages against the shared log",
                       "path-only commit matches may be a later entry; seal time is the SHA256SUMS.txt mtime"]}
json.dump(man, open(os.path.join(ST, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
files = sorted(f for f in glob.glob(os.path.join(ST, "**", "*"), recursive=True) if os.path.isfile(f) and os.path.basename(f) not in ("SHA256SUMS.txt", "FILELIST.json") and "__pycache__" not in f)
json.dump({"delivery": man["deliveryId"], "generated": datetime.datetime.now().astimezone().isoformat(timespec="seconds"), "count": len(files),
           "files": [{"file": rel(f), "sha256": sha(f), "bytes": os.path.getsize(f)} for f in files]},
          open(os.path.join(ST, "FILELIST.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
allf = files + [os.path.join(ST, "FILELIST.json")]
open(os.path.join(ST, "SHA256SUMS.txt"), "w", encoding="utf-8").write("".join("%s  %s\n" % (sha(f), rel(f)) for f in allf)); print("PACKAGE_INDEX_OK", len(allf))
