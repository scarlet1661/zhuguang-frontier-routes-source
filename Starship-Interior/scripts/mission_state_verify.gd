extends SceneTree
const Mission=preload("res://src/mission.gd")
var checks: Array=[]
var root_path: String
var failed:=false

func check(title: String,ok: bool) -> void:
	checks.append({"check":title,"passed":ok})
	failed=failed or not ok
	print(("PASS " if ok else "FAIL ")+title)

func write_file(path: String, text: String) -> void:
	var f:=FileAccess.open(path,FileAccess.WRITE)
	f.store_string(text)
	f.close()

func _initialize() -> void:
	root_path="res://artifacts/mission-v3/state-"+str(Time.get_unix_time_from_system()).replace(".","-")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(root_path))
	var path:=root_path+"/campaign.json"
	var m=Mission.new(path)
	check("cannot settle before accepting",not m.act("settle").ok and m.data.credits==0)
	check("cannot load before accepting",not m.act("load").ok and m.data.loaded==0)
	check("accept persists",m.act("accept").ok and Mission.new(path).data.stage=="loading")
	check("cannot accept twice",not m.act("accept").ok)
	check("cannot skip cargo checks",not m.act("test").ok and not m.act("handover").ok)
	for i in 3: check("load batch "+str(i+1),m.act("load").ok)
	check("cannot overfill cargo",not m.act("load").ok and m.data.loaded==3)
	check("cannot test before inspections",not m.act("test").ok)
	for action in ["secure","life","power"]: check("inspection "+action,m.act(action).ok)
	check("repeat inspection has no effect",not m.act("power").ok)
	check("fault triggered by bridge test",m.act("test").ok and m.data.stage=="fault")
	check("cannot replace live undiagnosed pump",not m.act("replace").ok)
	check("cannot isolate before diagnosis",not m.act("isolate").ok)
	check("diagnose",m.act("diagnose").ok)
	check("isolate",m.act("isolate").ok)
	check("cannot replace without spare",not m.act("replace").ok)
	check("issue spare",m.act("spare").ok)
	check("duplicate spare blocked",not m.act("spare").ok and m.data.spare)
	check("restart preserves spare and fault",Mission.new(path).data.spare and Mission.new(path).data.fault_step==2)
	check("replace consumes spare",m.act("replace").ok and not m.data.spare)
	check("cannot replace twice",not m.act("replace").ok)
	check("cannot bypass retest",not m.act("release").ok)
	check("retest",m.act("retest").ok)
	check("cannot deliver without release",not m.act("handover").ok)
	check("release",m.act("release").ok)
	check("cannot handover before rendezvous confirmation",not m.act("handover").ok)
	check("receiver blocked at departure port",not m.act("dispatch").ok)
	check("save arrival at destination",m.save_flight({"dock":"relay","pos":[0,0,-6000],"yaw":0,"pitch":0}))
	check("dispatch confirms receiving crew",m.act("dispatch").ok)
	check("cannot settle before signed handover",not m.act("settle").ok)
	check("handover",m.act("handover").ok)
	check("cannot handover twice",not m.act("handover").ok)
	check("settle",m.act("settle").ok and m.data.credits==1010)
	check("double-click payout blocked",not m.act("settle").ok and m.data.credits==1010 and m.data.paid.size()==1)
	var restarted=Mission.new(path)
	check("restart cannot pay settled contract again",not restarted.act("settle").ok and restarted.data.credits==1010)
	check("next contract retains ledger",m.act("next").ok and m.data.credits==1010 and m.contract_id()=="BR-002" and m.data.paid.size()==1)
	check("next contract retains recent duty history","\n".join(m.data.journal).contains("合同完成"))
	for action in ["accept","load","load","load","secure","life","power","spare","test","diagnose","isolate","replace","retest","release","dispatch","handover","settle"]:
		if action=="dispatch": m.save_flight({"dock":"haven","pos":[0,0,0],"yaw":0,"pitch":0})
		if not m.act(action).ok: check("second contract action "+action,false)
	check("second unique contract pays once",m.data.credits==2020 and m.data.paid.size()==2 and Mission.new(path).data.credits==2020)
	# Corrupt primary must fall back, preserve damaged content, then safely resume.
	write_file(path,"damaged-primary")
	var recovered=Mission.new(path)
	check("bad checksum or JSON recovers backup",not recovered.read_only and not recovered.warning.is_empty() and recovered.data.stage=="delivered")
	check("recovered ledger settles consistently",recovered.act("settle").ok and recovered.data.credits==2020)
	var corrupt_files:=DirAccess.get_files_at(root_path)
	var kept:=false
	for filename in corrupt_files:
		if filename.contains(".corrupt-"): kept=true
	check("damaged primary preserved for recovery",kept)
	DirAccess.rename_absolute(ProjectSettings.globalize_path(path),ProjectSettings.globalize_path(path+".missing-primary-simulation"))
	check("missing primary still loads backup",Mission.new(path).data.credits==1010 and not Mission.new(path).read_only)
	var future_path:=root_path+"/future.json"
	write_file(future_path,JSON.stringify({"version":4,"payload":"future"}))
	var future=Mission.new(future_path)
	check("future version protected",future.read_only and not future.act("accept").ok and FileAccess.get_file_as_string(future_path).contains("future"))
	var bad_path:=root_path+"/unrecoverable.json"
	write_file(bad_path,"preserve-me")
	var bad=Mission.new(bad_path)
	check("unrecoverable save never overwritten",bad.read_only and not bad.act("accept").ok and FileAccess.get_file_as_string(bad_path)=="preserve-me")
	var blocked_path:=root_path+"/block"
	write_file(blocked_path,"not-a-directory")
	var no_write=Mission.new(blocked_path+"/campaign.json")
	check("disk failure rolls back action",not no_write.act("accept").ok and no_write.data.stage=="available" and no_write.data.credits==0)
	var invalid: Dictionary=Mission.new(root_path+"/unused.json").initial()
	invalid.credits=9999
	check("ledger rejects inconsistent money",not m.valid(invalid))
	var conflict_path:=root_path+"/conflict.json"
	var first=Mission.new(conflict_path)
	var stale=Mission.new(conflict_path)
	first.act("accept")
	check("stale instance cannot overwrite newer save",not stale.act("accept").ok and Mission.new(conflict_path).data.stage=="loading")
	var legacy_path:=root_path+"/legacy.json"
	var legacy:=m.initial()
	legacy.erase("transport")
	legacy.erase("destination")
	legacy.erase("flight")
	legacy.erase("order_key")
	legacy.erase("economy")
	var legacy_payload:=JSON.stringify(legacy)
	var legacy_file:=JSON.stringify({"version":1,"payload":legacy_payload,"sha256":legacy_payload.sha256_text()})
	write_file(legacy_path,legacy_file)
	var migrated=Mission.new(legacy_path)
	check("v1 load preserves current contract without writing",not migrated.read_only and not migrated.data.transport and FileAccess.get_file_as_string(legacy_path)==legacy_file)
	check("v1 first action keeps immutable migration backup",migrated.act("accept").ok and FileAccess.get_file_as_string(legacy_path+".pre-flight-v1")==legacy_file)
	var invalid_flight:=m.initial()
	invalid_flight.flight.pos=["bad",0,0]
	check("invalid flight coordinates rejected",not m.valid(invalid_flight))
	invalid_flight=m.initial()
	invalid_flight.flight.dock="relay"
	check("dock cannot disagree with saved position",not m.valid(invalid_flight))
	var f:=FileAccess.open(root_path+"/state-checks.json",FileAccess.WRITE)
	f.store_string(JSON.stringify({"passed":not failed,"checks":checks},"\t"))
	f.close()
	print("STATE_TESTS_COMPLETE ",not failed," checks=",checks.size()," path=",root_path)
	quit(1 if failed else 0)
