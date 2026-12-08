"""Record the twelve ordinary-client originals reviewed by Codex for MAIN382."""
import hashlib
import json
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
OUT = LAB/'Automation/Evidence/Review382'
def read(p):
    raw = p.read_bytes()
    return json.loads(raw.decode('utf-16' if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p, value): p.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', 'utf-8')

plan = read(OUT/'normal/plan.json')
digest = plan['normalExecutableSHA']
images = []
for height in (720, 1080):
    root = OUT/f'terminal/shipping/{height}'
    state, phase = read(root/'status.json'), read(root/'phase-110.json')
    assert state['passed'] and state['sha256'] == digest and state['pid'] is None
    assert phase['passed'] and phase['presentationMetrics']['normalSessionUnchanged']
    assert state['nativeWindows'] == 0 and not state['osInput'] and not state['personalSaveAccessed']
    original = read(root/'originals.json')
    for name in ('ore-parts-F12', 'water-food-F12', 'struts-seat', 'struts-left', 'struts-right', 'struts-upper'):
        path = root/(name+'.png')
        assert sha(path) == original[path.name]
        images.append(dict(path=str(path), sha256=sha(path), height=height, view=name))

review = dict(task='MAIN382', passed=True, sha256=digest, images=images,
    inspectedBy='Codex visual review of all twelve native Shipping originals',
    observations=[
        '两档F12矿料/配件、净水/食品端面与斜通道面图形可区分；文字随货物更新，没有丢失图集或WorldGrid回退。',
        '两档驾驶座正视、左右转头与抬头的C′窗柱保持已验倒角、厚度与原材质；所见区域未见新增露缝或遮挡。',
        '资产正式路径、货签随装卸移动与卸完清理由同一次普通客户端断言核对。'],
    scope=['真实普通Shipping客户端、独立合成档、脚本固定机位',
           '货物摆放为识别夹具；不是人工驾驶或玩家辨认率测试',
           '完整柱长/外视前后几何差异沿用已验MAIN381；本轮是正式接入的定向复核',
           '药品/中性仅映射和生命周期通过，不宣称全部货类视觉辨认已验'],
    authorRepairs=[], frozenPackagesModified=False, personalSaveAccessed=False)
write(OUT/'normal/visual-review.json', review)
write(OUT/'originals-for-claude.json', dict(task='MAIN382', source='ordinary Shipping client', executableSHA=digest,
    images=images, reuse='Reference these original paths and SHA; do not copy or relabel as author renders.'))
flight_images = []
for height in (720, 1080):
    receipt = read(OUT/f'normal/flight{height}.json')
    assert receipt['passed'] and receipt['sha256'] == digest and receipt['pid'] is None
    for name in ('flight-28-02-on.png','flight-29-04-on.png','flight-29-08-on.png'):
        path = Path(receipt['output'])/name
        flight_images.append(dict(path=str(path),sha256=sha(path),height=height))
write(OUT/'normal/flight-visual-review.json', dict(passed=True, sha256=digest, images=flight_images,
    scope='定向审阅两档量子驾驶座、进近驾驶座和外视；既有自动驾驶呈现夹具，不是人工手感验收。',
    observations=['窗柱保持安装形态，航行中未见新增遮挡或材质回退。','本轮没有改变航路、速度、量子时长或现有HUD布局。']))
print(json.dumps(dict(passed=True, images=len(images), executableSHA=digest)))
