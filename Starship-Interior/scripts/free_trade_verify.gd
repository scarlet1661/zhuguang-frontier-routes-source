extends "res://scripts/dock_services_verify.gd"
const Mission=preload("res://src/mission.gd")

func arrive_free(port: String) -> void:
	for i in 3300:
		await physics_frame
		if not game.flight.dock.is_empty(): break
	await frames()
	check("free voyage automatically docks at "+port,game.flight.dock==port and game.mission.data.flight.dock==port and game.flight.speed==0 and not game.flight.cruise and not game.flight.docking)
	check("arrival restores trade without contract payout",game.mission.data.stage=="available" and game.flight_ui.services.visible and not game.flight_ui.delivery.visible)

func run() -> void:
	var save_path:=""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=") and arg.contains("artifacts/"): save_path=arg.trim_prefix("--mission-save=")
		if arg.begins_with("--capture-output="): output_dir=arg.trim_prefix("--capture-output=")
	if save_path.is_empty() or output_dir.is_empty() or FileAccess.file_exists(save_path): quit(2); return
	output_dir=ProjectSettings.globalize_path(output_dir)
	DirAccess.make_dir_recursive_absolute(output_dir)
	# Starting capital comes from a real settled contract in the isolated fixture.
	var fixture=Mission.new(save_path)
	check("fixture earns starting capital",fixture.select_order("bulk").ok and fixture.act("accept").ok and fixture.act("load").ok and fixture.save_flight({"dock":"relay","pos":[0,0,-6000],"yaw":0,"pitch":0}) and fixture.act("deliver").ok and fixture.data.credits==1630)
	# The shortcut fixture has not simulated travel; align its market origin using
	# a real return/reposition pair before exercising actual client voyages.
	check("fixture records market route",fixture.depart_free({"dock":"","pos":[0,0,-6000],"yaw":0,"pitch":0},"haven") and fixture.save_flight({"dock":"haven","pos":[0,0,0],"yaw":0,"pitch":0}) and fixture.depart_free({"dock":"","pos":[0,0,0],"yaw":0,"pitch":0},"relay") and fixture.save_flight({"dock":"relay","pos":[0,0,-6000],"yaw":0,"pitch":0}))
	viewport=SubViewport.new(); viewport.size=Vector2i(1024,720)
	viewport.own_world_3d=true; viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	viewport.msaa_3d=Viewport.MSAA_2X; root.add_child(viewport)
	await new_game()
	key(KEY_V); await frames()
	check("settled contract exposes free destination controls",game.flight_ui.routes.visible and not game.flight_ui.launch.disabled and game.flight_ui.route_buttons.relay.disabled)
	await services("market")
	var ore_cost: int=game.mission.Economy.quote(game.mission.data,"ore",24,true).total
	var departure_cycle: int=game.mission.data.economy.market.cycle
	await trade("ore",24,true)
	await close_station()
	click(game.flight_ui.route_buttons.haven); await frames()
	check("full hold available without a contract",game.mission.data.credits==1630-ore_cost and game.mission.data.economy.hold.ore.units==24 and game.mission.Economy.reserved(game.mission.data)==0)
	var ore_estimate: int=game.mission.Economy.projected_sale_total(game.mission.data,"haven","ore")
	check("destination estimate shows batch proceeds and market caveat",game.flight.target_id()=="haven" and game.flight_ui.route_info.text.contains("售出 %d" % ore_estimate) and game.flight_ui.route_info.text.contains("已计到站供需变化"))
	check("free controls fit720p",Rect2(0,0,1024,720).encloses(game.flight_ui.panel.get_global_rect()))
	await shot("01-full-hold-route")
	key(KEY_ESCAPE); await frames(); key(KEY_C); await frames()
	check("pause blocks free departure",game.flight.dock=="relay")
	key(KEY_ESCAPE); await frames()
	await cockpit_controls()
	click(game.flight_ui.launch); await frames()
	check("one click starts independent voyage",game.flight.cruise and game.flight.dock.is_empty() and game.mission.data.stage=="available" and game.mission.data.serial==2 and game.mission.data.paid.size()==1)
	check("free voyage contains no phantom contract cargo",game.mission.data.loaded==0 and not game.ship.cargo_crates[0].visible and game.ship.cargo_crates[3].visible and not game.mission.allowed("deliver"))
	for i in 80: await physics_frame
	await cockpit_controls()
	click(game.flight_ui.brake)
	for i in 180:
		await physics_frame
		if game.flight.speed==0: break
	check("free midflight checkpoint",game.flight.checkpoint())
	await new_game()
	key(KEY_V); await frames()
	check("independent voyage reload keeps route and cargo",game.flight.dock.is_empty() and game.flight.target_id()=="haven" and game.flight.speed==0 and not game.flight.cruise and game.mission.data.economy.hold.ore.units==24)
	await cockpit_controls()
	click(game.flight_ui.launch)
	await arrive_free("haven")
	check("arrival pays no fictitious reward",game.mission.data.credits==1630-ore_cost and game.mission.data.paid.size()==1)
	check("actual automatic docking advances supply once",game.mission.data.economy.market.cycle==departure_cycle+1)
	await services("market")
	var ore_sale: int=game.mission.Economy.quote(game.mission.data,"ore",24,false).total
	await shot("01a-arrival-market")
	await trade("ore",24,false)
	check("full hold trade realizes actual dynamic margin",game.mission.data.credits==1630-ore_cost+ore_sale and game.mission.data.economy.ledger[-1].profit==ore_sale-ore_cost)
	var medicine_cost: int=game.mission.Economy.quote(game.mission.data,"medicine",4,true).total
	var after_repair:=1630-ore_cost+ore_sale-medicine_cost-120
	await trade("medicine",4,true)
	await close_station()
	click(game.flight_ui.route_buttons.relay); await frames()
	await cockpit_controls()
	click(game.flight_ui.launch); await frames()
	check("own medicine gets refrigerated without contract",game.mission.data.stage=="available" and game.mission.data.voyage.prepared and game.mission.Cold.active(game.mission.data))
	game.mission.data.voyage.plan="pump"
	game.mission.data.voyage.trigger_at=1.0
	check("controlled fault fixture saved only to isolated game",game.mission.save_flight(game.mission.data.flight))
	for i in 100:
		await physics_frame
		if game.mission.data.voyage.event=="pump": break
	check("free voyage triggers real equipment failure",game.mission.Cold.broken(game.mission.data) and game.flight.cruise)
	key(KEY_E); await frames()
	if not await visit("cargo"): return finish()
	await action("backup"); await close_station()
	if not await visit("engineering"): return finish()
	await action("diagnose"); await action("isolate"); await close_station()
	if not await visit("equipment"): return finish()
	await action("spare"); await close_station()
	if not await visit("pump"): return finish()
	await action("replace")
	check("free repair charges exactly once",game.mission.data.credits==after_repair and game.mission.data.economy.ledger[-1].kind=="maintenance" and not game.mission.act("replace").ok)
	await close_station()
	if not await visit("engineering"): return finish()
	await action("retest"); await close_station()
	check("real repair restores cooling",game.mission.data.voyage.resolved and game.mission.data.voyage.parts==120)
	key(KEY_V); await frames()
	await cockpit_controls()
	check("underway estimate retains this voyage maintenance",game.flight_ui.route_info.text.contains("本航次已付维护 −120"))
	key(KEY_V); await frames()
	var position: Vector3=game.player.position
	for i in 3300:
		await physics_frame
		if not game.flight.dock.is_empty(): break
	check("free voyage docks while captain stays in engineering",game.flight.dock=="relay" and game.player.position.distance_to(position)<.05 and not game.orbit.external)
	key(KEY_V); await frames()
	check("docked estimate explicitly switches to next voyage",game.flight_ui.earnings_caption.text.contains("下一航次"))
	check("arrival keeps prior maintenance separate from next forecast",game.flight_ui.route_info.text.contains("上一航次已付维护 −120") and not game.flight_ui.route_info.text.contains("本航次已付维护"))
	check("arrival shows local unsold cargo return",game.flight_ui.route_info.text.contains("本站在船货物可售"))
	await shot("01b-arrival-cost-breakdown")
	await services("market")
	var expected: int=game.mission.Economy.quote(game.mission.data,"medicine",4,false).total
	await trade("medicine",4,false)
	check("sale preserves real cargo quality and repair cost",game.mission.data.credits==after_repair+expected and game.mission.data.paid.size()==1)
	click(game.mission_ui.tab_buttons.ledger); await frames()
	check("ledger separates maintenance from trade",game.mission_ui.commerce.ledger.text.contains("维护支出 120") and game.mission_ui.commerce.ledger.text.contains("冷却泵芯"))
	await shot("02-free-trade-ledger")
	await close_station()
	await new_game(); key(KEY_V); await frames()
	check("v6 reload preserves independent earnings and market cycle",game.mission.data.credits==after_repair+expected and game.flight.dock=="relay" and not game.mission.read_only and game.mission.data.economy.market.cycle==departure_cycle+2)
	await services("task")
	click(game.mission_ui.order_buttons.medical); await frames()
	check("new order offer ignores previous voyage repair fee",game.mission.panel("contracts").actions[0].text.contains("最高净收入 830"))
	await action("accept"); await action("load"); await close_station()
	check("new contract uses current station and no duplicate repair fee",game.mission.data.destination=="haven" and game.mission.data.voyage.parts==0 and game.mission.data.voyage.plan=="none" and game.mission.data.credits==after_repair+expected)
	check("active contract locks destination",not game.flight_ui.routes.visible)
	game.flight.choose_destination("relay")
	check("contract route cannot be bypassed",game.flight.target_id()=="haven")
	finish()


