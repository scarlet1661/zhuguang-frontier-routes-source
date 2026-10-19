extends RefCounted
## True headless checks and CPU layout evidence; no rendering or native input.
var t: SceneTree

func check(title: String, ok: bool, detail: String="") -> void:
	t.check("helm / "+title,ok,detail)

func validate(tag: String) -> void:
	var ui=t.game.flight_ui
	var bounds:=Rect2(Vector2.ZERO,Vector2(t.viewport.size))
	var fit: bool=bounds.encloses(ui.panel.get_global_rect()) and ui.panel.size.y<=145
	var previous: Rect2
	for node in ui.columns.get_children():
		fit=fit and ui.panel.get_global_rect().encloses(node.get_global_rect())
		if previous.has_area():fit=fit and previous.end.x<=node.get_global_rect().position.x+.1
		previous=node.get_global_rect()
	check(tag+" four-column strip fits without overlap",fit,str(ui.panel.get_global_rect()))
	if ui.expanded:
		check(tag+" drawer fits separate from strip",bounds.encloses(ui.drawer.get_global_rect()) and not ui.drawer.get_global_rect().intersects(ui.panel.get_global_rect()),str(ui.drawer.get_global_rect()))
		var buttons_ok:=true
		for b in ui.drawer.find_children("*","Button",true,false):
			if not b.is_visible_in_tree():continue
			buttons_ok=buttons_ok and ui.drawer.get_global_rect().encloses(b.get_global_rect())
			var style: StyleBox=b.get_theme_stylebox("normal")
			var width: float=b.get_theme_font("font").get_string_size(b.text,HORIZONTAL_ALIGNMENT_LEFT,-1,b.get_theme_font_size("font_size")).x
			buttons_ok=buttons_ok and width+style.get_content_margin(SIDE_LEFT)+style.get_content_margin(SIDE_RIGHT)<=b.size.x+.5
		check(tag+" visible actions fit and captions uncut",buttons_ok)
	if ui.cockpit_layout():
		var screen_top:=Vector3(0,1.24,-8.57)+Basis(Vector3.RIGHT,deg_to_rad(-20))*Vector3(0,.325,.08)
		check(tag+" summary clears physical console",ui.panel.get_rect().end.y+12<t.viewport.get_camera_3d().unproject_position(screen_top).y)

func rect_data(r: Rect2) -> Array:
	return [r.position.x,r.position.y,r.size.x,r.size.y]

func snapshot(tag: String, control: Node=null) -> void:
	var rows: Array=[]
	collect(t.game.flight_ui if control==null else control,rows,Rect2(Vector2.ZERO,Vector2(t.viewport.size)))
	FileAccess.open(t.output_dir.path_join("ui-"+tag+".json"),FileAccess.WRITE).store_string(JSON.stringify({"size":[t.viewport.size.x,t.viewport.size.y],"nodes":rows,"evidence":"CPU reconstruction of actual Control rectangles, text and styles; not a GPU screenshot"}))

func collect(node: Node, rows: Array, clip: Rect2) -> void:
	if node is Control:
		if not node.is_visible_in_tree():return
		var r: Rect2=node.get_global_rect()
		var row: Dictionary={"type":node.get_class(),"rect":rect_data(r),"clip":rect_data(clip)}
		var key:=""
		if node is PanelContainer:key="panel"
		elif node is Button:key="disabled" if node.disabled else ("pressed" if node.button_pressed else "normal")
		elif node is Label:key="normal"
		elif node is Separator:key="separator"
		if not key.is_empty() and node.has_theme_stylebox(key):
			var style: StyleBox=node.get_theme_stylebox(key)
			if style is StyleBoxFlat:
				row.style={"bg":style.bg_color.to_html(),"border":style.border_color.to_html(),"radius":style.corner_radius_top_left,"width":style.border_width_left,"pad":[style.content_margin_left,style.content_margin_top,style.content_margin_right,style.content_margin_bottom]}
			elif style is StyleBoxLine:row.line=style.color.to_html()
		if node is Label or node is Button or node is RichTextLabel:
			row.text=node.text;row.font_size=node.get_theme_font_size("font_size")
			row.color=node.get_theme_color("font_disabled_color" if node is Button and node.disabled else "font_color").to_html()
			row.wrap=node is Label and node.autowrap_mode!=TextServer.AUTOWRAP_OFF
			if node is RichTextLabel:
				row.font_size=node.get_theme_font_size("normal_font_size")
				row.color=node.get_theme_color("default_color").to_html();row.wrap=true
			row.center=node is Button and node.alignment==HORIZONTAL_ALIGNMENT_CENTER
			row.emphasis=node is Button or row.font_size>=20
		if node is ColorRect:row.fill=node.color.to_html()
		rows.append(row)
		if node.clip_contents:clip=clip.intersection(r)
	for child in node.get_children():collect(child,rows,clip)

func run(harness: SceneTree) -> void:
	t=harness
	var g=t.game
	g.flight.set_physics_process(false)
	g.player.position=Vector3(0,0,-3.6)
	t.key(KEY_V);await t.frames()
	var ui=g.flight_ui
	await t.cockpit_controls()
	t.click(ui.route_buttons.meadow);await t.frames()
	check("route selection has pressed state and event context",ui.route_buttons.meadow.button_pressed and not ui.route_buttons.relay.button_pressed and ui.event_note.is_visible_in_tree() and ui.event_note.text.contains("8 U"))
	check("details hidden by default",not ui.details_scroll.visible and ui.launch.is_visible_in_tree())
	for dim in [Vector2i(1024,720),Vector2i(1280,800),Vector2i(1920,1080),Vector2i(2560,1080)]:
		t.viewport.size=dim;await t.frames(10)
		validate("dock "+str(dim.x))
		if dim.x==1280:snapshot("dock-1280")
		t.click(ui.details_toggle);await t.frames(10)
		check("details disclosure opens "+str(dim.x),ui.details_scroll.visible)
		validate("details "+str(dim.x))
		if dim.x==1024:
			g.notify("交易完成。".repeat(45));await t.frames()
			check("long notice does not overlap expanded drawer",not g.hud.toast.get_global_rect().intersects(ui.drawer.get_global_rect()))
			g.message_time=0
		if dim.x==1024:snapshot("details-1024")
		t.click(ui.details_toggle);await t.frames()
	t.viewport.size=Vector2i(1280,800);await t.frames()
	t.click(ui.orders);await t.frames()
	check("orders remains one click from helm",g.mission_ui.panel.visible and not ui.visible)
	t.click(g.mission_ui.order_buttons.greenhouse);await t.frames()
	check("order brief remains concise and discloses costs",g.mission_ui.body.text.length()<110 and g.mission_ui.body.text.contains("麦穗站") and g.mission_ui.body.text.contains("70") and g.mission_ui.body.text.contains("120"))
	snapshot("orders-1280",g.mission_ui)
	t.click(g.mission_ui.tab_buttons.market);await t.frames()
	var market=g.mission_ui.commerce
	check("market summary short with full conditions on hover",market.summary.text.split("\n").size()<=2 and market.summary.tooltip_text.contains("货损") and market.summary.tooltip_text.contains("批量"))
	snapshot("market-1280",g.mission_ui)
	t.click(g.mission_ui.tab_buttons.task);await t.frames()
	await t.action("accept");await t.close_station();await t.cockpit_controls()
	check("loading has one primary action",ui.load_cargo.is_visible_in_tree() and not ui.launch.visible and not ui.delivery.visible)
	snapshot("loading-1280")
	t.click(ui.load_cargo);await t.frames()
	check("one click loading reveals launch",ui.launch.is_visible_in_tree() and not ui.load_cargo.visible and ui.cargo.text.begins_with("8 /"))
	t.click(ui.launch);await t.frames()
	check("launch folds drawer and quiet event brief",g.flight.cruise and not ui.expanded and not ui.event_note.is_visible_in_tree() and ui.panel.size.y<=115)
	validate("cruise1280");snapshot("cruise-1280")
	t.click(ui.toggle);await t.frames()
	check("expanding controls keeps autopilot",g.flight.cruise and ui.brake.is_visible_in_tree())
	t.click(ui.brake);await t.frames()
	check("stop button cancels autopilot",not g.flight.cruise)
	# Layout-only fault fixture; production economy/save files are never modified by this mutation.
	var original: Dictionary=g.mission.data.duplicate(true)
	g.mission.data.economy.hold.medicine.units=4
	g.mission.data.economy.hold.medicine.quality=72.0
	g.mission.data.voyage.temperature=10.0
	g.mission.data.voyage.event="pump"
	g.mission.data.voyage.repaired=false
	ui.set_expanded(false);await t.frames()
	check("collapsed cold alert stays visible",ui.alert.is_visible_in_tree() and ui.alert.text.contains("10.0"))
	g.notify("冷链警报：C-02 泵压异常。")
	await t.frames();check("initial alarm is not duplicated",not g.hud.toast.visible)
	t.viewport.size=Vector2i(1024,720);await t.frames(10)
	validate("fault720");snapshot("fault-1024")
	g.notify("航行存档未写入，飞船已安全停车。")
	await t.frames();check("save warning remains visible",g.hud.toast.visible)
	g.mission.data=original
	# Actual seated camera, with read-only layout fixtures and no auto-pilot step.
	g.orbit.set_external(false)
	g.player.position=g.ship.PILOT_ACCESS;g.player.face(g.ship.PILOT_ACCESS+Vector3(0,0,-1))
	t.key(KEY_E);await t.frames()
	check("actual player seats for UI clearance",g.player.seated)
	for dim in [Vector2i(1024,720),Vector2i(1280,800),Vector2i(2560,1080)]:
		t.viewport.size=dim;await t.frames(10)
		ui.set_expanded(false);await t.frames(10);validate("seated "+str(dim.x))
		t.click(ui.toggle);await t.frames(10)
		t.click(ui.details_toggle);await t.frames(10);validate("seated details "+str(dim.x))
		if dim.x==1024:snapshot("cockpit-1024")
		ui.set_expanded(false)
	check("UI keeps test mouse capture untouched",g.auto_mode and DisplayServer.get_name()=="headless")
	# Restart clean isolated campaign for the original 145-check playthrough.
	g.flight.set_physics_process(false)
	var fresh: Dictionary=g.mission.initial()
	check("restore isolated campaign via production save",g.mission.persist(fresh))
	await t.new_game()
