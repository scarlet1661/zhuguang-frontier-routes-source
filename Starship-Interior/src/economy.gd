extends RefCounted
## All prices, capacity and ledger rules are shared by the UI and saved campaign.
const CAPACITY := 24
const Greenhouse = preload("res://src/greenhouse.gd")
const BASE_GOODS := ["water","food","medicine","ore"]
const PORT_NAMES := {"haven":"启明港","relay":"远望站","meadow":"麦穗站"}
const UPGRADES := {
 "hold":{"name":"模块货架","prices":[900,1800]},
 "insulation":{"name":"冷藏隔热","prices":[700,1400]},
 "reliability":{"name":"冗余控制","prices":[800,1600]}
}

static func level(e: Dictionary, key: String) -> int:
	var value:=0
	for entry in e.ledger:
		if entry.kind=="upgrade" and entry.get("key")==key: value=int(entry.level)
	return value

static func capacity(e: Dictionary) -> int:
	return CAPACITY+4*level(e,"hold")

static func upgrade_quote(d: Dictionary, key: String) -> Dictionary:
	if not key in UPGRADES: return {"ok":false,"message":"未知改装。"}
	if d.flight.dock.is_empty(): return {"ok":false,"message":"停靠后才能改装。"}
	if not d.stage in ["available","settled"]: return {"ok":false,"message":"当前委托结算后才能改装；已接单请先完成运输与结算。"}
	var current:=level(d.economy,key)
	if current>=2: return {"ok":false,"message":"已安装最高等级。"}
	var price: int=UPGRADES[key].prices[current]
	if d.credits<price: return {"ok":false,"message":"需要 %d CR，还差 %d CR。" % [price,price-int(d.credits)]}
	return {"ok":true,"key":key,"level":current+1,"price":price,"port":d.flight.dock,"revision":d.economy.ledger.size()}

static func upgrade_gain(key: String, current: int) -> String:
	if current==2:
		match key:
			"hold": return "已装备 32 U · 比出厂多 8 单位\n工程委托后仍余 12U · 原装仅余 4U"
			"insulation": return "已装备 0.08°C/s 隔热 · 原装 0.18°C/s\n4→8°C 缓冲约 50 秒 · 原装约 22 秒"
			"reliability": return "已装备 10% 冷链可触发航次故障率 · 原装 40%\n下次接单／自由起航生效；事故后下一航次仍无事故"
	var next:=mini(2,current+1)
	match key:
		"hold": return "%d → %d U · 多装 %d 单位\n工程委托占 20U，余舱 %d → %dU 可做贸易" % [24+4*current,24+4*next,4*(next-current),4+4*current,4+4*next]
		"insulation": return "故障升温 %.2f → %.2f°C/s\n4→8°C 缓冲约 %d → %d 秒 · 不恢复已损品质" % [[.18,.12,.08][current],[.18,.12,.08][next],int(4/[.18,.12,.08][current]),int(4/[.18,.12,.08][next])]
		"reliability": return "冷链可触发航次故障率 %d%% → %d%%\n下次接单／自由起航生效；事故后下一航次仍无事故" % [[40,25,10][current],[40,25,10][next]]
	return ""

const ORDERS := {
	"greenhouse":{"name":"温室循环泵补给","batches":["循环泵组件","配套管路与备件"],"gross":1100,"note":"送往麦穗站 · 8U 常温配件 · 一键交付，由站员安装"},
	"relief":{"name":"边境补给","batches":["净水补给","营养食品","常温医疗包"],"gross":1200,"note":"常温委托 · 12 单位 · 留出一半货舱做贸易"},
	"medical":{"name":"医疗专送","batches":["密封医疗箱"],"gross":900,"note":"冷藏委托 · 4 单位 · 要求 2–8°C"},
	"bulk":{"name":"工程物资","batches":["结构件","维修组件","管路组件","线缆盘","工程耗材"],"gross":1700,"note":"重载委托 · 20 单位 · 无需本金，固定收入最高"}
}
const GOODS := ["water","food","medicine","ore","parts"]
const NAMES := {"water":"净水","food":"食品","medicine":"药品","ore":"矿料","parts":"工程配件"}
# Reference prices and normal stock. Historical ledger entries retain these prices.
const MARKET := {
	"haven":{"water":[38,30,48],"food":[60,48,40],"medicine":[180,145,12],"ore":[130,110,12],"parts":[95,75,32]},
	"relay":{"water":[110,90,12],"food":[165,135,16],"medicine":[330,270,8],"ore":[45,35,60],"parts":[115,90,24]},
	"meadow":{"water":[65,50,24],"food":[38,30,48],"medicine":[250,200,10],"ore":[85,65,20],"parts":[150,120,12]}
}

static func initial(balance: int=0, paid: Array=[], dynamic: bool=true) -> Dictionary:
	var e := {"opening":balance,"legacy_paid":paid.duplicate(),"hold":{},"stocks":{},"ledger":[]}
	for good in BASE_GOODS: e.hold[good]={"units":0,"cost":0}
	e.hold.medicine.quality=100.0
	for port in ["haven","relay"]:
		e.stocks[port]={}
		for good in BASE_GOODS: e.stocks[port][good]=MARKET[port][good][2]
	if dynamic:
		enable_market(e,"haven")
		enable_frontier(e)
	return e

static func goods(e: Dictionary) -> Array:
	return GOODS if e.has("frontier") else BASE_GOODS

static func stations(e: Dictionary) -> Array:
	return MARKET.keys() if e.has("frontier") else ["haven","relay"]

static func enable_frontier(e: Dictionary) -> void:
	if e.has("frontier"):return
	e.frontier=Greenhouse.initial(int(e.market.cycle))
	e.hold.parts={"units":0,"cost":0}
	for port in ["haven","relay"]:e.stocks[port].parts=MARKET[port].parts[2]
	e.stocks.meadow={}
	for good in GOODS:e.stocks.meadow[good]=MARKET.meadow[good][2]
	e.stocks.meadow.food=8
	e.stocks.meadow.parts=0 # Needed pump parts are unavailable locally during the shortage.
	e.ledger.append({"kind":"frontier_open","delta":0,"cycle":e.market.cycle})

static func destination(d: Dictionary) -> String:
	return d.destination if d.destination in MARKET and d.destination!=d.flight.dock else other(d.flight.dock)

static func enable_market(e: Dictionary, port: String) -> void:
	if e.has("market"): return
	e.market={"cycle":0,"last_port":port}
	e.ledger.append({"kind":"market_open","delta":0,"port":port})

static func focus(e: Dictionary, port: String, ahead: int=0) -> String:
	if port=="meadow" and Greenhouse.unreserved(e)>0:return "parts"
	return BASE_GOODS[(int(e.get("market",{}).get("cycle",0))+ahead+(3 if port=="haven" else 0))%4]

static func market_note(e: Dictionary, port: String) -> String:
	return "第 %d 轮 · %s需求上升" % [int(e.market.cycle)+1,NAMES[focus(e,port)]] if e.has("market") else "旧版固定行情"

static func availability(e: Dictionary, port: String, good: String) -> String:
	var ratio:=float(e.stocks[port][good])/float(MARKET[port][good][2])
	return "紧缺" if ratio<0.6 else ("富余" if ratio>1.3 else "平稳")

static func unit_price(e: Dictionary, port: String, good: String, buying: bool, stock: int=-1, supplied: int=0) -> int:
	var base: int=MARKET[port][good][0 if buying else 1]
	if not e.has("market"): return base
	if stock<0: stock=int(e.stocks[port][good])
	# Both sides price the same inventory edge: buying S->S-1 costs more than
	# selling S-1->S can return. This also holds at caps and rounding boundaries.
	var edge:=maxi(0,stock-(1 if buying else 0))
	var normal: int=MARKET[port][good][2]
	var demand:=0.35 if focus(e,port)==good else 0.0
	if port=="meadow" and good=="parts":demand=0.4 if Greenhouse.unreserved(e)>supplied else 0.0
	var factor:=clampf(1.0+0.45*float(normal-edge)/maxi(24,normal)+demand,0.65,1.65)
	return maxi(1,int(ceil(base*factor)) if buying else int(floor(base*factor)))

static func trade_total(e: Dictionary, port: String, good: String, qty: int, buying: bool, quality: float=100.0) -> int:
	if not e.has("market"): return int(floor(MARKET[port][good][0 if buying else 1]*qty*quality/100.0))
	var total:=0
	for i in qty:
		var stock: int=int(e.stocks[port][good])+(-i if buying else i)
		# Parts assigned to the greenhouse leave sale inventory immediately.
		if not buying and port=="meadow" and good=="parts":stock-=mini(i,Greenhouse.unreserved(e))
		total+=int(floor(unit_price(e,port,good,buying,stock,i if not buying else 0)*quality/100.0))
	return total

static func sale_total(d: Dictionary, port: String, good: String) -> int:
	return trade_total(d.economy,port,good,int(d.economy.hold[good].units),false,float(d.economy.hold.medicine.quality) if good=="medicine" else 100.0)

static func projected_market(e: Dictionary, port: String) -> Dictionary:
	if not e.has("market") or e.market.last_port==port: return e
	# Only pricing state is copied. Forecasting never changes real stock, money,
	# ledger or cargo, and does not copy the whole campaign history per UI frame.
	var projected:={"market":e.market.duplicate(true),"stocks":e.stocks.duplicate(true),"ledger":[]}
	if e.has("frontier"):projected.frontier=e.frontier.duplicate(true)
	advance_market(projected,port)
	return projected

static func projected_sale_total(d: Dictionary, port: String, good: String) -> int:
	return trade_total(projected_market(d.economy,port),port,good,int(d.economy.hold[good].units),false,float(d.economy.hold.medicine.quality) if good=="medicine" else 100.0)

static func break_even(e: Dictionary, port: String, qty: int, cost: int) -> float:
	if trade_total(e,port,"medicine",qty,false)<cost: return -1.0
	var low:=0
	var high:=1000
	while low<high:
		var mid:=int((low+high)/2)
		if trade_total(e,port,"medicine",qty,false,float(mid)/10.0)>=cost: high=mid
		else: low=mid+1
	return float(low)/10.0

static func advance_market(e: Dictionary, port: String) -> bool:
	if not e.has("market") or port==e.market.last_port: return false
	e.market.cycle+=1
	e.market.last_port=port
	Greenhouse.advance(e)
	restock(e)
	for station in stations(e):
		var good:=focus(e,station)
		e.stocks[station][good]=maxi(0,int(e.stocks[station][good])-6)
	e.ledger.append({"kind":"market_tick","delta":0,"port":port,"cycle":e.market.cycle})
	return true

static func integer(value: Variant) -> bool:
	return (value is int or value is float) and is_finite(float(value)) and float(value)==floorf(float(value)) and absf(float(value))<1000000000

static func units(e: Dictionary) -> int:
	var total := 0
	for good in goods(e): total+=int(e.hold[good].units)
	return total

static func basis(e: Dictionary) -> int:
	var total := 0
	for good in goods(e): total+=int(e.hold[good].cost)
	return total

static func reserved(d: Dictionary) -> int:
	return ORDERS[d.order_key].batches.size()*4 if d.stage in ["loading","checks","fault","ready","rendezvous","handover"] else 0

static func net(key: String) -> int:
	return ORDERS[key].gross-70

static func offer(key: String, own_units: int=0, limit: int=CAPACITY) -> Dictionary:
	# Read-only comparison of new orders; never reprice a saved contract/ledger.
	var count: int=ORDERS[key].batches.size()*4
	var maximum:=net(key)
	var loss: int=int(ORDERS[key].gross/2) if key=="medical" else 0
	return {"units":count,"free":maxi(0,limit-count-own_units),"shortfall":maxi(0,count+own_units-limit),"maximum":maximum,"minimum":maximum-loss,"cold":key=="medical"}

static func route_margins(port: String, e: Dictionary={}, target: String="") -> String:
	if e.is_empty(): e=initial(0,[],false)
	if target.is_empty():target=other(port)
	var projected:=projected_market(e,target)
	var parts: Array[String]=[]
	for good in goods(e):
		parts.append("%s %+d%s" % [NAMES[good],unit_price(projected,target,good,false)-unit_price(e,port,good,true)," 冷藏" if good=="medicine" else ""])
	return " / ".join(parts)

static func invoice(d: Dictionary) -> Dictionary:
	var legacy: bool=d.voyage.legacy
	var quality:=100 if legacy or d.order_key!="medical" else int(floor(d.voyage.quality))
	var gross: int=ORDERS[d.order_key].gross
	var parts:=120 if legacy else int(d.voyage.parts)
	var loss:=int(floor(gross*(100-quality)/200.0))
	return {"gross":gross,"service":70,"parts":parts,"fuel":0,"loss":loss,"quality":quality,"net":gross-70-parts-loss}

static func sell_price(d: Dictionary, port: String, good: String) -> float:
	return float(unit_price(d.economy,port,good,false))*(float(d.economy.hold.medicine.quality)/100.0 if good=="medicine" else 1.0)

static func other(port: String) -> String:
	return "relay" if port=="haven" else "haven"

static func quote(d: Dictionary, good: String, qty: int, buying: bool) -> Dictionary:
	var port: String=d.flight.dock
	if not port in stations(d.economy): return {"ok":false,"message":"航行中只能查看行情；停靠后才能交易。"}
	if not good in goods(d.economy) or qty<1 or qty>capacity(d.economy): return {"ok":false,"message":"数量须为 1–%d 单位。" % capacity(d.economy)}
	var e: Dictionary=d.economy
	var held: Dictionary=e.hold[good]
	var quality:=100.0 if buying or good!="medicine" else float(held.quality)
	var total := trade_total(e,port,good,qty,buying,quality)
	if buying:
		if qty>int(e.stocks[port][good]): return {"ok":false,"message":"本站库存不足，请减少购买数量。"}
		if units(e)+reserved(d)+qty>capacity(e): return {"ok":false,"message":"货位不足：已为整单委托预留空间，请减少数量。"}
		if total>int(d.credits): return {"ok":false,"message":"余额不足。先完成无需本金的运输委托可赚取本金。"}
	else:
		if qty>int(held.units): return {"ok":false,"message":"自营货物不足；委托货物不能出售。"}
	var cost := total if buying else (int(held.cost) if qty==int(held.units) else int(floor(float(held.cost)*qty/maxi(1,int(held.units)))))
	var profit: int = trade_total(projected_market(e,destination(d)),destination(d),good,qty,false)-total if buying else total-cost
	return {"ok":true,"port":port,"good":good,"qty":qty,"buying":buying,"total":total,"cost":cost,"profit":profit,"quality":quality,"revision":e.ledger.size(),"cycle":int(e.get("market",{}).get("cycle",-1)),"message":"报价有效"}

static func apply_trade(d: Dictionary, q: Dictionary) -> void:
	var e: Dictionary=d.economy
	var sign_value := 1 if q.buying else -1
	if q.good=="medicine" and q.buying:
		var held: Dictionary=e.hold.medicine
		held.quality=(float(held.quality)*int(held.units)+100.0*int(q.qty))/(int(held.units)+int(q.qty))
	d.credits+=-sign_value*int(q.total)
	e.hold[q.good].units+=sign_value*int(q.qty)
	e.hold[q.good].cost+=sign_value*int(q.cost)
	e.stocks[q.port][q.good]-=sign_value*int(q.qty)
	if e.hold.medicine.units==0: e.hold.medicine.quality=100.0
	e.ledger.append({"kind":"buy" if q.buying else "sell","port":q.port,"good":q.good,"qty":q.qty,"delta":-sign_value*int(q.total),"cost":q.cost,"profit":0 if q.buying else q.profit,"quality":q.quality})
	if e.has("market"):
		e.ledger[-1].rules=3
		e.ledger[-1].cycle=e.market.cycle
	if not q.buying and q.port=="meadow" and q.good=="parts":
		var used:=mini(int(q.qty),Greenhouse.unreserved(e))
		e.stocks.meadow.parts-=used
		Greenhouse.supply(e,used)

static func settle(d: Dictionary, id: String) -> void:
	var bill:=invoice(d)
	d.credits+=bill.net
	d.paid.append(id)
	var entry:={"kind":"contract","id":id,"order":d.order_key,"delta":bill.net}
	if not d.voyage.legacy:
		entry.rules=2
		entry.parts=bill.parts
		entry.loss=bill.loss
		entry.quality=bill.quality
	d.economy.ledger.append(entry)
	if d.order_key=="greenhouse":Greenhouse.supply(d.economy,8)
	if not d.economy.has("market"): restock(d.economy)

static func restock(e: Dictionary) -> void:
	# Shared by market arrivals and historical fixed-price contract replay.
	for port in stations(e):
		for good in goods(e):
			var normal: int=MARKET[port][good][2]
			if port=="meadow" and good=="food" and e.frontier.phase!="recovered":normal=8
			if port=="meadow" and good=="parts" and e.frontier.phase=="shortage":normal=0
			e.stocks[port][good]=int(move_toward(float(e.stocks[port][good]),float(normal),8))

static func valid(d: Dictionary) -> bool:
	if not d.get("order_key") in ORDERS or not d.get("economy") is Dictionary: return false
	var e: Dictionary=d.economy
	if not e.has_all(["opening","legacy_paid","hold","stocks","ledger"]): return false
	if not integer(e.opening) or e.opening<0 or not e.legacy_paid is Array or not e.ledger is Array: return false
	if e.opening!=e.legacy_paid.size()*1010: return false
	var paid: Array=[]
	for id in e.legacy_paid:
		if not id is String or id in paid: return false
		paid.append(id)
	var replay := initial(int(e.opening),paid,false)
	var balance: int=e.opening
	for entry in e.ledger:
		if not entry is Dictionary or not entry.has_all(["kind","delta"]) or not integer(entry.delta): return false
		if entry.kind=="market_open":
			if replay.has("market") or entry.delta!=0 or not entry.get("port") in stations(replay): return false
			enable_market(replay,entry.port)
		elif entry.kind=="frontier_open":
			if replay.has("frontier") or not replay.has("market") or entry.delta!=0 or entry.get("cycle")!=replay.market.cycle:return false
			enable_frontier(replay)
		elif entry.kind=="greenhouse_accept":
			if not replay.has("frontier") or Greenhouse.remaining(replay)==0 or replay.frontier.booked!="" or entry.delta!=0 or not entry.get("id") is String or entry.id in paid:return false
			replay.frontier.booked=entry.id
		elif entry.kind=="market_tick":
			if not replay.has("market") or entry.delta!=0 or not entry.get("port") in stations(replay) or entry.get("cycle")!=replay.market.cycle+1: return false
			if not advance_market(replay,entry.port): return false
		elif entry.kind=="contract":
			if not entry.has_all(["id","order"]) or not entry.id is String or entry.id in paid or not entry.order in ORDERS: return false
			var expected: int=ORDERS[entry.order].gross-190
			if entry.has("rules"):
				if entry.rules!=2 or not entry.has_all(["parts","loss","quality"]): return false
				if (entry.parts!=0 and entry.parts!=120) or not integer(entry.quality) or entry.quality<0 or entry.quality>100: return false
				if entry.order!="medical" and entry.quality!=100: return false
				if entry.loss!=int(floor(ORDERS[entry.order].gross*(100-entry.quality)/200.0)): return false
				expected=net(entry.order)-int(entry.parts)-int(entry.loss)
			if entry.delta!=expected: return false
			if entry.order=="greenhouse":
				if not replay.has("frontier") or replay.frontier.booked!=entry.id:return false
				Greenhouse.supply(replay,8)
			paid.append(entry.id)
			if not replay.has("market"): restock(replay)
		elif entry.kind=="upgrade":
			if not entry.has_all(["key","level","port"]) or not entry.key in UPGRADES or not entry.port in stations(replay): return false
			var prior:=level(replay,entry.key)
			if not integer(entry.level) or prior>=2 or entry.level!=prior+1: return false
			if entry.delta!=-UPGRADES[entry.key].prices[prior]: return false
			replay.ledger.append(entry.duplicate(true))
		elif entry.kind=="maintenance":
			if entry.get("part")!="coolant_pump" or entry.delta!=-120: return false
		elif entry.kind in ["buy","sell"]:
			if not entry.has_all(["port","good","qty","cost","profit"]) or not entry.port in stations(replay) or not entry.good in goods(replay): return false
			if not integer(entry.qty) or entry.qty<1 or entry.qty>capacity(replay) or not integer(entry.cost) or not integer(entry.profit): return false
			var buying: bool=entry.kind=="buy"
			var sign_value := 1 if buying else -1
			var quality: Variant=entry.get("quality",100.0)
			if not (quality is int or quality is float) or not is_finite(float(quality)) or quality<0 or quality>100: return false
			if (buying or entry.good!="medicine") and quality!=100: return false
			if replay.has("market"):
				if entry.get("rules")!=3 or entry.get("cycle")!=replay.market.cycle: return false
			elif entry.has("rules"): return false
			var total:=trade_total(replay,entry.port,entry.good,int(entry.qty),buying,float(quality))
			var held: Dictionary=replay.hold[entry.good]
			var cost := total if buying else (int(held.cost) if entry.qty==held.units else int(floor(float(held.cost)*entry.qty/maxi(1,int(held.units)))))
			if entry.delta!=-sign_value*total or entry.cost!=cost or entry.profit!=(0 if buying else total-cost): return false
			held.units+=sign_value*int(entry.qty)
			held.cost+=sign_value*cost
			replay.stocks[entry.port][entry.good]-=sign_value*int(entry.qty)
			if not buying and entry.port=="meadow" and entry.good=="parts":
				var used:=mini(int(entry.qty),Greenhouse.unreserved(replay))
				replay.stocks.meadow.parts-=used
				Greenhouse.supply(replay,used)
			if held.units<0 or held.cost<0 or replay.stocks[entry.port][entry.good]<0 or units(replay)>capacity(replay): return false
		else: return false
		balance+=int(entry.delta)
		if balance<0: return false
	if balance!=d.credits or paid!=d.paid: return false
	if e.has("frontier")!=replay.has("frontier"):return false
	if replay.has("frontier"):
		if not e.frontier is Dictionary or e.frontier.size()!=replay.frontier.size():return false
		for key in replay.frontier:
			if e.frontier.get(key)!=replay.frontier[key]:return false
	if e.has("market")!=replay.has("market"): return false
	if replay.has("market"):
		if not e.market is Dictionary or e.market.get("cycle")!=replay.market.cycle or e.market.get("last_port")!=replay.market.last_port: return false
	if not e.hold is Dictionary or not e.stocks is Dictionary: return false
	if not e.hold.get("medicine") is Dictionary: return false
	var quality: Variant=e.hold.medicine.get("quality")
	if not (quality is int or quality is float) or not is_finite(float(quality)) or quality<0 or quality>100: return false
	# JSON numbers may be floats; compare numeric leaves instead of dictionary hashes.
	for good in goods(replay):
		if not e.hold.get(good) is Dictionary or not e.hold[good].has_all(["units","cost"]): return false
		if e.hold[good].units!=replay.hold[good].units or e.hold[good].cost!=replay.hold[good].cost: return false
	for port in stations(replay):
		if not e.stocks.get(port) is Dictionary: return false
		for good in goods(replay):
			if e.stocks[port].get(good,-1)!=replay.stocks[port][good]: return false
	return units(e)+reserved(d)<=capacity(e)
