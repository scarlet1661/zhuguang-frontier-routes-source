# ART-DELIVERY-INDEX (Claude): read-only index of every delivered package under artifacts/gameplay-art. Re-hashes each file listed in
# every SHA256SUMS.txt, records path / delivery id / counts / full SHA256SUMS hash / log commit / Codex status / supersession, then packages
# the index itself. Never writes inside a delivered package. Usage: python build_delivery_index.py <game root> <index batch dir> <git exe>
import sys, os, re, json, glob, hashlib, datetime, subprocess
ROOT, B, GIT = sys.argv[1:4]
GA = os.path.join(ROOT, "Starship-Interior", "artifacts", "gameplay-art")
LOG_REL = "Starship-Interior/docs/并行开发.md"
ST = os.path.join(B, "staging"); SELF = os.path.basename(os.path.normpath(B))
assert not os.path.exists(os.path.join(ST, "SHA256SUMS.txt")), "index staging sealed - make a new index folder instead"
NOW = datetime.datetime.now().astimezone().isoformat(timespec="seconds")

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()

def git(*a):
    r = subprocess.run([GIT, "-C", ROOT, "-c", "core.quotepath=false"] + list(a), capture_output=True, encoding="utf-8", errors="replace",
                       stdin=subprocess.DEVNULL, creationflags=0x08000000, shell=False)
    assert r.returncode == 0, (a, r.stderr)
    return r.stdout

# ---- 1. every directory holding a SHA256SUMS.txt (outside work/ source/ history/ and this index) ----
pkgs = []
for s in sorted(glob.glob(os.path.join(GA, "**", "SHA256SUMS.txt"), recursive=True)):
    d = os.path.dirname(s); rel = os.path.relpath(d, GA).replace("\\", "/"); parts = rel.split("/")
    if parts[0] == SELF or any(p in ("work", "source", "history") for p in parts[1:]): continue
    stg = [i for i, p in enumerate(parts) if p.startswith("staging")]
    kind = "staging" if len(parts) == 2 and stg == [1] else ("nested" if stg and stg[0] < len(parts) - 1 else "other")
    pkgs.append({"rel": rel, "abs": d, "kind": kind})
# staging* folders with no SHA256SUMS and top folders with no staging* at all
unsealed = []
for top in sorted(os.listdir(GA)):
    tp = os.path.join(GA, top)
    if not os.path.isdir(tp) or top == SELF: continue
    stgs = [x for x in sorted(os.listdir(tp)) if x.startswith("staging") and os.path.isdir(os.path.join(tp, x))]
    for x in stgs:
        if not os.path.exists(os.path.join(tp, x, "SHA256SUMS.txt")):
            n = sum(len(f) for _, _, f in os.walk(os.path.join(tp, x)))
            unsealed.append({"rel": top + "/" + x, "abs": os.path.join(tp, x), "files": n, "note": "staging 目录没有 SHA256SUMS.txt" + ("（空目录）" if n == 0 else "")})
    if not stgs:
        unsealed.append({"rel": top, "abs": tp, "files": None, "note": "没有 staging* 子目录" + ("；根目录有 SHA256SUMS.txt，已作为非 staging 交付目录复核" if os.path.exists(os.path.join(tp, "SHA256SUMS.txt")) else "")})

# ---- 2. verify each package against its own SHA256SUMS ----
LINE = re.compile(r"^([0-9a-fA-F]{64}) [ *](.+?)\s*$")
def verify(p):
    d = p["abs"]; sp = os.path.join(d, "SHA256SUMS.txt")
    ok, bad, missing, malformed, listed = [], [], [], [], set()
    for ln in open(sp, encoding="utf-8-sig").read().splitlines():
        if not ln.strip(): continue
        m = LINE.match(ln)
        if not m: malformed.append(ln[:120]); continue
        h, f = m.group(1).lower(), m.group(2).replace("\\", "/")
        listed.add(f); fp = os.path.join(d, *f.split("/"))
        if not os.path.isfile(fp): missing.append(f)
        elif sha(fp) != h: bad.append(f)
        else: ok.append(f)
    actual = sorted(os.path.relpath(os.path.join(r, f), d).replace("\\", "/") for r, _, fs in os.walk(d) for f in fs)
    unlisted = [f for f in actual if f != "SHA256SUMS.txt" and f not in listed]
    p.update({"sumsSha256": sha(sp), "sumsEntries": len(ok) + len(bad) + len(missing), "actualFiles": len(actual),
              "verifiedOk": len(ok), "mismatch": bad, "missing": missing, "malformedLines": malformed, "unlistedFiles": unlisted,
              "verify": "通过" if not (bad or missing or malformed) else "失败"})
    # delivery id: manifest first, then FILELIST, else the folder name
    did, src = None, None
    for fn, keys in (("manifest.json", ("deliveryId", "id", "batch", "task")), ("FILELIST.json", ("delivery", "batch", "repair"))):
        fp = os.path.join(d, fn)
        if did or not os.path.isfile(fp): continue
        try: j = json.load(open(fp, encoding="utf-8-sig"))
        except Exception as e: p.setdefault("jsonErrors", []).append("%s: %s" % (fn, e)); continue
        if not isinstance(j, dict): continue
        for k in keys:
            v = j.get(k).strip() if isinstance(j.get(k), str) else ""
            if v and not re.search(r"\s", v): did, src = v, "%s/%s" % (fn, k); break
            if v: p.setdefault("deliveryLabel", v)  # a description, not an id
        if fn == "FILELIST.json" and isinstance(j.get("count"), int): p["filelistCount"] = j["count"]
        if fn == "manifest.json":
            dec = {k: j[k] for k in ("supersedes", "replaces", "replacesInBase", "replacedFbx") if k in j}
            if dec: p["declaredSupersedes"] = dec
    if not did and os.path.isfile(os.path.join(d, "FILELIST.json")):
        try:
            j = json.load(open(os.path.join(d, "FILELIST.json"), encoding="utf-8-sig"))
            if isinstance(j.get("count"), int): p["filelistCount"] = j["count"]
        except Exception: pass
    p["deliveryId"], p["deliveryIdSource"] = (did, src) if did else (p["rel"], "无 id 字段，取目录名")
    rd = os.path.join(d, "README.md")
    if os.path.isfile(rd):
        lines = ["；".join(c.strip() for c in l.strip().strip("|").split("|") if c.strip()) for l in open(rd, encoding="utf-8-sig").read().splitlines() if "取代" in l]
        if lines: p["readmeSupersedes"] = [l if len(l) <= 220 else l[:219] + "…" for l in lines]

for p in pkgs: verify(p)

# ---- 3. log commits: Claude commits whose added log lines cite this package's SHA256SUMS hash, or its exact path after it was sealed ----
commits = git("log", "--author=Claude", "--reverse", "--format=%h%x09%ad%x09%ct%x09%s", "--date=short", "--", LOG_REL).splitlines()
added = []
for c in commits:
    h, dt, ct, subj = c.split("\t", 3)
    diff = git("show", "--format=", "--unified=0", h, "--", LOG_REL)
    added.append((h, dt, int(ct), subj, "\n".join(l[1:] for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++"))))
for p in pkgs:
    full = p["sumsSha256"]; sealed = os.path.getmtime(os.path.join(p["abs"], "SHA256SUMS.txt"))
    short = re.compile(re.escape(full[:8]) + r"[0-9a-f]*\s*(?:…|\.{2,3})\s*[0-9a-f]*" + re.escape(full[-4:]))
    names = [p["rel"]] + ([p["rel"].split("/")[-1]] if p["kind"] == "nested" else [])
    path = re.compile(r"(?<![\w-])(?:%s)(?![\w-])" % "|".join(re.escape(n).replace("/", r"[/\\\\]") for n in names))
    hits = []
    for h, dt, ct, subj, txt in added:
        if full in txt: hits.append({"commit": h, "date": dt, "match": "完整哈希", "subject": subj})
        elif short.search(txt): hits.append({"commit": h, "date": dt, "match": "缩写哈希（前8…末4）", "subject": subj})
        elif ct >= sealed - 60 and path.search(txt): hits.append({"commit": h, "date": dt, "match": "封包后首次写路径（未引用清单哈希）", "subject": subj})
    p["sealedAt"] = datetime.datetime.fromtimestamp(sealed).astimezone().isoformat(timespec="seconds")
    p["logCommits"] = hits
    p["logCommit"] = hits[0]["commit"] if hits else "未查到"
    p["logCommitMatch"] = hits[0]["match"] if hits else None

# ---- 4. status from Codex's own words only (shared log / ArtRequests); everything else is not reviewed here ----
D6 = "ART-GP-006D-qinghe-terrain-material/"; T = "ART-FUT-TRANSIT-01-concept"
STATUS = {
 D6 + "staging-r5-tool-fix": ("A 局部返修待交", "MAIN-185（共享日志最终追加段、ArtRequests 顶部）",
     "“原坏JSON、无窗口、独立child/driver字段与启动失败分类关闭，不派重复返修”；“当前返修限定四类：严格统计、预检报告、稳定driver退出码/原始child码和原因、测试失败退出非零”",
     "取代 r5 与 r6 的 run_textures_sequential.py / test_batch_failstop.py；r5、r6 原样保留"),
 T + "-r3/staging": ("A 局部返修待交", "MAIN-185（共享日志 r3几何/基准段、ArtRequests TRANSIT r3段）",
     "“C2尾部收纳保持优先概念候选，A2备选，腹部B/A1/C1仍不推荐”；“零表面相交不等于实际碰撞、实体包含、热防护或安装强度通过，不能开始正式建模/特效”；ArtRequests 列 5 项最小返修，要求交 r4 概念补包",
     "data/clearance-r3.json 取代 r2 data/hardware-datums.json 的候选结论；r2 原样保留"),
 T + "-r2/staging": ("B 待验收（未查到 Codex 单独评审）", "共享日志与 ArtRequests 中未查到针对本包的评审段",
     "未查到 Codex 原话（说明：本包是按 MAIN-182 的 6 项返修要求做的）",
     "data/frames-r2.json 取代 r1 frames.json；data/effect-spec-r2.json 取代 r1 effect-spec.json；hardware-datums.json 补 r1 hardware.json 的说明；r1 原样保留"),
 "ART-GP-007-interceptor-concept/staging": ("B 待验收（未评审）", "MAIN-183 接手段；ArtRequests MAIN-185 第4项",
     "“期间Claude另提交1e49d26的ART-GP-007概念，未动/未纳入本轮验收”；“GP007仍是未冻结概念”", "无"),
 "ART-FUT-WORLD-01-proposal/staging": ("C 已收件、未评审（远期储备）", "MAIN-185 最终追加段",
     "“893c8ad另交远期WORLD-01占位，本轮仅记收到，未做概念评审或将其当新阶段启动”", "无"),
 D6 + "staging-r5": ("D 部分通过", "MAIN-184（共享日志标题与最终隔离结果段、ArtRequests MAIN-184）",
     "“材质CPU隔离通过，工具报告局部待修，GPU待验”；“GPU动态摩尔纹/闪烁、远处田块边界观感与帧率仍未验证，不批准正式安装或桌面发布”",
     "material-recipe-r5.json 只取代 r3 配方的耕地部分；驱动器取代 r2 驱动器，生成器取代 r4 同名脚本；驱动器 / 测试后被 r6、tool-fix 取代"),
 D6 + "staging-r6": ("E 已复测、已被取代", "MAIN-185（共享日志 r6实际复测段、ArtRequests 青禾r6段）",
     "“作者8个128px用例重跑通过，损坏JSON缺批次记录的原问题已关闭。新增7个合成用例4过3未过”；ArtRequests：“最终可发给Claude的工具补充（覆盖下方旧r6指令对应部分）”",
     "驱动器 / 测试取代 r5 同名脚本；本身被 staging-r5-tool-fix 取代，原样保留"),
}
for r, mid, sub in (("staging", "4fa550c", "r1"), ("staging-r2", "a378497", "r2"), ("staging-r3", "22cca6d", "r3"), ("staging-r4", "4470ab7", "r4")):
    STATUS[D6 + r] = ("F 已关闭（CPU 隔离）", "MAIN-181（共享日志标题与范围/基线段、ArtRequests MAIN-181）",
        "“收齐4fa550c/r1、a378497/r2、22cca6d/r3、4470ab7/r4”，标题“CPU隔离完成”；“CPU图和SM6编译不代表UE像素、闪烁、反射、水深或性能通过”；“不要求重复交r3/r4已关闭项”",
        {"r1": "r3 配方取代本包配方；r4 glass-water-params 取代本包同名文件；r5 在其上追加耕地 B 方案", "r2": "生成器被 r4 取代，驱动器被 r5 取代",
         "r3": "配方耕地部分被 r5 取代", "r4": "生成器被 r5 取代"}[sub])
for r in ("staging-near", "staging-near-r2", "staging-far"):
    STATUS["ART-GP-006C-qinghe/" + r] = ("F 已关闭（CPU 完整流程）", "MAIN-180（共享日志最终结果段与收件段）",
        "“收件：近区r1 47项、近区r2 33项、远区r1 122项及精确依赖全部通过”；标题“CPU完整流程通过，未正式安装”；“GPU材质/透明/文字像素、玩家实际驾驶手感及任意角度连续CCD未验”",
        {"staging-near": "4 块地形 FBX 由 near-r2 取代（near-r2 manifest replaces），其余文件仍有效", "staging-near-r2": "取代 near r1 的 4 块地形 FBX",
         "staging-far": "无（与 near-r2 接缝逐位一致）"}[r])
STATUS[T + "/staging"] = ("F 已复核、部分字段被取代", "MAIN-182（共享日志与 ArtRequests MAIN-182）",
    "标题“CPU源级复核完成，未安装”；“暂不批准可安装特效/硬件”；列 6 项接手修正",
    "frames.json / effect-spec.json 被 r2 取代；硬件候选结论先由 r2 hardware-datums 补充，再由 r3 clearance-r3 取代；原字节保留")
for p in pkgs:
    st = STATUS.get(p["rel"])
    if st: p["statusGroup"], p["statusSource"], p["codexWords"], p["supersession"] = st
    else:
        p["statusGroup"] = "G 本索引未复核" if p["kind"] != "nested" else "G 本索引未复核（staging 内子包）"
        p["statusSource"] = "见共享日志对应 MAIN 条目"; p["codexWords"] = "本索引未复核，见共享日志对应 MAIN 条目"
        p["supersession"] = "见包内自述" if (p.get("declaredSupersedes") or p.get("readmeSupersedes")) else "包内未声明"

# cross-check against the commits recorded at hand-off time (only flags disagreement, never overrides the lookup)
HANDOFF = {D6 + "staging-r5-tool-fix": "38a7fdb", D6 + "staging-r6": "47b2f4e", T + "-r2/staging": "3d52ba1", T + "-r3/staging": "c500581",
           "ART-GP-007-interceptor-concept/staging": "1e49d26", "ART-FUT-WORLD-01-proposal/staging": "893c8ad", T + "/staging": "41a6464",
           D6 + "staging-r5": "5d83e86", D6 + "staging": "4fa550c", D6 + "staging-r2": "a378497", D6 + "staging-r3": "22cca6d", D6 + "staging-r4": "4470ab7",
           "ART-GP-006C-qinghe/staging-near": "da5a76a", "ART-GP-006C-qinghe/staging-near-r2": "a9cd82c", "ART-GP-006C-qinghe/staging-far": "7cec915"}
for p in pkgs:
    exp = HANDOFF.get(p["rel"])
    if exp: p["handoffCommit"] = exp; p["handoffAgrees"] = (p["logCommit"] == exp)

# ---- 5. write index.json / index.md ----
os.makedirs(os.path.join(ST, "source"), exist_ok=True)
fails = [p for p in pkgs if p["verify"] != "通过"]
disagree = [p for p in pkgs if p.get("handoffAgrees") is False]
idx = {"schema": "claude-delivery-index/1", "generated": NOW, "readOnly": True, "gameplayArtRoot": GA, "logFile": LOG_REL,
       "head": git("rev-parse", "--short", "HEAD").strip(), "branch": git("rev-parse", "--abbrev-ref", "HEAD").strip(),
       "packages": pkgs, "unsealedOrNoStaging": unsealed,
       "summary": {"packages": len(pkgs), "verifyPass": len(pkgs) - len(fails), "verifyFail": [p["rel"] for p in fails],
                   "filesHashed": sum(p["verifiedOk"] + len(p["mismatch"]) for p in pkgs),
                   "noLogCommit": [p["rel"] for p in pkgs if p["logCommit"] == "未查到"], "handoffDisagree": [p["rel"] for p in disagree],
                   "withUnlistedFiles": [p["rel"] for p in pkgs if p["unlistedFiles"]]}}
json.dump(idx, open(os.path.join(ST, "index.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

ORDER = ["A", "B", "C", "D", "E", "F", "G"]
pk = sorted(pkgs, key=lambda p: (ORDER.index(p["statusGroup"][0]), p["rel"]))
def cell(s): return str(s).replace("|", "\\|").replace("\n", " ")
md = ["# 待验收交付索引（2026-10-26，只读）", "",
      "- **范围**：`%s` 下每个含 `SHA256SUMS.txt` 的目录（不含 work / source / history 及本索引）。" % GA,
      "- **复核方法**：按各包自己的 SHA256SUMS 逐文件重算 SHA-256；另列实际文件数和未列入清单的文件。只读，没有改动任何包。",
      "- **日志提交号**：在 Claude 对 `%s` 的提交中（只读 git log / git show），取新增行最早引用该包的一次：引用 SHA256SUMS 完整哈希、“前8…末4”缩写，或在封包时间（SHA256SUMS 修改时间）之后写出该包精确路径。只靠路径的标“路径”；都没有写“未查到”，不推测。" % LOG_REL,
      "- **状态**：只按共享日志 / ArtRequests 里 Codex 的原话归类；没有对应原话的包写“本索引未复核”。本索引不代表任何包已通过验收。",
      "- **生成**：%s，HEAD %s（%s）。" % (NOW, idx["head"], idx["branch"]), "",
      "## 复核结果", "",
      "- 共 %d 个包，复核通过 %d 个，失败 %d 个；共重算 %d 个文件。" % (len(pkgs), len(pkgs) - len(fails), len(fails), idx["summary"]["filesHashed"])]
md += ["- **复核失败**：" + ("；".join("`%s`（不符 %d、缺失 %d、格式错 %d）" % (p["rel"], len(p["mismatch"]), len(p["missing"]), len(p["malformedLines"])) for p in fails) if fails else "无")]
md += ["- **与交接记录的提交号不一致**：" + ("；".join("`%s` 查到 %s，交接记 %s" % (p["rel"], p["logCommit"], p["handoffCommit"]) for p in disagree) if disagree else "无（已核 %d 个）" % len(HANDOFF))]
md += ["- **未查到日志提交**：%d 个包，见下表。" % len(idx["summary"]["noLogCommit"])]
md += ["- **有未列入清单的文件**：" + ("；".join("`%s`（%d 个）" % (p["rel"], len(p["unlistedFiles"])) for p in pkgs if p["unlistedFiles"]) or "无"), ""]
GROUPS = {"A": "局部返修待交", "B": "待验收", "C": "已收件、未评审", "D": "部分通过", "E": "已复测、已被取代", "F": "已关闭 / 冻结", "G": "本索引未复核"}
md += ["## 总表", "", "| 分组 | 包（相对 gameplay-art） | deliveryId | SHA 记录 / 实际文件 | 复核 | SHA256SUMS 完整哈希 | 日志提交 |", "|---|---|---|---|---|---|---|"]
for p in pk:
    lc = p["logCommit"] + ("（路径）" if p["logCommitMatch"] and p["logCommitMatch"].startswith("封包后") else "")
    md.append("| %s | `%s` | %s | %d / %d | %s | `%s` | %s |" % (cell(p["statusGroup"]), p["rel"], cell(p["deliveryId"]), p["sumsEntries"], p["actualFiles"], p["verify"], p["sumsSha256"], lc))
md += ["", "## 状态与取代关系（有 Codex 原话的包）", ""]
for p in pk:
    if p["statusGroup"][0] == "G": continue
    md += ["### `%s`" % p["rel"], "", "- **绝对路径**：`%s`" % p["abs"], "- **SHA256SUMS**：`%s`（%d 项记录，实际 %d 个文件，复核%s）" % (p["sumsSha256"], p["sumsEntries"], p["actualFiles"], p["verify"]),
           "- **日志提交**：%s" % ("；".join("%s %s（%s）" % (h["commit"], h["date"], h["match"]) for h in p["logCommits"]) or "未查到"),
           "- **状态**：%s　出处：%s" % (p["statusGroup"], p["statusSource"]), "- **Codex 原话**：%s" % p["codexWords"], "- **取代关系**：%s" % p["supersession"], ""]
md += ["## 其他包的包内自述取代关系（未复核状态）", ""]
for p in pk:
    if p["statusGroup"][0] != "G" or not (p.get("readmeSupersedes") or p.get("declaredSupersedes")): continue
    md.append("- `%s`：" % p["rel"] + "；".join(cell(l) for l in p.get("readmeSupersedes", [])[:4]) + ("（manifest 另有 %s 字段）" % "、".join(p.get("declaredSupersedes", {})) if p.get("declaredSupersedes") else ""))
md += ["", "## 没有封包或没有 staging 的目录", "", "| 目录 | 说明 |", "|---|---|"] + ["| `%s` | %s |" % (u["rel"], u["note"]) for u in unsealed]
md += ["", "## 未验证", "", "- 本索引只复核文件字节与清单一致，不判断任何包的内容质量、工程可用性或验收结论。",
       "- G 组包的状态没有逐条对照共享日志，需要时按对应 MAIN 条目查。",
       "- 标“路径”的提交号只说明该提交在封包后首次写出这个路径，没有引用清单哈希，可能是后续条目而非交付条目；“未查到”不等于没有日志。",
       "- 封包时间取 SHA256SUMS.txt 的文件修改时间；如果文件被复制或触碰过，这一筛选会不准。",
       "- 这是生成时刻的快照：之后新交或返修的包不在其中。"]
open(os.path.join(ST, "index.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
print("INDEX_OK packages=%d pass=%d fail=%d files=%d nocommit=%d disagree=%d" % (len(pkgs), len(pkgs) - len(fails), len(fails), idx["summary"]["filesHashed"], len(idx["summary"]["noLogCommit"]), len(disagree)))
