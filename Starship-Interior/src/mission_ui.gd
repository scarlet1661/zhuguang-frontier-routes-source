extends Control
## Presentation only. Contract authority and save format remain in mission.gd.
var game: Node3D
var panel: PanelContainer
var title_label: Label
var body: RichTextLabel
var feedback: Label
var buttons: VBoxContainer
var close_button: Button
var station := ""
var remote_dock:=false
var action_buttons: Dictionary = {}
var steps: Array[Label] = []
var checks_label: Label
var account: Label
var status: Label
var objective: Label
var metrics: Array[Label] = []
var receipt: GridContainer
var description_title: Label
const Economy = preload("res://src/economy.gd")
var upgrades: ScrollContainer
var commerce: ScrollContainer
var tabs: HBoxContainer
var tab_buttons: Dictionary={}
var view_mode := "task"
var order_choices: HFlowContainer
var order_buttons: Dictionary={}
var task_nodes: Array[Control]=[]
var order_title: Label
var metric_cards: HBoxContainer

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel = PanelContainer.new()
	panel.add_theme_stylebox_override("panel",game.hud.style("101c24fc","47606b",10))
	add_child(panel)
	var layout := VBoxContainer.new()
	layout.add_theme_constant_override("separation",16)
	panel.add_child(layout)
	var header := HBoxContainer.new()
	layout.add_child(header)
	var heading := VBoxContainer.new()
	heading.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	header.add_child(heading)
	heading.add_child(game.hud.label("W / 01     舰内服务网络",12,"81b9b8"))
	title_label=game.hud.label("",27,"edf0e8")
	heading.add_child(title_label)
	status=game.hud.label("",14,"a5ddd0")
	status.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
	header.add_child(status)
	layout.add_child(HSeparator.new())
	var columns := HBoxContainer.new()
	columns.add_theme_constant_override("separation",24)
	columns.size_flags_vertical=Control.SIZE_EXPAND_FILL
	layout.add_child(columns)
	var sidebar := VBoxContainer.new()
	sidebar.custom_minimum_size.x=210
	sidebar.add_theme_constant_override("separation",8)
	columns.add_child(sidebar)
	order_title=game.hud.label("",22,"edf0e8")
	sidebar.add_child(order_title)
	sidebar.add_child(game.hud.label("合同流程 / CONTRACT",11,"7f9ca7"))
	for text in ["接取委托","装载货物","运输与交付","结算报酬"]:
		var step: Label=game.hud.label(text,16)
		step.custom_minimum_size.y=32
		sidebar.add_child(step)
		steps.append(step)
	sidebar.add_child(HSeparator.new())
	checks_label=game.hud.label("",13,"9bb0b7")
	checks_label.add_theme_constant_override("line_spacing",5)
	sidebar.add_child(checks_label)
	var space:=Control.new()
	space.size_flags_vertical=Control.SIZE_EXPAND_FILL
	sidebar.add_child(space)
	account=game.hud.label("",15,"a5ddd0")
	sidebar.add_child(account)
	columns.add_child(VSeparator.new())
	var content:=VBoxContainer.new()
	content.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	content.add_theme_constant_override("separation",12)
	columns.add_child(content)
	tabs=HBoxContainer.new()
	content.add_child(tabs)
	for item in [["task","委托"],["market","市场"],["ledger","账本"],["upgrades","改装"]]:
		var tab:=make_button(item[1],false)
		tab.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		tab.add_theme_font_size_override("font_size",14)
		tabs.add_child(tab)
		tab_buttons[item[0]]=tab
		tab.pressed.connect(func(): view_mode=item[0]; commerce.invalidate(); upgrades.invalidate(); refresh())
	var cards:=HBoxContainer.new()
	metric_cards=cards
	cards.add_theme_constant_override("separation",8)
	content.add_child(cards)
	task_nodes.append(cards)
	for caption in ["合同报酬 / CR","补给批次","冷却回路"]:
		var card:=PanelContainer.new()
		card.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		var card_style: StyleBoxFlat=game.hud.style("182932","29424b",5)
		card_style.content_margin_left=12
		card_style.content_margin_right=12
		card_style.content_margin_top=9
		card_style.content_margin_bottom=9
		card.add_theme_stylebox_override("panel",card_style)
		cards.add_child(card)
		var stack:=VBoxContainer.new()
		card.add_child(stack)
		stack.add_child(game.hud.label(caption,11,"8da8af"))
		var value: Label=game.hud.label("",22,"e3eee8")
		stack.add_child(value)
		metrics.append(value)
	description_title=game.hud.label("",14,"a5ddd0")
	content.add_child(description_title)
	task_nodes.append(description_title)
	order_choices=HFlowContainer.new()
	order_choices.add_theme_constant_override("separation",6)
	content.add_child(order_choices)
	for key in Economy.ORDERS:
		var choice:=make_button("",false)
		choice.add_theme_font_size_override("font_size",14)
		choice.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		choice.custom_minimum_size=Vector2(210,82)
		order_choices.add_child(choice)
		order_buttons[key]=choice
		choice.pressed.connect(func(): show_feedback(game.perform_commerce("order",key)); refresh())
	body=RichTextLabel.new()
	body.add_theme_font_override("normal_font",game.hud.font)
	body.add_theme_font_size_override("normal_font_size",16)
	body.add_theme_color_override("default_color",Color("bdcdd1"))
	body.add_theme_constant_override("normal_font_outline_size",0)
	body.add_theme_constant_override("line_separation",6)
	body.custom_minimum_size.y=60
	body.size_flags_vertical=Control.SIZE_EXPAND_FILL
	body.bbcode_enabled=false
	body.scroll_active=true
	content.add_child(body)
	task_nodes.append(body)
	receipt=GridContainer.new()
	receipt.columns=2
	receipt.add_theme_constant_override("h_separation",24)
	receipt.add_theme_constant_override("v_separation",9)
	content.add_child(receipt)
	objective=game.hud.label("",14,"e4c698")
	objective.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	content.add_child(objective)
	task_nodes.append(objective)
	buttons=VBoxContainer.new()
	content.add_child(buttons)
	task_nodes.append(buttons)
	commerce=ScrollContainer.new()
	commerce.set_script(preload("res://src/commerce_ui.gd"))
	commerce.terminal=self
	content.add_child(commerce)
	# Keep the financial commit button outside the scrolling market content.
	commerce.layout.remove_child(commerce.confirm_button)
	content.add_child(commerce.confirm_button)
	upgrades=ScrollContainer.new()
	upgrades.set_script(preload("res://src/upgrades_ui.gd"))
	upgrades.terminal=self
	content.add_child(upgrades)
	upgrades.layout.remove_child(upgrades.preview)
	content.add_child(upgrades.preview)
	upgrades.layout.remove_child(upgrades.confirm_button)
	content.add_child(upgrades.confirm_button)
	layout.add_child(HSeparator.new())
	var footer:=HBoxContainer.new()
	footer.add_theme_constant_override("separation",20)
	layout.add_child(footer)
	feedback=game.hud.label("",13,"a5ddd0")
	feedback.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	feedback.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	feedback.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
	feedback.custom_minimum_size.y=52
	footer.add_child(feedback)
	close_button=make_button("返回舱内  ·  Esc",false)
	footer.add_child(close_button)
	close_button.pressed.connect(close)
	resized.connect(resize_panel)
	resize_panel()
	panel.hide()

func resize_panel() -> void:
	if not is_instance_valid(panel): return
	panel.size=Vector2(minf(1000,size.x-48),minf(760 if view_mode=="upgrades" else 660,size.y-104))
	panel.position=(size-panel.size)*0.5

func _process(_delta: float) -> void:
	# Wrapped labels resolve minimum sizes after the container's first layout.
	# Recenter on that resolved size, including the first open after resizing.
	if panel.visible: resize_panel()
	queue_redraw()

func _draw() -> void:
	if is_instance_valid(panel) and panel.visible:
		draw_rect(Rect2(Vector2.ZERO,size),Color(0.015,0.025,0.035,0.7))

func make_button(text: String, primary: bool) -> Button:
	return game.hud.button(text,primary)

func open(id: String, dock_mode: bool=false, initial_view: String="task") -> void:
	game.flight.stop_inputs()
	station=id
	remote_dock=dock_mode
	view_mode=initial_view
	commerce.invalidate()
	upgrades.invalidate()
	feedback.text="Esc 返回驾驶" if remote_dock else "Esc 返回舱内"
	close_button.text="返回驾驶  ·  Esc" if remote_dock else "返回舱内  ·  Esc"
	feedback.add_theme_color_override("font_color",Color("8faab3"))
	panel.show()
	game.player.active=false
	game.hud.map_open=false
	if not game.auto_mode: Input.mouse_mode=Input.MOUSE_MODE_VISIBLE
	refresh()
	# A deliberate Tab is required before Enter can activate an action.
	close_button.grab_focus()

func refresh() -> void:
	var info: Dictionary=game.mission.panel(station)
	var d: Dictionary=game.mission.data
	if remote_dock and d.stage=="loading":
		info.body="委托 %d U · 自营 %d U\n货物待装船。" % [game.mission.batch_count()*4,Economy.units(d.economy)]
		info.actions=[game.mission.button("load","装货")]
	if remote_dock and d.stage=="rendezvous" and not game.mission.arrived():
		info.body="货物已就位，可以启程。"
	if station=="contracts" and d.stage=="available":
		info.body="目的地："+game.mission.PORTS[Economy.destination(d)].name+"\n"+info.body
	var index: int=game.hud.phase_index()
	order_title.text=game.mission.order().name
	tabs.visible=station=="contracts"
	var task_view: bool=view_mode=="task" or station!="contracts"
	for node in task_nodes: node.visible=task_view
	metric_cards.visible=task_view and not (station=="contracts" and d.stage in ["available","delivered","settled"])
	if station=="contracts" and d.stage in ["delivered","settled"]:
		body.visible=false
		objective.visible=false
	order_choices.visible=task_view and station=="contracts" and d.stage=="available"
	for key in order_buttons:
		var offer: Dictionary=Economy.offer(key,Economy.units(d.economy),Economy.capacity(d.economy))
		var capacity: String="接单后余舱 %d U" % offer.free if offer.shortfall==0 else "接单还缺 %d U" % offer.shortfall
		var target: String="meadow" if key=="greenhouse" else Economy.destination(d)
		order_buttons[key].text="%s · %d U\n→ %s · %s\n净收入上限 %d CR\n%s" % [Economy.ORDERS[key].name,offer.units,Economy.PORT_NAMES[target],"冷藏" if offer.cold else "常温",offer.maximum,capacity]
		order_buttons[key].tooltip_text="合同报酬 %d CR；上限已扣服务费，未扣货损与实际换泵费。\n余舱已扣现有自营货物；1 U 占 1 货位。" % Economy.ORDERS[key].gross
		order_buttons[key].visible=key!="greenhouse" or Economy.Greenhouse.offer(d) or d.order_key==key
		order_buttons[key].disabled=game.mission.read_only or d.flight.dock.is_empty() or (key=="greenhouse" and not Economy.Greenhouse.offer(d))
		order_buttons[key].add_theme_color_override("font_color",Color("a5ddd0" if key==d.order_key else "bdcdd1"))
	upgrades.visible=not task_view and view_mode=="upgrades"
	upgrades.confirm_button.visible=upgrades.visible
	upgrades.preview.visible=upgrades.visible
	if upgrades.visible: upgrades.refresh()
	commerce.visible=not task_view and view_mode!="upgrades"
	commerce.confirm_button.visible=not task_view and view_mode=="market"
	commerce.mode=view_mode
	if commerce.visible: commerce.refresh()
	for id in tab_buttons:
		tab_buttons[id].add_theme_color_override("font_color",Color("a5ddd0" if id==view_mode else "bdcdd1"))
	title_label.text=info.title
	status.text=game.mission.contract_id()+"  /  "+game.mission.stage_name()
	status.add_theme_color_override("font_color",Color("e4bb80" if d.stage=="fault" or game.mission.Cold.broken(d) else "a5ddd0"))
	var names: Array[String]=["接取委托","装载货物","运输与交付","结算报酬"]
	for i in steps.size():
		steps[i].text=("✓  " if i<index else ("›  " if i==index else "%02d  " % (i+1)))+names[i]
		steps[i].add_theme_color_override("font_color",Color("a5ddd0" if i<index else ("f0d2a4" if i==index else "6c858f")))
	checks_label.text="船况\n"+("冷却报警 · 需要处理" if game.mission.Cold.broken(d) or d.stage=="fault" else "设备正常")+"\n备用泵芯 %d 件" % (1 if d.spare else 0)
	account.text="账户   %s CR" % game.hud.number(int(d.credits))
	metrics[0].text=game.hud.number(game.mission.order().gross)
	metrics[1].text="已交付" if d.stage in ["delivered","settled"] else "%d / %d" % [int(d.loaded),game.mission.batch_count()]
	metrics[2].text="已恢复" if d.fault_step==3 and d.stage!="fault" else ("待复测" if d.fault_step==3 else ("异常" if d.stage=="fault" else "待自检"))
	if not d.voyage.legacy: metrics[2].text="%.1f°C" % float(d.voyage.temperature) if game.mission.Cold.has_cargo(d) else "无需冷藏"
	if not d.voyage.legacy and d.order_key=="medical" and d.stage in ["available","loading"] and d.loaded==0: metrics[2].text="装载后冷藏"
	metrics[2].add_theme_color_override("font_color",Color("e4bb80" if d.stage=="fault" or game.mission.Cold.broken(d) else "a5ddd0"))
	description_title.text="值班记录" if station in ["journal","crew"] else "委托详情"
	body.text=info.body if station in ["journal","crew"] else info.body.replace(game.mission.brief(),"").strip_edges()
	if order_choices.visible:
		var offer: Dictionary=Economy.offer(d.order_key,Economy.units(d.economy),Economy.capacity(d.economy))
		body.tooltip_text=body.text
		var destination_id: String=Economy.destination(d)
		body.text=Economy.PORT_NAMES[d.flight.dock if not d.flight.dock.is_empty() else d.economy.market.last_port]+" → "+Economy.PORT_NAMES[destination_id]+" · 无需垫资"
		body.text+="\n报酬 %d · 服务费 %d CR" % [game.mission.order().gross,game.mission.order().gross-offer.maximum]
		body.text+="\n上限未扣货损 · 换泵另扣 120 CR"
		body.text+="\n冷藏 2–8°C · 超温扣报酬" if offer.cold else "\n常温货物 · 自营药品仍需冷藏"
		body.tooltip_text+="\n净收入上限按无货损、未换泵计算；委托方提供货物。已损品质不可恢复。"
		if offer.shortfall>0:body.text+="\n还需腾出 %d U 货位" % offer.shortfall
		if not game.mission.warning.is_empty():body.text+="\n"+game.mission.warning
	body.scroll_to_line(0)
	for child in receipt.get_children():
		receipt.remove_child(child)
		child.queue_free()
	receipt.visible=task_view and station=="contracts" and d.stage in ["delivered","settled"]
	if receipt.visible:
		description_title.text="结算明细  /  "+game.mission.contract_id()
		body.text="%d 单位委托货物已签收。" % (game.mission.batch_count()*4)+("本单已入账，重复查看不会再次领取。" if d.stage=="settled" else "核对费用后，确认领取本单收入。")
		if not game.mission.warning.is_empty(): body.text+="\n"+game.mission.warning
		var bill: Dictionary=Economy.invoice(d)
		for row in [["合同报酬","+"+game.hud.number(bill.gross)],["服务费 / 燃料补贴","−%d / %d" % [bill.service,bill.fuel]],["实际使用泵芯","−%d" % int(bill.parts)],["货物品质 %d%% / 货损" % int(bill.quality),"−%d" % int(bill.loss)],["本单净收入","+%s CR" % game.hud.number(bill.net)]]:
			var is_total: bool=row[0]=="本单净收入"
			var label: Label=game.hud.label(row[0],19 if is_total else 15,"a5ddd0" if is_total else "bdcdd1")
			label.size_flags_horizontal=Control.SIZE_EXPAND_FILL
			receipt.add_child(label)
			var value: Label=game.hud.label(row[1],23 if is_total else 16,"a5ddd0" if is_total else "edf0e8")
			value.horizontal_alignment=HORIZONTAL_ALIGNMENT_RIGHT
			receipt.add_child(value)
	objective.text="下一步  /  "+game.mission.objective().text
	if remote_dock and station=="contracts":objective.visible=false
	for child in buttons.get_children():
		buttons.remove_child(child)
		child.queue_free()
	action_buttons.clear()
	for action in info.actions:
		var b:=make_button({"accept":"接下这单","load":"装货","deliver":"卸货结算","next":"再接一单"}.get(action.id,action.text) if remote_dock else action.text,true)
		b.disabled=not action.enabled
		if b.disabled:
			b.text="暂不可用  ·  "+action.text
			b.tooltip_text=game.mission.objective().text
		buttons.add_child(b)
		action_buttons[action.id]=b
		b.pressed.connect(func(): execute(action.id))
	resize_panel()

func execute(action: String) -> void:
	var result: Dictionary=game.perform_mission_action("dock" if remote_dock else station,action)
	if result.ok and remote_dock and action in ["load","deliver"]:
		close()
		return
	show_feedback(result)
	refresh()
	close_button.grab_focus()

func show_feedback(result: Dictionary) -> void:
	feedback.text=("已保存  /  " if result.ok else "未生效  /  ")+result.message
	feedback.add_theme_color_override("font_color",Color("a5ddd0" if result.ok else "efbd85"))

func close() -> void:
	panel.hide()
	station=""
	remote_dock=false
	commerce.invalidate()
	upgrades.invalidate()
	if not game.hud.menu.visible:
		game.player.active=true
		if not game.auto_mode: Input.mouse_mode=Input.MOUSE_MODE_VISIBLE if game.player.seated or game.orbit.external else Input.MOUSE_MODE_CAPTURED

func suspend() -> void:
	panel.hide()
	station=""
	remote_dock=false
	commerce.invalidate()
	upgrades.invalidate()
