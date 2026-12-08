"""MAIN251 engineering reference for P1 layout and bounded GP008 preview parameters.
Not an encounter authority or installed gameplay renderer. Coordinates use 1920x1080
Slate space; physical pixels are used only for the effect-width calculation.
"""
import math
def overlap(a,b):return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]
def clip_line(line,rects):
 pieces=[line]
 for r in rects:
  nxt=[]
  for x0,y0,x1,y1 in pieces:
   if y0==y1:
    if not r[1]-1<=y0<=r[3]+1:nxt.append([x0,y0,x1,y1]);continue
    if x0<r[0]-1:nxt.append([x0,y0,min(x1,r[0]-1),y1])
    if x1>r[2]+1:nxt.append([max(x0,r[2]+1),y0,x1,y1])
   else:
    if not r[0]-1<=x0<=r[2]+1:nxt.append([x0,y0,x1,y1]);continue
    if y0<r[1]-1:nxt.append([x0,y0,x1,min(y1,r[1]-1)])
    if y1>r[3]+1:nxt.append([x0,max(y0,r[3]+1),x1,y1])
  pieces=[p for p in nxt if math.hypot(p[2]-p[0],p[3]-p[1])>=2]
 return pieces
def target_layout(screen,centre,size,blockers,active=True,held=False,terminal=False,occluded=False):
 if not active or held or terminal:return dict(mode='hidden',reason='state-gate',lines=[])
 if len(centre)!=2 or not all(math.isfinite(x) for x in centre):return dict(mode='hidden',reason='projection-unknown',lines=[])
 cx,cy=centre
 if screen in ('off','behind'):
  if math.hypot(cx-960,cy-540)<1e-6:return dict(mode='hidden',reason='direction-unknown',lines=[])
  return dict(mode='arrow',reason='actual-frustum-only',lines=[])
 if screen!='on' or not(0<=cx<=1920 and 0<=cy<=1080):return dict(mode='hidden',reason='inconsistent-projection',lines=[])
 if occluded:return dict(mode='hidden',reason='own-hull-occlusion',lines=[])
 side=min(360,max(56,max(size)*1.15));x0,y0,x1,y1=cx-side/2,cy-side/2,cx+side/2,cy+side/2
 # Keep the true projected box; clip individual corner strokes, never relocate it.
 n=16.;lines=[[x0,y0,x0+n,y0],[x0,y0,x0,y0+n],[x1-n,y0,x1,y0],[x1,y0,x1,y0+n],
             [x0,y1,x0+n,y1],[x0,y1-n,x0,y1],[x1-n,y1,x1,y1],[x1,y1-n,x1,y1]]
 outside=[[-10000,-10000,10000,15],[-10000,1065,10000,10000],[-10000,-10000,15,10000],[1905,-10000,10000,10000]]
 lines=[q for line in lines for q in clip_line(line,list(blockers)+outside)]
 label=None
 for r in ([cx-75,y1+6,cx+75,y1+38],[cx-75,y0-38,cx+75,y0-6],[x1+6,cy-16,x1+156,cy+16],[x0-156,cy-16,x0-6,cy+16]):
  if r[0]>=16 and r[1]>=16 and r[2]<=1904 and r[3]<=1064 and not any(overlap(r,b) for b in blockers):label=r;break
 return dict(mode='frame' if lines else 'hidden',reason='true-centre-clipped' if lines else 'under-ui',centre=list(centre),rawRect=[x0,y0,x1,y1],lines=lines,label=label if lines else None)
def tracer_parameters(depth_cm,fov_h_deg,width_px,height_px,enabled=False):
 if not all(math.isfinite(x) for x in (depth_cm,fov_h_deg,width_px,height_px)) or depth_cm<=0 or not(1<fov_h_deg<179) or min(width_px,height_px)<=0:return dict(Enabled=False,reason='invalid-projection')
 minimum_px=2.*height_px/720.
 width_cm=max(10.,min(60.,2.*depth_cm*math.tan(math.radians(fov_h_deg)/2)*minimum_px/width_px))
 return dict(Enabled=bool(enabled),SizeCm=[400.,width_cm],Intensity=1.,
             alternateIntensity=math.sqrt(10./width_cm),nominalWidthCm=10.,
             targetWidthPx=minimum_px,projectedWidthPx=width_cm*width_px/(2.*depth_cm*math.tan(math.radians(fov_h_deg)/2)),
             status='candidate-only; compare brightness on GPU before selection')
