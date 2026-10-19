extends SceneTree
## Actual return trip with medical order, buy ore, transport, sell, ledger and reload.
var game: Node3D
var viewport: SubViewport
var results: Array = []
var failed := false
var output_dir := ""

func _initialize() -> void:
	root.unfocusable=true
	root.position=Vector2i(-16000,-16000)
	root.hide()
	call_deferred("run")

func check(title: String, ok: bool, detail: String="") -> void:
	results.append({"check":title,"passed":ok,"detail":detail})
	failed=failed or not ok
	print(("PASS " if ok else "FAIL ")+title+" "+detail)

func frames(count: int=6) -> void:
	for i in count: await process_frame

func key(code: int) -> void:
	var e:=InputEventKey.new()
	e.physical_keycode=code
	e.keycode=code
	e.pressed=true
	viewport.push_input(e)
	e=e.duplicate()
	e.pressed=false
	viewport.push_input(e)

func click(b: Button) -> void:
	var p:=b.get_global_rect().get_center()
	var motion:=InputEventMouseMotion.new()
	motion.position=p
	motion.global_position=p
	viewport.push_input(motion)
	for pressed in [true,false]:
		var e:=InputEventMouseButton.new()
		e.position=p
		e.global_position=p
		e.button_index=MOUSE_BUTTON_LEFT
		e.pressed=pressed
		viewport.push_input(e)

func action(id: String) -> bool:
	await frames()
	var b: Button=game.mission_ui.action_buttons.get(id)
	if not is_instance_valid(b) or b.disabled:
		check("action available "+id,false)
		return false
	click(b)
	await frames()
	check("GUI action "+id,not game.mission_ui.feedback.text.contains("失败"),game.mission_ui.feedback.text)
	return true

func open_station(id: String) -> bool:
	game.player.test_direction=Vector3.ZERO
	var marker: Vector3=game.mission_props.STATIONS[id].marker
	game.player.face(marker)
	key(KEY_E)
	await frames()
	var ok: bool=game.mission_ui.panel.visible and game.mission_ui.station==id
	check("E opens "+id,ok,str(game.player.position))
	return ok

func close_station() -> void:
	key(KEY_ESCAPE)
	await frames()
	check("Esc closes terminal and resumes movement",not game.mission_ui.panel.visible and game.player.active)

func walk(target: Vector3) -> bool:
	for i in 1100:
		var offset: Vector3=target-game.player.position
		offset.y=0
		if offset.length()<0.21:
			game.player.test_direction=Vector3.ZERO
			for j in 8: await physics_frame
			return true
		game.player.test_direction=offset.normalized()
		await physics_frame
	game.player.test_direction=Vector3.ZERO
	check("walk blocked",false,"target="+str(target)+" actual="+str(game.player.position))
	return false

func route(points: Array, title: String) -> bool:
	for p in points:
		if not await walk(p): return false
	check(title,true,str(game.player.position))
	return true

func shot(title: String) -> void:
	await frames(8)
	await RenderingServer.frame_post_draw
	var error:=viewport.get_texture().get_image().save_png(output_dir+"/"+title+".png")
	check("capture "+title,error==OK)

func new_game() -> void:
	if is_instance_valid(game):
		game.queue_free()
		await frames()
	game=load("res://src/main.tscn").instantiate()
	game.auto_mode=true
	viewport.add_child(game)
	game.player.testing=true
	Engine.time_scale=4.0
	await frames(8)
	click(game.hud.start_button)
	await frames()
	check("start via actual GUI",game.player.active and not game.hud.menu.visible)

func run() -> void:
	output_dir=ProjectSettings.globalize_path("res://artifacts/mission-v3")
	var isolated:=false
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-output="): output_dir=arg.trim_prefix("--capture-output=")
		if arg.begins_with("--mission-save=") and arg.contains("artifacts/"): isolated=true
	if not isolated:
		push_error("This test requires an isolated --mission-save path under artifacts/")
		quit(2)
		return
	output_dir=ProjectSettings.globalize_path(output_dir)
	DirAccess.make_dir_recursive_absolute(output_dir)
	var save_path:=""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save="): save_path=arg.trim_prefix("--mission-save=")
	if FileAccess.file_exists(save_path):
		push_error("Economy playthrough requires a fresh isolated save")
		quit(2)
		return
	var seed:=FileAccess.open(save_path,FileAccess.WRITE)
	seed.store_string(FileAccess.get_file_as_string("res://artifacts/flight-v5/packed-final-campaign.json"))
	seed.close()
	viewport=SubViewport.new()
	viewport.size=Vector2i(1280,800)
	viewport.own_world_3d=true
	viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	viewport.msaa_3d=Viewport.MSAA_2X
	root.add_child(viewport)
	await new_game()
	check("isolated v2 completion imported",game.mission.data.stage=="settled" and game.mission.data.credits==1010)
	if failed: return finish()
	check("remote acceptance rejected",not game.perform_mission_action("contracts","accept").ok)
	if not await route([Vector3(8,0,-18),Vector3(0,0,-18),Vector3(0,0,4.5),Vector3(-3.3,0,5.1)],"walk from dock to contract terminal"): return finish()
	if not await open_station("contracts"): return finish()
	await action("next")
	click(game.mission_ui.order_buttons.medical)
	await frames()
	check("GUI chooses medical order",game.mission.data.order_key=="medical" and game.mission.batch_count()==1)
	await shot("01-contract")
	click(game.mission_ui.tab_buttons.market)
	await frames()
	click(game.mission_ui.commerce.rows.ore)
	await frames()
	game.mission_ui.commerce.quantity.value=10
	await frames()
	click(game.mission_ui.commerce.buy_button)
	await frames()
	check("quote has price and forecast",game.mission_ui.commerce.quote_data.get("total")==450 and game.mission_ui.commerce.quote_data.get("profit")==650)
	await shot("01b-buy-preview")
	click(game.mission_ui.commerce.confirm_button)
	await frames()
	check("GUI buys and shows physical own cargo",game.mission.data.credits==560 and game.mission.data.economy.hold.ore.units==10 and game.ship.cargo_crates[3].visible)
	check("confirm resets to avoid repeat buy",game.mission_ui.commerce.confirm_button.disabled)
	click(game.mission_ui.tab_buttons.task)
	await frames()
	await action("accept")
	check("contract accepted",game.mission.data.stage=="loading")
	await close_station()
	key(KEY_M)
	await frames()
	check("map shows current cargo objective",game.hud.map_open and game.mission.objective().station=="cargo")
	await shot("01b-task-map")
	key(KEY_M)
	if not await route([Vector3(0,0,4.5),Vector3(0,0,8.5),Vector3(-8.5,0,8.5),Vector3(-8.5,-3,19.4),Vector3(-5.5,-3,19.4),Vector3(-5.5,-3,11.5)],"descend ramp to loading terminal"): return finish()
	if not await open_station("cargo"): return finish()
	for i in game.mission.batch_count():
		await action("load")
		check("cargo batch visible "+str(i+1),game.ship.cargo_crates[i].visible and game.mission.data.loaded==i+1)
	await action("secure")
	await close_station()
	game.player.face(Vector3(1,-3,14))
	await shot("02-loaded-cargo")
	if not await route([Vector3(-5.5,-3,19.4),Vector3(-8.5,-3,19.4),Vector3(-8.5,0,8.5),Vector3(0,0,8.5),Vector3(0,0,-10.4),Vector3(7,0,-10.4)],"return to life support cabin"): return finish()
	if not await open_station("life"): return finish()
	await action("life")
	await close_station()
	# This visit makes the optional bunk terminal useful without adding a mandatory chore.
	if not await route([Vector3(0,0,-10.4),Vector3(-3.1,0,-10.4),Vector3(-4.3,0,-7.0)],"visit bunk duty log"): return finish()
	if not await open_station("crew"): return finish()
	check("bunk terminal shows persisted duty history",game.mission_ui.body.text.contains("生命保障检查通过") and game.mission_ui.action_buttons.is_empty())
	await close_station()
	if not await route([Vector3(-3.1,0,-10.4),Vector3(0,0,-10.4)],"leave bunk cabin"): return finish()
	if not await route([Vector3(0,0,-10.4),Vector3(0,0,8.5),Vector3(8.5,0,8.5),Vector3(8.5,0,21.5),Vector3(0,0,21.5),Vector3(0,0,28.3),Vector3(2.3,0,28.3)],"reach engineering diagnostics"): return finish()
	if not await open_station("engineering"): return finish()
	await action("power")
	await close_station()
	if not await to_bridge(): return finish()
	if not await open_station("bridge"): return finish()
	await action("test")
	check("load test exposes cold-loop fault",game.mission.data.stage=="fault" and game.ship.emergency)
	await shot("03-fault-alert")
	await close_station()
	if not await to_engineering(): return finish()
	if not await open_station("engineering"): return finish()
	await action("diagnose")
	await action("isolate")
	await close_station()
	if not await route([Vector3(0,0,26.6),Vector3(-5.5,0,26.6),Vector3(-5.5,0,28.4)],"reach physical cooling pump"): return finish()
	if not await open_station("pump"): return finish()
	check("repair disabled without spare",game.mission_ui.action_buttons.replace.disabled)
	await shot("04-repair-needs-spare")
	# Recreate the actual scene from disk, exactly as a restart would (spawn at boarding deck).
	await new_game()
	check("restart restores isolated fault and cargo",game.mission.data.stage=="fault" and game.mission.data.fault_step==2 and game.ship.cargo_crates[0].visible and game.ship.cargo_crates[3].visible and game.mission.data.secured)
	if not await route([Vector3(8,0,-18),Vector3(0,0,-18),Vector3(-3.8,0,-18)],"collect spare after restart"): return finish()
	if not await open_station("equipment"): return finish()
	await action("spare")
	check("spare issued exactly once",game.mission.data.spare and not game.mission.allowed("spare"))
	await close_station()
	if not await route([Vector3(0,0,-18),Vector3(0,0,8.5),Vector3(8.5,0,8.5),Vector3(8.5,0,21.5),Vector3(0,0,21.5),Vector3(0,0,26.6),Vector3(-5.5,0,26.6),Vector3(-5.5,0,28.4)],"carry spare to pump"): return finish()
	if not await open_station("pump"): return finish()
	await action("replace")
	check("repair consumes one spare",game.mission.data.fault_step==3 and not game.mission.data.spare)
	await close_station()
	if not await route([Vector3(-5.5,0,26.6),Vector3(0,0,26.6),Vector3(2.3,0,28.3)],"return to restore power"): return finish()
	if not await open_station("engineering"): return finish()
	await action("retest")
	check("retest clears alert",game.mission.data.stage=="ready" and not game.ship.emergency)
	await close_station()
	if not await to_bridge(): return finish()
	if not await open_station("bridge"): return finish()
	await action("release")
	await close_station()
	if game.mission.data.transport:
		if not await flight_leg(): return finish()
	if not await route([Vector3(0,0,-24),Vector3(0,0,8.5),Vector3(8.5,0,8.5),Vector3(8.5,0,21.5),Vector3(0,0,21.5),Vector3(0,0,34.5),Vector3(-3.5,0,35)],"reach aft relay for dispatch"): return finish()
	if not await open_station("observation"): return finish()
	await action("dispatch")
	await close_station()
	if not await route([Vector3(0,0,34.5),Vector3(0,0,21.5),Vector3(8.5,0,21.5),Vector3(8.5,0,8.5),Vector3(-8.5,0,8.5),Vector3(-8.5,-3,19.4),Vector3(-5.5,-3,19.4),Vector3(-5.5,-3,11.5)],"walk to final cargo handover"): return finish()
	if not await open_station("cargo"): return finish()
	await action("handover")
	check("handover unloads visible cargo",not game.ship.cargo_crates[0].visible and not game.ship.cargo_crates[2].visible and game.mission.data.stage=="delivered")
	await close_station()
	if not await route([Vector3(-5.5,-3,19.4),Vector3(-8.5,-3,19.4),Vector3(-8.5,0,8.5),Vector3(0,0,8.5),Vector3(0,0,4.5),Vector3(-3.3,0,5.1)],"return to contract settlement"): return finish()
	if not await open_station("contracts"): return finish()
	await action("settle")
	check("medical net710 credited with purchase deducted",game.mission.data.stage=="settled" and game.mission.data.credits==1270 and game.mission.data.paid.size()==2)
	check("own cargo survives mission unloading",game.mission.data.economy.hold.ore.units==10 and game.ship.cargo_crates[3].visible)
	await shot("05-settlement")
	click(game.mission_ui.tab_buttons.market)
	await frames()
	click(game.mission_ui.commerce.rows.ore)
	game.mission_ui.commerce.quantity.value=10
	await frames()
	click(game.mission_ui.commerce.sell_button)
	await frames()
	check("destination quote uses purchase cost",game.mission_ui.commerce.quote_data.get("total")==1100 and game.mission_ui.commerce.quote_data.get("profit")==650)
	await shot("12-sell-preview")
	click(game.mission_ui.commerce.confirm_button)
	await frames()
	check("GUI sale credits real profit and unloads own crate",game.mission.data.credits==2370 and game.mission.data.economy.hold.ore.units==0 and not game.ship.cargo_crates[3].visible)
	click(game.mission_ui.tab_buttons.ledger)
	await frames()
	check("ledger separates freight and realized profit",game.mission_ui.commerce.ledger.text.contains("710") and game.mission_ui.commerce.ledger.text.contains("+650"))
	await shot("13-ledger")
	check("duplicate payout rejected",not game.perform_mission_action("contracts","settle").ok and game.mission.data.credits==2370)
	await new_game()
	check("trade and settlement survive full scene restart",game.mission.data.credits==2370 and game.mission.data.stage=="settled" and not game.ship.cargo_crates[0].visible)
	key(KEY_J)
	await frames()
	check("J opens read-only journal",game.mission_ui.panel.visible and game.mission_ui.station=="journal" and game.mission_ui.action_buttons.is_empty())
	await shot("06-journal")
	var rect: Rect2=game.mission_ui.panel.get_global_rect()
	check("terminal fits 1280x800",rect.position.x>=0 and rect.position.y>=0 and rect.end.x<=1280 and rect.end.y<=800,str(rect))
	finish()

func to_bridge() -> bool:
	return await route([Vector3(0,0,28.3),Vector3(0,0,21.5),Vector3(8.5,0,21.5),Vector3(8.5,0,8.5),Vector3(0,0,8.5),Vector3(0,0,-24),Vector3(2.2,0,-26.9)],"walk engineering to bridge")

func press(code: int, down: bool) -> void:
	var event:=InputEventKey.new()
	event.physical_keycode=code
	event.keycode=code
	event.pressed=down
	viewport.push_input(event)

func sit_pilot() -> bool:
	if not await route([Vector3(0,0,-26.6),Vector3(-2.2,0,-27.1)],"walk to pilot chair"): return false
	key(KEY_E)
	await frames()
	check("E seats pilot with flight controls",game.player.seated and game.flight_ui.visible)
	return game.player.seated

func flight_leg() -> bool:
	check("cannot confirm receiver before travelling",not game.mission.allowed("dispatch") and not game.mission.allowed("handover"))
	if not await sit_pilot(): return false
	await shot("07-pilot-ready")
	click(game.flight_ui.launch)
	await frames()
	check("GUI departure releases dock and locks airlock",game.flight.dock.is_empty() and game.ship.doors[1].locked)
	press(KEY_W,true)
	press(KEY_A,true)
	await frames(15)
	press(KEY_W,false)
	press(KEY_A,false)
	check("manual throttle and steering move ship",game.flight.speed>1 and absf(game.flight.yaw)>0.1 and game.flight.space_position.length()>0.1)
	key(KEY_X)
	await frames(60)
	check("X brakes to stationary hover",game.flight.speed<0.1)
	click(game.flight_ui.cruise)
	for i in 600:
		await physics_frame
		if game.flight.distance()<5700: break
	check("cruise advances toward destination",game.flight.cruise and game.flight.distance()<5700)
	await shot("08-cruise")
	key(KEY_ESCAPE)
	await frames()
	var paused: Vector3=game.flight.space_position
	await frames(30)
	check("pause freezes flight",game.flight.space_position.is_equal_approx(paused))
	key(KEY_ESCAPE)
	await frames()
	key(KEY_E)
	await frames()
	check("can leave seat during assisted cruise",not game.player.seated and game.flight.cruise)
	var distance_before_walk: float=game.flight.distance()
	if not await route([Vector3(0,0,-26),Vector3(0,0,-18),Vector3(0,0,2)],"walk to commons while ship cruises"): return false
	check("local interior remains stable in flight",absf(game.player.position.y)<0.2 and game.flight.distance()<distance_before_walk-100,str(game.player.position)+" distance="+str(game.flight.distance()))
	await shot("09-cruise-commons")
	game.flight.checkpoint()
	var saved: Vector3=game.flight.space_position
	await new_game()
	check("midflight reload restores position at safe hover",game.flight.dock.is_empty() and game.flight.space_position.distance_to(saved)<1 and game.flight.speed==0 and not game.flight.cruise)
	check("midflight reload spawns safely inside ship",game.player.position.x<6 and game.player.position.y>-1)
	if not await sit_pilot(): return false
	key(KEY_R)
	await frames()
	check("remote docking is rejected",not game.flight.docking and game.flight.dock.is_empty())
	key(KEY_C)
	for i in 1800:
		await physics_frame
		if not game.flight.cruise: break
	check("autopilot stops safely at destination approach",game.flight.distance()<180 and game.flight.distance()>80 and game.flight.speed<1)
	if failed: return false
	await shot("10-station-approach")
	click(game.flight_ui.launch)
	for i in 600:
		await physics_frame
		if not game.flight.dock.is_empty(): break
	check("destination docking persists and unlocks airlock",game.flight.dock==game.mission.data.destination and game.mission.data.flight.dock==game.mission.data.destination and not game.ship.doors[1].locked)
	check("arrival enables receiver confirmation",game.mission.allowed("dispatch"))
	await shot("11-arrival")
	key(KEY_E)
	await frames()
	return not failed

func to_engineering() -> bool:
	return await route([Vector3(0,0,-24),Vector3(0,0,8.5),Vector3(8.5,0,8.5),Vector3(8.5,0,21.5),Vector3(0,0,21.5),Vector3(0,0,28.3),Vector3(2.3,0,28.3)],"walk bridge to engineering")

func finish() -> void:
	var f:=FileAccess.open(output_dir+"/playthrough.json",FileAccess.WRITE)
	f.store_string(JSON.stringify({"passed":not failed,"checks":results,"method":"Real CharacterBody3D route, viewport E/Esc/J and GUI clicks. Scene restarts reload isolated disk save. No OS input."},"\t"))
	f.close()
	print("MISSION_PLAYTHROUGH_COMPLETE ",not failed," checks=",results.size())
	quit(1 if failed else 0)
