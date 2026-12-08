"""Generate the material design/addendum, without editing the author's work."""
import hashlib
import html
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import material_adapter as adapter

LAB = adapter.LAB
OUT = LAB / 'Automation/Evidence/Exterior408'
CONTRACT = LAB / 'Docs/ArtContracts/ART-K01-01-port-materials-main408.json'


def write_json(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', 'utf-8')


def linear(hexcode):
    values = [int(hexcode[i:i+2], 16) / 255 for i in (1, 3, 5)]
    return [round(v / 12.92 if v <= .04045 else ((v+.055)/1.055)**2.4, 6) for v in values]


def main():
    roles = [
        dict(id='hullPaint', name='壳漆', hex='#9AA49F', roughness=[.42, .52], metallic=0,
             area='主船壳左舷外板；延续低饱和灰绿，保留大面完整性。'),
        dict(id='coat', name='动力罩涂层', hex='#788781', roughness=[.52, .62], metallic=0,
             area='动力肩与发动机罩外板；稍深、稍哑，不做一整块黑色外挂。'),
        dict(id='structure', name='承接结构', hex='#4B5357', roughness=[.62, .74], metallic=0,
             area='原有接合退台、承接带；暗色涂层仍保留受光层次，不沿所有边描黑。'),
        dict(id='bare', name='裸金属', hex='#9AA2A7', roughness=[.27, .38], metallic=1,
             area='仅现有裸露接合面、后端结构；不凭空增加亮边或剥漆。'),
        dict(id='seal', name='密封材料', hex='#3B4144', roughness=[.72, .85], metallic=0,
             area='仅真实存在且在本次范围内的密封界面；没有这种面就不用。'),
    ]
    for r in roles:
        r['linearRGB'] = linear(r['hex'])
        r['roughnessStart'] = round(sum(r['roughness'])/2, 3)
    contract = dict(
        task='MAIN408', status='design_and_adapter_prepared_candidate_not_delivered',
        baseContract={'path':'Docs/ArtContracts/ART-K01-01-port-section-main407.json',
                      'sha256':adapter.sha(LAB/'Docs/ArtContracts/ART-K01-01-port-section-main407.json')},
        priority='只补材质制作与单槽例外；MAIN407几何/轮廓/保护范围、16000三角和资源预算不变。',
        authorWorkingFiles='继续现有source-port/work/port；这是制作中工作稿，不是待验冻结交付。',
        output=str(adapter.PACKAGE.relative_to(LAB.parent)).replace('\\','/'),
        slotException={
            'reason':'part_02484为全船共用件，原3槽SRC保留未选区域；左舷新增面独立材质。',
            'approvedOrder':adapter.SLOTS,
            'sourceMaterialBindings':adapter.SOURCE_MATERIALS,
            'scope':'只允许part_02484在原3槽末尾追加mat_k01port；肩部/罩原槽名顺序数量不变。',
            'assignment':'主壳原三槽slotMaterials均为SRC；mat_k01port与另两件的所有槽用私有角色（现稿K01Port）。',
            'geometryCheck':'新增槽只指向批准的左舷面；未选区域逐面几何/法线/UV/材质身份保留，原本选中的mat_0241仍SRC。',
        },
        design={
            'type':'制作起点，不是已通过的实机颜色，也不把表中范围当资产拒收硬阈值。',
            'roles':roles,
            'colorSpace':'hex是PNG的sRGB编码；linearRGB只供着色器常数/Blender颜色输入参考。不可把hex归一化后当linear常数。',
            'sourceUntouched':'SRC三槽沿用现装MI，不修其历史色彩空间写法、不重建共享材质。',
            'macro':'可在0.5–1.5m范围做低频粗糙度变化，幅度建议±0.03；避免细密噪点与高反差污渍。',
            'scale':'正常整船视距优先读出板面/退台/罩体职责；毫米级刻线、微划痕不作为达标条件。',
            'edges':'用实体厚度、接合、正确法线产生高光；接触AO单独放R，不把黑缝/固定高光烘焙入底色。',
            'bounds':'保留整体轮廓、主要硬转折、内饰、碰撞、机构及其它侧；密封/裸金属只给现有功能面，不为凑五种材料增零件。',
        },
        textureInterface={
            'setMax':1, 'maxDimension':2048, 'uvChannel':0,
            'bc':{'colorSpace':'sRGB','compression':'TC_DEFAULT','output':'BaseColor RGB'},
            'orm':{'colorSpace':'linear','compression':'TC_MASKS','channels':{'R':'AO','G':'Roughness','B':'Metallic'}},
            'n':{'optional':True,'convention':'DirectX','flipGreenInUnreal':False,'colorSpace':'linear','compression':'TC_NORMALMAP'},
            'alpha':'不透明单面；不用透明度制造接缝。',
            'mips':'正常流送和mip；图岛向外扩边，建议2K至少8px，按实际UV与缩小结果确认，不加巨大纹理或禁用mip补救。',
            'runtime':'独立不透明母材质，角色色/粗糙/金属由共享图集分区；已有cyclesScale默认1，不额外叠全局Tint。',
        },
        lighting={'reuse':'Exterior407/review.json及原图，Lumen已开、未见错绑；不重复此前三图诊断。',
                  'doNotAdopt':'天光减半/关反射均是诊断，不是本轮正式美术方案。'},
        next={
            'main':'完成三件连续材质贴图与结构样段，合并一次完整候选，不为本补充另出小包。',
            'backup':'同样段UV/显式法线/硬边、定向导出与SRC回退映射；不扩右舷或重渲旧12件。',
            'delivery':'3FBX+可编辑源+BC/ORM（有用才交N）+candidate.json+改动范围/回退映射+一组全船CPU同机位对照+SHA清单。',
            'stop':'正常视距收益不足，说明受限部位后停，不加长片或无限调色；CPU单作业4线程/20%，预计超过15分钟降采样。',
            'engineering':'正式交齐后隔离原生导入/重开；无游戏且GPU连续20秒≤15%才拍720p/1080p同机位前后各一张并做一次视角移动。',
            'publish':'真正改善且无保护项退化才更新桌面；未交齐时保持MAIN405。',
        },
        installed=False, unrealVerified=False, gpuVerified=False)
    assert not CONTRACT.exists(), 'Existing contract is immutable; revise through a new addendum'
    write_json(CONTRACT, contract)
    OUT.mkdir(parents=True, exist_ok=True)
    cards = ''.join('<article><div class="swatch" style="background:'+r['hex']+'"></div><h2>'+r['name']+'</h2><code>'+r['hex']+'</code><p>'+html.escape(r['area'])+'</p><small>粗糙度 '+str(r['roughness'][0])+'–'+str(r['roughness'][1])+' · 金属 '+str(r['metallic'])+'</small></article>' for r in roles)
    (OUT/'material-board.html').write_text('''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>MAIN408 · 左舷材料方向</title><style>body{margin:0;background:#182024;color:#e8edef;font:16px/1.6 "Microsoft YaHei",sans-serif}main{max-width:1200px;margin:48px auto;padding:0 28px}h1{margin-bottom:6px}header p{color:#b5c2c7}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:16px;margin:32px 0}article{background:#253036;padding:16px;border:1px solid #435057}.swatch{height:110px}h2{font-size:20px}small,code{color:#b5c2c7}p{margin:10px 0}footer{border-top:1px solid #435057;padding-top:18px}</style><main><header><h1>左舷主船壳 · 动力肩 · 发动机罩</h1><p>材料分工与贴图制作起点 · 设计色板，不是游戏实拍或PBR球体渲染</p></header><div class="grid">'''+cards+'''</div><footer><p>一套共享 ≤2K BaseColor / ORM；必要时加 DirectX 法线。</p><p>完整大面、实体接合、受光层次。保留轮廓，不靠黑线、满船噪点或改变曝光。</p><p>主船壳原三槽保留 SRC，末尾追加左舷私有槽；未改区域沿原材质。</p><p>五类按实际功能面使用，不为凑材料种类新增零件。颜色须在同光照、同机位的720p / 1080p实拍中确认。</p></footer></main></html>''','utf-8')
    prompt = '''先读 ArtRequests MAIN408、ART-K01-01-port-materials-main408.json；MAIN407原契约不改，只有本次单槽例外以408为准。现在没有作者阻断返修，不重做406旧12件候选，也不逐稿出包。

主要任务：沿现有source-port/work/port，完成part_02484左舷外壳、02487动力肩、02478发动机罩的连续结构与材质样段，最终一次交candidate-port-section-p0。保持整体轮廓、主要硬转折、内饰、碰撞与机构空间。g2roles是分区诊断，紫色SRC不是最终配色，不为此重渲工作图。

材质继续做：壳漆低饱和灰绿、动力罩稍深稍哑、暗结构保留受光层次、仅功能接合处少量裸金属，密封仅实际存在才用。五类起始色和粗糙度见契约及Exterior408/material-board.html；这是制作起点，不是已验硬指标。正常整船视距要先读到体块和装配，不靠黑线、噪点、随意污渍或改曝光。共享一套≤2K BC(sRGB)/ORM(线性R AO G粗糙 B金属)，必要才加DirectX法线；AO不乘底色，不做无意义平坦法线图。颜色常数注意sRGB转linear，SRC历史材质不动。

唯一槽位放行：part_02484保留mat_0237/0239/0241原顺序，末尾追加mat_k01port；原三槽映射SRC，新增槽映射K01Port，仅作用于批准左舷面。02487、02478槽名/顺序/数量仍原样、映射私有角色。当前candidate.json的SRC/K01Port表达可以直接沿用，不为迁就旧406检查器回写右舷或合并源槽；工程已另备408适配。其余资源预算与保护项沿407。

备用：不等GPU，收口同样段UV扩边/缩小检查、显式法线/硬边与三件导出、源槽回退映射；并入本包，不单独出小包、不扩另侧。现有检查足够，不新造大检查体系。单个Blender后台作业、≤4线程/20%CPU；对照只一组整船同机位同曝光，超过15分钟先降采样，不长片。

交付3FBX、共享纹理、可编辑源、candidate.json、改动面/原件保留证据、替换回退映射、清单SHA和一组有限CPU对照。正常视距仍无改善就指出具体边界后停，不继续无边界调色。候选未冻结前不把工作稿当正式通过。不要写Unreal、Unity、个人存档或已有冻结包。

工程只复用407光照诊断；交齐后隔离原生导入、两档真实客户端同机位对照，有明显改善才更新桌面。当前桌面仍405。
'''
    (OUT/'claude-prompt.txt').write_text(prompt,'utf-8')
    print('MAIN408 design and single-slot addendum written; no author/production writes')


if __name__ == '__main__':
    main()
