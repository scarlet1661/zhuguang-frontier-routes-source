"""Build the MAIN294 read-only editorial index. Run with ordinary Python 3."""
import argparse
import ast
import bisect
import collections
import csv
import hashlib
import json
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT.parent / "Starship-Interior/artifacts/gameplay-art/ART-UI-01-interface-rebuild-v1"
PRIVATE = ROOT / "Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private"
OUT = ROOT / "Docs/文案评审"
HAN = re.compile(r"[\u3400-\u9fff]")
LEX = re.compile(r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\\n])*\'')
FUNC = re.compile(r"\b([A-Za-z_]\w*)\s*\([^;{}]*?\)\s*(?:const\s*)?(?:override\s*)?\{")
DIAG = re.compile(r"Audit|Commandlet|Fixture|WayfarerPackage|Wayfarer(?:Crew223|Player213|Repair232)\.inl")
OLD, HIDDEN, TECH = "旧文／源稿", "已隐藏／空值", "技术／诊断"
CODE, TABLE, SCENE = "运行源码", "文案表定义", "场景绑定"
REF, UNUSED = "设计参照", "条件／待核"
SEPARATOR = re.compile(r"^[\s·•→←↑↓…—｜|%+\-./:0-9]+$")


def read(f):
    return f.read_text("utf-8-sig")


def data(f):
    return json.loads(read(f))


def ref(f):
    return f.relative_to(ROOT).as_posix() if f.is_relative_to(ROOT) else "../Starship-Interior/" + f.relative_to(ROOT.parent / "Starship-Interior").as_posix()


def decode(s):
    return re.sub(r'\\([nrt"\\])', lambda m: {"n":"\n","r":"\r","t":"\t"}.get(m[1], m[1]), s[1:-1])


def surface(name, fn, key=""):
    s = (key + " " + fn + " " + name.replace("Wayfarer", "")).lower()
    groups = [
        ("故障报告与启动", r"bugreport|modal\.report|startup|reportpanel|fatal"),
        ("存档与错误", r"save(store|error)|readonly|unsaved|save_failed"),
        ("驾驶舱仪表", r"instrument|\bpfd\b|\binst\."),
        ("设备终端", r"device|scre(en)?\.device|\bterminal\b"),
        ("空间标牌与货签", r"sign|label|surfaceart|cabinpresentation|cargoart"),
        ("日志与回执", r"journal|ledger|receipt|manifest|historypanel"),
        ("接单与运输", r"orders|transport|contract|suggestion|order(route|reason|panel)?\b"),
        ("贸易、加工与升级", r"trade|market|process|upgrade|sales|business|agricultur|industry|mining|economy|region"),
        ("维修与船员", r"engineer|repair|crew|coldchain|robot"),
        ("遭遇与自卫", r"encounter|^enc\."),
        ("交互与按键", r"interact|keybar|hud\.key|hint\b|hud\.prompt"),
        ("航行与导航", r"guide|approach|flight|stellar|transit|route|nav|orbit|quantum|surfaceport"),
        ("舱门与装卸", r"cargo|mechanism|airlock|ramp"),
        ("名称与地点", r"glossary|catalog|portname|world"),
        ("HUD 与菜单", r"hud|interface|pause|detail|modal|panel"),
        ("操作结果与状态", r"session|message|notice|gameplay|game(runtime)?|view")]
    for domain in (key, fn, s):
        for title, pattern in groups:
            if re.search(pattern, domain.lower()):
                return title
    return "通用与拼接"


# Specific decisions below are review proposals, never runtime replacements.
CASES = [
    ("先列本站可安排路线", "移到详情", "运输机会按地点分组就能表达顺序，收益口径留在金额旁。"),
    ("库存只代表当前时点", "拆到决策处", "行内留收益上限和接货限制，库存、费用、调船规则在相应报价或详情显示。"),
    ("本批成本 %d CR", "同屏择一", "有本港报价时让报价区拥有本港应收与利润。比价区保留成本和异港预计。"),
    ("地表港不收购。", "按条件显示", "玩家选地表目的地或查看不收购原因时显示。"),
    ("首件行情仅作参考", "拆到决策处", "区分首件与整批。农业预留、地表销售规则各归自己对应的决策。"),
    ("加工已受理：4 U", "缩短回执", "保留交付物、剩余航段与领取地。已成交的原料与费用进流水。"),
    ("已领取 · 工程配件", "同屏择一", "本地回执只说装船数量。同一动作只主动提示一次，流水保留。"),
    ("保存失败，交易未成交", "保留保护语义", "同屏就地显示结果及余额货物未变。可重试时指向真实可用的入口。"),
    ("保存失败，本次操作未生效", "保留保护语义", "玩家必须知道是否扣款或装货；同屏第二处只在第一处不可见时接替。"),
    ("轮机员等待材料授权", "保留", "需要玩家决策，值得中断。金额和操作入口归授权处。"),
    ("推力或转向即切回手动", "按条件显示", "首航详情保留操作规则；熟练航行时仪表只报当前模式。"),
    ("先转向 · 引导点在后方", "保留", "动作加短原因，适用于迷失方向时。"),
    ("领用免费 · 更换 120 CR", "保留", "两个动作计费不同，删掉其中一半会误导玩家。"),
    ("通道留空", "保留", "两个地点的实体安全标识各服务当地视线。"),
    ("已停泊 · 登船梯就位", "核对归属", "牌面提供固定地标；梯状态只由随机构更新的载体表达。"),
    ("故障率 {p0}% → {p1}%", "保留", "数值变化与生效时点直接影响升级选择。"),
    ("常温货物 · 无冷链风险", "按条件显示", "普通进港时不占驾驶主区。接冷货或查看货种兼容性时再显示。"),
    ("已启航", "检查提示时效", "离港回执限于离港时；若已进港，过期成功条应收起，日志可仍保留。"),
    ("可外运矿料 %d U", "保留", "石脊现场的真实出货量帮助玩家判断是否装货。"),
    ("矿业供需未启用", "核对回退", "内部系统名在港牌上突兀。仅在确实无业务时用港方口吻写当前状态。"),
    ("请等待装卸和搬运车返回完成", "缩短阻塞原因", "建议写“搬运车归位后可启航”；装卸与返程分阶段时显示当下瓶颈。"),
    ("泵芯已领取，实际使用时计费", "按决策保留", "领用和安装计费时点不同。费用归设备报价，回执只在容易误判扣款时补充。"),
    ("临时旁路已开启", "拆到决策处", "确认前展现限速、温度和品质后果。回执只报已启用；仪表持续显示限速与柜温。"),
    ("经营区间：上次结算后", "保留在账本", "主动查账需要期间、现金和利润口径，可分行对账；不搬到 HUD。"),
    ("已实现贸易利润", "保留财务口径", "利润、现金与未售成本含义不同。只在账本或相关交易处并列。"),
    ("{gross} · 服务费", "保留在账本", "玩家要能独立重算净收，每类扣项保留到对应流水。"),
    ("每次不同港到站", "移到生产明细", "常态先给可买量或缺料；周期、产出与预留的因果关系留在生产明细。"),
    ("冷链故障率 {chance}%", "按条件显示", "有冷链风险且需要接单或出航决策时给出真实风险。"),
    ("{temperature} °C　要求", "保留仪表读数", "实际柜温与目标范围是判断是否需要维修的依据。"),
    ("船头 → 驾驶舱", "保留在导览", "位置与次序能让玩家找到舱室。打开地图时保留，走路时无需常驻。"),
    ("{straight} · 量子航距", "保留在航线详情", "直线、量子段和剩余全程有不同口径。默认层只保留当前需要的那一种。"),
    ("W/S 推力 · A/D 转向", "保留在帮助", "首次或主动查键位时适合全表；已显示的操作面板仅留可用动作。"),
    ("正常", "按风险区分", "短状态适合设备；常态不要无故升为 HUD 横幅。"),
]


ROLE_REVIEW = {
    "故障报告与启动": "保留失败原因、处理入口或自愿发送边界；调试细节归可复制的报告。",
    "存档与错误": "先交代是否生效，再给真实可用的恢复操作。退出失败要能判断能否安全离开。",
    "驾驶舱仪表": "保留驾驶用读数、目标与模式；核对 HUD 是否又报了相同状态。",
    "设备终端": "按当前设备的状态、读数、可操作项判断；与当前操作无关的流程归维修详情。",
    "空间标牌与货签": "保留当地找路、辨认设备或货权所需文字；从正常视点检查是否与邻牌重复。",
    "日志与回执": "玩家主动追溯的时间、对象、金额与后果可保留；成功流水不必逐条弹窗。",
    "接单与运输": "保留起终点、货量、报酬口径和阻塞条件；重复规则可移到条款。",
    "贸易、加工与升级": "按报价前、确认前、成交后三种时刻分别读；数量、成本和生效时点有决策价值。",
    "维修与船员": "保留由谁处理、是否需要干预及风险；后台工序默认只进日志。",
    "遭遇与自卫": "威胁和需玩家作出的选择优先；未接入的战斗文案只作设计参照。",
    "交互与按键": "提示只对应眼前可执行的动作；已出现键帽时无需再写点击说明。",
    "航行与导航": "保留当前航段、必要修正与接管方式；常规动作说明只在首次或帮助显示。",
    "舱门与装卸": "保留暂停原因、剩余量或可离港条件；只在状态改变时更新回执。",
    "名称与地点": "专名、货名和空间地标可重复以帮助辨认；工程代号不得替代玩家熟悉的名称。",
    "HUD 与菜单": "当前目标与需要干预的变化优先；导航和设备的详细读数留在各自主界面。",
    "操作结果与状态": "仅在动作发生或玩家需要干预时呈现，保留谁做了什么和真实结果。",
    "通用与拼接": "随最终组成的句子审核，不孤立删单位、空缺或键位。"
}


def decision(text, state, area):
    if state == TECH:
        return "排除", "内部键、断言或工程诊断，不参与玩家文案删改。"
    if state in (OLD, HIDDEN, REF):
        return "仅追溯", "保留版本／设计关系，不作为现行同屏重复。"
    for needle, act, why in CASES:
        if (needle in text if needle != "正常" else text == needle):
            return act, why
    if re.search(r"保存失败|未生效|只读|不能覆盖|存档已保护|未成交|未扣款|未保存", text):
        return "保留保护语义", "区分成功与未生效；同一视野内集中到操作处。"
    if re.search(r"隐私|字体|许可证|未上传|不含存档", text):
        return "保留说明", "按需在报告或声明页展示。"
    if len(text) >= 38 or text.count("\n") > 1 or text.count("；") >= 2:
        return "审阅层级", "核对是否把多个决定塞进同一处。列表、日志或账单可保留长格式。"
    if state == UNUSED:
        return "核对可见性", "按条件或待定位的源字面串，确认入口再决定。"
    if SEPARATOR.match(text) or not text.strip():
        return "格式", "数值、单位或拼接符，随完整成句评审。"
    return "暂留", ROLE_REVIEW.get(area, ROLE_REVIEW["通用与拼接"])


def scan():
    rows, inputs, tech_counts = [], {}, collections.Counter()

    def track(f):
        inputs[ref(f)] = hashlib.sha256(f.read_bytes()).hexdigest()

    def add(f, loc, text, state, area, key=""):
        act, why = decision(text, state, area)
        rows.append([state, area, text, ref(f), str(loc), key, act, why])

    for f in sorted(PRIVATE.parent.rglob("*")):
        if f.suffix not in (".cpp", ".inl", ".h"): continue
        track(f)
        src = read(f)
        if DIAG.search(f.name):
            tech_counts[ref(f)] = sum(bool(HAN.search(m[0])) for m in LEX.finditer(src) if m[0].startswith('"'))
            continue
        if "InterfaceCopy" in f.name:
            for n, line in enumerate(src.splitlines(), 1):
                vals = [decode(m[0]) for m in LEX.finditer(line) if m[0].startswith('"')]
                if not vals: continue
                if len(vals) not in (2, 3): raise ValueError((f, n, vals))
                key, val = vals[0], vals[-1]
                owner = surface(f.name, "", key)
                if len(vals) == 3 and vals[1]: add(f, n, vals[1], OLD, owner, key)
                add(f, n, val, TABLE if val else HIDDEN, owner, key)
            continue
        starts = [0] + [m.end() for m in re.finditer("\n", src)]
        masked = LEX.sub(lambda m: re.sub(r"[^\n]", " ", m[0]), src)
        brace_stack, ends = [], {}
        for b in re.finditer(r"[{}]", masked):
            if b[0] == "{": brace_stack.append(b.start())
            elif brace_stack: ends[brace_stack.pop()] = b.start()
        spans = [(m.end()-1, ends[m.end()-1], m[1]) for m in FUNC.finditer(masked)
                 if m[1] not in ("if","for","while","switch","catch","else","AddSlot","OnClicked","Button","BindLambda") and m.end()-1 in ends]
        for m in LEX.finditer(src):
            if not m[0].startswith('"'): continue
            t = decode(m[0])
            if not t.strip(): continue
            n = bisect.bisect_right(starts, m.start())
            line = src[starts[n-1]:starts[n] if n<len(starts) else len(src)]
            before = src[starts[n-1]:m.start()]
            if before.lstrip().startswith("#include"): continue
            fn = next((s[2] for s in reversed(spans) if s[0]<m.start()<s[1]), "")
            owner = surface(f.name, fn)
            visible_en = re.search(r"\b(?:CR|Mk|FLIGHT|CARGO|SYSTEMS|POWER|TRANSIT|PILOT|CREW|HUD|ETA|AIRLOCK|DOCK|DC)\b|\b[mU](/s)?\b|°|[%→←↑↓—·]", t) or (t.isupper() and len(t)<=28)
            tech = ("Audit" in fn or "Commandlet" in fn or fn in ("StructureKey","Validate","ClearFoldSpace")
                    or (not HAN.search(t) and (t.startswith(("|","capsule sweep:","blocking actor","missing CPU")) or "|%" in t))
                    or re.search(r'\b(?:Check|UE_LOG|UE_LOGFMT|ensureMsgf)\s*\(', before)
                    or "WFPackageAudit::Requested()" in before or ('IsRunningCommandlet()' in before and '验证' in t)
                    or re.search(r"\bReportError=.*?测试报告路径",line) and '测试报告路径' in t)
            if tech:
                state = TECH
            elif HAN.search(t) or visible_en:
                state = CODE
            elif re.search(r"\s", t) and (t.isprintable() or "\n" in t):
                state = UNUSED
            else:
                state = TECH
            if not HAN.search(t) and (t.startswith(("/Game/","/Script/","Automation/")) or re.fullmatch(r"[0-9A-Fa-f]{6,64}", t)):
                state = TECH
            # Retain technical tokens as a searchable appendix: a short English
            # key can also double as a keycap. Do not count them as descriptions.
            add(f, f"{n}:{m.start()-starts[n-1]+1}", t, state, owner, fn)

    bindings = ROOT / "SourceData/runtime-cabin-bindings.json"
    bind = data(bindings)
    freight = read(PRIVATE / "WayfarerFreightArt.h")
    installed = dict(re.findall(r'TEXT\("(SIGN_\w+)"\),TEXT\("text_(part_\d+)"\)', freight))
    hidden = set(re.findall(r'text_(part_\d+)', freight))
    hidden.update(x.removeprefix("text_") for x in bind["hideAlways"])
    for s in bind["texts"]:
        if not s["key"].startswith("terminal_"): hidden.update(x.removeprefix("text_") for x in s["hide"])
    cabin = read(PRIVATE / "WayfarerCabinPresentation.cpp")
    for ids in re.findall(r'for\(const TCHAR\* Id:\{([^}]+)\}\)HiddenLabels', cabin):
        hidden.update(re.findall(r'text_(part_\d+)',ids))
    hidden.update(re.findall(r'text_(part_\d+)',read(PRIVATE / "WayfarerSigns226.inl")))
    hidden.update(re.findall(r'text_(wpart_\d+)',read(PRIVATE / "WayfarerHangarSigns.cpp")))
    for f in sorted((ROOT/"SourceData").rglob("ship.json")):
        track(f)
        for i,s in enumerate(data(f)["labels"]):
            add(f, f"/labels/{i}/text", s["text"], HIDDEN if s["id"] in hidden else SCENE, "空间标牌与货签", s["id"])
    def walk(x, pointer=""):
        if isinstance(x,dict):
            for k,v in x.items(): yield from walk(v,pointer+"/"+k)
        elif isinstance(x,list):
            for i,v in enumerate(x): yield from walk(v,pointer+"/"+str(i))
        elif isinstance(x,str): yield pointer,x
    for f in [bindings, ROOT/"SourceData/runtime-cargo-bindings.json", ROOT/"SourceData/RuntimeCabin/installed-models.json", ROOT/"SourceData/RuntimeCargo/installed-models.json", ROOT/"SourceData/GameplayIcons152/manifest.json", ROOT/"SourceData/FreightArt132/hud/tokens.json"]:
        track(f)
        for ptr, t in walk(data(f)):
            k=ptr.rsplit("/",1)[-1]
            if k in ("text","initial","fallback") or f.name=="tokens.json" and HAN.search(t):
                add(f,ptr,t,REF if f.name=="tokens.json" else OLD if k=="text" else UNUSED, "空间标牌与货签" if k!="fallback" and f.name!="tokens.json" else "HUD 与菜单",k)
    b3=ART/"staging-b3/data/signs-b3.json"
    track(b3)
    for i,s in enumerate(data(b3)["signs"]):
        lines=[r["text"] for r in s["layout"]["lines"] if r.get("text")]
        if not lines: continue
        mesh=ROOT/"Content/Wayfarer/Runtime/FreightArt132/Signs"/(s["name"]+".uasset")
        state = SCENE if installed.get(s["name"])==s["labelId"] and mesh.is_file() else REF
        add(b3,f"/signs/{i}/layout/lines","\n".join(lines),state,"空间标牌与货签",s["name"])
    # Combat concept copy is explicitly separate from the game's installed HUD.
    encounter=ART.parent/"ART-UI-04-encounter-guidance-v1/staging-p1/copy-table.csv"
    track(encounter)
    with encounter.open(encoding="utf-8-sig",newline="") as stream:
        reader=csv.DictReader(stream)
        for row in reader:
            if row["new"]: add(encounter,reader.line_num,row["new"],REF,"遭遇与自卫",row["id"])
    # Standalone export-class strings in UE binary packages, and serialized
    # wide text in the production map. Verification maps are not gameplay.
    packages=collections.Counter(); textures=[]; texture_sources={}; maps={}; other_text=[]
    images=collections.defaultdict(list)
    for base in (ROOT/"SourceData", ART/"staging-b1", ART.parent/"ART-FLIGHT-01-flight-visuals-v1/staging-p1",
                 ART.parent/"ART-GP-006-NPC-engineer-v1/staging-p1-r2/textures"):
        for png in sorted(base.rglob("*.png")): images[png.name.lower()].append(png)
    for f in sorted((ROOT/"Content").rglob("*")):
        if f.suffix not in (".uasset",".umap"): continue
        blob=f.read_bytes()
        classes=set(x.decode() for x in re.findall(rb"/Script/\w+\.(\w+)\x00",blob))
        main=next((x for x in ("World","StringTable","WidgetBlueprint","DataTable","DialogueWave","Texture2D","StaticMesh","SkeletalMesh","Font","MaterialInstanceConstant","Material","Skeleton","AnimSequence") if x in classes),"+".join(sorted(classes)) or "unknown")
        packages[main]+=1
        if main=="Texture2D":
            textures.append(ref(f))
            tag=re.search(rb'\[\{ "RelativeFilename"[^\x00]+?\}\s*\]',blob)
            if tag:
                imported=json.loads(tag[0])[0]
                name=Path(imported["RelativeFilename"]).name.lower()
                for png in images[name]:
                    if hashlib.md5(png.read_bytes()).hexdigest()==imported["FileMD5"].lower():
                        texture_sources[ref(f)]=ref(png)
                        break
        if main in ("DataTable","StringTable","WidgetBlueprint","DialogueWave","unknown"):other_text.append(ref(f))
        if f.suffix != ".umap":continue
        maps[ref(f)] = "主图" if f.stem=="WayfarerPlay" else "验证地图"
        if f.stem!="WayfarerPlay": continue
        track(f)
        for m in re.finditer(rb"(?=[\x00-\xff][\xf0-\xff]\xff\xff)",blob):
            a=m.start()+4;n=-struct.unpack_from("<i",blob,a-4)[0];b=a+n*2
            if not 2<=n<=4096 or b>len(blob) or blob[b-2:b]!=b"\0\0":continue
            try:t=blob[a:b-2].decode("utf-16-le")
            except UnicodeDecodeError:continue
            if HAN.search(t) and all(c.isprintable() or c in "\n\t\r" for c in t):
                add(f,"byte "+str(a),t,UNUSED,"场景内嵌","FString")
    historic=ART/"staging-b1/reports/string-inventory.json"
    track(historic)
    old=data(historic)["rows"]
    indexed={(Path(r[3]).name,r[2]) for r in rows}
    # The earlier inventory stored literal escapes. Include original source
    # location so a disappeared line can be distinguished from a missed string.
    retired=[(r["file"],r["line"],r["text"]) for r in old if (Path(r["file"]).name,decode('"'+r["text"]+'"')) not in indexed and (Path(r["file"]).name,r["text"]) not in indexed]
    return dict(columns=["状态","界面／归属","原文","文件","行:列／JSON路径","稳定ID／函数","建议","理由"],rows=rows,
                inputs=inputs,diagnosticFiles=tech_counts,assetClasses=packages,pixelTextures=textures,textureSources=texture_sources,maps=maps,
                otherTextPackages=other_text,historicalOccurrences=len(old),historicalNotInCurrentFile=retired)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--verify",action="store_true",help="Rebuild and compare without writing")
    args=parser.parse_args()
    inventory=scan()
    payload=json.dumps(inventory,ensure_ascii=False,separators=(",",":"))
    shell=read(Path(__file__).with_name("index-template.html"))
    book=shell.replace("/*INVENTORY*/null",payload.replace("<","\\u003c"))
    outputs={"全文索引.html":book}
    if args.verify:
        for name,s in outputs.items():
            if read(OUT/name)!=s: raise SystemExit("索引与重建结果不同："+name)
    else:
        OUT.mkdir(parents=True,exist_ok=True)
        for name,s in outputs.items(): (OUT/name).write_text(s,encoding="utf-8",newline="\n")
    print(" | ".join(f"{k} {v}" for k,v in collections.Counter(r[0] for r in inventory["rows"]).items()))
    print("资产",inventory["assetClasses"],"历史回查",len(inventory["historicalNotInCurrentFile"]),"/",inventory["historicalOccurrences"])


if __name__=="__main__":
    main()
