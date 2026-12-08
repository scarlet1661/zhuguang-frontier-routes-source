"""Pair two Shipping screenshots by capture time, retaining the original cockpit framing."""
import argparse
import bisect
import json
import subprocess
from pathlib import Path

from PIL import Image

def compose(folder):
    receipt=json.loads((folder/"receipt.json").read_bytes())
    shots={role:sorted((folder/role).glob("sight-*.png")) for role in ("supply","ore")}
    stamp=lambda f:f.stat().st_mtime
    starts=max(stamp(v[0]) for v in shots.values())
    ends=min(stamp(v[-1]) for v in shots.values())
    clocks={k:[stamp(f) for f in items] for k,items in shots.items()}

    def nearest(role,t):
        arr=clocks[role];i=min(bisect.bisect_left(arr,t),len(arr)-1)
        if i and t-arr[i-1]<arr[i]-t:i-=1
        return shots[role][i]

    def pair(t):
        board=Image.new("RGB",(1920,540));paths=[nearest(role,t) for role in ("supply","ore")]
        for i,src in enumerate(paths):
            with Image.open(src) as img:board.paste(img.convert("RGB").resize((960,540),Image.Resampling.LANCZOS),(960*i,0))
        return board,paths

    target=folder/"supply"/receipt["voyages"]["supply"]["bestImage"]
    still,raw=pair(min(ends,max(starts,stamp(target))))
    still.save(folder/"encounter.jpg",quality=94)
    # Interrupted capture can happen on a quick head turn. Never bridge intervals with invented frames.
    times=[starts+i/12 for i in range(int((ends-starts)*12)+1)]
    runs=[];seq=[]
    for t in times:
        if all(abs(stamp(nearest(k,t))-t)<.20 for k in shots):seq.append(t)
        elif seq:runs.append(seq);seq=[]
    if seq:runs.append(seq)
    seq=max(runs,key=len)
    args=["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s","1920x540","-r","12","-i","pipe:0",
        "-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(folder/"encounter.mp4")]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as enc:
        for t in seq:enc.stdin.write(pair(t)[0].tobytes())
        enc.stdin.close()
        if enc.wait():raise RuntimeError("encoding failed")
    result={"stillSources":[str(p.relative_to(folder)) for p in raw],"stillTimeSkewMs":round(abs(stamp(raw[0])-stamp(raw[1]))*1000),
            "videoFrames":len(seq),"videoSeconds":len(seq)/12}
    (folder/"media.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(result)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("folder",type=Path);compose(p.parse_args().folder)
