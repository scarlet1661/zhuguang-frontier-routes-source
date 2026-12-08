extends Control

var game: Node3D
const Typography=preload("res://src/typography.gd")
var font: Font
var title_font: Font
var menu: PanelContainer
var start_button: Button
var status_label: Label
var map_open := false
var hud_visible := true
var first_start := true
var cyan := Color("a5ddd0")
var toast: Label
var view_button: Button

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	font=Typography.ui()
	title_font=Typography.ui(true)
	build_menu()
	view_button=button("V  查看整船")
	view_button.focus_mode=Control.FOCUS_NONE
	add_child(view_button)
	view_button.pressed.connect(func(): game.orbit.set_external(not game.orbit.external))
	toast=label("",14,"ebcca1")
	toast.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	var toast_skin:=style("101b23fc","806b4b",3)
	toast_skin.content_margin_top=10
	toast_skin.content_margin_bottom=10
	toast.add_theme_stylebox_override("normal",toast_skin)
	toast.mouse_filter=Control.MOUSE_FILTER_IGNORE
	add_child(toast)

func style(bg: String, border: String, radius: int = 4) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = Color(bg)
	s.border_color = Color(border)
	s.set_border_width_all(1)
	s.set_corner_radius_all(radius)
	s.content_margin_left = 22
	s.content_margin_right = 22
	s.content_margin_top = 15
	s.content_margin_bottom = 15
	return s

func label(text: String, font_size: int, color: String = "c0d0db") -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_override("font", title_font if font_size>=20 else font)
	l.add_theme_font_size_override("font_size", font_size)
	l.add_theme_color_override("font_color",Color(color))
	return l

func button(text: String, primary: bool = false) -> Button:
	var b:=Button.new()
	b.text=text
	b.custom_minimum_size.y=46
	b.add_theme_font_override("font",title_font)
	b.add_theme_font_size_override("font_size",16)
	for state in ["normal","hover","pressed","disabled","focus"]:
		var bg: String={"normal":"a5ddd0" if primary else "1b3039","hover":"c6eee0" if primary else "2b444d","pressed":"79b7ad" if primary else "12272f","disabled":"1c2b32","focus":"00000000"}[state]
		var border: String="d8eee7" if state=="focus" else ("3c5058" if state=="disabled" else "496c73")
		var box:=style(bg,border,5)
		box.content_margin_top=10
		box.content_margin_bottom=10
		b.add_theme_stylebox_override(state,box)
	for state in ["font_color","font_hover_color","font_pressed_color","font_focus_color"]:
		b.add_theme_color_override(state,Color("12292c" if primary else "d4e1df"))
	b.add_theme_color_override("font_disabled_color",Color("79909a"))
	return b

func number(value: int) -> String:
	var raw:=str(value)
	var out:=""
	for i in raw.length():
		if i>0 and (raw.length()-i)%3==0: out+=","
		out+=raw[i]
	return out

func phase_index() -> int:
	if game.mission.allowed("deliver"): return 3
	return [0,1,1,2,2,2,2,3,4][game.mission.STAGES.find(game.mission.data.stage)]

func build_menu() -> void:
	menu = PanelContainer.new()
	menu.add_theme_stylebox_override("panel",style("101c24f5","47606b",10))
	add_child(menu)
	menu.set_anchors_preset(Control.PRESET_CENTER_RIGHT)
	menu.offset_left = -490
	menu.offset_right = -40
	menu.offset_top = -300
	menu.offset_bottom = 300
	var stack := VBoxContainer.new()
	stack.add_theme_constant_override("separation",8)
	menu.add_child(stack)
	stack.add_child(label("K / 01     FRONTIER ROUTES",14,"a5ddd0"))
	var game_title:=label("逐光：边境航线",36,"e8f0f2")
	game_title.name="GameTitle"
	stack.add_child(game_title)
	stack.add_child(label("红隼 · 单人运输艇",21,"d3e0e5"))
	var sep := HSeparator.new()
	stack.add_child(sep)
	stack.add_child(label("从一艘小船开始，在星港之间谋生。\nV 查看整船；回到舱内照料生活与货物。",16))
	var controls:=GridContainer.new()
	controls.columns=2
	controls.add_theme_constant_override("h_separation",22)
	controls.add_theme_constant_override("v_separation",6)
	stack.add_child(controls)
	for row in [["V / 右键 / 滚轮","双视角 / 环绕 / 缩放"],["WASD / 鼠标","移动 / 环顾"],["Shift / 空格","快走 / 跳跃"],["E / F","交互 / 手电"],["M / J","甲板地图 / 任务日志"],["Esc","暂停 / 释放鼠标"]]:
		controls.add_child(label(row[0],14,"a5ddd0"))
		controls.add_child(label(row[1],14,"9bb0b7"))
	var sensitivity := HSlider.new()
	sensitivity.min_value = 0.7
	sensitivity.max_value = 3.5
	sensitivity.step = 0.1
	sensitivity.value = 2.2
	sensitivity.custom_minimum_size.y = 28
	stack.add_child(label("鼠标灵敏度",14,"94aaba"))
	stack.add_child(sensitivity)
	sensitivity.value_changed.connect(func(v: float): game.player.look_sensitivity = v * 0.001)
	start_button = button("开始登舰    →",true)
	start_button.custom_minimum_size.y = 54
	start_button.add_theme_font_override("font",title_font)
	start_button.add_theme_font_size_override("font_size",20)
	stack.add_child(start_button)
	start_button.pressed.connect(func():
		if first_start: game.orbit.set_external(false)
		first_start=false
		game.resume())
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation",10)
	stack.add_child(row)
	for item in [["回到安全位置",0],["退出游戏",1]]:
		var b := button(item[0])
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.add_theme_font_override("font",title_font)
		row.add_child(b)
		if item[1] == 0: b.pressed.connect(func(): game.reset_player(); game.resume())
		else: b.pressed.connect(func(): game.quit_game())
	stack.add_child(label("外部视角可直接下达航行指令\n巡航中 V 返回原位，在舱内照料货物",12,"6e879b"))

func _process(_delta: float) -> void:
	# Font metrics determine content height; keep the whole menu centered.
	if menu.visible:
		menu.size=Vector2(minf(450,size.x-48),0)
		menu.position=Vector2(size.x-menu.size.x-40,maxf(12,(size.y-menu.size.y)*.5))
	var terminal: bool=is_instance_valid(game.mission_ui) and game.mission_ui.panel.visible
	view_button.visible=hud_visible and not menu.visible and not map_open and not terminal
	view_button.text="V  返回舱内" if game.orbit.external else "V  查看整船"
	view_button.size=Vector2(176,46)
	view_button.position=Vector2(size.x-200,22 if game.player.seated or game.orbit.external else 90)
	toast.visible=hud_visible and game.message_time>0 and not menu.visible and not map_open and not terminal
	toast.text=game.message
	if is_instance_valid(game.flight_ui) and game.flight_ui.visible and game.flight_ui.cockpit_layout() and not game.flight_ui.expanded:
		toast.text=toast.text.replace("点击“卸货结算”即可完成交付。","点“操作 +”后卸货结算。")
	# Reset both axes so a short notice does not inherit a long notice's height.
	var notice_width:=180.0
	for line in toast.text.split("\n"):
		notice_width=maxf(notice_width,toast.get_theme_font("font").get_string_size(line,HORIZONTAL_ALIGNMENT_LEFT,-1,14).x+44)
	notice_width=minf(notice_width,minf(540,size.x-64))
	toast.size=Vector2(notice_width,0)
	toast.position=Vector2(28,size.y-(340 if (game.player.seated or game.orbit.external) else 200)-toast.size.y)
	if is_instance_valid(game.flight_ui) and game.flight_ui.visible:
		var ui=game.flight_ui
		# Only the initial cold-chain alarm duplicates the persistent strip.
		# Battery expiry, quality loss, save errors and other notices still appear.
		if ui.cold_alarm_active() and game.message.begins_with("冷链警报："):
			toast.visible=false
		if ui.cockpit_layout():
			if ui.drawer.visible: toast.size=Vector2(minf(notice_width,ui.drawer.position.x-ui.panel.position.x-12),0)
			toast.position=Vector2(ui.panel.position.x,ui.panel.get_rect().end.y+12)
		else:
			toast.position=Vector2(ui.panel.position.x,maxf(96,ui.obstruction_top()-toast.size.y-12))
			if ui.drawer.visible and toast.get_rect().intersects(ui.drawer.get_rect()):
				toast.size=Vector2(minf(notice_width,maxf(180,ui.drawer.position.x-ui.panel.position.x-12)),0)
	queue_redraw()

func text_at(at: Vector2, text: String, size_px: int = 17, color: Color = Color("d2e0e8")) -> void:
	draw_string(title_font if size_px>=18 else font,at,text,HORIZONTAL_ALIGNMENT_LEFT,-1,size_px,color)

func _draw() -> void:
	if not game or not font or not is_instance_valid(game.player) or not hud_visible: return
	var w := size.x
	var h := size.y
	var terminal_open: bool = is_instance_valid(game.mission_ui) and game.mission_ui.panel.visible
	if terminal_open: return
	if menu.visible:
		draw_rect(Rect2(Vector2.ZERO,size),Color(0.02,0.03,0.04,0.28))
		text_at(Vector2(40,48),"逐光：边境航线",20,cyan)
		text_at(Vector2(40,h-38),"K–01    /    "+game.flight.status_text(),14,Color("b7c9ce"))
		return
	draw_style_box(style("0c1921d9","2e4650",5),Rect2(24,22,320,62))
	text_at(Vector2(40,46),"K / 01    ·    舰内位置",11,cyan)
	text_at(Vector2(40,71),("整船视角 / KESTREL" if game.orbit.external else game.ship.region(game.player.global_position)),20)
	if not (game.player.seated or game.orbit.external):
		text_at(Vector2(w-270,44),game.flight.status_text(),14,cyan)
		text_at(Vector2(w-245,68),"舱压正常   ·   人工重力在线",12,Color("a1b6bd"))
	if map_open:
		draw_map()
		return
	# Driving information belongs to the single voyage panel. Walking retains
	# the room objective and cooling cards for physical repairs.
	if game.player.seated or game.orbit.external:
		if game.player.seated and not game.orbit.external: draw_circle(Vector2(w/2,h/2),2,Color("a5ddd0"))
		return
	var task: Dictionary = game.mission.objective()
	var target: Vector3 = game.mission_props.STATIONS[task.station].point
	var meters: float = game.player.position.distance_to(target)
	var navigation: bool=not game.mission.Cold.broken(game.mission.data) and (game.player.seated or game.orbit.external) and game.mission.data.transport and (game.mission.data.stage=="rendezvous" or (game.mission.free_flight() and game.flight.dock.is_empty())) and not game.mission.arrived()
	if navigation: meters=game.flight.distance()
	var delivery_ready: bool=game.mission.allowed("deliver")
	var dock_tasks: bool=not game.flight.dock.is_empty() and game.mission.data.stage in ["available","loading","settled"]
	var phase:=phase_index()
	draw_style_box(style("101d26e8","3a515b",6),Rect2(24,102,376,134))
	text_at(Vector2(42,129),"自由贸易 / 站点服务" if game.mission.free_flight() else game.mission.order().name,18,Color("edf0e8"))
	text_at(Vector2(235,128),game.mission.stage_name(),14,Color("e4c698"))
	for i in 4:
		draw_rect(Rect2(42+i*84,143,76,3),Color("a5ddd0" if i<phase else ("d9b57e" if i==phase else "30454e")))
	var objective_text: String="自动前往目的地，到站自动停靠" if navigation else task.text
	if delivery_ready and (game.player.seated or game.orbit.external): objective_text="已到站：点击右侧“卸货结算”"
	if dock_tasks and (game.player.seated or game.orbit.external): objective_text="点击右侧“装齐货物”即可准备出发" if game.mission.data.stage=="loading" else "右侧：买卖货物、选目的地或接单"
	text_at(Vector2(42,174),objective_text,15)
	text_at(Vector2(42,209),"无需前往其他舱室" if delivery_ready or dock_tasks else ("航程剩余 %.0f m" if navigation else "舱内目标 %.0f m") % meters,12,cyan)
	text_at(Vector2(222,209),"M 地图   ·   J 日志",12,Color("a1b6bd"))
	var d: Dictionary=game.mission.data
	if game.mission.Cold.has_cargo(d):
		var alarm: bool=(game.mission.Cold.broken(d) and d.flight.dock.is_empty()) or d.voyage.temperature>8
		var accent: Color=Color("e4bb80") if alarm else cyan
		draw_style_box(style("101d26ef","a17848" if alarm else "3a515b",6),Rect2(24,248,376,96))
		text_at(Vector2(42,273),"冷链 / "+game.mission.Cold.status(d),15,accent)
		var quality: float=minf(float(d.voyage.quality) if game.mission.Cold.has_contract(d) else 100.0,float(d.economy.hold.medicine.quality) if d.economy.hold.medicine.units>0 else 100.0)
		text_at(Vector2(42,301),"%.1f°C  /  2–8°C     最低品质 %.1f%%" % [float(d.voyage.temperature),quality],15,accent)
		text_at(Vector2(42,326),"E 离席处理 · 货舱可应急保冷" if alarm and (game.player.seated or game.orbit.external) else ("巡航继续；工程诊断 / 货舱保冷" if alarm else "主冷却运行 · 无需重复维修"),12,Color("a1b6bd"))
	if not (game.player.seated or game.orbit.external) and not game.interaction_hint.is_empty():
		var hint: String="E  离开座椅 · 舰桥观察模式" if (game.player.seated or game.orbit.external) else game.interaction_hint
		var tw := font.get_string_size(hint,HORIZONTAL_ALIGNMENT_LEFT,-1,17).x
		draw_style_box(style("10232bee","759d9c",6),Rect2((w-tw)/2-24,h-136,tw+48,50))
		text_at(Vector2((w-tw)/2,h-104),hint,17,cyan)
	var c := Vector2(w/2,h/2)
	if not game.orbit.external: draw_circle(c,2,Color(0.85,1,0.94,0.8))
	if not game.orbit.external: draw_arc(c,7,0,TAU,24,Color(0.8,0.95,1,0.25),1,true)
	if not (game.player.seated or game.orbit.external):
		draw_style_box(style("0c1921ce","2c414b",5),Rect2(24,h-58,530,36))
		text_at(Vector2(38,h-34),"WASD 移动    Shift 快走    E 交互    F 手电    Esc 暂停",13,Color("adc1c8"))
	if not (game.player.seated or game.orbit.external):
		text_at(Vector2(w-236,h-48),"账户  %s CR" % number(int(game.mission.data.credits)),14,cyan)
		text_at(Vector2(w-236,h-26),"K–01 / 单人运输艇",12,Color("8ca4ae"))

func draw_map() -> void:
	var w:=size.x
	var h:=size.y
	draw_rect(Rect2(0,94,w,h-94),Color("0b1821fa"))
	text_at(Vector2(42,141),"红隼 / 单层甲板",28,Color("edf0e8"))
	text_at(Vector2(42,171),"KESTREL K–01  /  25 m",13,cyan)
	var objective: Dictionary=game.mission.objective()
	var target: Vector3=game.mission_props.STATIONS[objective.station].point
	text_at(Vector2(42,225),"当前目标",14,Color("e4c698"))
	text_at(Vector2(42,255),game.mission_props.STATIONS[objective.station].name,16)
	for i in 4:
		text_at(Vector2(42,330+i*28),["01  驾驶舱：航线与轻驾驶","02  生活区：订单 / 床铺 / 气闸","03  货舱：装载 / 冷藏 / 接驳","04  维修区：供电 / 泵组"][i],14,Color("a9bfc4"))
	text_at(Vector2(42,h-42),"M 返回   ·   V 双视角   ·   J 日志",13,cyan)
	var scale_z:=minf((h-225)/20.0,29)
	var scale_x:=minf((w-440)/14.0,44)
	var scaling:=Vector2(scale_x,scale_z)
	var origin:=Vector2(w*.64,150+9*scale_z)
	var rooms: Array=[[Rect2(-2.3,-9,4.6,4.7),"驾驶舱"],[Rect2(-3.25,-4.3,6.5,6.3),"生活区"],[Rect2(-3.25,2,6.5,5.3),"货舱"],[Rect2(-3.25,7.3,6.5,2.5),"维修区"]]
	for item in rooms:
		var r: Rect2=item[0]
		var out:=Rect2(origin+r.position*scaling,r.size*scaling).grow(-3)
		var goal:=r.has_point(Vector2(target.x,target.z))
		draw_style_box(style("24423f" if goal else "172d3a","7ebbad" if goal else "385763",4),out)
		text_at(out.get_center()+Vector2(-24,5),item[1],15)
	for id in game.mission_props.STATIONS:
		var p: Vector3=game.mission_props.STATIONS[id].point
		draw_circle(origin+Vector2(p.x,p.z)*scaling,3,cyan)
	var target_dot:=origin+Vector2(target.x,target.z)*scaling
	draw_circle(target_dot,10,cyan,false,2,true)
	var p: Vector3=game.player.position
	var dot:=origin+Vector2(p.x,p.z)*scaling
	draw_circle(dot,6,Color("efc184"))
	var forward: Vector3=-game.player.global_basis.z
	var direction:=Vector2(forward.x,forward.z).normalized()
	draw_colored_polygon(PackedVector2Array([dot+direction*18,dot+direction.orthogonal()*6,dot-direction.orthogonal()*6]),Color("efc184"))
	draw_line(origin+Vector2(3.25,0)*scaling,origin+Vector2(5,0)*scaling,cyan,3)
	text_at(origin+Vector2(3.5*scale_x,-20),"气闸",13,cyan)

