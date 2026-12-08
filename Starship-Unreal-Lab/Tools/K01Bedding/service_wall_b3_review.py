"""Assemble the two actual client pairs and neutral assembly views without image edits."""
from pathlib import Path
import json
import os
import sys

from PIL import Image

from service_wall_review import card, digest

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT/"Automation/Evidence/K01BeddingStudy/living-service-wall-b"
OUT = BASE/"b3-long-sweep"
REVIEW = OUT/"review"


def original_pair(name, paths, labels):
    imgs = [Image.open(p).convert("RGB") for p in paths]
    assert all(im.size == (1280,720) for im in imgs)
    assert digest(paths[0]) != digest(paths[1])
    card(imgs, labels, 1280, 9).save(REVIEW/(name+".jpg"), quality=95, subsampling=0)
    return [{"path":Path(os.path.relpath(p,REVIEW)).as_posix(), "sha256":digest(p)} for p in paths]


def build(oblique_before, oblique_after):
    REVIEW.mkdir(exist_ok=True)
    pairs = {}
    pairs["galley"] = original_pair("galley-before-after",
      [BASE/"shipping/galley/after-r2/720/galley.png",OUT/"shipping/galley/720/galley.png"],
      ["B 原版　｜　厨房通道", "B3　｜　同机位"])
    pairs["oblique"] = original_pair("oblique-before-after",[oblique_before,oblique_after],
      ["B 原版　｜　斜看水槽与床头之间的过渡", "B3　｜　同机位"])
    grey_models()
    geometry = json.loads((OUT/"geometry.json").read_bytes())
    rel = lambda p: Path(os.path.relpath(p, REVIEW)).as_posix()
    receipt = {"status":"isolated Shipping", "installed":False, "resolution":[1280,720],
               "baseline":"MAIN786 with the unchanged R2 living-area furniture and wall",
               "pairs":pairs, "geometry":rel(OUT/"geometry.json"), "curve":geometry["curve"],
               "clearances":geometry["clearances"],
               "fullModel":rel(OUT/"K01-Living-Service-Wall-B3.blend"),
               "nativeReopen":rel(OUT/"native-reopen.json"), "bundle":rel(OUT/"bundle/files.json"),
               "mounted":rel(OUT/"mounted/files.json")}
    (REVIEW/"review.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (REVIEW/"实拍审阅.md").write_text(
        "# 红隼厨房与床头设备带 B3\n\n"
        "从厨房看，下折边在龙头后方逐渐抬起，贴着最右一扇防溅板的下角经过，"
        "到床头时钟位置已经收平。斜视实拍中，防溅板端部留有一道短接缝，"
        "金属回边在那里略亮。接缝两边的轮廓连续。\n\n"
        "R2 的抬升区为 47 cm，B3 用 166 cm 完成同样的 43.6 cm 高差，最大坡角约 26.2°。"
        "第三块防溅板的下沿和端部回边随曲线成形，抬升段的黑色折边也薄了一些。"
        "保留原来的时钟、床头灯、检修口字样、柜台、龙头和卧铺。\n\n"
        "[厨房通道前后实拍](galley-before-after.jpg) · [斜侧近景前后实拍](oblique-before-after.jpg) · "
        "[同机位灰模前后](grey-before-after.jpg) · [多角度灰模](wall-grey-angles.jpg)\n\n"
        "两幅前后对照均为 1280 × 720 普通客户端实拍。厨房通道的改前画面复用 R2，"
        "斜侧近景沿用厨房站位并转向收边，改前、改后使用同一观察程序。"
        "B3 为 R2 之上的六件私有增量，目前只在隔离客户端验收。\n\n"
        "[面数、机位和原图 SHA](review.json) · [可编辑模型](../K01-Living-Service-Wall-B3.blend)\n",
        encoding="utf-8")


def grey_models():
    REVIEW.mkdir(exist_ok=True)
    greys = [Image.open(OUT/"clay"/(n+".png")) for n in ("both-bays","sweep-from-bed","sheet-return")]
    card(greys,["整体模型　｜　厨房和卧铺", "斜视　｜　水槽至床头",
                "近景　｜　末块防溅板与下沿"], 1000, 6).save(
                    REVIEW/"wall-grey-angles.jpg",quality=94,subsampling=0)
    side = [Image.open(OUT/n/"sweep-from-bed.png") for n in ("clay-before", "clay")]
    card(side,["B 原版模型　｜　同一斜视","B3 模型　｜　同一斜视"], 1100, 6).save(
        REVIEW/"grey-before-after.jpg",quality=94,subsampling=0)


if __name__ == "__main__":
    if sys.argv[1:] == ["grey"]:
        grey_models()
    else:
        build(*(Path(p).resolve() for p in sys.argv[1:]))
