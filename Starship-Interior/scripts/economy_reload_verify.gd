extends SceneTree
const Mission=preload("res://src/mission.gd")

func _initialize() -> void:
	var path:=""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=") and arg.contains("artifacts/"): path=arg.trim_prefix("--mission-save=")
	if path.is_empty(): quit(2); return
	var m=Mission.new(path)
	var d: Dictionary=m.data
	var ok: bool=not m.read_only and d.stage=="settled" and d.credits==2370 and d.order_key=="medical" and d.paid.size()==2
	ok=ok and d.flight.dock=="haven" and d.economy.hold.ore.units==0 and d.economy.hold.ore.cost==0 and d.economy.ledger.size()==3
	ok=ok and d.economy.stocks.relay.ore==58 and d.economy.stocks.haven.ore==22 and not m.allowed("settle")
	print("ECONOMY_NEW_PROCESS_RELOAD ",ok," wallet=",d.credits," dock=",d.flight.dock," ledger=",d.economy.ledger.size())
	quit(0 if ok else 1)
