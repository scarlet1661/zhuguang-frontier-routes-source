"""Record same-binary originals only after individual visual inspection."""
import hashlib,json,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];OUT=LAB/'Automation/Evidence/Review389'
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
  mp=read(root/'phase-113.json')['presentationMetrics'];assert mp['passed'] and mp['inputPassed'] and mp['normalSessionUnchanged']
  names+=tuple(n+'.png' for n in publish.SHOTS[113])
  for x in mp['samples']:
   motion=x['layout']['motion'];cue=x['file'] in ('motion-hit.png','motion-arrival.png','motion-blocked.png','motion-rapid.png')
   assert (motion['stageLeft']>0) if cue else (motion['stageLeft']==0 and motion['readyLeft']==0),x
  layout.append(dict(height=h,realDeltaMotion=True,temporalProbeFrames=len(mp['frames']),pauseResumeQuiet=True,reducedQuiet=True))
 else:
  r=read(OUT/f'normal/flight{h}.json');root=Path(r['output']);names=('flight-28-02-on.png','flight-29-04-on.png','flight-29-08-on.png');originals=None
 assert r['passed'] and r['sha256']==digest and r['pid'] is None
 assert not any(r.get(k,False) for k in ('nativeWindows','osInput','personalSaveAccessed'))
 for name in names:
  path=root/name;actual=sha(path)
  if originals is not None:assert originals[name]==actual
  images.append(dict(path=str(path),sha256=actual,height=h,view=name))
if mode=='terminal':
 observations=['两档普通客户端实际玩家视口：底部状态/动作行让出船体和接应灯；状态、读数和当前动作可辨。',
  '两条装饰在固定控件内绘制，受击、到岗、受阻的提示终态不残留；暂停、恢复、切视、重开和减少动态不补播；快速重入不恢复满亮。',
  '受击、配平、派工、到岗、接手、隔离、旁路、限功、暂停与进入/错过结果逐屏审阅；暂停和结果页三个出口同位。',
  '实际 Slate 按下、移出、松开后Enter/空格不执行按钮，空格到达PlayerController；复制演练物理状态验证上升映射。实际指针双击配平没有误触原位替换的恢复全推；Esc连发忽略、原生失焦暂停、授权只领一包；退出演练恢复原测试会话与磁盘。']
 limits=['普通Shipping、独立测试档，脚本操作与固定时刻的真实渲染；不称人工连续驾驶。',
  'hud-blocked使用标注的合成受阻/演练时钟探针，验证去抖和显示；无包分支由原生NullRHI验证。',
  '动效时序使用明确标注的合成阶段探针，实际Slate帧时间推进和实际GPU绘制；原操作链另由phase112复验。']
 write(OUT/'originals-for-claude.json',dict(task='MAIN389',executableSHA=digest,source='ordinary Shipping; scripted independent-profile acceptance',images=images,limits=limits))
 name='visual-review.json'
else:
 observations=['两档量子驾驶座、近港驾驶座与船外共6张定向审阅，正式驾驶仪、窗柱和航行显示未见本轮演练HUD引入的异常。']
 limits=['普通Shipping加速模拟航行定向截图，不称自然航程计时、全路线人工手感或性能基准。'];name='flight-visual-review.json'
write(OUT/'normal'/name,dict(task='MAIN389',passed=True,sha256=digest,images=images,layout=layout,inspectedBy='Codex individually inspected the listed originals',observations=observations,scope=limits,authorRepairs=[],personalSaveAccessed=False))
print(json.dumps(dict(mode=mode,images=len(images),sha256=digest)))
