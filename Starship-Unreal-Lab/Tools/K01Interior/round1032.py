"""Independent offscreen galley round. Use identical optics in the reference and candidate."""
from round1031 import plan as previous

def plan(step,names,camera,out):
    previous("trim",names,camera,out)
    camera.JOINTS.update({"rail-front":([116,-194,121],[24,-253,78],51),"rail-end":([60,-161,98],[26,-261,79],45),"bowl":([6,-193,162],[-29,-246,100],57),"enamel":([13,-104,164],[-68,-215,185],68)})
    actions={"dial-home":(257.5,0,4),"dial-page":(257.5,1,14),
             "dial-gap":(263.2,1,-1),"dial-dim":(268.9,-1,13),
             "dial-night":(268.9,-1,12),"dial-up":(268.9,1,13),
             "dial-full":(268.9,1,14),"dial-reset":(257.5,-1,4)}
    for k,(x,*_) in actions.items():camera.JOINTS[k]=([242,180,131],[x,280.81,104.11],71)
    frames=camera.frames
    def tagged(keys):
        data=frames(keys)
        for frame in data:
            if frame["name"] in actions:
                x,step,result=actions[frame["name"]]
                frame["testLoad"]=True
                if step:frame.update(wheelStep=step,wheelResult=result)
        return data
    camera.frames=tagged
    if step.startswith("joints"):
        checks={"valance":([-116,-159,170],[-123,-226,219],54),
                "soap-end":([-88,-208,149],[6,-300,133],51),
                "soap-under":([-56,-182,129],[0,-298,144],55),
                "collector":([-65,-160,214],[-65,-240,243],67),
                "pan-side":([-29,-153,164],[-94,-267,120],47)}
        camera.JOINTS.update(checks)
        return list(checks)
    if step.startswith("rake"):
        details={"hood-rise":([39,-163,182],[-50,-230,235],69),
                 "hood-sole":([-117,-154,181],[-63,-231,240],69)}
        for j in range(9):
            details["sway%d"%j]=([13-j*1.75,-177,161],[-30,-246,103],56)
        camera.JOINTS.update(details)
        return list(details)
    if step.startswith("controls"):return list(actions)
    if step.startswith("detail"):return ["rail-front","rail-end","bowl","enamel","sink-detail","hab-80-port","galley-front","hab-ceiling"]
    if step.startswith("trim"):return ["hab-80-port","rail-front","rail-end","bowl","enamel","sink-detail","hab-ceiling","galley-front","hab-250-starboard","mess-seat","pilot-workspace-clean"]
    return ["hab-80-port","rail-front","rail-end","bowl","enamel","sink-detail","hab-ceiling","galley-front","hab-250-starboard","mess-seat","pilot-workspace-clean","hab-fwd-look-aft","hab-aft-look-fwd"]+list(actions)
