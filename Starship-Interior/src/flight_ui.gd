extends Control
var game: Node3D
var panel: PanelContainer
var launch: Button
var cruise: Button
var brake: Button
var delivery: Button
var receipt: Label
var state: Label
var services: HBoxContainer
var orders: Button
var market: Button
var load_cargo: Button
var routes: HBoxContainer
var route_buttons: Dictionary={}
var route_info: Label
var destination: Label
var origin: Label
var navigation: Label
var cargo: Label
var manifest: Label
var earnings: Label
var earnings_title: Label
var account: Label
var action_hint: Label
var alert: Label
var columns: HBoxContainer
var help: Label
var drawer: PanelContainer
var toggle: Button
var expanded:=false
var previous_dock:="?"
var previous_cockpit:=false
var route_caption: Label
var cargo_caption: Label
var status_detail: Label
var marks: Control
var state_light: ColorRect
var earnings_caption: Label
var care_advice: Label
var station_title: Label
var event_note: Label
var details_toggle: Button
var details_scroll: ScrollContainer
var details_box: VBoxContainer
var details_open:=false
var drawer_stack: VBoxContainer

func label_in(parent: Node, text: String, px: int, color: String="bdcdd1", wrap: bool=false) -> Label:
	var result: Label=game.hud.label(text,px,color)
	result.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART if wrap else TextServer.AUTOWRAP_OFF
	parent.add_child(result)
	return result

func column(title: String, ratio: float) -> VBoxContainer:
	var box:=VBoxContainer.new()
	box.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	box.size_flags_stretch_ratio=ratio
	box.add_theme_constant_override("separation",5)
	columns.add_child(box)
	label_in(box,title,11,"9caeb2")
	return box

func control(parent: Node, text: String, primary: bool=false) -> Button:
	var result: Button=game.hud.button(text,primary)
	result.focus_mode=Control.FOCUS_NONE
	result.custom_minimum_size.y=34
	result.add_theme_font_size_override("font_size",13)
	for key in ["normal","hover","pressed","disabled","focus"]:
		var style: StyleBoxFlat=result.get_theme_stylebox(key).duplicate()
		style.content_margin_left=10
		style.content_margin_right=10
		style.content_margin_top=7
		style.content_margin_bottom=7
		style.set_corner_radius_all(2)
		style.bg_color=Color(("b8cec0" if primary else "233239") if key=="normal" else ("d3e1d7" if primary else "32464d") if key=="hover" else ("93b2a5" if primary else "38564f") if key=="pressed" else "18252b")
		style.border_color=Color("9bb7a7" if primary and key!="disabled" else "42565c")
		result.add_theme_stylebox_override(key,style)
	result.add_theme_stylebox_override("hover_pressed",result.get_theme_stylebox("pressed").duplicate())
	parent.add_child(result)
	return result

func rule(parent: Node, vertical: bool=false) -> void:
	var line: Separator=VSeparator.new() if vertical else HSeparator.new()
	var skin:=StyleBoxLine.new()
	skin.color=Color("34444a")
	skin.thickness=1
	skin.vertical=vertical
	line.add_theme_stylebox_override("separator",skin)
	parent.add_child(line)

func surface(background: String, edge: String, pad: int=16) -> StyleBoxFlat:
	var skin: StyleBoxFlat=game.hud.style(background,edge,2)
	skin.content_margin_left=pad;skin.content_margin_right=pad
	skin.content_margin_top=12;skin.content_margin_bottom=14
	return skin

func set_details(value: bool) -> void:
	details_open=value
	details_scroll.visible=value
	details_toggle.text="货物与收益  −" if value else "货物与收益  +"

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter=Control.MOUSE_FILTER_IGNORE
	panel=PanelContainer.new()
	panel.add_theme_stylebox_override("panel",surface("121c22fc","3b4d52"))
	add_child(panel)
	var stack:=VBoxContainer.new()
	stack.add_theme_constant_override("separation",10)
	panel.add_child(stack)
	var row:=HBoxContainer.new()
	row.add_theme_constant_override("separation",16)
	stack.add_child(row)
	columns=HBoxContainer.new()
	columns.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	columns.add_theme_constant_override("separation",16)
	row.add_child(columns)
	var route:=column("目的地",1.05)
	destination=label_in(route,"",22,"edf0e8")
	route_caption=label_in(route,"",12,"9caeb2")
	rule(columns,true)
	var freight:=column("货舱",1.1)
	cargo=label_in(freight,"",21,"edf0e8")
	cargo_caption=label_in(freight,"",12,"9caeb2")
	cargo.mouse_filter=Control.MOUSE_FILTER_PASS
	cargo_caption.mouse_filter=Control.MOUSE_FILTER_PASS
	rule(columns,true)
	var profit:=column("预计收益",1.05)
	earnings=label_in(profit,"",22,"bad8c5")
	earnings_caption=label_in(profit,"尚未入账",12,"9caeb2")
	rule(columns,true)
	var flight:=column("航行",1.18)
	var state_row:=HBoxContainer.new()
	state_row.add_theme_constant_override("separation",8)
	flight.add_child(state_row)
	state_light=ColorRect.new()
	state_light.custom_minimum_size=Vector2(3,18)
	state_light.size_flags_vertical=Control.SIZE_SHRINK_CENTER
	state_light.mouse_filter=Control.MOUSE_FILTER_IGNORE
	state_row.add_child(state_light)
	state=label_in(state_row,"",22,"d6dfdf")
	state.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	status_detail=label_in(flight,"",12,"9caeb2")
	for item in [destination,route_caption,cargo,cargo_caption,earnings,earnings_caption,state,status_detail]:
		item.text_overrun_behavior=TextServer.OVERRUN_TRIM_ELLIPSIS
		item.clip_text=true
	toggle=control(row,"操作 +")
	toggle.custom_minimum_size=Vector2(78,36)
	toggle.size_flags_vertical=Control.SIZE_SHRINK_CENTER
	toggle.tooltip_text="展开站点服务与航行操作；C 前往，X 随时停车。"
	toggle.pressed.connect(func(): set_expanded(not expanded))
	alert=label_in(stack,"",12,"e4c698",true)

	drawer=PanelContainer.new()
	drawer.add_theme_stylebox_override("panel",surface("121c22fc","4b6063"))
	add_child(drawer)
	drawer_stack=VBoxContainer.new()
	drawer_stack.add_theme_constant_override("separation",8)
	drawer.add_child(drawer_stack)
	var header:=HBoxContainer.new()
	drawer_stack.add_child(header)
	var identity:=VBoxContainer.new()
	identity.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	identity.add_theme_constant_override("separation",2)
	header.add_child(identity)
	label_in(identity,"K–01   /   红隼",10,"9caeb2")
	station_title=label_in(identity,"",21,"edf0e8")
	account=label_in(header,"",13,"bad8c5")
	account.size_flags_vertical=Control.SIZE_SHRINK_CENTER
	rule(drawer_stack)
	origin=label_in(drawer_stack,"",12,"9caeb2",true)
	navigation=label_in(drawer_stack,"",12,"9caeb2")
	routes=HBoxContainer.new()
	routes.add_theme_constant_override("separation",6)
	drawer_stack.add_child(routes)
	for id in game.mission.PORTS:
		var b:=control(routes,"")
		b.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		b.toggle_mode=true
		b.custom_minimum_size.y=38
		route_buttons[id]=b
		b.pressed.connect(func(): game.flight.choose_destination(id))
	event_note=label_in(drawer_stack,"",12,"b6c8bd",true)
	var event_skin:=surface("1a282afa","50645c",10)
	event_skin.set_border_width_all(0);event_skin.border_width_left=2
	event_skin.content_margin_top=7;event_skin.content_margin_bottom=7
	event_note.add_theme_stylebox_override("normal",event_skin)
	action_hint=label_in(drawer_stack,"",12,"d1d9d5",true)
	load_cargo=control(drawer_stack,"装货",true)
	load_cargo.pressed.connect(func(): game.perform_dock_action("load"))
	launch=control(drawer_stack,"启程 · C",true)
	cruise=launch
	launch.pressed.connect(func(): game.flight.command(KEY_C))
	brake=control(drawer_stack,"停车 · X")
	brake.pressed.connect(func(): game.flight.command(KEY_X))
	delivery=control(drawer_stack,"卸货结算",true)
	delivery.pressed.connect(func(): game.perform_delivery())
	receipt=label_in(drawer_stack,"",12,"9caeb2",true)
	services=HBoxContainer.new()
	services.add_theme_constant_override("separation",6)
	drawer_stack.add_child(services)
	orders=control(services,"接单")
	market=control(services,"市场")
	for b in [orders,market]:b.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	orders.pressed.connect(func(): game.open_dock_services("task"))
	market.pressed.connect(func(): game.open_dock_services("market"))
	details_toggle=control(drawer_stack,"货物与收益  +")
	details_toggle.alignment=HORIZONTAL_ALIGNMENT_LEFT
	details_toggle.pressed.connect(func(): set_details(not details_open))
	details_scroll=ScrollContainer.new()
	details_scroll.horizontal_scroll_mode=ScrollContainer.SCROLL_MODE_DISABLED
	drawer_stack.add_child(details_scroll)
	details_box=VBoxContainer.new()
	details_box.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	details_box.add_theme_constant_override("separation",7)
	details_scroll.add_child(details_box)
	label_in(details_box,"货物",11,"9caeb2")
	manifest=label_in(details_box,"",13,"d1d9d5",true)
	earnings_title=label_in(details_box,"",11,"9caeb2",true)
	route_info=label_in(details_box,"",12,"d1d9d5",true)
	care_advice=label_in(details_box,"",12,"e4c698",true)
	help=label_in(drawer_stack,"C 前往  ·  X 停车  ·  E 返回舱内  ·  V 切换视角",11,"9caeb2")
	set_details(false)
	marks=Control.new()
	marks.mouse_filter=Control.MOUSE_FILTER_IGNORE
	add_child(marks)
	marks.draw.connect(paint_instruments)

func set_expanded(value: bool) -> void:
	expanded=value
	drawer.visible=expanded
	if not expanded:set_details(false)
	toggle.text="收起 −" if expanded else "操作 +"

func obstruction_top() -> float:
	return drawer.position.y if drawer.visible else panel.position.y

func cockpit_layout() -> bool:
	return game.player.seated and not game.orbit.external

func cold_alarm_active() -> bool:
	var m=game.mission
	return m.Cold.has_cargo(m.data) and ((m.Cold.broken(m.data) and game.flight.dock.is_empty()) or m.data.voyage.temperature>8)

func paint_instruments() -> void:
	if not visible: return
	var p:=panel.position
	# Indexed edge and restrained rails belong to the instruments, not a decorative HUD grid.
	marks.draw_line(p+Vector2(0,-3),p+Vector2(34,-3),Color("bad8c5"),2)
	marks.draw_line(p+Vector2(40,-3),p+Vector2(92,-3),Color("41565c"),1)
	var d: Dictionary=game.mission.data
	var units: int=(int(d.loaded)*4 if d.stage not in ["available","delivered","settled"] else 0)+game.mission.Economy.units(d.economy)
	var hold_rect: Rect2=columns.get_child(2).get_global_rect()
	var step: float=hold_rect.size.x/game.mission.Economy.capacity(d.economy)
	for i in game.mission.Economy.capacity(d.economy):
		var at:=Vector2(hold_rect.position.x+i*step,hold_rect.end.y+5)
		marks.draw_line(at,at+Vector2(maxf(1,step-2),0),Color("bad8c5" if i<units else "30434a"),2)
	var route_rect: Rect2=columns.get_child(0).get_global_rect()
	var start:=Vector2(route_rect.position.x,route_rect.end.y+5)
	var length: float=route_rect.size.x
	var progress: float=clampf(1.0-game.flight.distance()/maxf(1,game.mission.PORTS[game.mission.data.economy.market.last_port].point.distance_to(game.flight.target_point())),0,1)
	marks.draw_line(start,start+Vector2(length,0),Color("30434a"),1)
	marks.draw_line(start,start+Vector2(length*progress,0),Color("91a6ac"),2)
	marks.draw_circle(start+Vector2(length*progress,0),2,Color("bad8c5"))

func short_port(id: String) -> String:
	return game.mission.Economy.PORT_NAMES.get(id,"航道")

func refresh_summary() -> void:
	var f: Node3D=game.flight
	var m=game.mission
	var d: Dictionary=m.data
	var free: bool=m.free_flight()
	var target: String=f.target_id()
	var parked: bool=not f.dock.is_empty()
	var active_contract: bool=d.stage not in ["available","delivered","settled"]
	var contract_units: int=int(d.loaded)*4 if active_contract else 0
	var own: int=m.Economy.units(d.economy)
	var reserved: int=m.Economy.reserved(d)
	var bill: Dictionary=m.Economy.invoice(d)
	destination.text=short_port(target)
	destination.tooltip_text=m.PORTS[target].name
	origin.text=("" if parked else short_port(d.economy.market.last_port)+" → "+short_port(target)+" · ")
	origin.text+=("自由航次" if free else m.order().name)
	station_title.text=short_port(f.dock) if parked else "航行控制"
	event_note.visible=parked and (target=="meadow" or f.dock=="meadow") and d.economy.has("frontier")
	if event_note.visible:
		var front: Dictionary=d.economy.frontier
		match front.phase:
			"shortage":event_note.text="三号温室减产 · 等候你的补给" if front.booked!="" else "三号温室减产 · 缺 %d U 配件" % m.Economy.Greenhouse.remaining(d.economy)
			"restoring":event_note.text="温室维修中 · 下一航次后复产"
			"recovered":event_note.text="温室复产 · 食品供应回升"
		event_note.tooltip_text=m.Economy.Greenhouse.note(d.economy)
	var braking: bool=not parked and not f.cruise and not f.docking and f.speed>=.5 and is_zero_approx(f.throttle)
	state.text="自动停靠" if f.docking else ("自动航行" if f.cruise else ("正在制动" if braking else ("停车等待" if not parked and f.speed<.5 else ("手动航行" if not parked else "已停靠"))))
	if m.allowed("deliver"): state.text="待交付"
	elif parked and d.stage=="loading": state.text="待装货"
	elif parked and d.stage=="settled": state.text="已结算"
	status_detail.text="可离席 · %.0f m/s" % f.speed if f.cruise else ("进近引导接管" if f.docking else ("接驳就绪" if parked else "C 续航 · X 停车"))
	if braking: status_detail.text="减速至悬停 · %.0f m/s" % f.speed
	if parked and game.cargo_handling.active:
		state.text="卸货中" if game.cargo_handling.unloading else "装货中"
		status_detail.text=game.cargo_handling.status_text()
	var flight_color:=Color("a5ddd0" if f.cruise or f.docking else ("e4c698" if braking else "d6dfdf"))
	state.add_theme_color_override("font_color",flight_color)
	state_light.color=flight_color if not parked else Color("82999f")
	route_caption.text="剩余 %.2f km" % (f.distance()/1000.0) if not parked else ("航程 %.2f km" % (f.distance()/1000.0) if f.can_launch() else "停靠 "+short_port(f.dock))
	navigation.text="%.0f m/s  ·  剩余 %.2f km" % [f.speed,f.distance()/1000.0]
	navigation.visible=not parked
	cargo.text="%d / %d U" % [contract_units+own,game.mission.Economy.capacity(d.economy)]
	cargo.tooltip_text=preload("res://src/cargo_standard.gd").summary(d)+"\n"+preload("res://src/cargo_standard.gd").rules(d)
	var goods: Array[String]=[]
	if active_contract: goods.append("委托 %d / %d U" % [contract_units,reserved])
	for good in m.Economy.GOODS:
		if d.economy.hold[good].units>0: goods.append("%s %d U" % [m.Economy.NAMES[good],int(d.economy.hold[good].units)])
	manifest.text=" · ".join(goods) if not goods.is_empty() else "空载"
	manifest.tooltip_text=manifest.text
	cargo_caption.text=preload("res://src/cargo_standard.gd").summary(d) if contract_units+own>0 else "空载"
	cargo_caption.tooltip_text=cargo.tooltip_text+"\n"+manifest.text
	var proceeds:=0
	for good in m.Economy.GOODS:
		proceeds+=m.Economy.projected_sale_total(d,target,good)
	var margin: int=proceeds-m.Economy.basis(d.economy)
	var freight_net: int=bill.net if d.stage not in ["available","settled"] else 0
	var maintenance: int=int(d.voyage.parts) if d.stage=="available" and not parked else 0
	var expected:=freight_net+margin-maintenance
	earnings_title.text="预计净收入" if freight_net>0 or maintenance>0 else "预计贸易收益"
	if free and parked: earnings_title.text="下一航次 · 预计贸易收益"
	earnings_caption.text="售出后入账" if free and parked else "尚未入账"
	earnings.text=("%s%s CR" % ["+" if expected>=0 else "−",game.hud.number(absi(expected))]) if own>0 or freight_net>0 else "—"
	earnings.add_theme_color_override("font_color",Color("e4c698" if expected<0 else "a5ddd0"))
	var estimate: Array[String]=[]
	if freight_net>0: estimate.append("委托净收入  +%d CR" % freight_net)
	if own>0: estimate.append("货物估值 %d CR · 预计收益 %+d CR" % [proceeds,margin])
	if maintenance>0: estimate.append("已付维修费  −%d CR" % maintenance)
	if free and parked and d.stage=="available" and d.voyage.elapsed>0:
		if own>0:
			var local_proceeds:=0
			for good in m.Economy.GOODS: local_proceeds+=m.Economy.sale_total(d,f.dock,good)
			estimate.append("本站可售 %d CR · 预计收益 %+d CR" % [local_proceeds,local_proceeds-m.Economy.basis(d.economy)])
		if d.voyage.parts>0: estimate.append("上一航次维修  −%d CR" % int(d.voyage.parts))
	estimate.append("预计金额，以结算为准" if freight_net>0 else ("待出售 · 未扣后续维修费" if own>0 else "空载 · 暂无收益"))
	if d.economy.has("market") and own>0: estimate.append("已计到站行情")
	route_info.text="\n".join(estimate)
	earnings.tooltip_text=earnings_title.text+"\n"+route_info.text+"\n按当前品质估算到站售价；交付或出售后入账，未来货损和维修另计。"
	account.text="余额 %s CR" % game.hud.number(int(d.credits))
	action_hint.text="准备好就出发" if parked else "自动航行，可自由离席"
	if d.stage=="loading": action_hint.text="货物待装船"
	elif m.allowed("deliver"): action_hint.text="货已送到 · 自营货物请到市场出售"
	elif not parked and not f.cruise and not f.docking: action_hint.text="航程暂停"
	alert.visible=false
	care_advice.text=m.Cold.decision(d)
	care_advice.visible=not care_advice.text.is_empty()
	if m.Cold.has_cargo(d):
		var quality: float=minf(float(d.voyage.quality) if m.Cold.has_contract(d) else 100.0,float(d.economy.hold.medicine.quality) if d.economy.hold.medicine.units>0 else 100.0)
		var alarm: bool=cold_alarm_active()
		alert.visible=alarm or expanded
		alert.text="%s  ·  %.1f°C  ·  品质 %.1f%%" % [m.Cold.status(d),float(d.voyage.temperature),quality]
		alert.text+=("  ·  E 进舱处理") if alarm else ("" if parked else "")
		alert.add_theme_color_override("font_color",Color("e4c698" if alarm else "86a9ae"))

func _process(_delta: float) -> void:
	visible=(game.player.seated or game.orbit.external) and not game.flight.blocked() and game.hud.hud_visible
	if not visible: return
	var f: Node3D=game.flight
	if previous_dock!=f.dock or previous_cockpit!=cockpit_layout():
		previous_dock=f.dock
		previous_cockpit=cockpit_layout()
		# Station services still open automatically in the whole-ship view.
		# In the seat, only an explicit click should cover the physical console.
		set_expanded(not f.dock.is_empty() and not previous_cockpit)
	var ready: bool=game.mission.allowed("deliver") and not f.dock.is_empty() and not f.docking
	var settled: bool=game.mission.data.stage=="settled" and not f.dock.is_empty()
	var free: bool=game.mission.free_flight()
	services.visible=not f.dock.is_empty() and not f.docking
	load_cargo.visible=services.visible and game.mission.data.stage=="loading"
	load_cargo.disabled=not game.mission.allowed("load")
	routes.visible=free and not f.dock.is_empty()
	for id in route_buttons:
		route_buttons[id].disabled=id==f.dock or game.mission.read_only
		route_buttons[id].text=short_port(id)+(" · 停靠" if id==f.dock else (" ✓" if id==f.target_id() else ""))
		route_buttons[id].set_pressed_no_signal(id==f.target_id() and id!=f.dock)
		route_buttons[id].tooltip_text="当前停靠站" if id==f.dock else "选择"+short_port(id)+"作为目的地"
	launch.visible=(not (ready or settled) or free) and not load_cargo.visible
	brake.visible=f.dock.is_empty()
	delivery.visible=ready
	delivery.disabled=not ready
	receipt.visible=ready or settled
	if ready or settled:
		var bill: Dictionary=game.mission.Economy.invoice(game.mission.data)
		receipt.text=("上一单已入账" if settled else "服务费 −%d · 部件 −%d · 货损 −%d" % [bill.service,bill.parts,bill.loss])
		delivery.text=("已结算 · +%d CR" if settled else "卸货结算 · +%d CR") % bill.net
		delivery.tooltip_text="一次卸下委托货物、入账并保存；自营货物不会自动出售。"
	launch.text="自动停靠中" if f.docking else ("自动航行中" if f.cruise else ("继续航行 · C" if f.dock.is_empty() else "启程 · C"))
	launch.disabled=not f.can_travel() or f.cruise or f.docking
	launch.tooltip_text="自动离站、巡航并停靠所选目的地；途中可离席，X 取消航行并停车。"
	refresh_summary()
	panel.size=Vector2(minf(1120,size.x-48),0)
	panel.position=Vector2((size.x-panel.size.x)*.5,size.y-panel.size.y-18)
	# In the seat, the physical instrument occupies the lower view. Keep all
	# four summary fields above the windshield instead of covering that display.
	if cockpit_layout(): panel.position.y=96
	# Only the optional details scroll; primary actions remain immediately reachable.
	var available: float=panel.position.y-28 if not cockpit_layout() else size.y-panel.get_rect().end.y-28
	var extra: float=details_scroll.custom_minimum_size.y+8 if details_open else 0
	var base_height: float=drawer.get_combined_minimum_size().y-extra
	details_scroll.custom_minimum_size.y=minf(details_box.get_combined_minimum_size().y,minf(150,maxf(48,available-base_height-8))) if details_open else 0
	drawer.size=Vector2(minf(480,size.x-48),0)
	drawer.position=Vector2(panel.position.x+panel.size.x-drawer.size.x,panel.position.y-drawer.size.y-12)
	if cockpit_layout():drawer.position.y=panel.get_rect().end.y+12
	marks.queue_redraw()
	queue_redraw()

func _draw() -> void:
	if not visible: return
	var f: Node3D=game.flight
	if not f.dock.is_empty() or f.distance()<190: return
	var target: Vector3=f.world.transform*f.target_point()
	var camera: Camera3D=game.get_viewport().get_camera_3d()
	if camera.is_position_behind(target): return
	var pos:=camera.unproject_position(target)
	pos.x=clampf(pos.x,370,size.x-220)
	if cockpit_layout():
		pos.y=clampf(pos.y,panel.get_rect().end.y+28,size.y-28)
		if drawer.visible and drawer.get_rect().grow(28).has_point(pos):
			pos.x=drawer.position.x-30
	else:
		pos.y=clampf(pos.y,115,maxf(116,obstruction_top()-28))
	draw_polyline(PackedVector2Array([pos+Vector2(0,-10),pos+Vector2(10,0),pos+Vector2(0,10),pos+Vector2(-10,0),pos+Vector2(0,-10)]),Color("a5ddd0"),2,true)
	draw_string(game.hud.font,pos+Vector2(17,5),"目的地",HORIZONTAL_ALIGNMENT_LEFT,-1,13,Color("a5ddd0"))


