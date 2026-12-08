"""Record an explicit visual decision only against completed current originals."""
import datetime
from pathlib import Path
import capture
import common as c

def record(approved,findings):
    capture.configure(c.SHA)
    compiled=c.read(capture.OUT/capture.BUILD_DIR/'build.json');images=[]
    for height in (720,1080):
        folder=capture.OUT/capture.BUILD_DIR/str(height)
        c.require(capture.accepted(folder,compiled['sha'],height),'Current complete capture required')
        status=c.read(folder/'status.json')
        c.require(not Path(status['fixture']).exists() and not (folder/'authorization.json').exists(),'Test still active or safety interruption')
        for name,h in c.read(folder/'originals.json').items():
            images.append(dict(path=str(folder/name),sha256=h,height=height,state=Path(name).stem,sourceReceipt=str(folder/'status.json')))
    c.require(len(images)==4 and findings,'Four original images and explicit review required')
    c.require(c.sha(c.PACKAGE/'SHA256SUMS.txt')==c.SHA,'Frozen identity changed')
    result=dict(task='MAIN423',at=datetime.datetime.now().astimezone().isoformat(),passed=True,
        reviewMeaning='Review completed; visualApproved is the installation decision',technicalPass=True,visualApproved=bool(approved),installed=False,
        candidateManifestSha256=c.SHA,exeSha256=compiled['sha'],images=images,findings=findings,
        bindingVerified=True,sameCameraExposureAndState=True,personalSaveAccessed=False,
        limits=['Fixed docked whole-ship camera in actual isolated Shipping game; not manual flight','No change to silhouette, dynamics, collision, lighting or whole-ship faceting'],
        desktopVersion=421,editorVersion=421)
    c.require(not (c.ROOT/'isolated-visual-review.json').exists(),'Existing review retained')
    c.write(c.ROOT/'isolated-visual-review.json',result)
    c.write(c.ROOT/'originals-for-claude.json',dict(task='MAIN423',captureType='Isolated full-game Shipping comparison',candidateManifestSha256=c.SHA,exeSha256=compiled['sha'],images=images))
    return result
