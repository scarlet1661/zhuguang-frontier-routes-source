extends RefCounted
## Storage cells, not an economy migration: one existing U occupies one S-1 cell.
const FLOOR_BAYS=[0,1,3]
const BAY_ORDER=[0,1,3,2,4]
const BAY_CAPACITY=[8,8,4,8,4]
const SMALL=Vector3(.54,.50,.50)
const LARGE=Vector3(1.115,1.035,.50)
const PALLET=Vector3(1.20,1.24,1.10)
const Economy=preload("res://src/economy.gd")

static func cells(upper: bool=false) -> Array:
	var result: Array=[]
	for i in (4 if upper else 8):result.append({})
	return result

static func profile(contents: Array, upper: bool=false) -> Dictionary:
	var packages: Array=[];var units:=0;var used: Array[int]=[];var high:=.18
	# Ledger cells allocate capacity; visible cases are packed bottom-up on each pallet.
	# Trade enters from the end of the ledger and must never start on an unsupported top layer.
	var packed: Array=contents.filter(func(item):return not item.is_empty())
	for i in packed.size():
		if i in used:continue
		var item: Dictionary=packed[i];var large:=false
		if not upper and i%4==0 and item.kind=="equipment":
			large=i+4<=packed.size()
			if large:
				for j in range(i,i+4):large=large and packed[j]==item
		var n:=4 if large else 1
		for j in range(i,i+n):used.append(j)
		var col: int=i%2;var level: int=0 if upper else (i/2)%2;var row: int=i/2 if upper else i/4
		var size: Vector3=LARGE if large else SMALL
		var at:=Vector3(0 if large else (col-.5)*.575,.18+level*.535,(row-.5)*.525)
		packages.append({"at":at,"size":size,"kind":item.kind,"code":"L-4" if large else "S-1","units":n,"role":item.get("role","trade")})
		units+=n;high=maxf(high,at.y+size.y)
	return {"kind":"mixed","units":units,"count":packages.size(),"size":Vector3(1.15,high,1.025),"packages":packages,"contents":contents.duplicate(true),"upper":upper}

static func plan(d: Dictionary) -> Array:
	var bins: Array=[]
	for i in 5:bins.append(cells(i in [2,4]))
	var addresses: Array=[]
	var capacity: int=Economy.capacity(d.economy)
	for bay in BAY_ORDER:
		for cell in BAY_CAPACITY[bay]:addresses.append(Vector2i(bay,cell))
	var contract: int=0 if d.stage in ["available","delivered","settled"] else int(d.loaded)*4
	for i in contract:
		var a: Vector2i=addresses[i]
		var kind: String="equipment" if d.order_key=="bulk" or (d.order_key=="greenhouse" and i<4) else ("medical" if d.order_key=="medical" else "supplies")
		bins[a.x][a.y]={"kind":kind,"role":"contract"}
	# Replay the existing ledger into stable cells, rather than sorting by commodity.
	# New racks append capacity: buying an upgrade never moves existing cases upstairs.
	var trade_addresses: Array[Vector2i]=[]
	var reserved: int=maxi(contract,Economy.reserved(d))
	for i in range(23,reserved-1,-1):trade_addresses.append(addresses[i])
	for i in range(24,capacity):trade_addresses.append(addresses[i])
	var stored: Array=trade_cells(d.economy,trade_addresses.size())
	for i in stored.size():
		if stored[i].is_empty():continue
		var good: String=stored[i];var a: Vector2i=trade_addresses[i]
		bins[a.x][a.y]={"kind":"medical" if good=="medicine" else "trade","role":"trade","good":good}
	var result: Array=[]
	for i in 5:result.append(profile(bins[i],i in [2,4]))
	return result

static func counts(manifest: Array) -> Array:
	var result: Array=[]
	for bay in manifest:result.append(int(bay.units))
	return result

static func trade_cells(e: Dictionary, count: int) -> Array:
	var slots: Array=[];slots.resize(count);slots.fill("")
	# Historical loads may exceed today's reserved free space. Temporary overflow
	# exists only during replay; valid current inventory always fits the real cells.
	for entry in e.ledger:
		if entry.kind not in ["buy","sell"]:continue
		var good: String=entry.good
		for unit in int(entry.qty):
			if entry.kind=="buy":
				var empty: int=slots.find("")
				if empty<0:slots.append(good)
				else:slots[empty]=good
			else:
				var last: int=slots.rfind(good)
				if last>=0:slots[last]=""
		for i in range(count,slots.size()):
			if slots[i].is_empty():continue
			var empty: int=slots.find("")
			if empty>=0 and empty<count:slots[empty]=slots[i];slots[i]=""
	var exact:=true
	for good in Economy.goods(e):exact=exact and slots.count(good)==int(e.hold[good].units)
	# Legacy/test snapshots without a complete trade ledger still display exact quantities.
	if not exact:
		slots=[];slots.resize(count);slots.fill("");var cursor:=0
		for good in Economy.goods(e):
			for unit in int(e.hold[good].units):
				if cursor<count:slots[cursor]=good;cursor+=1
	slots.resize(count)
	return slots

static func label_text(p: Dictionary, bay: int, d: Dictionary) -> String:
	var id: String="R-%02d" % (1 if bay==2 else 2) if bay in [2,4] else "P-%02d" % (FLOOR_BAYS.find(bay)+1)
	var text: String="%s · %d/%d U" % [id,p.units,BAY_CAPACITY[bay]]
	if p.contents.any(func(item):return item.get("good","")=="medicine"):
		text+="\n药品品质 %.1f%%" % float(d.economy.hold.medicine.quality)
	if p.contents.any(func(item):return item.get("role","")=="contract" and item.get("kind","")=="medical"):
		text+="\n冷藏 / 品质 %.1f%%" % float(d.voyage.quality)
	return text

static func strapped(p: Dictionary, secured: bool) -> bool:
	return secured or p.packages.all(func(item):return item.role=="trade")

static func summary(d: Dictionary) -> String:
	var small:=0;var large:=0
	for bay in plan(d):
		for p in bay.packages:
			if p.code=="L-4":large+=1
			else:small+=1
	return "%d 小箱 · %d 大箱" % [small,large]

static func rules(d: Dictionary) -> String:
	return "S-1 小箱：1U · 0.57×0.52×0.50m\nL-4 设备箱：4U · 1.15×1.05×0.50m\n宽×高×深，含把手、绑带向上取整。\n3 个主托盘：每盘8小箱或2大箱。\n扩展架：每级4小箱，仅放S-1。\n当前上限：%d小箱，或6大箱＋%d小箱。\n货梯单次包络：1.20×1.24×1.10m（含托盘）。\n自动配载，无需手动摆箱。" % [Economy.capacity(d.economy),Economy.capacity(d.economy)-24]
