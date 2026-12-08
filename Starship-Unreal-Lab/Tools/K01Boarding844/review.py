"""Compare the two ordinary-client captures at their original pixel coordinates."""
import json
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import review as plate
from Workflow.shared_markdown import insert_before

out=plate.EVIDENCE/HERE.name
plate.OUT=out/"review"
old=plate.NEW
new=out/"shipping/after/1080"
file="haven-glass.png"
door=(744,425,1064,692)
oblique=(740,559,1470,930)
plate.board("door-compare.jpg",[
    ("设计原图",plate.original(plate.REFERENCE).crop((656,373,918,592))),
    ("MAIN843 · 改前实拍",plate.original(old/file).crop(door)),
    ("MAIN844 · 改后实拍",plate.original(new/file).crop(door))],(320,267),3)
plate.board("roof-compare.jpg",[(label,plate.original(p/"roof-service.png").crop(oblique))
            for label,p in [("MAIN843 · 高位斜看",old),("MAIN844 · 高位斜看",new)]],(535,272),2)
plate.board("boarding-whole.jpg",[(label,plate.original(p/file))
            for label,p in [("改前 · MAIN843",old),("改后 · MAIN844",new)]],(800,450),2)
plate.board("clay-views.jpg",[(text+" · "+caption,plate.original(plate.OUT/(side+"-"+kind+".png")))
            for side,text in [("boarding","登船侧"),("fore","前斜")]
            for kind,caption in [("assembly","与船壳装配"),("parts","门框及三片内衬")]],(484,255),2)
inputs=plate.read(HERE/"model/manifest.json")
prev,now=[plate.read(p/"captures.json") for p in (old,new)]
mount=Path(plate.read(out/"selected-assets.json")["directory"])
check=dict(geometryCm=inputs["sideProudCm"],reopenedMeshes=plate.read(mount/"reopen.json"),
           before=str(old),after=str(new),clientSHA256=now["clientSha256"],
           doorCrop=door,roofCrop=oblique,
           images={v:dict(before=prev["images"][v],after=now["images"][v])
                   for v in now["images"]},installedOnDesktop=plate.read(out/"playable.json")["installedOnDesktop"])
(plate.OUT/"acceptance.json").write_text(json.dumps(check,indent=2),encoding="utf8")
insert_before(plate.EVIDENCE/"K01HullShellStudy/zone-plan-main831/分区与验收.md","## 图源",
              "**10 登船门框贴合舷板 · MAIN844 隔离实拍。** 门框随侧壁和门楣折面收回，三片门洞内衬同步缩短。"
              "距地板 110 cm、两侧距门中线 133 cm 的位置，改前突出 52.4 / 50.4 cm，改后 2.8 / 2.5 cm。"
              "复用 MAIN843 基线，同一客户端、机位、曝光补拍登船侧和高位斜视。"
              "当前为隔离候选，待玩家审阅。[设计图与实拍](../../K01Boarding844/review/door-compare.jpg) · "
              "[斜视实拍](../../K01Boarding844/review/roof-compare.jpg) · "
              "[多角度灰模](../../K01Boarding844/review/clay-views.jpg)",
              identity="10 登船门框贴合舷板 · MAIN844")
