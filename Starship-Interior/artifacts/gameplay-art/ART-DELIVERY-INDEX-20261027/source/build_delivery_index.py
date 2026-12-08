# ART-DELIVERY-INDEX (Claude): read-only index of every delivered package under artifacts/gameplay-art. Re-hashes each file listed in
# every SHA256SUMS.txt, records path / delivery id / counts / full SHA256SUMS hash / log commit / Codex status / supersession, then packages
# the index itself. Never writes inside a delivered package. Usage: python build_delivery_index.py <game root> <index batch dir> <git exe>
# 2026-10-27 snapshot (copy of the frozen 20261026 tool): status table rewritten from Codex's words up to MAIN-202, hand-off commits of the
# 10-27 deliveries added, and a future-art readiness table (what is delivered, its verdict, the gate, the smallest next package).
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
D6 = "ART-GP-006D-qinghe-terrain-material/"; T = "ART-FUT-TRANSIT-01-concept"; DT = "ART-FUT-DETAIL-01-"; G7 = "ART-GP-007-interceptor-concept"
L = "共享日志"; AR = "ArtRequests"
STATUS = {
 # DETAIL-01 console shell chain (MAIN-195 .. MAIN-202)
 DT + "console-shell-v1-r3/staging": ("B 验收中（原生通过，GPU 待验）", "MAIN-201（%s 顶部“MAIN201原生复测结论”）；MAIN-202 执行中" % AR,
     "“r3已过隔离导入/第二进程重开138项，B LOD0/1完整保留1114/732面”；“原生缺面阻塞关闭，不再要求重做这几处”；“动态LOD/游戏照明/控件净空未验”",
     "运行 B LOD0 / LOD1 取代 r1 与 v1 的同名网格；A、B LOD2、六张贴图仍引用 v1 原字节"),
 DT + "console-shell-handover-main201/staging": ("F 已关闭（只读交接索引）", "MAIN-202（%s“MAIN202阶段进展”段）" % L,
     "“Claude新提交2d3ea08仅交接索引，4载荷/31引用独立哈希通过，r3冻结不变”", "无（只引用，不取代任何文件）"),
 DT + "console-shell-v1-r2/staging": ("E 已被后续版本吸收", "MAIN-199（%s MAIN-199 段）" % AR,
     "“UV面对应接受”；“中景中段横缝方向接受，r3以r2 LOD1的734面候选为基础”", "LOD1 候选是 r3 LOD1 的底稿；本包是证据包，不安装，原字节保留"),
 DT + "console-shell-v1-r1/staging": ("E 已被取代", "MAIN-198（%s MAIN-198 标题）" % AR,
     "“台面 r1 原生拒收；仅做 r2 局部返修”", "B LOD0 / LOD1 由 r3 取代（r3 LOD0 以本包 LOD0 为底稿局部重布线）；原字节保留"),
 DT + "console-shell-v1/staging": ("F 已关闭（部分文件仍是运行件）", "MAIN-195（%s MAIN-195 标题）" % AR,
     "“DETAIL-01 v1 CPU结构检查完成；B局部网格优化”", "B LOD0 / LOD1 被 r1→r3 取代；A、B LOD2 与六张贴图仍由 r3 按哈希引用"),
 DT + "cockpit-plan/staging": ("F 已收件（方案，不建模）", "MAIN-192（%s 13:57 收件段）" % L,
     "“补收cockpit-plan的10项/11文件及7个依赖哈希”；“未建模、未确认预算、未修改Claude包”；“正式方案为cockpit-plan，旧console-plan冻结；不再要求Claude重复出包”", "取代 console-plan"),
 DT + "console-plan/staging": ("E 已被取代", "MAIN-192（%s 13:57 收件段）" % L,
     "“正式方案为cockpit-plan，旧console-plan冻结；不再要求Claude重复出包”", "被 cockpit-plan 取代；原字节保留"),
 # trade page
 "ART-GP-TRADE-01-qinghe-procurement/staging-r2": ("F 已关闭（CPU 审查通过，待 Codex 接入）", "MAIN-192（%s）" % L,
     "“TRADE-01 r2 17项/18文件及29个引用资源/证据核对、三态预览完成，文字返修通过CPU审查，未安装”", "取代 r1 的文字与标注"),
 "ART-GP-TRADE-01-qinghe-procurement/staging": ("E 已被取代", "MAIN-192（%s 13:24 段）" % L, "“r2仅文字/标注返修”", "文字与标注被 r2 取代；原字节保留"),
 # GP-007 interceptor chain
 G7 + "-r3-tool-fix-r2/staging": ("F 已关闭", "MAIN-191（%s“Claude新返修验收”段）" % L,
     "“独立56项CPU检查全过”；“关闭已知工具返修”", "取代 r3-tool-fix 的检查工具"),
 G7 + "-r3-tool-fix/staging": ("E 已被取代", "MAIN-189（%s 12:26 段）" % L,
     "“body/mod定位图保留正常但最终comp全空”；“ArtRequests写新r2工具小包要求”", "工具被 r3-tool-fix-r2 取代；射线修复结论保留"),
 G7 + "-r3/staging": ("F 已关闭（图标 / 射线证据冻结）", "MAIN-189（%s“交付/图标通过”段）；MAIN-191" % L,
     "“48/64px正式图接受；24px保持诊断”", "其 20 张修正图标取代 r2 对应文件；检查工具后由 tool-fix / tool-fix-r2 取代"),
 G7 + "-r2/staging": ("E 已有后续版本", "MAIN-187（%s GP007 r2 段）" % L, "“Claude仅微调这些图标公共留白”", "20 张图标被 r3 修正；其余文件仍有效"),
 G7 + "/staging": ("E 已有后续版本", "MAIN-186（%s GP007 段）" % L, "“武器展开图标48/64px边缘alpha71/30，要求局部加2px透明边距”", "相关图标被 r2 / r3 修正；其余文件仍有效"),
 # transit
 T + "-r4/staging": ("F 已关闭（概念）", "MAIN-187（%s TRANSIT r4 段）" % L,
     "“关闭MAIN185参考/坐面返修”；“继续C2优先、A2备选”", "取代 r3 的参考范围 / 坐面结论"),
 T + "-r3/staging": ("E 已被取代", "MAIN-187（%s TRANSIT r4 段）" % L, "“关闭MAIN185参考/坐面返修”（由 r4 关闭）", "clearance-r3 结论由 r4 补充取代；原字节保留"),
 T + "-r2/staging": ("E 已被取代", "MAIN-185 / MAIN-187", "未查到针对本包的单独评审段；后续 r3、r4 已验收", "frames-r2 / effect-spec-r2 取代 r1 同名文件；硬件候选由 r3、r4 取代"),
 # world
 "ART-FUT-WORLD-01-proposal-r2/staging": ("F 已关闭（远期储备）", "MAIN-188（%s“WORLD01 r2已验”段）" % L,
     "“关闭原“RGB差异冒充剪影”的补证项，不新增必修”", "补充 r1 的同背景黑白主形；r1 原字节保留"),
 "ART-FUT-WORLD-01-proposal/staging": ("E 已有后续版本", "MAIN-186（%s WORLD01 段）" % L, "“要求另交同背景黑白主形64/32px”", "由 r2 补证"),
 # future concepts
 "ART-FUT-MOD-01-layout-r2/staging": ("F 已关闭（布局资料）", "%s MAIN-176 反馈" % AR,
     "“MOD-01 r2的7项SHA和源码快照来源通过”；“S3和货舱外让位点不批准安装”", "取代 r1 的表述"),
 "ART-FUT-MOD-01-layout/staging": ("E 已被取代", "%s MAIN-176 反馈" % AR, "“W1/W2共享终端、S2 55cm不足的表述已更正”（由 r2 更正）", "被 r2 取代；原字节保留"),
 "ART-FUT-KIT-01-index-r2/staging": ("F 已关闭（文档）", "%s MAIN-175 提示词" % AR, "“KIT-01 r2和NAV-01 r2本轮文档/概念返修通过，不重复重做”", "取代 r1 的索引说明"),
 "ART-FUT-NAV-01-concept-r2/staging": ("F 已关闭（概念）", "%s MAIN-175 提示词" % AR, "“KIT-01 r2和NAV-01 r2本轮文档/概念返修通过，不重复重做”", "取代 r1 的三个 24px 轮廓与灯条说明"),
 "ART-FUT-KIT-01-index/staging": ("E 已被取代", "%s MAIN-175 提示词" % AR, "由 r2 返修通过（见 r2 行）", "被 r2 取代；原字节保留"),
 "ART-FUT-NAV-01-concept/staging": ("E 已被取代", "%s MAIN-175 提示词" % AR, "由 r2 返修通过（见 r2 行）", "被 r2 取代；原字节保留"),
 "ART-FUT-SHIP-ROLES-01-concept/staging": ("C 已收件、未评审（远期储备）", "MAIN-186（%s“交接”段）" % L,
     "“已读交付条目并登记待概念评审，不能据作者IoU或索引哈希声明Codex通过”", "无"),
 "ART-FUT-SHIP-SKIFTS-01-concept/staging": ("C 已收件、未评审（远期储备）", "MAIN-189（%s 12:00 段）" % L, "“当前HEAD efcdad9仅追加远期小艇/伙伴船概念，不在本次范围”", "无"),
 "ART-FUT-SHIP-PARTNER-01-concept/staging": ("C 已收件、未评审（远期储备）", "MAIN-189（%s 12:00 段）" % L, "“当前HEAD efcdad9仅追加远期小艇/伙伴船概念，不在本次范围”", "无"),
 "ART-FUT-SHIP-CAPITAL-01-concept/staging": ("C 已收件、未评审（远期储备）", "MAIN-191（%s“Claude新返修验收”段）" % L, "“2ebb123另交主力/巨型叙事船概念，仅收件，未评审或批准阶段7”", "无"),
 "ART-DELIVERY-INDEX-20261026/staging": ("C 已收件（只读索引）", "MAIN-186（%s“过程中追加收件并验收”段）" % L, "“随后e904d72记录只读交付索引”", "状态部分由本快照更新；原字节保留"),
 # Haven markers / closeout
 "ART-GP-006-main175-marker-slot/staging": ("F 已关闭（源级）", "MAIN-176（%s“Claude新交付”段）" % L, "“07分槽包19项清单通过”；“仅源级通过”", "无"),
 "ART-GP-006-main173-closeout/staging/ART-GP-006A-haven-r4": ("F 已关闭（CPU 联动）", "%s MAIN-176 提示词" % AR, "“启明A-r4/B-r3已通过完整游戏隔离副本的CPU联动”", "取代 006A r1–r3"),
 "ART-GP-006-main173-closeout/staging/ART-GP-006B-haven-ring-r3": ("F 已关闭（CPU 联动）", "%s MAIN-176 提示词" % AR, "“启明A-r4/B-r3已通过完整游戏隔离副本的CPU联动”", "取代 006B r1–r2"),
 # Qinghe material tool fix
 D6 + "staging-r5-tool-fix-r2": ("F 已关闭", "MAIN-186（%s“过程中追加收件并验收”段）" % L, "“四类剩余工具问题全部关闭”", "取代 staging-r5-tool-fix 的驱动器 / 测试"),
 D6 + "staging-r5-tool-fix": ("E 已被取代", "MAIN-186（%s“过程中追加收件并验收”段）" % L, "“四类剩余工具问题全部关闭”（由 tool-fix-r2 关闭）", "被 tool-fix-r2 取代；原字节保留"),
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
           "ART-GP-006C-qinghe/staging-near": "da5a76a", "ART-GP-006C-qinghe/staging-near-r2": "a9cd82c", "ART-GP-006C-qinghe/staging-far": "7cec915",
           # 10-27 deliveries, as recorded in this session's hand-offs
           DT + "console-shell-v1/staging": "acd155b", DT + "console-shell-v1-r1/staging": "bb2149b", DT + "console-shell-v1-r2/staging": "4510703",
           DT + "console-shell-v1-r3/staging": "e9c94ae", DT + "console-shell-handover-main201/staging": "2d3ea08",
           G7 + "-r3/staging": "6581b0f", G7 + "-r3-tool-fix/staging": "4140f6c", G7 + "-r3-tool-fix-r2/staging": "c83a4f6",
           "ART-FUT-SHIP-CAPITAL-01-concept/staging": "2ebb123", "ART-FUT-SHIP-ROLES-01-concept/staging": "8042e0d",
           "ART-GP-TRADE-01-qinghe-procurement/staging": "ccaf3fb", "ART-GP-TRADE-01-qinghe-procurement/staging-r2": "fa389a2"}
for p in pkgs:
    exp = HANDOFF.get(p["rel"])
    if exp: p["handoffCommit"] = exp; p["handoffAgrees"] = (p["logCommit"] == exp)

# ---- 4b. future-art readiness: ArtRequests queue rows (MAIN-143 queue, future table, ship table) against what is delivered and Codex's verdict.
# Columns: item, ArtRequests state, delivered packages, verdict (see the status table above), the gate, the smallest package once the gate opens.
FUTURE = [
 ("ART-FUT-DETAIL-01 精细驾驶舱", "用户要求列入未来计划；当前只做台面外壳", "console-shell v1→r3、handover-main201；cockpit-plan、console-plan",
  "r3 原生通过，GPU 验收中（MAIN-202）；cockpit-plan 已收件，未建模", "Codex 的 GPU 结论（材质、角片高光、动态 LOD）；其余部件要 Codex 冻结范围",
  "只针对具体失败机位交 console-shell-v1-r4 小补包；不提前扩展到整台驾驶舱"),
 ("ART-GP-001–004 状态 / 货物 / 地区 / 升级图标", "首批可做", "在 `artifacts/gameplay-art-b0/staging/`（不在本索引根目录）",
  "已交；Codex 在 MAIN-145 前后做过边距与映射审查，结论见共享日志对应段（本索引未逐条复核）", "界面接入由 Codex 做", "无需新制作"),
 ("ART-GP-002 货签 / 005 / 005B / 006A–D 港口与环段", "既有交付，先复用", "见总表 ART-GP-002 / 005* / 006*",
  "006A-r4 / 006B-r3 CPU 联动通过；006D 材质 CPU 通过、GPU 待验；其余见总表", "Codex 的定向导入与 GPU 验收", "只按验收列出的问题交局部补包"),
 ("ART-FUT-KIT-01 通用工业组件", "等接口", "KIT-01 index r1、r2", "r2 文档返修通过", "实际缺件的模块尺寸、拼接面、LOD、UV / 图集",
  "按 Codex 给的缺件清单交单个组件小包；不建整库"),
 ("ART-FUT-NAV-01 近区导航识别", "概念可准备", "NAV-01 concept r1、r2", "r2 概念返修通过", "实体挂点、灯光亮度；Berth07 分件 / 独立槽 / 遮罩接口冻结",
  "接口冻结后交灯条或空牌的单件包；状态与数字由运行时提供"),
 ("ART-GP-006-NPC 第一名轮机员", "等接口（阶段 3）", "无", "—", "骨架、胶囊、步幅、门宽、手部目标、动画事件冻结", "一个角色 + 最小动画集的单人验证包"),
 ("ART-FUT-MOD-01 轮机员工位 / 折叠铺位", "概念可准备", "MOD-01 layout r1、r2", "r2 资料通过；S3 与货舱外让位点不批准安装",
  "寻路原型验证通路、起坐 / 展开全行程", "原型验证后交收放包络确定的铺位单件"),
 ("ART-GP-007 拦截者 / 自卫显示件", "概念可准备（阶段 4）", "interceptor r1–r3、tool-fix、tool-fix-r2", "图标与射线证据冻结，工具返修关闭",
  "阶段 4 锁定尺寸、武器挂点、射界、目标碰撞、受损状态和特效预算", "按冻结接口交一个对手的可安装包；不做舰队"),
 ("ART-FUT-PORT-01 地点差异与产业链表现", "等接口", "无（复用 005 / 005B / 006）", "—", "真实缺失的装卸设备、标识与远景层次清单", "按缺件清单交局部陈设包，保护六盒碰撞与装卸路径"),
 ("ART-FUT-TRANSIT-01 量子 / 跨星系表现", "概念可准备", "TRANSIT r1–r4", "r4 关闭参考 / 坐面返修；C2 优先、A2 备选",
  "阶段 6 跃迁规则小样、设备位置与功率 / 容量代价", "规则成立后交跃迁核心外观与航道设施剪影；不做全套特效"),
 ("ART-FUT-SHIP-C03 雪鸮 / S02 雨燕", "阶段 7A，概念已确认", "ship-concepts/snowowl-c03-v2、swift-s02；SHIP-7A-layout",
  "概念已确认；7A 布局研究未查到 Codex 评审", "7A 字段冻结：挂点、起降包络、机构扫掠、货柜接口（见 7A 布局 README）", "冻结后按分件交第一艘的主壳 / 玻璃 / 门梯等独立小包"),
 ("ART-FUT-SHIP-SHRIKE / ALBATROSS / STORK / EGRET", "等战斗合同 / 测绘小样 / 远期", "SHIP-ROLES-01", "已收件，待概念评审",
  "Codex 概念评审；对应玩法（护航、测绘、工程、客运）成立", "评审意见出来后只做定向修订；玩法成立前不做正式模型"),
 ("ART-FUT-SHIP-PELICAN 鹈鹕", "等轻型专精验收", "无", "—", "轻型船专精验收；NPC 岗位、大宗合同、中型泊位验证", "运营 / 货运分区与单层可走动方案"),
 ("ART-FUT-SHIP-SKIFTS / PARTNER / CAPITAL", "等实际任务 / 远期储备 / 只登记", "SKIFTS-01、PARTNER-01、CAPITAL-01", "已收件，未评审",
  "实际任务或叙事身份确定", "按任务做外观或叙事距离剪影；不做驾驶舱或全舰可走"),
 ("ART-FUT-WORLD-01 边境 / 工业星系与未知文明", "远期储备", "WORLD-01 proposal r1、r2", "r2 关闭补证项，无新必修", "正式地点、合同或叙事任务", "按地点交远景主地标；不预制全星系"),
 ("ART-GP-TRADE-01 青禾贸易页", "P2 建议稿", "TRADE-01 r1、r2", "r2 文字返修通过 CPU 审查，未安装", "Codex 接入报价位置与临时失败提示", "无需新制作；接入后按实机问题定向修"),
]
FUTURE_NOW = "当前没有不越界、又不重复的新美术可以开工：已允许先做的概念都已交付并验收或等待评审，其余各项都卡在工程接口、玩法成立或 GPU 结论上（见下表“闸门”一列）。"

# ---- 5. write index.json / index.md ----
os.makedirs(os.path.join(ST, "source"), exist_ok=True)
fails = [p for p in pkgs if p["verify"] != "通过"]
disagree = [p for p in pkgs if p.get("handoffAgrees") is False]
idx = {"schema": "claude-delivery-index/1", "generated": NOW, "readOnly": True, "gameplayArtRoot": GA, "logFile": LOG_REL,
       "head": git("rev-parse", "--short", "HEAD").strip(), "branch": git("rev-parse", "--abbrev-ref", "HEAD").strip(),
       "packages": pkgs, "unsealedOrNoStaging": unsealed,
       "futureArt": {"now": FUTURE_NOW, "rows": [dict(zip(("item", "artRequestsState", "delivered", "verdict", "gate", "nextPackage"), r)) for r in FUTURE]},
       "summary": {"packages": len(pkgs), "verifyPass": len(pkgs) - len(fails), "verifyFail": [p["rel"] for p in fails],
                   "filesHashed": sum(p["verifiedOk"] + len(p["mismatch"]) for p in pkgs),
                   "noLogCommit": [p["rel"] for p in pkgs if p["logCommit"] == "未查到"], "handoffDisagree": [p["rel"] for p in disagree],
                   "withUnlistedFiles": [p["rel"] for p in pkgs if p["unlistedFiles"]]}}
json.dump(idx, open(os.path.join(ST, "index.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

ORDER = ["A", "B", "C", "D", "E", "F", "G"]
pk = sorted(pkgs, key=lambda p: (ORDER.index(p["statusGroup"][0]), p["rel"]))
def cell(s): return str(s).replace("|", "\\|").replace("\n", " ")
md = ["# 交付索引与未来美术就绪表（2026-10-27，只读）", "",
      "- **说明**：这是 `ART-DELIVERY-INDEX-20261026` 之后的新快照。10-26 快照原样冻结，本快照只更新状态并补入之后的交付。", "",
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
md += ["## 未来美术就绪表", "", "- **结论**：" + FUTURE_NOW,
       "- 行项来自 ArtRequests 的玩法优先队列、未来资源表和船型储备表；“结论”一列是上面状态表里 Codex 原话的摘要，“闸门”一列是开工前必须先有的东西。", "",
       "| 需求 | ArtRequests 状态 | 已交 | 结论 | 闸门 | 闸门打开后最小的下一包 |", "|---|---|---|---|---|---|"]
md += ["| %s |" % " | ".join(cell(x) for x in r) for r in FUTURE] + [""]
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
