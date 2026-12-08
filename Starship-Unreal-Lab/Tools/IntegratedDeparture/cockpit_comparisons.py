"""Make same-view cockpit inspection sheets from signed ordinary-client captures."""
from pathlib import Path
import hashlib
import json
import sys

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/"Tools/K01HelmIntegration/craft"))
from compare_r8 import board,frame

evidence=LAB/"Automation/Evidence/K01HelmIntegration"
root=evidence/("craft-r10" if "--r10" in sys.argv else "craft-r9")
baseline=json.loads((evidence/"craft-r9/before.json").read_bytes())
after=root/"shipping/helm/haven/1080"
shots=json.loads((after/"installation.json").read_bytes())
target=root/"comparisons"
target.mkdir(exist_ok=True)


def pair(label,name,crop=None):
    key=name+"-clean.png"
    originals=baseline[key]
    a=Path(originals["path"])
    b=after/key
    for f,h in ((a,originals["sha256"]),(b,shots["views"][key])):
        if hashlib.sha256(f.read_bytes()).hexdigest()!=h:
            raise ValueError(f"Capture changed: {f}")
    before,now=frame(a),frame(b)
    if crop:
        before,now=before.crop(crop),now.crop(crop)
    return label,before,now


board(target/"01-cockpit.jpg","红隼 · 启明港驾驶舱",
      [pair("坐在驾驶座 · 四块实时屏及左右操纵台","pilot-workspace"),
       pair("从入口看驾驶椅、侧台和前窗","walk-in")],850)
board(target/"02-hands-and-glass.jpg","操纵台与风挡",
      [pair("左手工作区","port-hand"),pair("右手工作区","starboard-hand"),
       pair("仪表上方的除雾口与风挡脚座","demist-service")],720)
board(target/"03-rear-and-roof.jpg","转身看座椅和入口",
      [pair("后隔框与门侧壁","rear-bulkhead"),pair("座轨落地处","seat-track"),
       pair("仰看门内顶衬及照明","entry-headliner")],720)
board(target/"04-footwell.jpg","从台面到地板",
      [pair("左膝旁的风口、检修框和踢脚","port-knee-sill"),
       pair("两片脚蹬、脚跟滑板和中央检修盖","heels")],800)
if "--r10" in sys.argv:
    folder=evidence/"rear-filter"
    def filter_frame(version):
        source=folder/version/"haven/1080"
        path=source/"rear-filter-clean.png"
        receipt=json.loads((source/"installation.json").read_bytes())
        if receipt["views"][path.name]!=hashlib.sha256(path.read_bytes()).hexdigest():
            raise ValueError(str(path))
        return frame(path)
    board(target/"05-seat-and-filter.jpg","座椅正面与后隔框两侧",
          [pair("从驾驶台回望头枕和靠背","seat-back"),
           ("从驾驶区看后隔框回风侧",filter_frame("before"),filter_frame("r10")),
           pair("检修盖、图袋和靠过道一侧的扶手","rear-bulkhead")],800)
    board(target/"06-close-inspection.jpg","原画幅局部 · 两列同一裁切",
          [pair("图袋旁扶手 · 两端固定与握段","rear-bulkhead",(1450,118,1915,660)),
           pair("头枕 · 表皮、包边及颈部支承","seat-back",(560,395,1360,829)),
           pair("脚跟金属托与中央检修盖边缘","heels",(525,725,1325,1080))],560)
