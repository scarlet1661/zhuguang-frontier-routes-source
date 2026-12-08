"""Record the next engineering rules without changing the frozen author's MAIN436 contract."""
import json,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];sys.path.insert(0,str(LAB/'Tools'))
from Workflow import shared_markdown as md
from Session370.capture import write,sha
contract=LAB/'Docs/ArtContracts/ART-UI-13-ship-specialization-main437.json'
assert not contract.exists()
write(contract,dict(task='MAIN437',previous='ART-UI-13-ship-specialization-main436.json',rulesVersion=1,
    base=dict(profileId='freight',payloadCapacityU='24 + 4 * holdLevel',failureWarmRateCPerSec=[.18,.12,.08],installPartsU=0,installPriceCR=0),
    cold=dict(profileId='cold_chain',payloadCapacityU='20 + 4 * holdLevel',failureWarmRateCPerSec=[.09,.06,.04],installPartsU=4,installPriceCR=300),
    purchase='首次冷链装配消耗4U自营工程配件及300CR；保留所有已购独立升级；已有冷链模块不重复购买。',
    switching='仅启明港、无进行中委托、装卸归位后；首次允许且只允许携带所需4U配件，其余货舱须空。已拥有模块后空舱免费切换；无材料或现金退款。',
    effect='冷链配置占用可用容量末端4U，故障升温减半，不免疫故障，不改变品质/维修/航时或现有合同准入。',
    persistence='默认旧档freight只读无迁移；主动装配后schema17/envelope26；ship_fit流水记录购置与切换，旧档精确备份，拒写/陈旧报价/重复确认不生效。',
    fields=dict(profileId='WFShipProfile::Current(E)',ownedCold='WFShipProfile::OwnedCold(E)',payloadCapacityU='WFEconomy::Capacity(E)',
        failureWarmRateCPerSec='WFShipProfile::WarmRate(E, insulationLevel)',quote='Session.UpgradeQuote(profile_freight/profile_cold_chain)',
        installPartsU='quote.event.qty',installPriceCR='quote.price',partCostCR='quote.event.cost',action='existing upgrade confirm command, unchanged guard'),
    author=dict(main='同目录新staging-p1增量：只补准确容量/成本、空舱/缺件/余额不足、取消/失败重试、已拥有后的切回流程；不重做P0版式。',
        backup='二维货舱示意改为沿现有装载顺序末端4U占用，不固定占未解锁的货位5；纯示意，不定硬件挂点。',
        limits='每档最多3张代表图；其它条件用输入断言；未知价不允许成功安装；不用GPU/长片，不改冻结包或引擎。'),
    gameplayEnabled=False,installed=False))
pkg=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-UI-13-ship-specialization-v1/staging-p0'
write(LAB/'Docs/ArtContracts/ART-UI-13-specialization-main437-review.json',dict(task='MAIN437',package=str(pkg),manifestSHA256=sha(pkg/'SHA256SUMS.txt'),
    checkedHashes=23,layoutReusable=True,unrealVerified=False,gpuVerified=False,installed=False,
    findings=['已直接审阅720p选择/报价代表图，布局可复用。', 'P0无价格仍能确认安装只算样板模拟，正式接入必须由有效报价驱动。',
        '通用货运是旧档默认，不是另购增容；冷链设备扣末端4U，不固定占货位5。'],nextContract=str(contract)))
block='''## MAIN437 · K-01通用货运与冷链配置（Codex，2026-11-10，开发中）

上轮实际增量：MAIN435普通客户端720p/1080p、编辑器入口通过并已发布；恢复、持续补给与重进收口，不重验。MAIN436作者P0已发现并校验23条SHA（1ef09f3e…），代表布局可复用，未宣称原生/实机通过。

本轮工程只推进同船两个有取舍的配置：旧档通用24+4×货舱等级不变；冷链20+4×等级、故障升温按原隔热等级减半。首次启明装配4U自营配件+300CR，模块保留，空舱免费切换；原三项升级保留，不改变原冷货运输资格。只在无进行中委托且装卸归位后改装；首次只允许装配所需4U配件，其余须空舱。schema17/envelope26主动写入并精确备份旧档，纯查看不迁移。费用及消耗成本计改装投入，不重复算售货损失。独立档验证交易拒写/重试/重进、容量与冷链收益；共享核心按已知基线对比。无新船模型/碰撞/航时修改，桌面仍435直到普通客户端验收。

**给Claude（已先聊天告知）**：主要任务按ART-UI-13-ship-specialization-main437.json在新staging-p1补齐P0真实容量/购置成本、缺件/空舱/余额不足、取消与失败重试、已拥有后的免费切换；未知价不能确认成功，不把通用当成另购增容。备用修两张二维配置示意的末端4U占用，不能固定货位5。只补规则与状态，版式不推倒重做；每档最多三图，其它数据断言，不等GPU、不做长片。原P0与MAIN436契约冻结不改，N374-01仍随实际UI-11交付合并。

'''
for p in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
    md.insert_before(p,'## MAIN436 · K-01',block,identity='## MAIN437 · K-01')
print(contract)
