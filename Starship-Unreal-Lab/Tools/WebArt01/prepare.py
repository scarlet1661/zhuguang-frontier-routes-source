"""Prepare a small, self-contained school-Claude input; no game execution."""
from pathlib import Path
import hashlib
import json
import shutil
import zipfile
from PIL import Image, ImageDraw, ImageFont

LAB = Path(__file__).resolve().parents[2]
GAME = LAB.parent
ART = GAME / "Starship-Interior/artifacts/gameplay-art"
DEST = ART / "ART-WEB-01-service-icons-v1/brief-v1"
EVIDENCE = LAB / "Automation/Evidence/WebArt01"
OUT = GAME / "交付包/学校Claude-靠港图标任务01.zip"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    source_dir = LAB / "Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private"
    raw = (source_dir / "WayfarerWorkbench298.inl").read_text(encoding="utf-8")
    specifications = [
        ("market", "交易", "商品买卖", "货物与双向交换的关系；不要只画一个箱子，否则容易与补给混淆。"),
        ("orders", "委托", "查看和承接运输委托", "单据或签约关系，轮廓要与记录收支的账本不同；不放完成勾。"),
        ("upgrades", "升级", "改良当前飞船的配置和专长", "同一设备或模块的改良；不能只用与船坞完全相同的扳手。"),
        ("crew", "船员", "雇佣和管理轮机员", "清楚的人形/岗位意象；避免聊天气泡或战斗头盔。"),
        ("ledger", "账本", "查看收支和历史流水", "记账册/分栏记录；不使用货币字符、数字或微小文字。"),
        ("supply", "补给", "购买舰用维修备件等补给", "补给容器/备件柜意象，与交易双箭头及货物种类标志区别。"),
        ("yard", "船坞", "港修、建造和管理船队的入口", "船体被坞架托住的整体；不借用玩家飞船商标，不加医疗十字。"),
        ("factory", "委托加工", "原料加工和组件制造", "设备加工物料的关系，与更改船舶配置的升级图区分。"),
        ("relay_project", "中继恢复", "恢复既有中继设施", "中继天线/断开的连接需恢复的含义；不要画状态勾或当前航点。"),
    ]
    icons = []
    for key, label, meaning, direction in specifications:
        assert f'{{TEXT("{key}"),TEXT("{label}")}}' in raw, (key, label)
        icons.append({"id": "svc_" + key, "label": label, "priority": "main", "uiTarget": "dock:" + key, "meaning": meaning, "designDirection": direction})
    for key, label, meaning, direction in [
        ("build", "建造", "委托建造新船", "单船框架或装配结构；与已可用飞船的船队图不同。"),
        ("fleet", "船队", "查看已拥有的飞船和代运", "两艘简化飞船的组合；不要做船员群像。"),
    ]:
        shipyard = (source_dir / "WayfarerShipyard463.inl").read_text(encoding="utf-8")
        assert f'{{TEXT("{key}"),TEXT("{label}")}}' in shipyard
        icons.append({"id": "svc_" + key, "label": label, "priority": "backup", "uiTarget": "yard:tab:" + key, "meaning": meaning, "designDirection": direction})
    task = {"task": "WEB-ART-01", "edition": 1, "intent": "complete reusable icon assets; not a UI redesign or installation", "exportSizes": [16,24,32,48,64], "masterViewBox": [0,0,64,64], "maxVisualAttempts": 2, "icons": icons,
        "palette": {"Text": "#E9EFED", "Secondary": "#A7B6B8", "Disabled": "#56686C", "Amber": "#FFB547", "OnAmber": "#231705", "Good": "#5FD3C3", "Rule": "#2A393E", "PanelStart": "#131C1F", "PanelEnd": "#0C1315", "SelectedFill": "#252622"},
        "statePreview": {"normal": {"tint":"#A7B6B8", "background":"#131C1F"}, "selected":{"tint":"#E9EFED","background":"#252622","existingIndicator":"amber left edge; not part of PNG"}, "disabled":{"tint":"#56686C","background":"#131C1F"}},
        "plannedIntegration": {"status":"candidate only", "logicalSlotSize":24, "physicalChecksPx":[16,24], "textRetained":True, "stateOwnedBy":"existing Slate row", "gameplayEnabled":False, "installed":False, "unrealVerified":False, "gpuVerified":False}}
    write_json(DEST / "task.json", task)
    example = {"task":"WEB-ART-01", "installed":False,"unrealVerified":False,"gpuVerified":False,"icons":[{"id":icons[0]["id"],"label":icons[0]["label"],"uiTarget":icons[0]["uiTarget"],"source":"source/svg/svc_market.svg", "textures":{str(s):f"textures/{s}/svc_market.png" for s in task["exportSizes"]}, "tintable":True, "alpha":"straight", "notes":""}]}
    write_json(DEST / "bindings.example.json", example)
    schema = {"$schema":"https://json-schema.org/draft/2020-12/schema", "title":"WEB-ART-01 bindings", "type":"object", "required":["task","installed","unrealVerified","gpuVerified","icons"], "properties":{"task":{"const":"WEB-ART-01"}, **{k:{"const":False} for k in ("installed","unrealVerified","gpuVerified")}, "icons":{"type":"array","minItems":9,"maxItems":11,"items":{"type":"object","required":["id","label","uiTarget","source","textures","tintable","alpha"],"properties":{"id":{"enum":[i["id"] for i in icons]},"label":{"type":"string"},"uiTarget":{"type":"string"},"source":{"type":"string"},"textures":{"type":"object","required":[str(s) for s in task["exportSizes"]],"additionalProperties":{"type":"string"}},"tintable":{"const":True},"alpha":{"const":"straight"},"notes":{"type":"string"}}}}}}
    write_json(DEST / "delivery.schema.json", schema)

    inputs = []
    def copy(source, target, role, expected=None):
        digest = sha(source)
        if expected:
            assert digest == expected, str(source)
        output = DEST / target
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, output)
        inputs.append({"path":target,"sha256":digest,"source":source.relative_to(GAME).as_posix(),"role":role})

    receipt_file = LAB / "Automation/Evidence/Haul507/originals-for-claude.json"
    receipt = json.loads(receipt_file.read_text(encoding="utf-8-sig"))
    for height in (720,1080):
        image = next(i for i in receipt["images"] if i["height"] == height and i["state"] == "haul-dispatch-quote")
        copy(Path(image["path"]),f"references/gameplay/workbench-{height}.png","historical ordinary-client capture, synthetic test save; no new capture",image["sha256"])
    copy(LAB / "Docs/文案评审/玩家界面文案必读.md", "references/玩家界面文案必读.md", "current copy rules")
    copy(ART / "ART-UI-04-encounter-guidance-v1/staging-p1/source/svg/icons/enc_intent_defend.svg", "references/existing/enc_intent_defend.svg", "already delivered shield; white-alpha convention only, do not redesign")
    copy(ART / "ART-UI-15-destination-overview-v1/staging-p0/marks/place-marks.svg", "references/existing/place-marks.svg", "existing place glyphs; outside this batch")
    copy(ART / "ART-UI-19-navigation-map-v1/staging-p0/marks/state-marks.svg", "references/existing/state-marks.svg", "existing navigation state glyphs; outside this batch")

    excerpts = []
    for filename, first, last in [("WayfarerWorkbench298.inl",137,150),("WayfarerWorkbench298.inl",1077,1101),("WayfarerShipyard463.inl",1,13),("WayfarerWorkbenchColors.h",7,33)]:
        source = source_dir / filename
        lines = source.read_text(encoding="utf-8").splitlines()
        excerpt = f"{filename}:{first}-{last}\nSHA256 {sha(source)}\n" + "\n".join(f"{i+1}: {lines[i]}" for i in range(first-1,last)) + "\n"
        target = f"references/source/{source.stem}-{first}-{last}.txt"
        (DEST / target).parent.mkdir(parents=True, exist_ok=True)
        (DEST / target).write_text(excerpt, encoding="utf-8")
        excerpts.append({"path":target,"source":source.relative_to(GAME).as_posix(),"sourceSha256":sha(source),"lines":[first,last]})

    context = """# 工作台的既有界面与本次图标位置

两张 workbench 图是 MAIN507 的真实 Shipping 图，独立合成测试档；保留原始字节与 SHA。它们提供版式、配色、文字密度参照，不代表所有港口都有图中服务，也不要求照抄这些金额。当前名称/入口由 source/ 摘录核对。

- 现装靠港左栏：交易、委托、升级、船员、账本、补给、船坞；委托加工和中继恢复按已有条件出现。不要画新服务、改排序或重定快捷键。
- 船坞里另有维修、建造、船队；本次只补建造与船队为备用，不重复画维修图标。
- 现装 BenchButton 内容是文字，没有此批图形。拟接入位置是每行文字左侧一个 24×24 Slate 逻辑单位的装饰槽；这是待接入建议，不是已安装接口。按 1080 基准缩到 720 后约 16 像素，所以 16 像素必须可读。保持文字、行高、选中边和点击语义。
- 这个任务制作图形本身，不要求提交 C++ 或改 BenchButton。现有文字和快捷键不烘焙到图标。将来接入仍需工程验证实际余量；本批图标也能独立用在服务信息中。
- 默认 Secondary #A7B6B8；选中 Text #E9EFED；禁用 #56686C。选中强调属于原有琥珀边，图标本体不包边。白色源可以统一着色，不出三套彩色 PNG。
- 已有图形检查：现有货签、导航状态、地点标记、维修图标和自卫盾形已有用途，本轮都不重做。对现有专用 icons/marks 路径与当前 F2 源码的检查，未发现本次 9 枚功能导航图标；这不是宣称仓库所有嵌入式图形都已穷尽审计。
- 允许你为板上中文标签使用环境已有字体。图标 SVG 和 PNG 本身不能依赖字体；不要将系统字体或别的游戏资源打包。

预览板重点对比：交易/补给、委托/账本、升级/委托加工/船坞、船员/船队。先遮住文字看轮廓，再对照名称。这是作者视觉自检，不是已经完成玩家标定。
"""
    (DEST / "references/ui-context.md").write_text(context, encoding="utf-8")
    write_json(DEST / "inputs.json", {"task":"WEB-ART-01","madeAtLocalDate":"2026-11-16","inputs":inputs,"excerpts":excerpts,"receipt":{"source":receipt_file.relative_to(GAME).as_posix(),"sha256":sha(receipt_file)},"privacy":"only selected project source excerpts, art rules, original project glyphs and synthetic-test screenshots; no saves, credentials, commercial model references or fonts included"})

    # A reference-only board is useful to the user; it is not an asset or new game capture.
    board = Image.new("RGB", (1100,760), "#0c1315")
    draw = ImageDraw.Draw(board)
    font_path = Path("C:/Windows/Fonts/msyh.ttc")
    font = ImageFont.truetype(str(font_path), 22)
    small = ImageFont.truetype(str(font_path), 18)
    draw.text((28,20), "WEB-ART-01  学校 Claude 独立制作批次",font=font,fill="#e9efed")
    draw.text((28,58), "9 枚主图标 + 2 枚备用 · SVG / 透明 PNG / 小尺寸对照板",font=small,fill="#a7b6b8")
    with Image.open(DEST / "references/gameplay/workbench-720.png") as capture:
        preview=capture.convert("RGB");preview.thumbnail((760,428),Image.Resampling.LANCZOS)
        board.paste(preview,(28,110))
    draw.text((28,550), "历史游戏实拍：MAIN507，独立测试档。不是新图标接入效果。",font=small,fill="#a7b6b8")
    for index, icon in enumerate(icons):
        color="#e9efed" if icon["priority"]=="main" else "#ffb547"
        draw.text((815,110+index*38), icon["label"]+ ("（备用）" if icon["priority"]=="backup" else ""),font=small,fill=color)
    draw.text((28,610), "固定边界",font=font,fill="#ffb547")
    for index,line in enumerate(["保留原文字、键位和状态；图标辅助识别，不增加说明。", "先看 16 / 24 像素轮廓；只做一套统一风格，不做三套方案。", "不需 Unreal / Blender / 插件；本机开发目标保持暂停。"]):
        draw.text((28,650+index*30),line,font=small,fill="#e9efed")
    EVIDENCE.mkdir(parents=True,exist_ok=True)
    board.save(EVIDENCE / "input-overview.png")

    # Freeze input list and create a single-folder archive. Do not embed local absolute paths.
    files = sorted(p for p in DEST.rglob("*") if p.is_file() and p.name != "SHA256SUMS.txt" and "__pycache__" not in p.parts)
    (DEST / "SHA256SUMS.txt").write_text("".join(f"{sha(p)}  {p.relative_to(DEST).as_posix()}\n" for p in files),encoding="utf-8")
    files.append(DEST / "SHA256SUMS.txt")
    OUT.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(OUT,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for path in files:
            archive.write(path,"WEB-ART-01/"+path.relative_to(DEST).as_posix())
    with zipfile.ZipFile(OUT) as archive:
        assert archive.testzip() is None
        for path in files:
            assert archive.read("WEB-ART-01/"+path.relative_to(DEST).as_posix()) == path.read_bytes()
        assert all(not n.startswith(("/","\\")) and ".." not in Path(n).parts for n in archive.namelist())
    result={"task":"WEB-ART-01","zip":str(OUT),"zipSha256":sha(OUT),"bytes":OUT.stat().st_size,"fileCount":len(files),"verifiedInputCopies":len(inputs),"sourceExcerpts":len(excerpts),"crcAndByteComparison":"passed","mainIcons":9,"backupIcons":2,"gameExecuted":False,"uploaded":False}
    write_json(EVIDENCE / "input-check.json",result)
    print(json.dumps(result,ensure_ascii=False))


if __name__ == "__main__":
    main()
