extends "res://scripts/market_state_verify.gd"
const Cold=preload("res://src/cold_chain.gd")

func earn(m: RefCounted, count: int) -> void:
	for i in count:
		if m.data.stage=="settled": check("next paid contract",m.act("next").ok)
		check("earn upgrade capital via contract",m.select_order("bulk").ok and m.act("accept").ok and m.act("load").ok and m.save_flight(empty(m.data.flight.dock)) and m.save_flight(dock(m.data.destination)) and m.act("deliver").ok)

func _initialize() -> void:
	folder="res://artifacts/upgrades-v26/state-"+str(Time.get_unix_time_from_system()).replace(".","-")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(folder))
	var m=Mission.new(folder+"/campaign.json")
	check("no capital cannot install",not Economy.upgrade_quote(m.data,"hold").ok)
	earn(m,9)
	var base: Dictionary=m.data.duplicate(true)
	var old_raw:=write_envelope(folder+"/v6.json",base,6)
	var old=Mission.new(folder+"/v6.json")
	check("v6 read retains exact save and plan",not old.read_only and FileAccess.get_file_as_string(old.path)==old_raw and old.data.voyage.plan==base.voyage.plan and old.data.voyage.backup_left==base.voyage.backup_left and old.data.credits==base.credits)
	check("first upgrade preserves permanent v6 copy",old.upgrade(Economy.upgrade_quote(old.data,"hold")).ok and FileAccess.get_file_as_string(old.path+".pre-upgrades-v6")==old_raw)
	check("new envelope version seven",JSON.parse_string(FileAccess.get_file_as_string(old.path)).version==7)
	var voyage: Dictionary=m.data.voyage.duplicate(true)
	var before: int=m.data.credits
	for key in Economy.UPGRADES:
		for grade in [1,2]:
			var q:=Economy.upgrade_quote(m.data,key)
			check("paid installation "+key+str(grade),q.ok and m.upgrade(q).ok and Economy.level(m.data.economy,key)==grade)
			check("repeated upgrade quote cannot spend",not m.upgrade(q).ok)
		check("max grade enforced "+key,not Economy.upgrade_quote(m.data,key).ok)
	check("capital debited exactly once",m.data.credits==before-7200 and m.valid(m.data))
	check("install preserves voyage and remaining battery",m.data.voyage==voyage)
	m=Mission.new(m.path)
	check("all installed levels survive reload",not m.read_only and Economy.capacity(m.data.economy)==32 and Economy.level(m.data.economy,"insulation")==2 and Economy.level(m.data.economy,"reliability")==2)
	check("upgraded capacity accepts actual 32U",m.trade(Economy.quote(m.data,"ore",32,true)).ok and Economy.units(m.data.economy)==32 and m.valid(m.data))
	check("overcapacity rejected",not Economy.quote(m.data,"water",1,true).ok)
	var tampered: Dictionary=m.data.duplicate(true)
	for entry in tampered.economy.ledger:
		if entry.kind=="upgrade": entry.delta=-1;break
	check("discounted forged upgrade rejected",not m.valid(tampered))
	tampered=m.data.duplicate(true)
	for entry in tampered.economy.ledger:
		if entry.kind=="upgrade": entry.level=2;break
	check("skipped upgrade rejected",not m.valid(tampered))
	tampered=m.data.duplicate(true)
	for i in range(tampered.economy.ledger.size()-1,-1,-1):
		var entry: Dictionary=tampered.economy.ledger[i]
		if entry.kind=="upgrade" and entry.key=="hold": tampered.credits-=int(entry.delta);tampered.economy.ledger.remove_at(i)
	check("historical capacity enforced without upgrades",not m.valid(tampered))
	for grade in 3:
		var incidents:=0
		var quiet:=true
		for roll in 100:
			if Cold.upgraded_plan(roll,"none",grade)!="none": incidents+=1
			quiet=quiet and Cold.upgraded_plan(roll,"pump",grade)=="none"
		check("exact reliability probability grade"+str(grade),incidents==[40,25,10][grade] and quiet)
	var qualities: Array=[]
	var temperatures: Array=[]
	for grade in 3:
		var d: Dictionary=base.duplicate(true)
		d.stage="available";d.flight.dock="";d.voyage=Cold.initial()
		d.voyage.plan="pump";d.voyage.event="pump";d.voyage.elapsed=20.0
		d.economy.hold.medicine.units=4
		for i in grade: d.economy.ledger.append({"kind":"upgrade","key":"insulation","level":i+1,"delta":-Economy.UPGRADES.insulation.prices[i],"port":"relay"})
		for i in 40: Cold.advance(d,1.0)
		temperatures.append(d.voyage.temperature);qualities.append(d.economy.hold.medicine.quality)
	check("same 40s fault: actual temperature 11.2 / 8.8 / 7.2",is_equal_approx(temperatures[0],11.2) and is_equal_approx(temperatures[1],8.8) and is_equal_approx(temperatures[2],7.2))
	check("same 40s fault: higher upgrade preserves more sale value",qualities[0]<qualities[1] and qualities[1]<qualities[2] and qualities[2]==100)
	var damaged=Mission.new(folder+"/damaged.json")
	damaged.data=base.duplicate(true)
	var purchase:=Economy.quote(damaged.data,"medicine",4,true)
	check("damage fixture purchased real goods",damaged.trade(purchase).ok)
	damaged.data.economy.hold.medicine.quality=72.0
	check("insulation never heals damaged goods",damaged.upgrade(Economy.upgrade_quote(damaged.data,"insulation")).ok and damaged.data.economy.hold.medicine.quality==72.0)
	var stale:=Economy.upgrade_quote(damaged.data,"reliability")
	check("unrelated trade invalidates upgrade preview",damaged.trade(Economy.quote(damaged.data,"medicine",1,false)).ok and not damaged.upgrade(stale).ok)
	check("active orders block modifications",damaged.act("next").ok and damaged.act("accept").ok and not Economy.upgrade_quote(damaged.data,"hold").ok)
	var conflict=Mission.new(old.path)
	var q:=Economy.upgrade_quote(conflict.data,"hold")
	check("other instance commits independently",old.upgrade(Economy.upgrade_quote(old.data,"insulation")).ok)
	var balance: int=conflict.data.credits
	check("disk conflict keeps credits and installed levels",not conflict.upgrade(q).ok and conflict.data.credits==balance and Economy.level(conflict.data.economy,"hold")==1)
	var flying: Dictionary=base.duplicate(true);flying.flight.dock=""
	check("inflight upgrade rejected",not Economy.upgrade_quote(flying,"hold").ok)
	var report:={"passed":not failed,"checks":checks,"thermal_temperatures":temperatures,"thermal_qualities":qualities}
	var f:=FileAccess.open(folder+"/results.json",FileAccess.WRITE);f.store_string(JSON.stringify(report,"\t"));f.close()
	print("UPGRADES_STATE_COMPLETE ",not failed," ",folder)
	quit(1 if failed else 0)

