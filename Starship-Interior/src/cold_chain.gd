extends RefCounted
## Game-time simulation, never wall time. Pauses and offline time cause no loss.
static func initial(legacy: bool=false) -> Dictionary:
	return {"legacy":legacy,"plan":"none","previous_event":"none","trigger_at":18.0,"elapsed":0.0,"event":"none","resolved":false,"step":0,"prepared":false,"temperature":4.0,"quality":100.0,"backup_left":90.0,"backup_on":false,"parts":0,"warned":false}

static func choose_plan(roll: int, previous: String) -> String:
	# Quiet trips are common; never schedule an incident immediately after one.
	if previous!="none" or roll<3: return "none"
	return "fan" if roll==3 else "pump"

static func upgraded_plan(roll: int, previous: String, grade: int) -> String:
	if previous!="none" or roll<100-[40,25,10][grade]: return "none"
	return "fan" if roll%2==0 else "pump"

static func fault_rate(d: Dictionary) -> float:
	return [.18,.12,.08][preload("res://src/economy.gd").level(d.economy,"insulation")]

static func has_contract(d: Dictionary) -> bool:
	return d.order_key=="medical" and d.loaded>0 and not d.stage in ["available","delivered","settled"]

static func has_cargo(d: Dictionary) -> bool:
	return not d.voyage.legacy and (has_contract(d) or d.economy.hold.medicine.units>0)

static func broken(d: Dictionary) -> bool:
	return not d.voyage.legacy and d.voyage.event!="none" and not d.voyage.resolved

static func active(d: Dictionary) -> bool:
	return has_cargo(d) and d.stage in ["available","rendezvous"] and d.flight.dock.is_empty()

static func number(value: Variant, low: float, high: float) -> bool:
	return (value is int or value is float) and is_finite(float(value)) and value>=low and value<=high

static func valid(d: Dictionary) -> bool:
	if not d.get("voyage") is Dictionary: return false
	var v: Dictionary=d.voyage
	if not v.has_all(initial().keys()): return false
	for key in ["legacy","resolved","prepared","backup_on","warned"]:
		if not v[key] is bool: return false
	for key in ["plan","previous_event","event"]:
		if not v[key] in ["none","fan","pump"]: return false
	for item in [["trigger_at",1,120],["elapsed",0,10000000],["temperature",2,22],["quality",0,100],["backup_left",0,90],["step",0,3]]:
		if not number(v[item[0]],item[1],item[2]): return false
	if float(v.step)!=floorf(float(v.step)) or (v.parts!=0 and v.parts!=120): return false
	if v.event=="none" and (v.resolved or v.step!=0 or v.parts!=0): return false
	if v.event!="none" and (v.event!=v.plan or v.elapsed<v.trigger_at): return false
	if v.legacy and (v.event!="none" or v.elapsed!=0): return false
	if v.event=="fan" and (v.step>1 or v.parts!=0): return false
	if v.event=="pump" and ((v.step==3)!=(v.parts==120)): return false
	if v.resolved and ((v.event=="pump" and v.step!=3) or (v.event=="fan" and v.step!=1)): return false
	if v.backup_on and v.backup_left<=0: return false
	return true

static func advance(d: Dictionary, delta: float) -> Array[String]:
	var notes: Array[String]=[]
	if not active(d) or delta<=0: return notes
	var v: Dictionary=d.voyage
	v.elapsed=minf(10000000,float(v.elapsed)+delta)
	if v.event=="none" and v.plan!="none" and v.elapsed>=v.trigger_at:
		v.event=v.plan
		notes.append("冷链警报："+("风机停转" if v.event=="fan" else "C-02 泵压异常")+"。巡航继续，可离席前往工程舱；货舱有应急保冷。")
	var emergency: bool=v.backup_on and v.backup_left>0
	if emergency:
		v.backup_left=maxf(0,float(v.backup_left)-delta)
		if v.backup_left<=0:
			v.backup_on=false
			notes.append("应急保冷电池已耗尽，请恢复主冷却或尽快停靠。")
	var target:=6.0 if emergency else (22.0 if broken(d) else 4.0)
	var rate:=0.6 if emergency else (fault_rate(d) if broken(d) else 0.4)
	v.temperature=move_toward(float(v.temperature),target,rate*delta)
	var damage:=maxf(0,float(v.temperature)-8.0)*0.08*delta
	if has_contract(d): v.quality=maxf(0,float(v.quality)-damage)
	if d.economy.hold.medicine.units>0:
		d.economy.hold.medicine.quality=maxf(0,float(d.economy.hold.medicine.quality)-damage)
	if v.temperature>8 and not v.warned:
		v.warned=true
		notes.append("冷藏货物超过 8°C，品质开始下降。已损失的品质无法恢复；维修可阻止继续恶化。")
	return notes

static func allowed(d: Dictionary, action: String) -> bool:
	var v: Dictionary=d.voyage
	if v.legacy: return false
	match action:
		"cold_prepare": return d.stage in ["loading","checks"] and has_cargo(d) and not v.prepared
		"backup": return active(d) and (broken(d) or v.temperature>8) and not v.backup_on and v.backup_left>0
		"diagnose": return d.stage in ["available","rendezvous"] and broken(d) and v.step==0
		"restart_fan": return d.stage in ["available","rendezvous"] and broken(d) and v.event=="fan" and v.step==1
		"isolate": return d.stage in ["available","rendezvous"] and broken(d) and v.event=="pump" and v.step==1
		"replace": return d.stage in ["available","rendezvous"] and broken(d) and v.event=="pump" and v.step==2 and d.spare
		"retest": return d.stage in ["available","rendezvous"] and broken(d) and v.event=="pump" and v.step==3
	return false

static func act(d: Dictionary, action: String) -> String:
	var v: Dictionary=d.voyage
	match action:
		"cold_prepare":
			v.prepared=true
			return "冷藏柜设为 4°C，风道与温度探头通过检查；90 秒应急电池待命。"
		"backup":
			v.backup_on=true
			return "已开启应急保冷，剩余 %d 秒；货物开始降温，主设备仍需维修。" % int(v.backup_left)
		"diagnose":
			v.step=1
			return "诊断：风机保护开关跳脱，执行复位即可恢复，无需泵芯。" if v.event=="fan" else "诊断：C-02 泵芯卡滞。隔离回路，携带泵芯到左侧泵组更换。"
		"restart_fan":
			v.resolved=true
			v.backup_on=false
			return "风机复位，主冷却恢复。无需更换部件；货物逐渐降温，已损品质保留。"
		"isolate":
			v.step=2
			return "C-02 已断电隔离。前往工程舱左侧泵组更换泵芯；无备件时先去装备气闸。"
		"replace":
			v.step=3
			v.parts=120
			d.spare=false
			return "泵芯已更换，记录实际部件费 120 CR。回工程终端恢复供电并复测。"
		"retest":
			v.resolved=true
			v.backup_on=false
			return "复测通过，主冷却恢复。货物逐渐降温，巡航辅助仍保持原航线。"
	return ""

static func status(d: Dictionary) -> String:
	if d.voyage.legacy: return "旧版合同 · 原维修流程"
	if not has_cargo(d): return "本单无需冷藏"
	if not d.flight.dock.is_empty(): return "站点供冷"
	if d.voyage.backup_on: return "应急保冷 · %d 秒" % int(ceil(d.voyage.backup_left))
	if broken(d): return "风机停转" if d.voyage.event=="fan" else "冷却泵异常"
	return "主冷却正常"

static func summary(d: Dictionary) -> String:
	if d.voyage.legacy: return "旧版在途合同保持原约定；下一单启用航途冷链。"
	if not has_cargo(d) and d.order_key!="medical": return "常温货物无需冷藏；医疗货物装船后自动接入冷藏。"
	var v: Dictionary=d.voyage
	var text:="冷链 / %s\n柜温 %.1f°C · 安全范围 2–8°C\n" % [status(d),float(v.temperature)]
	if has_contract(d): text+="委托品质 %.1f%% · 货损最高扣除报酬的 50%%\n" % float(v.quality)
	if d.economy.hold.medicine.units>0: text+="自营药品品质 %.1f%% · 售价按品质折算\n" % float(d.economy.hold.medicine.quality)
	text+="应急电池 %d 秒 · 修复不恢复已损品质\n停靠接入站点供冷；暂停、终端、地图及离线不计时。" % int(ceil(v.backup_left))
	if active(d) and (broken(d) or v.temperature>8): text+="\n\n处置取舍\n"+decision(d)
	return text

static func decision(d: Dictionary) -> String:
	if not active(d) or (not broken(d) and d.voyage.temperature<=8): return ""
	var v: Dictionary=d.voyage
	var thermal: String
	if v.backup_on:
		thermal="保冷运行 · 剩余 %d 秒，柜温趋向 6°C" % int(ceil(v.backup_left))
	elif not broken(d):
		thermal="冷却已恢复 · 柜温正在回落，超过 8°C 仍有货损"
	elif v.temperature<8:
		thermal="不处理约 %d 秒后超过 8°C，随后开始货损" % int(ceil((8.0-float(v.temperature))/fault_rate(d)))
	else:
		thermal="已达货损温度 · 请权衡保冷、维修或继续到站"
	var cooling: String="保冷已耗尽" if v.backup_left<=0 else ("货舱应急保冷 %d 秒 · 不收费" % int(ceil(v.backup_left)))
	if v.backup_on: cooling="应急保冷不修复主设备"
	var repair: String="风机复位 0 CR" if v.event=="fan" else ("泵芯已计费 120 CR，复测不再收费" if v.parts>0 else ("换泵 120 CR · 立即扣款" if d.stage=="available" else "换泵 120 CR · 交付时扣款"))
	if broken(d) and v.event=="pump" and v.parts==0 and d.stage=="available" and d.credits<120:
		repair="余额 %d CR，不足 120，暂不能换泵" % int(d.credits)
	if not broken(d): repair="主冷却恢复，无需再换件"
	return thermal+"\n"+cooling+"；"+repair+"\n到站自动供冷，已损品质不恢复；不强制停车或维修"
