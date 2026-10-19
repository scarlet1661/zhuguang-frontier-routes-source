extends ScrollContainer
const Economy=preload("res://src/economy.gd")
var terminal: Control
var layout: VBoxContainer
var heading: Label
var cards: Dictionary={}
var quote_data: Dictionary={}
var preview: Label
var confirm_button: Button
var last_installed:=""

func card_style(selected: bool=false) -> StyleBoxFlat:
	var box: StyleBoxFlat=terminal.game.hud.style("20363e" if selected else "182932","87b7aa" if selected else "29424b",5)
	box.content_margin_top=8
	box.content_margin_bottom=8
	box.content_margin_left=12
	box.content_margin_right=12
	return box

func _ready() -> void:
	horizontal_scroll_mode=ScrollContainer.SCROLL_MODE_DISABLED
	size_flags_vertical=Control.SIZE_EXPAND_FILL
	layout=VBoxContainer.new()
	layout.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	layout.add_theme_constant_override("separation",6)
	add_child(layout)
	heading=terminal.game.hud.label("",14,"a5ddd0")
	heading.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	layout.add_child(heading)
	for key in Economy.UPGRADES:
		var card:=PanelContainer.new()
		card.add_theme_stylebox_override("panel",card_style())
		layout.add_child(card)
		var stack:=VBoxContainer.new()
		card.add_child(stack)
		var row:=HBoxContainer.new()
		stack.add_child(row)
		var title: Label=terminal.game.hud.label("",17,"edf0e8")
		title.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		row.add_child(title)
		var button: Button=terminal.make_button("",false)
		button.custom_minimum_size.y=30
		button.add_theme_font_size_override("font_size",14)
		for state in ["normal","hover","pressed","disabled","focus"]:
			var box: StyleBoxFlat=button.get_theme_stylebox(state).duplicate()
			box.content_margin_top=5
			box.content_margin_bottom=5
			button.add_theme_stylebox_override(state,box)
		row.add_child(button)
		var effect: Label=terminal.game.hud.label("",14,"bdcdd1")
		effect.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
		stack.add_child(effect)
		cards[key]={"title":title,"effect":effect,"button":button,"panel":card}
		button.pressed.connect(func():
			quote_data=Economy.upgrade_quote(terminal.game.mission.data,key)
			last_installed=""
			refresh()
			call_deferred("reveal_card",key))
	preview=terminal.game.hud.label("",14,"e4c698")
	preview.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	layout.add_child(preview)
	confirm_button=terminal.make_button("先选择改装",true)
	layout.add_child(confirm_button)
	confirm_button.pressed.connect(func():
		var key: String=quote_data.get("key","")
		var result: Dictionary=terminal.game.perform_commerce("upgrade",quote_data)
		terminal.show_feedback(result)
		invalidate()
		if result.ok: last_installed=key
		terminal.refresh()
		if not key.is_empty(): call_deferred("reveal_card",key)
		terminal.close_button.grab_focus())

func invalidate() -> void:
	quote_data={}
	last_installed=""

func refresh() -> void:
	var d: Dictionary=terminal.game.mission.data
	var e: Dictionary=d.economy
	heading.text="KESTREL / 改装机库 · 账户 %s CR" % terminal.game.hud.number(int(d.credits))
	var blocked: bool=d.flight.dock.is_empty() or not d.stage in ["available","settled"]
	if blocked: heading.text+="\n"+Economy.upgrade_quote(d,"hold").message
	var all_max:=true
	for key in cards:
		var grade:=Economy.level(e,key)
		all_max=all_max and grade==2
		var row: Dictionary=cards[key]
		row.title.text=Economy.UPGRADES[key].name+" / Mk.%d" % grade
		row.effect.text=Economy.upgrade_gain(key,grade)
		var q:=Economy.upgrade_quote(d,key)
		row.button.text="已满级" if grade==2 else "预览 · %s CR" % terminal.game.hud.number(int(Economy.UPGRADES[key].prices[grade]))
		var selected: bool=quote_data.get("key","")==key or last_installed==key
		if quote_data.get("key","")==key: row.button.text="已选 · %s CR" % terminal.game.hud.number(int(quote_data.price))
		row.panel.add_theme_stylebox_override("panel",card_style(selected))
		row.button.disabled=terminal.game.mission.read_only or not q.ok
		var location: String={"hold":"货舱：每级新增一组上层货架","insulation":"货舱左壁：隔热夹层与管线护套","reliability":"维修区尾墙：A / B 冗余控制模块"}[key]
		row.button.tooltip_text=location+"\n"+("预览费用与效果" if q.ok else q.message)
		if not q.ok and grade<2 and not blocked: row.effect.text+="\n"+q.message
	preview.text="货舱新增货架与隔热组件，维修区增加冗余控制。\n保温减慢故障升温；可靠性只影响后续冷链航次。"
	confirm_button.disabled=not quote_data.get("ok",false) or terminal.game.mission.read_only
	confirm_button.text="先选择改装"
	if not last_installed.is_empty():
		var grade:=Economy.level(e,last_installed)
		var benefit: String
		match last_installed:
			"hold": benefit="当前 %dU 货位 · 比出厂多 %dU" % [Economy.capacity(e),4*grade]
			"insulation": benefit="当前故障升温 %.2f°C/s · 4→8°C 缓冲约 %d 秒" % [[.18,.12,.08][grade],int(4/[.18,.12,.08][grade])]
			_: benefit="后续可触发冷链航次故障率 %d%% · 事故后下一航次无事故" % [40,25,10][grade]
		preview.text="%s Mk.%d 已安装 · 已保存\n%s" % [Economy.UPGRADES[last_installed].name,grade,benefit]
	if all_max:
		confirm_button.text="全部改装已满级"
		preview.text="全套 Mk.2 已装备 · 已保存\n32U 货位（+8U）· 故障保温约 50 秒（原装22秒）\n冷链可触发航次故障率10%（原装40%）；事故后下航次无事故"
	if quote_data.get("ok",false):
		var q:=quote_data
		preview.text="%s Mk.%d · 支出 %s CR · 余额 %s CR\n%s" % [Economy.UPGRADES[q.key].name,q.level,terminal.game.hud.number(int(q.price)),terminal.game.hud.number(int(d.credits)-int(q.price)),Economy.upgrade_gain(q.key,int(q.level)-1)]
		confirm_button.text="确认安装 %s Mk.%d · −%s CR" % [Economy.UPGRADES[q.key].name,q.level,terminal.game.hud.number(int(q.price))]

func reveal_card(key: String) -> void:
	await get_tree().process_frame
	await get_tree().process_frame
	if is_visible_in_tree() and key in cards: ensure_control_visible(cards[key].panel)
