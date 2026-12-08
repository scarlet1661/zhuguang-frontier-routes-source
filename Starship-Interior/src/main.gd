extends Node3D

const Ship = preload("res://src/starter_ship.gd")
const OrbitView = preload("res://src/orbit_view.gd")
var orbit: Node3D
const Player = preload("res://src/player.gd")
const HUD = preload("res://src/hud.gd")
const Mission = preload("res://src/mission.gd")
const MissionProps = preload("res://src/mission_props.gd")
const MissionUI = preload("res://src/mission_ui.gd")
const Flight = preload("res://src/flight.gd")
const FlightUI = preload("res://src/flight_ui.gd")
const RenderDiagnostics = preload("res://src/render_diagnostics.gd")
var render_diagnostics_busy := false
var flight: Node3D
var flight_ui: Control
var cargo_handling: Node3D
var mission: RefCounted
var mission_props: Node3D
var mission_ui: Control
var ship: Node3D
var player: CharacterBody3D
var hud: Control
var visited: Dictionary = {}
var interaction_hint := ""
var message := ""
var message_time := 0.0
var auto_mode := false
var interaction := ""

func _ready() -> void:
	get_tree().auto_accept_quit=false
	Engine.max_fps = 60
	configure_inputs()
	var save_path := ""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save="): save_path=arg.trim_prefix("--mission-save=")
	mission=Mission.new(save_path)
	mission.voyage_notice.connect(notify)
	ship = get_node("Kestrel")
	player = CharacterBody3D.new()
	player.set_script(Player)
	add_child(player)
	ship.bind_player(player)
	mission_props=Node3D.new()
	mission_props.set_script(MissionProps)
	mission_props.game=self
	add_child(mission_props)
	flight=Node3D.new()
	flight.set_script(Flight)
	flight.game=self
	add_child(flight)
	orbit=Node3D.new()
	orbit.set_script(OrbitView)
	orbit.game=self
	add_child(orbit)
	cargo_handling=preload("res://src/cargo_handling.gd").new()
	add_child(cargo_handling)
	cargo_handling.setup(self)
	reset_player()
	var layer := CanvasLayer.new()
	add_child(layer)
	hud = Control.new()
	hud.set_script(HUD)
	hud.game = self
	layer.add_child(hud)
	mission_ui=Control.new()
	mission_ui.set_script(MissionUI)
	mission_ui.game=self
	layer.add_child(mission_ui)
	flight_ui=Control.new()
	flight_ui.set_script(FlightUI)
	flight_ui.game=self
	layer.add_child(flight_ui)
	orbit.set_external(true)
	if not mission.warning.is_empty(): notify(mission.warning)
	if not auto_mode: Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	get_window().focus_exited.connect(_focus_lost)
	print("WAYFARER_READY / KESTREL / dual view / ",RenderingServer.get_current_rendering_method())

func configure_inputs() -> void:
	var mapping := {"forward":KEY_W,"back":KEY_S,"left":KEY_A,"right":KEY_D,"sprint":KEY_SHIFT,"jump":KEY_SPACE,"interact":KEY_E,"map":KEY_M,"lamp":KEY_F,"pause":KEY_ESCAPE,"journal":KEY_J,"view":KEY_V}
	for action in mapping:
		if not InputMap.has_action(action): InputMap.add_action(action)
		var e := InputEventKey.new()
		e.physical_keycode = mapping[action]
		InputMap.action_add_event(action,e)

func reset_player() -> void:
	if is_instance_valid(orbit): orbit.set_external(false)
	if is_instance_valid(flight): flight.leave_seat()
	if player.seated: player.stand()
	# Start beside the living area, clear of the airlock's automatic cargo lane.
	# Switching straight to the exterior controls must not park an unseen body
	# across the loading route. This does not move a player during a transaction.
	player.position = Ship.SPAWN+Vector3(0,0,-1.2)
	player.velocity = Vector3.ZERO
	player.face(Vector3(0,0,-5))

func resume() -> void:
	if is_instance_valid(mission_ui): mission_ui.suspend()
	hud.menu.visible = false
	hud.map_open = false
	player.active = true
	if not auto_mode: Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if player.seated or orbit.external else Input.MOUSE_MODE_CAPTURED

func pause() -> void:
	if is_instance_valid(flight): flight.stop_inputs()
	if is_instance_valid(mission_ui): mission_ui.suspend()
	player.active = false
	hud.map_open = false
	hud.menu.visible = true
	hud.start_button.text = "继续探索    →" if not hud.first_start else "开始登舰    →"
	if not auto_mode: Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

func _focus_lost() -> void:
	if not auto_mode and is_instance_valid(hud): pause()

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.echo: return
	if event.is_action_pressed("pause") and mission_ui.panel.visible:
		mission_ui.close()
		get_viewport().set_input_as_handled()
		return
	if event.is_action_pressed("journal") and not hud.menu.visible:
		if mission_ui.panel.visible: mission_ui.close()
		else: mission_ui.open("journal")
		get_viewport().set_input_as_handled()
		return
	if mission_ui.panel.visible: return
	if event.is_action_pressed("view") and not hud.menu.visible and not hud.map_open:
		orbit.set_external(not orbit.external)
		get_viewport().set_input_as_handled()
		return
	if event.is_action_pressed("pause"):
		if hud.menu.visible: resume()
		else: pause()
		get_viewport().set_input_as_handled()
	if event.is_action_pressed("map") and not hud.menu.visible:
		hud.map_open = not hud.map_open
		player.active = not hud.map_open
		flight.stop_inputs()
		if not auto_mode: Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if hud.map_open or player.seated or orbit.external else Input.MOUSE_MODE_CAPTURED
	if event.is_action_pressed("lamp") and player.active:
		player.lamp.visible = not player.lamp.visible
	if event.is_action_pressed("interact") and player.active:
		interact()
	if event is InputEventKey and event.pressed and event.physical_keycode == KEY_F12:
		if render_diagnostics_busy: return
		if event.shift_pressed: capture_render_diagnostics()
		else: capture_user()
		get_viewport().set_input_as_handled()

func _process(delta: float) -> void:
	message_time = maxf(0,message_time-delta)
	if not is_instance_valid(player): return
	var region_name: String = ship.region(player.global_position)
	if region_name not in ["登舰平台","船员通道","机库"]:
		visited[region_name] = true
	update_interaction()

func update_interaction() -> void:
	interaction_hint = ""
	interaction = ""
	if is_instance_valid(orbit) and orbit.external:
		interaction="interior"
		return
	if player.seated:
		interaction = "stand"
		return
	var station: String = mission_props.nearby(player.position)
	if not station.is_empty():
		interaction="mission:"+station
		interaction_hint="E  "+MissionProps.STATIONS[station].name
		return
	if player.position.distance_to(Ship.PILOT_ACCESS) < 1.25:
		interaction = "seat"
		interaction_hint = "E  坐入驾驶位 · 航行指令"
	elif player.position.distance_to(Vector3(0,0,9.2)) < 0.6:
		interaction = "power"
		interaction_hint = "E  切换应急照明 / 正常照明"

func interact() -> void:
	update_interaction()
	if interaction.begins_with("mission:"):
		mission_ui.open(interaction.trim_prefix("mission:"))
		return
	match interaction:
		"interior": orbit.set_external(false)
		"stand":
			flight.leave_seat()
			player.stand()
			if not auto_mode: Input.mouse_mode=Input.MOUSE_MODE_CAPTURED
		"seat":
			player.sit(Ship.PILOT)
			if not auto_mode: Input.mouse_mode=Input.MOUSE_MODE_VISIBLE
		"power":
			if mission.data.stage=="fault":
				notify("冷却故障警示已锁定，请在工程诊断终端完成维修。")
				return
			ship.set_emergency(not ship.emergency)
			notify("已切换至应急照明" if ship.emergency else "正常照明已恢复")
		"snub": notify("伴飞艇「雨燕」已停靠 · 舱内展示原型，暂未开放分离飞行")

func perform_mission_action(station: String, action: String) -> Dictionary:
	if station=="dock": return perform_dock_action(action)
	var station_actions := {"contracts":["accept","settle","next","deliver"],"cargo":["load","secure","handover","cold_prepare","backup","deliver"],"life":["life"],"equipment":["spare"],"engineering":["power","diagnose","isolate","retest","restart_fan"],"pump":["replace"],"bridge":["test","release","deliver"],"observation":["dispatch","deliver"]}
	if not station_actions.has(station) or not action in station_actions[station] or mission_props.nearby(player.position)!=station:
		return {"ok":false,"message":"请走近对应舱室的终端后操作。"}
	if not flight.checkpoint(): return {"ok":false,"message":"航行保存失败，本次操作未生效。"}
	var cargo_before: Array=cargo_handling.snapshot()
	var result: Dictionary=mission.act(action)
	if result.ok and action in ["load","deliver"]:cargo_handling.request(action=="deliver",cargo_before)
	notify(result.message)
	return result

func dock_access(panel_context: bool=false) -> bool:
	if flight.dock.is_empty() or flight.docking or flight.faulted_save or hud.menu.visible or hud.map_open or not (player.seated or orbit.external): return false
	if panel_context: return mission_ui.panel.visible and mission_ui.remote_dock and mission_ui.station=="contracts"
	return player.active and not mission_ui.panel.visible

func open_dock_services(mode: String="task") -> bool:
	if not dock_access() or mode not in ["task","market","ledger"]: return false
	if not flight.checkpoint(): return false
	mission_ui.open("contracts",true,mode)
	return true

func perform_dock_action(action: String) -> Dictionary:
	if action not in ["accept","load","next","deliver"] or not (dock_access() or dock_access(true)):
		return {"ok":false,"message":"请在停靠时从驾驶界面使用站点服务。"}
	if not flight.checkpoint(): return {"ok":false,"message":"保存失败，本次操作未生效。"}
	var cargo_before: Array=cargo_handling.snapshot()
	var result: Dictionary=mission.act(action)
	if result.ok and action in ["load","deliver"]:cargo_handling.request(action=="deliver",cargo_before)
	notify(result.message)
	return result

func perform_delivery() -> Dictionary:
	if not (player.seated or orbit.external) or not player.active or flight.blocked() or flight.docking or flight.dock.is_empty() or not mission.allowed("deliver"):
		return {"ok":false,"message":"停靠目的地后，可在驾驶界面卸货并结算。"}
	if not flight.checkpoint(): return {"ok":false,"message":"保存失败，货物和余额保持不变。"}
	var cargo_before: Array=cargo_handling.snapshot()
	var result: Dictionary=mission.act("deliver")
	if result.ok:cargo_handling.request(true,cargo_before)
	notify(result.message)
	return result

func notify(text: String) -> void:
	message = text
	message_time = 5.0

func quit_game() -> void:
	if is_instance_valid(flight): flight.checkpoint()
	get_tree().quit()

func _notification(what: int) -> void:
	if what==NOTIFICATION_WM_CLOSE_REQUEST: quit_game()

func capture_user() -> void:
	await RenderingServer.frame_post_draw
	var dir := OS.get_user_data_dir()+"/screenshots"
	DirAccess.make_dir_recursive_absolute(dir)
	var path := dir+"/wayfarer-"+str(Time.get_unix_time_from_system())+".png"
	var err := get_viewport().get_texture().get_image().save_png(path)
	notify("截图已保存至："+path if err==OK else "截图保存失败")

func capture_render_diagnostics() -> void:
	if render_diagnostics_busy or auto_mode: return
	render_diagnostics_busy = true
	var result: Dictionary = await RenderDiagnostics.new().capture(self)
	render_diagnostics_busy = false
	if result.get("ok",false): notify("画面对比已保存，显示已恢复："+str(result.get("path","")))
	else: notify("画面对比未完成："+str(result.get("error","未知错误")))

func perform_commerce(kind: String, payload: Variant) -> Dictionary:
	if not dock_access(true) and mission_props.nearby(player.position)!="contracts":
		return {"ok":false,"message":"请走近生活区空间站终端后操作。"}
	if not flight.checkpoint(): return {"ok":false,"message":"航行保存失败，交易未生效。"}
	var cargo_before: Array=cargo_handling.snapshot()
	var result: Dictionary=mission.select_order(str(payload)) if kind=="order" else (mission.upgrade(payload) if kind=="upgrade" else mission.trade(payload))
	if result.ok and kind=="trade":cargo_handling.request(not bool(payload.buying),cargo_before)
	notify(result.message)
	return result
