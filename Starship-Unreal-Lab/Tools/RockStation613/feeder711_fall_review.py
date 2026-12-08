"""Check the frozen delivery, then measure temporal contrast directly on the decoded clip."""
import subprocess
import sys
from pathlib import Path

import numpy as np
from feeder711 import family,out
from playable_study import read,write,digest


def run(ffmpeg):
    hand=read(family/'handoff-feeder711-stream-fall.json')['deliver']
    package=family/Path(hand['package']).name
    manifest=package/'SHA256SUMS.txt'
    assert digest(manifest)==hand['sha256sums']
    listed={manifest}
    for line in manifest.read_text('utf8').splitlines():
        h,name=line.split(maxsplit=1)
        p=(package/name).resolve()
        assert p.is_relative_to(package) and p not in listed and digest(p)==h
        listed.add(p)
    assert listed=={p for p in package.rglob('*') if p.is_file()} and len(listed)==hand['files']
    movie=package/'views/stream-fall-720.mp4'
    probe=subprocess.run([str(ffmpeg.with_name('ffprobe.exe')),'-v','error','-select_streams','v:0',
        '-show_entries','stream=width,height,r_frame_rate,nb_frames','-of','json',str(movie)],
        check=True,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    import json
    stream=json.loads(probe.stdout)['streams'][0]
    assert (stream['width'],stream['height'],stream['r_frame_rate'],int(stream['nb_frames']))==(1280,720,'30/1',90)
    # Decode only the area of the arc. RGB weighting matches the artist's stated luma convention.
    raw=subprocess.run([str(ffmpeg),'-v','error','-i',str(movie),'-vf','crop=24:32:836:172',
        '-pix_fmt','rgb24','-f','rawvideo','-'],check=True,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    luma=np.frombuffer(raw.stdout,np.uint8).reshape(90,32,24,3)@[.2126,.7152,.0722]
    sections=read(package/'data/arc-read-mp4.json')['segments']
    metrics={}
    for name,record in sections.items():
        a,b=np.array(record['screenPx'])-[836,172]
        p=np.linspace(a,b,max(2,round(np.linalg.norm(b-a)*4)+1))
        x,y=np.floor(p).astype(int).T;fx,fy=(p-np.floor(p)).T
        sample=(1-fy)*((1-fx)*luma[:,y,x]+fx*luma[:,y,x+1])+fy*((1-fx)*luma[:,y+1,x]+fx*luma[:,y+1,x+1])
        metrics[name]=float((sample-sample.mean(0)).std())
    write(out/'stream-motion-review.json',dict(manifestSHA=digest(manifest),files=len(listed),videoSHA=digest(movie),
        stream=stream,decodedTemporalStd=metrics,method='Bilinear Rec.709 luma along straight chords between documented segment ends; grey levels out of 255.',
        status='CPU preview only; departure from the belt remains unreadable at berth; close this motion study.'))

if __name__=='__main__':run(Path(sys.argv[1]))
