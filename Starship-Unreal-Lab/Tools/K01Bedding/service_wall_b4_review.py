"""Publish the matched raw B3/B4 client frames and three views of the actual geometry."""
import json
import os
from pathlib import Path

from PIL import Image
from service_wall_review import card, digest


WALL = Path(__file__).resolve().parents[2]/"Automation/Evidence/K01BeddingStudy/living-service-wall-b"
B3 = WALL/"b3-long-sweep"
OUT = WALL/"b4-continuous-liner/r1-clock-fit"
REVIEW = OUT/"review"


def read(path):
    return json.loads(path.read_bytes())


def record(path):
    return {"path":Path(os.path.relpath(path,REVIEW)).as_posix(),"sha256":digest(path)}


def main():
    REVIEW.mkdir(exist_ok=True)
    pairs = {}
    for view, filename, old, label in (
        ("galley","galley.png",B3/"shipping/galley/720","厨房通道"),
        ("oblique","bend-oblique.png",B3/"shipping/oblique/after/720","水槽旁斜看"),
    ):
        paths = [old/filename, OUT/"shipping"/view/"720"/filename]
        samples = []
        for path in paths:
            receipt = read(path.parent/"captures.json")
            assert digest(path) == receipt["images"][filename]
            sample = next(s for s in receipt["samples"] if s["file"] == filename)
            samples.append({k:sample[k] for k in ("cameraLocal","rotation","targetLocal","fov") if k in sample})
        assert samples[0] == samples[1]
        images = [Image.open(p).convert("RGB") for p in paths]
        assert all(image.size==(1280,720) for image in images)
        card(images, [f"B3　｜　{label}",f"B4　｜　{label}"],1280,9).save(
            REVIEW/(view+"-before-after.jpg"),quality=95,subsampling=0)
        pairs[view] = {"originals":[record(p) for p in paths], "camera":samples[0]}
    models = [OUT/"clay"/(s+".png") for s in ("wall-and-shoe","formed-liner","clock-return")]
    card([Image.open(p).convert("RGB") for p in models],
         ["安装状态　｜　从水槽板缝接到时钟底座","拆件　｜　同一视角，左右两头仍是整片板幅",
          "斜侧　｜　折边在原时钟底座收口"],1050,6).save(REVIEW/"grey-assembly.jpg",quality=95,subsampling=0)
    geometry = read(OUT/"geometry.json")
    fmt = {"status":"isolated ordinary Shipping","installed":False,
           "baseline":"B3 under the same mounted kitchen, bed, materials and lights",
           "pairs":pairs,"modelViews":[record(p) for p in models],
           "geometry":geometry["geometry"],"changedPart":geometry["assets"]["part_00198"]["asset"],
           "reimport":record(OUT/"native-reopen.json"),"overlay":record(OUT/"bundle/files.json")}
    (REVIEW/"review.json").write_text(json.dumps(fmt,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (REVIEW/"实拍审阅.md").write_text(
        "# 红隼厨房防溅背板 B4\n\n"
        "B3 的浅色背板在龙头右侧有一条独立的竖边。下边跟随设备带抬起，"
        "上边却停在原来的高度，所以浅面在途中截断。\n\n"
        "B4 把第三块板的上下口分别成形，带着整片浅色面向右延长 75.02 cm，"
        "在原时钟底座接住。上沿沿全段逐渐升高，在钟旁水平收口。"
        "板面全程至少宽 27.3 cm，端头与底座侧面相距 0.3 mm。"
        "两张 720p 实拍里，右端的独立竖条已经消失。斜看仍可辨认设备带原来的深色边缘，"
        "时钟前的一道细缝和舱壁模数缝对齐。\n\n"
        "[厨房通道前后](galley-before-after.jpg) · [斜侧前后](oblique-before-after.jpg) · "
        "[装配、拆件与钟座收口灰模](grey-assembly.jpg)\n\n"
        "一件私有网格叠装在 B3 隔离客户端上。改前原图取自 B3，"
        "改后用相同的观察程序补拍两个原机位。\n\n"
        "[两组原图和 SHA](review.json) · [可编辑装配](../K01-Living-Service-Wall-B4.blend) · "
        "[单件 FBX](../fbx/batch_001_part_00198.fbx)\n",
        encoding="utf-8")


if __name__ == "__main__":
    main()
