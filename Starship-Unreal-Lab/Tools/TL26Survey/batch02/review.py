"""Assemble direct links to unmarked ordinary-client captures and their run records."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from scope import OUT, read, write, sha

STATES=("before","after");HEIGHTS=(720,1080)
LABELS={"pilot-starboard":"驾驶座右看采样区","pass-prep":"准备间看传递窗","pass-lab":"分析台看传递窗","service-stowed":"平台看收回探头",
        "B2_04_prep_work_mat":"准备间工作面","B2_08_duty_approach_mat":"值班位入口","B2_12_whole_rear_mat":"船尾外观",
        "B2_03_pass_prep_mat":"准备间看传递窗","B2_06_archive_near_mat":"归档架","B2_03_pass_lab_mat":"分析台侧的传递窗",
        "B2_10_platform_below_mat":"平台下方","B2_12_stern_near_mat":"船尾散热与喷口","B2_07_pilot_right_hand_mat":"驾驶员右手侧"}
def textfont(size):
    return ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",size)
def board(names,filename,legend,width):
    head=46;rh=width*9//16
    out=Image.new("RGB",(width*2,head+len(names)*(rh+28)),(22,27,32))
    draw=ImageDraw.Draw(out)
    for i,txt in enumerate(("改前（P0＋P1）","改后（三组合并）")):
        draw.text((width*i+12,10),txt,font=textfont(20),fill=(245,245,245))
    for row,key in enumerate(names):
        top=head+row*(rh+28)
        for i,state in enumerate(STATES):
            img=Image.open(OUT/"shipping"/state/"1080"/(key+".png")).convert("RGB")
            out.paste(img.resize((width,rh),Image.Resampling.LANCZOS),(width*i,top))
        draw.text((12,top+rh+3),legend.get(key,key),font=textfont(16),fill=(230,230,230))
    out.save(OUT/filename)
def run():
    refs=read(OUT/"camera-index.json")["views"]
    plans=[read(OUT/state/"inspection-plan.json") for state in STATES]
    assert plans[0]["shots"]==plans[1]["shots"] and plans[0]["inspectionLightScale"]==plans[1]["inspectionLightScale"]
    run=read(OUT/"shipping/after/720/tl26-run.json")
    assert run["shipCollisionBoxes"]==run["submittedBoxCount"]==85
    assert {x["wall"] for x in run["samplePassages"]}=={"bulkhead_prep","prep_forward_wall"}
    for row in run["samplePassages"]:
        assert not row["submittedHit"] and not row["candidateHit"] and row["solidControlHit"].startswith(row["wall"]),row
    assert run["drivenMechanisms"]==18 and run["matrixReadbackMaxError"]<.005
    files={};rows=[];groups={};clarity={}
    for state in STATES:
        for h in HEIGHTS:
            loc=OUT/"shipping"/state/str(h); rec=read(loc/"capture.json")
            assert len(rec["images"])==len(refs)
            for n,v in rec["images"].items(): files[(loc/n).relative_to(OUT).as_posix()]=v["sha256"]
    for s in plans[0]["shots"]:
        key=s["name"]; group=refs[key]; whole=any(v["kind"]=="player" for v in group)
        links=[("改前" if st=="before" else "改后")+str(h) for st in STATES for h in HEIGHTS]
        paths=[f"shipping/{st}/{h}/{key}.png" for st in STATES for h in HEIGHTS]
        assert all(p in files for p in paths)
        if whole:
            a,b=(np.asarray(Image.open(OUT/p).convert("RGB"),dtype=np.int16) for p in (paths[0],paths[2]))
            deltas=np.max(np.abs(a-b),axis=2)
            clarity[key]=dict(fractionChangedBy16=float((deltas>16).mean()),beforeStd=float(a.std()),afterStd=float(b.std()))
        title=LABELS.get(key,key);item=f"| {title} | "+' | '.join(f'[{l}]({p})' for l,p in zip(links,paths))+' |'
        groups.setdefault("原机位与整船" if whole else "部件眼点在整船中的实际画面",[]).append(item)
    for g,items in groups.items():
        rows+=["","## "+g,"","| 机位 | 改前 720p | 改前 1080p | 改后 720p | 改后 1080p |","|---|---|---|---|---|"]+items
    doc=["# 听澜 TL26-BATCH-02 普通客户端原图","",
         f"共 {len(refs)} 组独立机位和机构姿态，{len(files)} 张无标注原图。每对使用相同眼点、视线、水平视场、灯光与曝光设置。四个 P0 机位使用 76°，其他机位按作者记录。用部件眼点拍整船时，相邻结构可能挡住该部件。",
         "","[尺寸与机构实测](acceptance.json) · [逐图 SHA-256](originals.json) · [机位与来源](camera-index.json)"]
    (OUT/"对照原图.md").write_text('\n'.join(doc+rows)+'\n',encoding='utf8')
    write(OUT/"originals.json",dict(method="ordinary Shipping with isolated vessel and comparison observer",files=files))
    write(OUT/"capture-visibility.json",clarity)
    allnames=list(refs)
    def actual(keys):
        return [next(k for k in allnames if any(r["view"]==name for r in refs[k])) for name in keys]
    panels=[("pair-pass.png",["pass-prep","pass-lab"]),("pair-crew.png",["B2_06_archive_near_mat","B2_08_duty_approach_mat"]),
            ("pair-exterior.png",["B2_10_platform_below_mat","B2_12_stern_near_mat"]),("pair-sight.png",["pilot-starboard","service-stowed"])]
    for filename,ids in panels:
        keys=actual(ids); board(keys,filename,{k:LABELS.get(q,q) for k,q in zip(keys,ids)},800)
    write(OUT/"acceptance.json",dict(scope="isolation only",assemblies=read(OUT/"selection.json"),sight=read(OUT/"pilot-sight.json"),
          doorsAndTray=read(OUT/"native-sweeps.json"),probeAndR4=read(OUT/"native-platform.json"),wrist=read(OUT/"native-wrist.json"),
          ordinary=dict(mechanisms=run["drivenMechanisms"],frames=run["mechanismFrames"],matrixError=run["matrixReadbackMaxError"],boxes=run["shipCollisionBoxes"],
                samplePassages=run["samplePassages"],routes=[{k:v for k,v in r.items() if k!="footTrack"} for r in run["routes"]],
                distinctEyes=len(refs),viewsWithBothSizesAndStates=len(files)//4,images=len(files),shaIndex=sha(OUT/"originals.json"))))
if __name__=="__main__":run()

