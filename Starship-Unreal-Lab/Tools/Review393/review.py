"""Record same-binary originals after contact-sheet and key-view inspection."""
import hashlib,json,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/Review393'
sys.path.insert(0,str(Path(__file__).parent));import publish
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
mode=sys.argv[1];assert mode in ('terminal','flight');digest=read(OUT/'normal/plan.json')['normalExecutableSHA'];images=[];layout=[]
for h in (720,1080):
 if mode=='terminal':
  root=OUT/f'terminal/shipping/{h}';r=read(root/'status.json');p=read(root/'phase-112.json');m=p['presentationMetrics']
  assert p['passed'] and m['normalSessionUnchanged'] and m['inputPassed']
  assert m['focus389']['passed'] and m['focus389']['spaceReceivedByController'] and m['focus389']['focusNotButton']
  names=tuple(n+'.png' for n in publish.SHOTS[112]);originals=read(root/'originals.json')
  samples={row['file']:row for row in m['samples']}
  assert set(samples)==set(names)
  for name,s in samples.items():
   if name=='hud-return.png':continue
   view=s['layout'];assert view['active'] and view['primaryCount']<=1
   controls=view['controls']
   for i,a in enumerate(controls):
    assert a['w']>0 and a['h']>0
    for b in controls[i+1:]:
     assert min(a['x']+a['w'],b['x']+b['w'])-max(a['x'],b['x'])<=.1 or min(a['y']+a['h'],b['y']+b['h'])-max(a['y'],b['y'])<=.1,(name,a,b)
  def exits(name):return {x['id']:{k:x[k] for k in ('x','y','w','h')} for x in samples[name]['layout']['controls'] if x['id'] in ('practice:patch','practice:light','practice:back')}
  assert exits('hud-paused.png')==exits('hud-arrived.png')==exits('hud-missed.png')
  layout.append(dict(height=h,nonOverlappingButtons=True,fixedPauseResultExitPositions=True))
  mp=read(root/'phase-114.json')['presentationMetrics'];assert mp['passed'] and mp['inputPassed'] and mp['normalSessionUnchanged']
  names+=tuple(n+'.png' for n in publish.SHOTS[114])
  assert len(mp['samples'])==24 and all(x.get('passed',x.get('stateUnchanged',False)) for x in mp['checks'])
  layout.append(dict(height=h,titleCancelOutlineMatchesFocus=True,doubleClickNoFallthrough=True,resultSurvivesPause=True,disabledInactiveActions=True))
 else:
  r=read(OUT/f'normal/flight{h}.json');root=Path(r['output']);names=('flight-28-02-on.png','flight-29-04-on.png','flight-29-08-on.png');originals=None
 assert r['passed'] and r['sha256']==digest and r['pid'] is None
 assert not any(r.get(k,False) for k in ('nativeWindows','osInput','personalSaveAccessed'))
 for name in names:
  path=root/name;actual=sha(path)
  if originals is not None:assert originals[name]==actual
  images.append(dict(path=str(path),sha256=actual,height=h,view=name))
if mode=='terminal':
 observations=['两档开始界面取消点击后描边与焦点一致，Enter/空格执行可见选中项；退出项仅取消点击与移出，不实际退出测试。',
  '轻载、艉盾、带伤脱离的切换、暂停和返回双击不再触发重建后控件；减少动态只切换一次。',
  '艉盾/带伤脱离结束后Esc或失焦保留结果，三种紧凑布局按状态刷新，暂停中的姿态/推力动作禁用，结果时不再显示动作。',
  '抢修演练原18帧链、取消点击Enter/空格与控制器上升映射回归通过。']
 limits=['普通Shipping独立档，由客户端内部Slate事件脚本操作，不使用系统鼠标键盘，不称人工连续游玩。',
  '结果状态通过真实模拟推进到结束；phase112受阻为已标注的合成探针，不声称全路线人工手感。']
 write(OUT/'originals-for-claude.json',dict(task='MAIN393',executableSHA=digest,source='ordinary Shipping; scripted independent-profile acceptance',images=images,limits=limits))
 name='visual-review.json'
else:
 observations=['两档量子驾驶座、近港驾驶座与船外共6张定向审阅，正式驾驶仪、窗柱和航行显示未见本轮演练HUD引入的异常。']
 limits=['普通Shipping加速模拟航行定向截图，不称自然航程计时、全路线人工手感或性能基准。'];name='flight-visual-review.json'
write(OUT/'normal'/name,dict(task='MAIN393',passed=True,sha256=digest,images=images,layout=layout,inspectedBy='Codex inspected every terminal view in contact sheets and selected full-resolution key views; flight images inspected individually at original resolution',observations=observations,scope=limits,authorRepairs=[],personalSaveAccessed=False))
print(json.dumps(dict(mode=mode,images=len(images),sha256=digest)))
