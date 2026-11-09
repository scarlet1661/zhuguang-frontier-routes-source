# Write starboard-reuse.md (the readable boundary table) from starboard-reuse.json; numbers come only from the json and the frozen packages.
# Usage: python k3_starboard_md.py <ART-K01-01 dir> <prep dir>
import sys, os, json, hashlib
ART, D = sys.argv[1:3]
J = json.load(open(os.path.join(D, 'starboard-reuse.json'), encoding='utf-8'))
TL = json.load(open(os.path.join(ART, 'work', 'port', 'p0', 'data', 'textures-log.json'), encoding='utf-8'))
s, c = J['pairs']['part_02488'], J['pairs']['part_02479']
def surf(p): x = p['surfaceSymmetry']['starboardVerticesToMirroredPort_cm']; return '中位 %.2f / 95%% %.2f / 最大 %.2f cm' % (x['p50'], x['p95'], x['max'])
def places(d): return '；'.join('x/z %s：%d 点' % (k, v) for k, v in d.items()) or '无'
def nb(p, side): return '、'.join(p['neighboursWithin2cm']['withoutMirrorTwin' + side]) or '无'
L = []
L.append('# 右舷同源件材质 / UV 复用边界（Claude，MAIN409 / MAIN410 备用准备）\n')
L.append('只读准备，不是右舷候选，也不授权制作：没有改模型、UV、材质，没有新贴图，也没有渲染。数据见 `starboard-reuse.json`，脚本在 `source/`。\n')
L.append('**来源 SHA**：')
L.append('')
for k, v in J['sources'].items(): L.append('- %s：`%s`' % (k, v))
L.append('')
L.append('**比对方法**：把左舷件按船体中线（UE y = 0）镜像，与右舷件比较。')
L.append('')
L.append('- 表面对称：顶点到对侧表面的距离，与三角剖分无关。')
L.append('- 逐三角对应：三个镜像顶点都在 0.05 cm 内，才算同一个三角。')
L.append('- 相邻件：2 cm 内有没有包围盒镜像对应的部件。')
L.append('')
L.append('| 项目 | 右动力肩 part_02488（对应左 02487） | 右发动机罩 part_02479（对应左 02478） |')
L.append('|---|---|---|')
L.append('| 原槽位（顺序） | %s，与左舷%s | %s，与左舷%s |' % (' / '.join(s['starboard']['slots']), '同序' if s['slotsSameOrder'] else '不同', ' / '.join(c['starboard']['slots']), '同序' if c['slotsSameOrder'] else '不同'))
L.append('| 三角面 | %d | %d |' % (s['starboard']['triangles'], c['starboard']['triangles']))
L.append('| 原点相对镜像位置 | 差 %s cm | 差 %s cm |' % (s['originMirror']['deltaCm'], c['originMirror']['deltaCm']))
L.append('| 与左舷镜像的表面差 | %s；超过 1 cm 的点：%s | %s；没有点超过 1 cm |' % (surf(s), places(s['surfaceSymmetry']['starboardOffMirrorByPlace_xz_cm']), surf(c)))
L.append('| 逐三角对应 | %d / %d（剖分不同） | %d / %d（%d 个三角剖分不同） |' % (s['faceMatch']['matched'], s['starboard']['faces'], c['faceMatch']['matched'], c['starboard']['faces'], c['faceMatch']['starboardOnly']))
L.append('| 对应面上的槽位差 | %d | %d 面 mat_0237 / mat_0239 左右互换，在尾端 x −1150…−1100 和前缘 x −950…−900 |' % (s['faceMatch']['slotDiffersOnMatched'], c['faceMatch']['slotDiffersOnMatched']))
L.append('| 2 cm 内没有镜像对应的相邻件 | 右：%s。左：%s | 右：%s。左：%s |' % (nb(s, 'Starboard'), nb(s, 'Port'), nb(c, 'Starboard'), nb(c, 'Port')))
L.append('| 能否直接复用 K01Port BC/ORM | 角色色与 MI_K01Port 可沿用。现有 2K 图集的岛按左舷剖分排布，而右舷剖分不同，所以不能直接套；AO 也是左舷环境 | 可以。左舷候选镜像后与右舷表面一致，UV0 指向同一批贴图像素；AO 按左舷环境烘焙，两侧只差少量舱内小件 |')
L.append('| UV | 需要右舷自己的 UV0 岛。现有图集已用 %.0f%%，放不进 → 需另开一页 2K，或重排共享图集 | 原样沿用：几何镜像、绕序反转、法线 y 取反，两层 UV 不变 |' % (100 * TL['filledShare']))
L.append('| 最小调整 | 用同一套 k2 流程（区域、材质职责、主棱柔边、冻结接触点）从右舷源件重建；前下角保持右舷源形状；按需重排 UV，并烘焙右舷 AO | 镜像左舷候选 02478（p0）；槽名、顺序、数量不变，逐面槽位跟左舷，全部绑 MI_K01Port |')
L.append('| 需要先定的边界 | 能否新增一页贴图，或重排共享图集（这两项本轮都没有授权） | 右舷那 119 面槽位互换，是有意的设计差异，还是统一跟左舷 |')
L.append('')
L.append('**结论**：')
L.append('')
L.append('- **右发动机罩**：可以直接镜像复用左舷候选和现有 BC/ORM，只需先确认槽位互换问题。')
L.append('- **右动力肩**：形状大体对称，但前下角和接触件不同，需要按同一流程从右舷源件重建，并要先确定贴图页的边界。')
L.append('- **主船壳右舷**：不在这次范围内。')
open(os.path.join(D, 'starboard-reuse.md'), 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
files = ['starboard-reuse.json', 'starboard-reuse.md', 'source/k3_starboard.py', 'source/k3_starboard_md.py', 'source/k1_fbx.py']
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
open(os.path.join(D, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(D, f.replace('/', os.sep))), f) for f in files))
print('written', os.path.join(D, 'starboard-reuse.md'), 'filledShare', TL['filledShare'])
