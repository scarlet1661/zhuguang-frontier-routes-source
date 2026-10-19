extends RefCounted
## One quiet regional event. Only persisted trades, delivery and cross-port arrivals advance it.
const REQUIRED := 8

static func initial(cycle: int) -> Dictionary:
	return {"phase":"shortage","delivered":0,"player_units":0,"opened":cycle,"repair_cycle":-1,"booked":""}

static func remaining(e: Dictionary) -> int:
	return maxi(0,REQUIRED-int(e.frontier.delivered)) if e.has("frontier") else 0

static func unreserved(e: Dictionary) -> int:
	return remaining(e) if e.has("frontier") and e.frontier.booked=="" else 0

static func supply(e: Dictionary, units: int, player: bool=true) -> void:
	if not e.has("frontier") or e.frontier.phase!="shortage":return
	var used:=mini(remaining(e),units)
	e.frontier.delivered+=used
	if player:e.frontier.player_units+=used
	if remaining(e)==0:
		e.frontier.phase="restoring"
		e.frontier.repair_cycle=e.market.cycle

static func advance(e: Dictionary) -> void:
	if not e.has("frontier"):return
	if e.frontier.phase=="restoring" and e.market.cycle>e.frontier.repair_cycle:
		e.frontier.phase="recovered"
	elif e.frontier.phase=="shortage" and e.frontier.booked=="" and e.market.cycle>=e.frontier.opened+6:
		supply(e,REQUIRED,false) # Port carrier arrives if the player chose other business.

static func offer(d: Dictionary) -> bool:
	return d.economy.has("frontier") and remaining(d.economy)>0 and d.economy.frontier.booked=="" and d.flight.dock in ["haven","relay"]

static func note(e: Dictionary) -> String:
	if not e.has("frontier"):return ""
	var f: Dictionary=e.frontier
	match f.phase:
		"shortage":
			if f.booked!="":return "麦穗站 · 三号温室减产\n补给委托已安排，站员等候交付。缺口已预留，自营配件按常规收购。"
			return "麦穗站 · 三号温室减产\n尚缺 %dU 工程配件 · 食品出口减少。送达配件投入维修，超额部分常规收购；没有倒计时。" % remaining(e)
		"restoring":
			return "麦穗站 · 配件到齐，正在恢复\n林禾：站员已接手安装。完成下一段跨站航程后恢复生产，无需驻站等待。"
		"recovered":
			return "麦穗站 · 三号温室恢复生产\n%s食品出口库存将随正常航次逐步回升。" % ("林禾：谢谢你送来的配件。" if f.player_units>0 else "港务承运商已送达配件。")
	return ""
