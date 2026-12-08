"""Record WORLD05 review and the bounded next author task; frozen packages are read-only."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
E=LAB/'Automation/Evidence/Planet428'
P=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-05-station-interior-v1/staging-p0'

def main():
    cpu=read(E/'world05/cpu.json');native=read(E/'world05-native/receipt.json')
    assert cpu['cpuPassed'] and native['passed'] and len(native['rows'])==17
    assert sha(P/'SHA256SUMS.txt')==cpu['packageSHA256']
    contract={
        'task':'MAIN428','id':'ART-WORLD-05-station-interior-main428-followup',
        'baseContract':{'path':'Docs/ArtContracts/ART-WORLD-05-station-interior-main426.json','sha256':sha(LAB/'Docs/ArtContracts/ART-WORLD-05-station-interior-main426.json')},
        'frozenBase':{'path':str(P),'sha256':cpu['packageSHA256']},
        'main':'观察窗贯通与完整站内步行边界的一个P0增量，不做精装修',
        'authorAllowedChange':{
            'asset':'WORLD04/fbx/SM_W04_Hub_Terminal.fbx 的独立替换候选，原件不改',
            'cutRegionSiteUeCm':{'min':[350,8290,-75],'max':[1000,8495,135]},
            'reason':'原12条视线被外墙阻断；原建议X430对部分泊位边缘射线不足。现区域覆盖观察点横移±32cm/眼高±10cm到原12目标的前墙交点X372.86–702.40、Z−29.70–38.72。不是完整手动视角认证。',
            'allowed':'仅切除该盒内实墙/窗带，补穿墙洞口侧面与简洁窗框；轮廓、其余顶点、槽与装配轴不变。光学窗片留给工程透明材质，不以不透明黄色板挡窗。',
            'collisionProposal':'剔除洞内旧墙接触；窗面保留独立阻挡防坠盒。补柜台/长凳的简化静态接触建议，不碰主路/服务站位。',
            'limits':{'newTrianglesMax':300,'newTextures':0,'newMaterialSlots':0,'previewFramesMax':2,'attemptsMax':2},
            'unchanged':'WORLD04/05冻结源、其它站体/地点、泊位保护体、楼层高度、接口与服务规则保持。'
        },
        'minimumDelivery':['另目录candidate-window-p1；替换FBX及可编辑差分源','受影响面/轴心/材质/碰撞差分，未改部分SHA或数组证据','原眼点到泊位目标的无遮挡射线及最多两张CPU低成本对照','引用原WORLD05装配/挂点/模块索引，不复制重包不变文件'],
        'acceptance':['原12射线及眼点±32cm/眼高±10cm在窗洞内不命中实墙；窗片另测','与原主路、门、补给和观察站位联合检查，碰撞盒不封窗洞和通道','外部轮廓、保护体、现装装配位置不变'],
        'backup':'同包补窗框/玻璃/静态柜台接触的复用与安装索引，仅更新本次差异；不重做已交模块表或UI。',
        'stop':'超出切口、需动结构轮廓或两次布局仍不通即记录具体冲突，不无限试做。完成后等待工程，不另开PBR/LOD/长片。',
        'engineering':['透明窗片私有材质与现场照明','17件+24实例原生接触与实际步行/相机','柜台共用F2事务、离船禁启航和安全重进','同版两档少量实拍及普通发布'],
        'installed':False,'gpuVerified':False}
    cp=LAB/'Docs/ArtContracts/ART-WORLD-05-station-interior-main428-followup.json';write(cp,contract)
    review=dict(task='MAIN428',package=str(P),packageSHA256=cpu['packageSHA256'],files=42,
        conclusion='CPU与原生导入通过；观察角功能未通过，完整游戏接入待工程。',
        cpu={'report':str(E/'world05/cpu.json'),'sha256':sha(E/'world05/cpu.json'),'combinedShellPathClear':True},
        native={'report':str(E/'world05-native/receipt.json'),'sha256':sha(E/'world05-native/receipt.json'),'meshes':17,'reopened':True,'maxCornerErrorCm':max(x['maxCornerErrorCm'] for x in native['rows']),'localYawDegrees':90},
        previewReview={'kind':'author CPU preview, not game screenshot','images':{str(p):sha(p) for p in sorted((P/'frames').glob('*.png'))},'result':'一层动线和柜台位置清楚；回看泊位确被墙挡，当前灰材质不作为最终观感。'},
        blockers=[{'id':'W05-C01','file':'WORLD04 SM_W04_Hub_Terminal','observed':'12条观察射线全被前墙挡住','expected':'按新契约另交局部开窗增量，不改冻结包'}],
        notes=['SM_W05_Pane_View目前是MI_W05_GreyAccent不透明占位，透明显示由工程处理，不让作者重复做贴图。','924三角是24处装配后的总数；17件原生导入数据单独保留。','普通步速410cm/s；48m直线路段约11.7s仅为估算，舱门到柜台实际时间未测。'],
        nextContract={'path':str(cp),'sha256':sha(cp)},unrealVerified=True,gpuVerified=False,installed=False,
        flagsScope='只在工程回执记录原生导入通过；冻结作者标记不修改。')
    for q in (E/'world05-review.json',LAB/'Docs/ArtContracts/ART-WORLD-05-station-interior-main428-review.json'):write(q,review)
    prompt='''先读 ArtRequests MAIN428、玩家界面文案必读和 ART-WORLD-05-station-interior-main428-followup.json。
WORLD05 42文件清单、12项CPU、联合外壳主路/门/支路及碰撞盒检查、17件Unreal导入和重开已通过。原包1e029ea2…保持冻结，不重渲或重包。尚未通过实际步行/服务/GPU。
主要任务：另目录candidate-window-p1，把观察泊位和站内静态步行边界一次收口。只为WORLD04的SM_W04_Hub_Terminal另交替换候选，在地点UE厘米X350–1000、Y8290–8495、Z−75–135内开观察窗，补洞口侧面和简洁窗框；不改全站外轮廓、楼层/轴心/其它面/材质槽。原X430边界对部分目标射线不足，验收点见契约。内窗不重建，透明材质由Codex适配。
同包更新受影响墙体的碰撞建议，玻璃单独防坠，柜台和长凳各给简单静态阻挡建议；保持主路≥240cm、门≥160×240cm及全部现有服务站位净空。不加门动画、NPC、服务规则、贴图或PBR。新增≤300三角、0新槽/贴图、最多两张CPU对照；提供源/FBX差分、原12条与眼点变化的射线证据、SHA和替换索引。
备用：只整理这次窗框/玻璃/柜台接触的复用与安装差异，复用已交模块表和短导向，不重新做完整样板。两次低成本尝试仍失败或需要越界就列具体冲突；完成即可交付，不为保持忙碌扩项。Unreal/碰撞启用/透明材质/服务与步行验收由Codex负责。
保留WORLD04/05冻结包、存档和Unity；仅清本次已结束且可重建的临时物，保留源和有效证据。
'''
    (E/'claude-prompt.txt').write_text(prompt,'utf8')
    passage=('WORLD05新交付已核对：1e029ea2…，42文件。CPU12项、与WORLD04外壳联合主路/门/支路及27碰撞建议检查通过；17分件原生导入并重开，最大角点误差0.000173cm，局部Yaw+90一次，未安装。四张作者CPU图已看，观察泊位12射线被外墙挡住W05-C01；窗片仍不透明占位，工程后续适配。新回执world05-review.json和main428-followup契约允许仅前墙局部开窗增量，主要任务为观察与步行边界一次收口，备用只补同包安装差异；已先聊天告知，不开PBR/LOD/新楼层。实际步行、服务和GPU未验。')
    progress=('行星实拍当前未通过：r1已修正反面剔除、实体能遮挡星空，但原港区地面被高出的行星基础覆盖，且远景/实体在大气处有色差。720p六张失败证据保留surface-visual-r1；不继续同因1080p或发布。工程正在定位，不归咎作者网格。桌面和编辑器MAIN425保持。')
    for q in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
        text=q.read_text('utf-8-sig');head,tail=text.split('## MAIN427',1)
        if passage not in head:head=head.rstrip()+'\n\n'+passage+'\n\n'+progress+'\n\n'
        q.write_text(head+'## MAIN427'+tail,'utf8')
    p=LAB/'Docs/美术资源与优化清单.md';text=p.read_text('utf-8-sig');marker='## 按当前收益排序的资源清单\n\n'
    text=text.replace(marker,marker+'MAIN428站内增量：WORLD05 P0已完成CPU和17件原生导入，观察角仍被外墙挡。下一制作只按main428-followup做局部开窗和静态步行边界；备用同包安装差异，不开精装修。\n\n',1);p.write_text(text,'utf8')
    state=read(E/'work-state.json');state['authorProgress']='WORLD05 P0 CPU and 17 native imports/reopen passed; bounded observation aperture follow-up dispatched; no production install.';state['evidence']['world05']='world05-review.json';write(E/'work-state.json',state)
    print('WORLD05 review and bounded follow-up recorded; no frozen source or production modification.')

if __name__=='__main__':main()
