extends SceneTree
const Mission=preload("res://src/mission.gd")
const Economy=preload("res://src/economy.gd")
var checks: Array=[]
var failed:=false
var directory: String

func check(title: String, ok: bool) -> void:
	checks.append({"check":title,"passed":ok})
	failed=failed or not ok
	print(("PASS " if ok else "FAIL ")+title)

func write(path: String, content: String) -> void:
	var file:=FileAccess.open(path,FileAccess.WRITE)
	file.store_string(content)
	file.close()

func finish_contract(m: RefCounted) -> void:
	for i in m.batch_count(): check("load "+str(i+1),m.act("load").ok)
	for action in ["secure","life","power","test","diagnose","isolate","spare","replace","retest","release"]:
		check("contract step "+action,m.act(action).ok)
	check("buying after seal blocked",not Economy.quote(m.data,"water",1,true).ok)
	check("destination required",not m.act("dispatch").ok)
	var pos: Vector3=m.PORTS[m.data.destination].point
	check("arrival saved",m.save_flight({"dock":m.data.destination,"pos":[pos.x,pos.y,pos.z],"yaw":0,"pitch":0}))
	for action in ["dispatch","handover","settle"]: check(action,m.act(action).ok)

func _initialize() -> void:
	directory="res://artifacts/economy-v6/state-"+str(Time.get_unix_time_from_system()).replace(".","-")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(directory))
	var path:=directory+"/campaign.json"
	var m=Mission.new(path)
	check("zero money cannot purchase",not Economy.quote(m.data,"food",1,true).ok)
	check("cargo cannot be sold from nothing",not Economy.quote(m.data,"food",1,false).ok)
	check("reject unknown and invalid quantity",not Economy.quote(m.data,"missing",1,true).ok and not Economy.quote(m.data,"food",0,true).ok)
	check("all three orders selectable",m.select_order("medical").ok and m.batch_count()==1 and m.select_order("bulk").ok and m.batch_count()==5 and m.select_order("relief").ok)
	check("free consignment accepts without money",m.act("accept").ok)
	check("cannot change accepted order",not m.select_order("medical").ok)
	finish_contract(m)
	check("relief pays 1010",m.data.credits==1010)
	check("next retains money",m.act("next").ok and m.data.credits==1010)
	check("medical return order accepts",m.select_order("medical").ok and m.act("accept").ok and m.data.destination=="haven")
	var q:=Economy.quote(m.data,"ore",10,true)
	check("return purchase shows exact margin",q.ok and q.total==450 and q.profit==650)
	check("purchase persists stock wallet and cargo",m.trade(q).ok and m.data.credits==560 and m.data.economy.hold.ore.units==10 and m.data.economy.stocks.relay.ore==50)
	check("same quote cannot execute twice",not m.trade(q).ok and m.data.credits==560)
	var restored=Mission.new(path)
	check("reload retains inventory cost and prices",not restored.read_only and restored.data.economy.hold.ore.cost==450 and restored.data.economy.stocks.relay.ore==50)
	check("reserved capacity enforced",not Economy.quote(m.data,"ore",11,true).ok)
	check("sell only owned cargo",not Economy.quote(m.data,"medicine",1,false).ok)
	finish_contract(m)
	check("medical uses one batch and net 710",m.data.loaded==1 and m.data.receipt.net==710 and m.data.credits==1270)
	check("handover leaves own cargo",m.data.economy.hold.ore.units==10)
	q=Economy.quote(m.data,"ore",4,false)
	check("partial sale allocates cost",q.ok and q.total==440 and q.cost==180 and q.profit==260)
	check("partial sale commits",m.trade(q).ok and m.data.economy.hold.ore.units==6 and m.data.economy.hold.ore.cost==270)
	q=Economy.quote(m.data,"ore",6,false)
	check("remaining sale closes cost basis",m.trade(q).ok and m.data.economy.hold.ore.cost==0 and m.data.credits==2370)
	check("overselling blocked",not Economy.quote(m.data,"ore",1,false).ok)
	check("trade ledger roundtrip",not Mission.new(path).read_only and Mission.new(path).data.credits==2370)
	check("bulk offered at haven",m.act("next").ok and m.select_order("bulk").ok)
	check("preload own cargo",m.trade(Economy.quote(m.data,"food",5,true)).ok)
	check("bulk refuses insufficient space",not m.act("accept").ok and m.data.stage=="available")
	check("make room by selling one",m.trade(Economy.quote(m.data,"food",1,false)).ok and m.act("accept").ok)
	check("full reservation prevents more buying",not Economy.quote(m.data,"water",1,true).ok)
	finish_contract(m)
	check("bulk five batches and net1510",m.data.loaded==5 and m.data.receipt.net==1510 and m.data.credits==3628)
	check("all three unique payouts",m.data.paid.size()==3 and not m.act("settle").ok)
	var invalid: Dictionary=m.data.duplicate(true)
	invalid.credits+=1
	check("forged balance rejected",not m.valid(invalid))
	invalid=m.data.duplicate(true)
	invalid.economy.hold.food.units+=1
	check("forged inventory rejected",not m.valid(invalid))
	invalid=m.data.duplicate(true)
	invalid.economy.ledger[1].cost+=1
	check("forged trade history rejected",not m.valid(invalid))
	var stale=Mission.new(path)
	check("new transaction valid",m.trade(Economy.quote(m.data,"food",1,false)).ok)
	check("stale writer cannot duplicate sale",not stale.trade(Economy.quote(stale.data,"food",1,false)).ok)
	check("available at reload",not Mission.new(path).read_only)
	check("station stock limits purchase",not Economy.quote(m.data,"medicine",9,true).ok)
	var airborne: Dictionary=m.data.duplicate(true)
	airborne.flight.dock=""
	check("trading unavailable in flight",not Economy.quote(airborne,"food",1,false).ok and not Economy.quote(airborne,"ore",1,true).ok)
	var blocked:=directory+"/not-a-folder"
	write(blocked,"keep")
	var unwritable=Mission.new(blocked+"/save.json")
	unwritable.data=m.data.duplicate(true)
	var before:=JSON.stringify(unwritable.data)
	check("failed trade save rolls back inventory and wallet",not unwritable.trade(Economy.quote(unwritable.data,"food",1,false)).ok and JSON.stringify(unwritable.data)==before)
	# Import an actual v2 completion as a fixture. Never touch the normal save.
	var old_path:="res://artifacts/flight-v5/packed-final-campaign.json"
	var legacy_path:=directory+"/legacy.json"
	var old_text:=FileAccess.get_file_as_string(old_path)
	write(legacy_path,old_text)
	var legacy=Mission.new(legacy_path)
	check("v2 migrated without write",not legacy.read_only and legacy.data.credits==1010 and legacy.data.stage=="settled" and FileAccess.get_file_as_string(legacy_path)==old_text)
	check("first write keeps immutable v2 original",legacy.act("next").ok and FileAccess.get_file_as_string(legacy_path+".pre-economy-v2")==old_text)
	check("migrated account can trade",legacy.trade(Economy.quote(legacy.data,"ore",2,true)).ok and Mission.new(legacy_path).data.credits==920)
	var fallback_path:=directory+"/recovered.json"
	write(fallback_path,"damaged")
	write(fallback_path+".bak",old_text)
	var recovered=Mission.new(fallback_path)
	check("recovered legacy backup preserved",not recovered.read_only and recovered.act("next").ok and FileAccess.get_file_as_string(fallback_path+".pre-economy-v2")==old_text)
	var future_path:=directory+"/future.json"
	write(future_path,JSON.stringify({"version":4,"payload":"future"}))
	check("future protected",Mission.new(future_path).read_only)
	write(directory+"/results.json",JSON.stringify({"passed":not failed,"checks":checks},"\t"))
	print("ECONOMY_STATE_COMPLETE ",not failed," checks=",checks.size()," path=",directory)
	quit(1 if failed else 0)
