extends RefCounted
## The only authority for contract progress, inventory and credits.
signal changed
signal voyage_notice(message: String)
const Economy = preload("res://src/economy.gd")
const Cold = preload("res://src/cold_chain.gd")
var voyage_dirty:=false
var voyage_clock:=0.0

const STAGES := ["available","loading","checks","fault","ready","rendezvous","handover","delivered","settled"]
const BATCHES := ["净水补给", "营养食品", "医疗物资"]
const PORTS := {"haven":{"name":"启明港 · 07 号泊位","point":Vector3.ZERO},"relay":{"name":"远望站 · 02 号泊位","point":Vector3(0,0,-6000)},"meadow":{"name":"麦穗站 · 03 号泊位","point":Vector3(-4800,0,-3000)}}
var path := "user://border_relief.json"
var data: Dictionary = {}
var warning := ""
var read_only := false
var source_token := ""

func initial() -> Dictionary:
	return {"serial":1,"stage":"available","loaded":0,"secured":false,"life":false,"power":false,"spare_issued":false,"spare":false,"fault_step":0,"credits":0,"paid":[],"journal":[],"receipt":{},"transport":true,"destination":"relay","flight":{"dock":"haven","pos":[0.0,0.0,0.0],"yaw":0.0,"pitch":0.0},"order_key":"relief","economy":Economy.initial(),"voyage":Cold.initial()}

func _init(save_path: String = "") -> void:
	if not save_path.is_empty(): path = save_path
	source_token = disk_token()
	data = initial()
	if not FileAccess.file_exists(path) and not FileAccess.file_exists(path+".bak"): return
	if FileAccess.file_exists(path):
		var header = parse_json(FileAccess.get_file_as_string(path))
		if header is Dictionary and header.get("version",0) is float and header.version>8:
			read_only=true
			warning="存档由较新版本创建，已保护文件；请使用对应版本，当前不会覆盖存档。"
			return
	var restored := read_save(path)
	if not restored.is_empty():
		data = restored
		resume_departure()
		return
	var backup := read_save(path+".bak")
	if not backup.is_empty():
		data = backup
		resume_departure()
		warning = "主存档校验失败，已恢复上一份备份。原文件保留，后续保存会另存损坏副本。"
	else:
		read_only = true
		warning = "存档无法读取或版本不兼容，已保护原文件。任务暂停写入，请保留存档并联系开发者。"

func contract_id() -> String:
	return "BR-%03d" % int(data.serial)

func order() -> Dictionary:
	return Economy.ORDERS[data.order_key]

func batch_count() -> int:
	return order().batches.size()

func batch_name(index: int) -> String:
	return order().batches[clampi(index,0,batch_count()-1)]

func choose_destination(id: String) -> Dictionary:
	if read_only or not free_flight() or data.flight.dock.is_empty() or not id in PORTS or id==data.flight.dock:
		return {"ok":false,"message":"停靠且没有进行中的委托时才能选择航线。"}
	var next:=fresh_contract() if data.stage=="settled" else data.duplicate(true)
	var switched: bool=next.order_key=="greenhouse" and id!="meadow"
	if switched:next.order_key="relief"
	next.destination=id
	return commit(next,"航线已选择："+PORTS[id].name+"。"+("未接取的温室补给已切换为普通补给。" if switched else ""))

func select_order(key: String) -> Dictionary:
	if read_only or data.stage!="available" or data.flight.dock.is_empty() or not key in Economy.ORDERS:
		return {"ok":false,"message":"停靠且没有进行中的委托时才能选择订单。"}
	if key=="greenhouse" and not Economy.Greenhouse.offer(data):return {"ok":false,"message":"温室补给已安排或配件已齐，请选择普通委托。"}
	var next:=data.duplicate(true)
	next.order_key=key
	if key=="greenhouse":next.destination="meadow"
	return commit(next,"已选择「"+Economy.ORDERS[key].name+"」。接单前仍可更换。")

func trade(quote: Dictionary) -> Dictionary:
	if read_only or not quote.get("ok",false) or not quote.has_all(["good","qty","buying","revision","port","total","cost","profit"]):
		return {"ok":false,"message":"请先生成有效报价。"}
	var current:=Economy.quote(data,quote.good,int(quote.qty),quote.buying)
	if not current.ok: return current
	for key in ["revision","port","total","cost","profit"]:
		if current[key]!=quote[key]: return {"ok":false,"message":"报价已过期，请重新预览，余额没有改变。"}
	var next:=data.duplicate(true)
	Economy.apply_trade(next,current)
	if Cold.has_cargo(next) and not next.flight.dock.is_empty(): next.voyage.prepared=true
	var message: String=("买入" if current.buying else "卖出")+" %d 单位%s · %s%d CR" % [current.qty,Economy.NAMES[current.good],"−" if current.buying else "+",current.total]
	if not current.buying: message+=" · 已实现利润 %+d CR" % int(current.profit)
	return commit(next,message)

func upgrade(quote: Dictionary) -> Dictionary:
	if read_only or not quote.get("ok",false) or not quote.has_all(["key","level","price","port","revision"]):
		return {"ok":false,"message":"请先预览改装。"}
	var current:=Economy.upgrade_quote(data,str(quote.key))
	if not current.ok: return current
	for key in ["level","price","port","revision"]:
		if current[key]!=quote[key]: return {"ok":false,"message":"改装报价已过期，请重新预览；余额未变。"}
	var next:=data.duplicate(true)
	next.credits-=int(current.price)
	next.economy.ledger.append({"kind":"upgrade","key":current.key,"level":current.level,"delta":-int(current.price),"port":current.port})
	return commit(next,"%s Mk.%d 已安装 · −%d CR。改装已保存。" % [Economy.UPGRADES[current.key].name,current.level,current.price])

func free_flight() -> bool:
	return data.stage in ["available","settled"] and not data.voyage.legacy

func fresh_contract() -> Dictionary:
	var fresh:=initial()
	fresh.serial=int(data.serial)+1
	for key in ["credits","economy","paid","journal","receipt","flight"]:
		fresh[key]=data[key].duplicate(true) if data[key] is Dictionary or data[key] is Array else data[key]
	fresh.voyage.previous_event=data.voyage.event
	fresh.destination=Economy.other(data.flight.dock)
	return fresh

func reset_voyage(d: Dictionary, previous: String) -> void:
	d.voyage=Cold.initial()
	d.voyage.previous_event=previous
	d.voyage.plan=Cold.upgraded_plan(randi_range(0,99),previous,Economy.level(d.economy,"reliability"))
	d.voyage.trigger_at=float(randi_range(14,22))
	d.voyage.prepared=Cold.has_cargo(d)
	d.spare=false
	d.spare_issued=false

func depart_free(snapshot: Dictionary, destination: String) -> bool:
	# Route, new voyage and departure commit together. No unpaid contract is skipped.
	if read_only or not free_flight() or data.flight.dock.is_empty() or not destination in PORTS or destination==data.flight.dock or snapshot.get("dock")!="": return false
	var next:=fresh_contract() if data.stage=="settled" else data.duplicate(true)
	var previous: String=data.voyage.event if data.voyage.elapsed>0 or data.stage=="settled" else data.voyage.previous_event
	if next.order_key=="greenhouse":next.order_key="relief" # A selected offer is not an accepted contract.
	reset_voyage(next,previous)
	next.destination=destination
	next.flight=snapshot.duplicate(true)
	next.secured=true
	next.life=true
	next.power=true
	return commit(next,"自由航次：前往"+PORTS[destination].name+"。自营货物已固定；到站按需出售，无委托报酬。").ok

func commit(next: Dictionary, message: String) -> Dictionary:
	next.journal.append(message)
	if next.journal.size()>40: next.journal.pop_front()
	if not persist(next): return {"ok":false,"message":"保存失败，本次操作未生效；原任务进度和余额保持不变。"}
	data=next
	changed.emit()
	return {"ok":true,"message":message}

func valid(d: Dictionary) -> bool:
	for key in initial():
		if not d.has(key): return false
	if not d.order_key in Economy.ORDERS: return false
	if not Cold.valid(d): return false
	var batches: int=Economy.ORDERS[d.order_key].batches.size()
	if not d.stage is String or not d.stage in STAGES: return false
	if not d.transport is bool or not d.destination in PORTS or not d.flight is Dictionary: return false
	var f: Dictionary=d.flight
	if not f.has_all(["dock","pos","yaw","pitch"]): return false
	if not (f.dock=="" or f.dock in PORTS) or not f.pos is Array or f.pos.size()!=3: return false
	for v in f.pos+[f.yaw,f.pitch]:
		if not (v is float or v is int) or not is_finite(float(v)) or absf(float(v))>25000: return false
	if absf(float(f.pitch))>0.81: return false
	if not f.dock.is_empty() and Vector3(f.pos[0],f.pos[1],f.pos[2]).distance_to(PORTS[f.dock].point)>0.1: return false
	if d.transport and d.stage in ["handover","delivered","settled"] and f.dock!=d.destination: return false
	for key in ["serial","loaded","fault_step","credits"]:
		if not (d[key] is int or d[key] is float): return false
		if float(d[key]) != floorf(float(d[key])): return false
	if d.serial<1 or d.loaded<0 or d.loaded>batches or d.fault_step<0 or d.fault_step>3 or d.credits<0: return false
	for key in ["secured","life","power","spare_issued","spare"]:
		if not d[key] is bool: return false
	if not d.paid is Array or not d.journal is Array or not d.receipt is Dictionary: return false
	for entry in d.journal:
		if not entry is String: return false
	var unique := {}
	for id in d.paid:
		if not id is String or unique.has(id): return false
		unique[id] = true
	if not Economy.valid(d): return false
	if d.order_key=="greenhouse" and d.stage!="available":
		if not d.economy.has("frontier") or d.economy.frontier.booked!=("BR-%03d" % int(d.serial)) or d.destination!="meadow" or d.voyage.legacy:return false
	if d.stage == "settled":
		if not ("BR-%03d" % int(d.serial)) in d.paid: return false
		for key in ["id","gross","service","parts","fuel","net"]:
			if not d.receipt.has(key): return false
		if d.receipt.id != "BR-%03d" % int(d.serial): return false
		var bill:=Economy.invoice(d)
		for key in bill:
			if d.receipt.get(key)!=bill[key]: return false
	elif ("BR-%03d" % int(d.serial)) in d.paid: return false
	if d.stage in ["checks","fault","ready","rendezvous","handover","delivered","settled"] and d.loaded!=batches: return false
	if d.stage in ["fault","ready","rendezvous","handover","delivered","settled"] and not (d.secured and d.life and d.power): return false
	if d.voyage.legacy and d.stage in ["ready","rendezvous","handover","delivered","settled"] and d.fault_step!=3: return false
	if not d.voyage.legacy:
		if d.stage=="fault" or d.fault_step!=0: return false
		if d.stage in ["ready","rendezvous","handover"] and Cold.has_cargo(d) and not d.voyage.prepared: return false
		if d.voyage.parts==120 and (not d.spare_issued or d.spare): return false
	if d.spare and not d.spare_issued: return false
	if d.fault_step==3 and (not d.spare_issued or d.spare): return false
	return true

func read_save(filename: String) -> Dictionary:
	if not FileAccess.file_exists(filename): return {}
	var f := FileAccess.open(filename,FileAccess.READ)
	if not f: return {}
	var envelope = parse_json(f.get_as_text())
	f.close()
	if not envelope is Dictionary: return {}
	if not Economy.integer(envelope.get("version",0)) or envelope.version<1 or envelope.version>8: return {}
	if not envelope.get("payload") is String or not envelope.get("sha256") is String: return {}
	var payload: String = envelope.payload
	if payload.sha256_text() != envelope.sha256: return {}
	var d = parse_json(payload)
	if d is Dictionary and envelope.version==1:
		# Keep the current legacy contract and its promised payout intact.
		# The next contract opts into transport; migration itself never writes.
		d.transport=false
		d.destination="relay"
		d.flight=initial().flight
	if d is Dictionary and envelope.version<3:
		if not d.get("paid") is Array or not Economy.integer(d.get("credits")) or d.credits!=d.paid.size()*1010: return {}
		d.order_key="relief"
		d.economy=Economy.initial(int(d.credits),d.paid,false)
	if d is Dictionary and envelope.version<4:
		if not d.get("economy") is Dictionary or not d.economy.get("hold") is Dictionary or not d.economy.hold.get("medicine") is Dictionary: return {}
		d.voyage=Cold.initial(envelope.version==1 or d.get("stage")!="available")
		d.economy.hold.medicine.quality=100.0
		if d.get("receipt") is Dictionary and not d.receipt.is_empty():
			d.receipt.loss=0
			d.receipt.quality=100
	if not d is Dictionary or not valid(d): return {}
	if envelope.version<6:
		if d.economy.has("market"): return {}
		Economy.enable_market(d.economy,d.flight.dock if not d.flight.dock.is_empty() else Economy.other(d.destination))
	elif not d.economy.has("market"): return {}
	if envelope.version<8:
		if d.economy.has("frontier"):return {}
		Economy.enable_frontier(d.economy)
	elif not d.economy.has("frontier"):return {}
	if not valid(d): return {}
	return d

func parse_json(text: String) -> Variant:
	var parser := JSON.new()
	if parser.parse(text) != OK: return null
	return parser.data

func persist(next: Dictionary) -> bool:
	if read_only or not valid(next): return false
	if disk_token()!=source_token:
		warning="磁盘存档已被其他实例更新，当前操作未保存。请退出并重新打开以载入最新进度。"
		return false
	var absolute := ProjectSettings.globalize_path(path)
	# Preserve the exact pre-frontier envelope before the first successful v8 write.
	for source in [path,path+".bak"]:
		if not FileAccess.file_exists(source):continue
		var header=parse_json(FileAccess.get_file_as_string(source))
		if header is Dictionary and Economy.integer(header.get("version",0)) and header.get("version",0)>0 and header.get("version",0)<8 and not read_save(source).is_empty():
			var backup_name:=absolute+".pre-frontier-v"+str(int(header.version))
			if not FileAccess.file_exists(backup_name) and DirAccess.copy_absolute(ProjectSettings.globalize_path(source),backup_name)!=OK:return false
			break
	if DirAccess.make_dir_recursive_absolute(absolute.get_base_dir()) != OK: return false
	for source in [path,path+".bak"]:
		if not FileAccess.file_exists(source): continue
		var header=parse_json(FileAccess.get_file_as_string(source))
		if header is Dictionary and Economy.integer(header.get("version",0)) and header.get("version",0)>0 and header.get("version",0)<7 and not read_save(source).is_empty():
			var backup_name:=absolute+".pre-upgrades-v"+str(int(header.version))
			if not FileAccess.file_exists(backup_name) and DirAccess.copy_absolute(ProjectSettings.globalize_path(source),backup_name)!=OK: return false
			break
	for source in [path,path+".bak"]:
		if not FileAccess.file_exists(source): continue
		var header=parse_json(FileAccess.get_file_as_string(source))
		if header is Dictionary and Economy.integer(header.get("version",0)) and header.get("version",0)>0 and header.get("version",0)<6 and not read_save(source).is_empty():
			var backup_name:=absolute+".pre-market-v"+str(int(header.version))
			if not FileAccess.file_exists(backup_name) and DirAccess.copy_absolute(ProjectSettings.globalize_path(source),backup_name)!=OK: return false
			break
	for source in [path,path+".bak"]:
		if not FileAccess.file_exists(source): continue
		var header=parse_json(FileAccess.get_file_as_string(source))
		if header is Dictionary and Economy.integer(header.get("version",0)) and header.get("version",0)>0 and header.get("version",0)<5 and not read_save(source).is_empty():
			var backup_name:=absolute+".pre-free-trade-v"+str(int(header.version))
			if not FileAccess.file_exists(backup_name) and DirAccess.copy_absolute(ProjectSettings.globalize_path(source),backup_name)!=OK: return false
			break
	for source in [path,path+".bak"]:
		if not FileAccess.file_exists(source): continue
		var header=parse_json(FileAccess.get_file_as_string(source))
		if header is Dictionary and Economy.integer(header.get("version",0)) and header.get("version",0)>0 and header.get("version",0)<4 and not read_save(source).is_empty():
			var backup_name:=absolute+".pre-coldchain-v"+str(int(header.version))
			if not FileAccess.file_exists(backup_name) and DirAccess.copy_absolute(ProjectSettings.globalize_path(source),backup_name)!=OK: return false
			break
	for source in [path,path+".bak"]:
		if not FileAccess.file_exists(source): continue
		var header=parse_json(FileAccess.get_file_as_string(source))
		if header is Dictionary and Economy.integer(header.get("version",0)) and header.get("version",0)>0 and header.get("version",0)<3 and not read_save(source).is_empty():
			var backup_name:=absolute+".pre-economy-v"+str(int(header.version))
			if not FileAccess.file_exists(backup_name) and DirAccess.copy_absolute(ProjectSettings.globalize_path(source),backup_name)!=OK: return false
			break
	if not FileAccess.file_exists(path+".pre-flight-v1"):
		# Also preserve a v1 backup when it was the recovery source for a bad primary.
		for source in [path,path+".bak"]:
			if not FileAccess.file_exists(source): continue
			var old_header=parse_json(FileAccess.get_file_as_string(source))
			if old_header is Dictionary and Economy.integer(old_header.get("version",0)) and old_header.get("version",0)==1 and not read_save(source).is_empty():
				if DirAccess.copy_absolute(ProjectSettings.globalize_path(source),absolute+".pre-flight-v1")!=OK: return false
				break
	var payload := JSON.stringify(next)
	var f := FileAccess.open(path+".tmp",FileAccess.WRITE)
	if not f: return false
	f.store_string(JSON.stringify({"version":8,"payload":payload,"sha256":payload.sha256_text()},"\t"))
	f.flush()
	var error := f.get_error()
	f.close()
	if error != OK or read_save(path+".tmp").is_empty(): return false
	# Never replace a good backup with an invalid primary.
	if FileAccess.file_exists(path):
		var old := read_save(path)
		var backup_path := absolute+".bak" if not old.is_empty() else absolute+".corrupt-"+str(Time.get_unix_time_from_system())
		if DirAccess.copy_absolute(absolute,backup_path) != OK: return false
	if DirAccess.rename_absolute(absolute+".tmp",absolute) != OK: return false
	source_token=disk_token()
	voyage_dirty=false
	return true

func disk_token() -> String:
	return FileAccess.get_sha256(path) if FileAccess.file_exists(path) else ""

func save_flight(snapshot: Dictionary) -> bool:
	var next:=data.duplicate(true)
	next.flight=snapshot.duplicate(true)
	if data.flight.dock.is_empty() and not snapshot.dock.is_empty() and snapshot.dock in PORTS:
		Economy.advance_market(next.economy,snapshot.dock)
	if not snapshot.dock.is_empty() and not next.voyage.legacy:
		next.voyage.temperature=4.0
		next.voyage.backup_on=false
	if not persist(next): return false
	data=next
	changed.emit()
	return true

func advance_voyage(delta: float) -> void:
	if read_only or not Cold.active(data): return
	voyage_clock+=delta
	if voyage_clock<0.25: return
	# Bounded increments make thermal damage independent of render frame rate.
	while voyage_clock>=0.25:
		voyage_clock-=0.25
		var notes:=Cold.advance(data,0.25)
		for note in notes:
			data.journal.append(note)
			if data.journal.size()>40: data.journal.pop_front()
			voyage_notice.emit(note)
	voyage_dirty=true
	changed.emit()

func arrived() -> bool:
	return not data.transport or data.flight.dock==data.destination

func checks_complete() -> bool:
	return data.secured and data.life and data.power and (not Cold.has_cargo(data) or data.voyage.prepared)

func prepare_departure(d: Dictionary) -> void:
	# Routine dock services are one atomic loading operation, with no timer.
	d.secured=true
	d.life=true
	d.power=true
	if Cold.has_cargo(d): d.voyage.prepared=true
	d.stage="rendezvous"

func resume_departure() -> void:
	# Upgrade only unfinished routine checks, in memory. Never clear a real fault,
	# restore cargo quality, alter a ledger or rewrite a save just by reading it.
	if not data.voyage.legacy and not Cold.broken(data) and not data.flight.dock.is_empty() and data.stage in ["checks","ready"]:
		prepare_departure(data)

func allowed(action: String) -> bool:
	if read_only: return false
	if action=="replace" and data.stage=="available" and data.credits<120: return false
	if Cold.allowed(data,action): return true
	match action:
		"accept": return (data.order_key!="greenhouse" or Economy.Greenhouse.offer(data)) and data.stage=="available" and not data.flight.dock.is_empty() and Economy.units(data.economy)+batch_count()*4<=Economy.capacity(data.economy)
		"load": return data.stage=="loading" and data.loaded<batch_count()
		"secure": return data.stage=="checks" and not data.secured
		"life": return data.stage=="checks" and not data.life
		"power": return data.stage=="checks" and not data.power
		"spare": return (data.stage in ["loading","checks","fault","ready","rendezvous"] or (data.stage=="available" and data.flight.dock.is_empty())) and not data.spare_issued
		"test": return data.stage=="checks" and checks_complete()
		"diagnose": return data.stage=="fault" and data.fault_step==0
		"isolate": return data.stage=="fault" and data.fault_step==1
		"replace": return data.stage=="fault" and data.fault_step==2 and data.spare
		"retest": return data.stage=="fault" and data.fault_step==3
		"release": return data.stage=="ready"
		"deliver": return data.stage in ["rendezvous","handover","delivered"] and not data.flight.dock.is_empty() and arrived() and not contract_id() in data.paid
		"dispatch": return data.stage=="rendezvous" and arrived()
		"handover": return data.stage=="handover" and arrived()
		"settle": return data.stage=="delivered" and not contract_id() in data.paid
		"next": return data.stage=="settled"
	return false

func act(action: String) -> Dictionary:
	if not allowed(action): return {"ok":false,"message":"当前条件不满足，任务与余额未改变。"}
	var next := data.duplicate(true)
	var message := ""
	if Cold.allowed(data,action):
		message=Cold.act(next,action)
		if action=="replace" and data.stage=="available":
			next.credits-=120
			next.economy.ledger.append({"kind":"maintenance","part":"coolant_pump","delta":-120})
			message="泵芯已更换，已支付 120 CR 并记入维护支出。回工程终端复测。"
		return commit(next,message)
	match action:
		"accept":
			next.stage = "loading"
			if not next.voyage.legacy:
				reset_voyage(next,data.voyage.event if data.voyage.elapsed>0 else data.voyage.previous_event)
			next.destination=Economy.destination(next)
			if next.order_key=="greenhouse":
				next.destination="meadow"
				next.economy.frontier.booked=contract_id()
				next.economy.ledger.append({"kind":"greenhouse_accept","delta":0,"id":contract_id()})
			message = "已接取 "+contract_id()+" · "+order().name+"。可在驾驶界面一次装齐 %d 单位物资。" % (batch_count()*4)
		"load":
			next.loaded = batch_count()
			if next.voyage.legacy:
				next.stage="checks"
			else:
				prepare_departure(next)
			message = "全部 %d 单位已装载并自动固定。常规准备完成，可直接离站。" % (batch_count()*4)
			if next.voyage.legacy: message="旧版合同物资已一次装齐，继续原有检查与维修约定。"
		"secure":
			next.secured = true
			message = "委托与自营货物固定完成，清单一致，%d / %d 货位已用。" % [batch_count()*4+Economy.units(data.economy),Economy.capacity(data.economy)]
		"life":
			next.life = true
			message = "生命保障检查通过：氧气储量正常、过滤器通畅、舱压稳定。"
		"power":
			next.power = true
			message = "供电检查通过：母线 48 V，储能 92%。仍需舰桥带载自检。"
		"spare":
			next.spare_issued = true
			next.spare = true
			message = "已领取备用冷却泵芯。领用暂不扣款，使用后在结算中计入 120。"
			if data.stage=="available": message="已领取备用泵芯。自由航次在实际更换时支付 120 CR；领用暂不扣款。"
		"test":
			if data.voyage.legacy:
				next.stage = "fault"
				message = "旧版合同自检中止：C-02 电流异常。保留原维修进度，请前往维修区诊断。"
			else:
				next.stage="ready"
				message="带载自检通过，可以签发航行许可。本单没有强制故障；冷藏货物请在航途中关注温度。"
		"diagnose":
			next.fault_step = 1
			message = "诊断：C-02 泵芯过流，流量 18%。先隔离回路，再更换泵芯。"
		"isolate":
			next.fault_step = 2
			message = "C-02 已隔离：0 V，可安全维护。生命保障回路仍在线。"
		"replace":
			next.spare = false
			next.fault_step = 3
			message = "新泵芯安装完成，备件已使用。请回工程终端恢复供电并复测。"
		"retest":
			next.stage = "ready"
			message = "复测通过：流量恢复 100%，冷却回路稳定。请在舰桥签发交接许可。"
		"release":
			next.stage = "rendezvous"
			message = "航行许可已签发。坐入驾驶舱中央座椅，按 C 自动前往"+PORTS[data.destination].name+"的巡航辅助。" if data.transport else "站内接驳许可已签发。请到货舱接驳终端，与接驳队确认交接窗口。"
		"dispatch":
			next.stage = "handover"
			message = "接驳队已确认舱压与接收窗口。请到货舱卸货交接。"
		"handover":
			next.stage = "delivered"
			message = "%d 单位委托物资已交给接驳队，自营货物留在货舱。前往生活区结算及交易。" % (batch_count()*4)
		"settle", "deliver":
			# Unloading and payment share one persisted state transition. A failed
			# save must leave both the visible cargo and the wallet untouched.
			next.stage = "settled"
			Economy.settle(next,contract_id())
			next.receipt = Economy.invoice(next)
			next.receipt.id=contract_id()
			message = "合同完成：%d − 70 服务费 − %d 部件费 − %d 货损 = %d CR。已保存到账。" % [order().gross,next.receipt.parts,next.receipt.loss,next.receipt.net]
		"next":
			next = fresh_contract()
			message = "本站订单已刷新。余额、自营货物和账本保留，可选择回程委托。"
	return commit(next,message)

func objective() -> Dictionary:
	if read_only: return {"station":"contracts","text":"存档已保护，请查看任务终端的提示"}
	if allowed("deliver"): return {"station":"bridge","text":"已到站：V 整船视角，一键卸货并结算"}
	if Cold.active(data) and Cold.broken(data):
		var v: Dictionary=data.voyage
		if v.step==0: return {"station":"engineering","text":"维修区：诊断冷链警报，可先去货舱保冷"}
		if v.event=="fan": return {"station":"engineering","text":"维修区：复位冷却风机"}
		if v.step==1: return {"station":"engineering","text":"维修区：隔离 C-02 冷却回路"}
		if v.step==2 and not data.spare: return {"station":"equipment","text":"装备气闸：领取泵芯；货舱可应急保冷"}
		if v.step==2: return {"station":"pump","text":"维修区左侧：更换冷却泵芯"}
		return {"station":"engineering","text":"维修区：恢复主冷却并复测"}
	match data.stage:
		"available": return {"station":"bridge","text":"自由航次：前往"+PORTS[data.destination].name} if data.flight.dock.is_empty() else {"station":"contracts","text":"V 买卖货物、选目的地，或接委托"}
		"loading": return {"station":"cargo","text":"停靠服务：一键装齐货物后出发"}
		"checks":
			if not data.secured: return {"station":"cargo","text":"货物已装齐，检查固定装置与清单"}
			if Cold.has_cargo(data) and not data.voyage.prepared: return {"station":"cargo","text":"货舱：设置冷藏柜并检查温度探头"}
			if not data.life: return {"station":"life","text":"生活区：检查生命保障"}
			if not data.power: return {"station":"engineering","text":"维修区：检查供电与储能"}
			return {"station":"bridge","text":"舰桥：启动带载自检"}
		"fault":
			if data.fault_step<2: return {"station":"engineering","text":"维修区："+("诊断冷却异常" if data.fault_step==0 else "隔离 C-02 回路")}
			if data.fault_step==2 and not data.spare: return {"station":"equipment","text":"装备气闸：领取备用冷却泵芯"}
			if data.fault_step==2: return {"station":"pump","text":"维修区左侧：更换 C-02 泵芯"}
			return {"station":"engineering","text":"维修区：恢复供电并复测"}
		"ready": return {"station":"bridge","text":"舰桥：签发航行许可" if data.transport else "舰桥：签发站内接驳许可"}
		"rendezvous":
			if data.transport and not arrived(): return {"station":"bridge","text":"驾驶指令：一键前往"+Economy.PORT_NAMES[data.destination]}
			return {"station":"observation","text":"已到站，货舱接驳终端确认接收方" if data.transport else "货舱接驳终端：协调接驳窗口"}
		"handover": return {"station":"cargo","text":"货舱：卸货并确认交接"}
		"delivered": return {"station":"contracts","text":"生活区：核对账单并领取报酬"}
	return {"station":"contracts","text":"本单已结算 · V 选新单或买卖货物"}

func stage_name() -> String:
	if data.stage=="available" and data.flight.dock.is_empty(): return "自由航行"
	if allowed("deliver"): return "待卸货结算"
	if data.stage=="rendezvous" and data.transport: return "已到站" if arrived() else ("航行中" if data.flight.dock.is_empty() else "等待起飞")
	return ["待接取","装载物资","设备检查","冷却故障","复测通过","协调接驳","等待交接","等待结算","已完成"][STAGES.find(data.stage)]

func receipt_text() -> String:
	var bill:=Economy.invoice(data)
	return "合同报酬 +%d\n服务费 −70 · 实际部件费 −%d\n货物品质 %d%% · 货损扣款 −%d\n燃料费（试航补贴）0\n本单净收入 +%d" % [bill.gross,bill.parts,bill.quality,bill.loss,bill.net]

func brief() -> String:
	if not data.voyage.legacy:
		return "合同："+contract_id()+" · "+order().name+" · "+stage_name()+"\n"+objective().text+"\n\n委托货物：%d / %d 单位\n常规准备随装载自动完成\n携带泵芯：%s · 账户 %d CR\n自营货物：%d 单位 · 成本 %d CR" % [int(data.loaded)*4,batch_count()*4,"1 件" if data.spare else "无",int(data.credits),Economy.units(data.economy),Economy.basis(data.economy)]
	return "合同："+contract_id()+" · "+order().name+" · "+stage_name()+"\n"+objective().text+"\n\n委托批次：%d / %d（每批 4 单位）\n固定检查：%s   生命保障：%s   供电：%s\n携带泵芯：%s    账户：%d 信用点\n自营货物：%d 单位 · 购入成本 %d CR" % [int(data.loaded),batch_count(),"通过" if data.secured else "待查","通过" if data.life else "待查","通过" if data.power else "待查","1 件" if data.spare else "无",int(data.credits),Economy.units(data.economy),Economy.basis(data.economy)]

func panel(station: String) -> Dictionary:
	var result := {"title":"","body":"","actions":[]}
	match station:
		"contracts":
			result.title="空间站服务 / "+("航行中" if data.flight.dock.is_empty() else PORTS[data.flight.dock].name)
			var preview_destination: String=Economy.destination(data) if data.stage=="available" else data.destination
			result.body=order().name+" · "+contract_id()+"\n"+order().note+"\n目的地："+PORTS[preview_destination].name+"\n\n委托方提供货物，无需垫资。\n报酬 %d · 无货损且未用泵芯时净收入 %d CR\n服务费 70；仅使用泵芯才扣 120，医疗货损另计。\n燃料由委托方承担；余舱可在本站市场采购自营货物。\n停靠期间可随时采购，到站后出售赚取差价。" % [order().gross,Economy.net(data.order_key)]
			if data.voyage.legacy: result.body="旧版委托按原约定保留。\n"+receipt_text()+"\n\n"+brief()
			if not data.transport: result.body+="\n旧版合同保留站内交接；下一单启用短途运输。"
			if data.stage=="available":
				result.actions=[button("accept","接取「%s」 · 最高净收入 %d" % [order().name,Economy.net(data.order_key)])]
				if not allowed("accept"): result.body+="\n货位不足或未停靠：请先出售自营货物，或选择更小的订单。"
			elif data.stage=="delivered":
				result.body="委托货物已签收。\n"+receipt_text()
				result.actions=[button("settle","确认结算 · 领取 %d" % Economy.invoice(data).net)]
			elif data.stage=="settled":
				result.body="已结算 · "+contract_id()+"\n"+receipt_text()+"\n自营货物可在本站市场出售。"
				result.actions=[button("next","查看本站新订单（保留余额与货物）")]
		"cargo":
			result.title="货舱 / 装卸控制"
			result.body=preload("res://src/cargo_standard.gd").rules(data)+"\n\n"+"装载容量 %d · 委托预留 %d · 自营货物 %d\n已装载：%d / %d 批，每批 4 单位\n\n%s\n装载时自动固定、接入冷藏并完成常规自检。\n\n" % [Economy.capacity(data.economy),Economy.reserved(data),Economy.units(data.economy),int(data.loaded),batch_count()," / ".join(order().batches)]+objective().text
			if data.stage=="loading": result.actions=[button("load","装齐货物 · 准备出发")]
			elif data.stage=="checks" and not data.secured: result.actions=[button("secure","锁定货架并核对全部清单")]
			elif data.stage=="handover": result.actions=[button("handover","卸下 %d 单位委托货物 · 确认交接" % (batch_count()*4))]
			elif data.stage in ["delivered","settled"]: result.body="委托货物已卸下，自营货物仍在船上。\n自营货位 %d / %d。可在驾驶界面市场出售。\n\n" % [Economy.units(data.economy),Economy.capacity(data.economy)]+objective().text
			if data.voyage.legacy:
				result.body="旧版合同保留原维修与结算约定。\n"+brief()
				if data.stage=="loading": result.actions=[button("load","装齐旧版合同物资")]
		"life":
			result.title="生活区 / 生命保障"
			result.body="检查项目：舱压、供氧与水循环过滤器。\n此回路与工程冷却回路独立。\n\n"+("检查通过：101 kPa · 供氧正常 · 过滤器通畅。" if data.life else "尚未完成本单检查。先在货舱装齐物资。")
			result.actions=[button("life","检查生命保障系统")]
		"equipment":
			result.title="装备气闸 / 备件领用"
			result.body="冷却泵芯 × 1\n为本单预留，领用时不扣款。安装后结算 120 信用点。\n每单仅可领用一件，不会重复计费。\n\n"+("备件已领用。" if data.spare_issued else "可在装货后提前备好，也可在故障诊断后领取。")
			result.actions=[button("spare","领取备用泵芯")]
		"engineering":
			result.title="维修区 / 系统诊断"
			if data.stage=="fault":
				result.body=["警报 C-02：带载电流异常，交接许可已锁定。\n诊断后才能确定需要处理的部件。","诊断结果：泵芯过流，流量降至 18%。\n先隔离 C-02 回路，再去左侧泵组维护。\n不要带电拆卸。","C-02 已隔离 · 0 V\n请携带备用泵芯，前往维修区左侧泵组。\n装备气闸可以领取本单预留备件。","新泵芯已安装，回路仍隔离。\n恢复供电并运行复测，确认维修结果。"][int(data.fault_step)]
				result.actions=[button(["diagnose","isolate","","retest"][int(data.fault_step)],["读取故障诊断","隔离 C-02 回路","等待更换泵芯","恢复供电并复测"][int(data.fault_step)])]
			else:
				result.body="供电母线 48 V · 储能 92%\n"+("C-02 复测通过 · 流量 100%。" if data.fault_step==3 else "静态供电检查完成后，还需在舰桥进行带载自检。")+"\n\n"+objective().text
				result.actions=[button("power","检查供电与储能")]
		"pump":
			result.title="维修区左侧 / C-02 冷却泵"
			result.body="C-02 泵芯维护口\n更换条件：诊断完成、回路隔离、携带备用泵芯。\n\n"+["尚未诊断，请先到工程诊断终端。","故障已确认，请先隔离回路。","回路已隔离，可更换泵芯。" if data.spare else "回路已隔离，但缺少泵芯。请去装备气闸领取。","新泵芯已安装，回工程终端复测。"][int(data.fault_step)]
			result.actions=[button("replace","更换泵芯（使用 1 件备件）")]
		"bridge":
			result.title="舰桥 / 调度与自检"
			result.body="边境补给 · 站内交接程序\n飞船保持停泊，由轨道站接驳队承担后续运输。\n\n"+brief()
			if data.transport: result.body="航线：前往"+PORTS[data.destination].name+"\n检查与维修完成后签发航行许可，再坐入中央驾驶位。\nC 前往目的地 · X 停船\n巡航中可按 E 离席；辅助系统会自动减速并停靠。\n\n"+brief()
			if data.stage=="ready": result.actions=[button("release","签发航行许可" if data.transport else "签发接驳交接许可")]
			else: result.actions=[button("test","启动带载自检")]
		"observation":
			result.title="货舱接驳终端 / 接驳通信"
			result.body="轨道站 07 号接驳队\n接收净水、食品与医疗补给，后续运输由接驳队承担。\n\n"+ ("舰桥许可已收到，可确认安全交接窗口。" if data.stage=="rendezvous" else "请先完成设备检查、维修复测和舰桥放行。")
			if data.stage in ["handover","delivered","settled"]: result.body="轨道站接驳队已确认接收窗口。\n\n"+objective().text
			if data.transport: result.body="接收方："+PORTS[data.destination].name+"\n"+("已安全停靠，可确认接收窗口。" if arrived() else "尚未停靠目的地。请从舰桥离站并完成短途航行。")+"\n\n"+objective().text
			result.actions=[button("dispatch","确认接驳窗口与接收方")]
		"journal", "crew":
			result.title="床铺 / 值班日志" if station=="crew" else "任务日志 / 边境补给"
			result.body=brief()+"\n\n最近记录\n"+"\n".join(data.journal.slice(maxi(0,data.journal.size()-8)))
	# New voyage state augments the existing physical terminals; legacy contracts
	# keep their original repair steps and financial promise until completion.
	if not data.voyage.legacy:
		var v: Dictionary=data.voyage
		if station=="life":
			result.body="101 kPa · 供氧正常 · 水循环在线。\n生命保障持续运行，无需每单手动检查。"
			result.actions=[]
		if station=="engineering" and not Cold.broken(data):
			result.body="供电母线 48 V · 储能 92%\n设备正常运行，无需启航前重复检查。\n航途中出现警报时，在这里诊断和维修。"
			result.actions=[]
		if station=="bridge":
			result.title="舰桥 / 航线"
			result.body="目的地："+PORTS[data.destination].name+"\n货物装齐即可离站，不需要额外许可。\nC 自动离站 / 巡航 / 停靠 · X 停船\n巡航中可 E 离席处理船内事务。"
			result.actions=[]
		if station in ["contracts","bridge","cargo","engineering","pump","journal","crew"]:
			result.body+="\n\n"+Cold.summary(data)
		if station=="cargo":
			if allowed("backup"): result.actions.append(button("backup","启动应急保冷 · 剩余 %d 秒" % int(ceil(v.backup_left))))
		if station=="engineering" and Cold.broken(data):
			result.body=Cold.summary(data)+"\n\n"+[("已检测到风机停转；读取诊断确认复位条件。" if v.event=="fan" else "已检测到 C-02 泵异常；读取诊断确认隔离与维修条件。"),"风机保护跳脱，可直接复位。" if v.event=="fan" else "泵芯卡滞，必须先隔离回路。","回路已隔离，携带泵芯到左侧泵组更换。","新泵芯已装好，请恢复供电并复测。"][int(v.step)]
			var action: String="diagnose" if v.step==0 else ("restart_fan" if v.event=="fan" else ("isolate" if v.step==1 else ("retest" if v.step==3 else "")))
			var labels:={"diagnose":"读取冷链诊断","restart_fan":"复位风机 · 无部件费用","isolate":"隔离 C-02 回路","retest":"恢复主冷却并复测"}
			result.actions=[] if action.is_empty() else [button(action,labels[action])]
		if station=="pump":
			result.body=Cold.summary(data)+"\n\n"+("诊断并隔离后可更换；需要从装备气闸领取泵芯。" if v.event=="pump" and not v.resolved else "泵组当前无需更换。风机保护开关在工程诊断终端复位。")
			var pump_price: String="已安装泵芯 · 请回工程终端复测" if v.parts>0 else ("更换泵芯 · 立即支付 120 CR" if data.stage=="available" else "更换泵芯 · 交付时扣 120 CR")
			if data.stage=="available" and v.parts==0 and data.credits<120: pump_price="无法换泵 · 余额 %d / 需 120 CR" % int(data.credits)
			result.actions=[button("replace",pump_price)] if v.event=="pump" and not v.resolved else []
		if station=="equipment":
			result.body="本航次预留泵芯 × 1。可出发前领取，也可收到警报后领取。\n只在实际更换时计入 120 CR；风机复位不消耗泵芯。\n未使用的预留件随委托交接退还，不扣费。\n\n"+("备件已领取。" if data.spare_issued else "备件待领取。")
		if data.stage=="available" and station in ["equipment","pump"]:
			if station=="equipment": result.body="自由航次备用泵芯 × 1\n领用不扣款，未使用的备件到港后收回。\n"+("已领取备件。" if data.spare_issued else "航途中可领取备件。")
			result.body+="\n自由航次：更换时立即支付 120 CR，单列维护支出。余额不足可先应急保冷或继续进站供冷。"
		if station=="engineering" and not Cold.broken(data) and data.stage in ["ready","rendezvous","handover","delivered","settled"]:
			result.body=Cold.summary(data)+"\n\n冷却回路已通过检查，无需重复维修。"
			result.actions=[]
	# Every existing arrival terminal exposes the same single transaction, so
	# older saves partway through handover do not require another tour of rooms.
	if station in ["contracts","cargo","bridge","observation"] and allowed("deliver"):
		result.title="到站交付 / "+PORTS[data.flight.dock].name
		result.body="一次卸下委托物资并结算到账。\n自营货物留在船上，不会自动出售。\n\n"+receipt_text()
		result.actions=[button("deliver","卸货并结算 · +%d CR" % Economy.invoice(data).net)]
	if not warning.is_empty(): result.body += "\n\n存档提示："+warning
	return result

func button(id: String, title: String) -> Dictionary:
	return {"id":id,"text":title,"enabled":allowed(id)}
