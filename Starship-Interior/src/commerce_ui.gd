extends ScrollContainer
const Economy = preload("res://src/economy.gd")
var terminal: Control
var mode := "market"
var selected := "food"
var quote_data: Dictionary={}
var layout: VBoxContainer
var summary: Label
var rows: Dictionary={}
var quantity: SpinBox
var preview: RichTextLabel
var confirm_button: Button
var buy_button: Button
var sell_button: Button
var ledger: RichTextLabel
var market_nodes: Array[Control]=[]
var cells: Dictionary={}

func table_line(parent: Control, values: Array, px: int) -> Array[Label]:
	var line:=HBoxContainer.new()
	parent.add_child(line)
	line.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	line.offset_left=12
	line.offset_right=-12
	line.mouse_filter=Control.MOUSE_FILTER_IGNORE
	var labels: Array[Label]=[]
	for i in values.size():
		var cell: Label=terminal.game.hud.label(values[i],px,"bdcdd1")
		cell.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		cell.size_flags_stretch_ratio=[1.0,1.7,1.1,1.8][i]
		cell.clip_text=true
		cell.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
		cell.mouse_filter=Control.MOUSE_FILTER_IGNORE
		line.add_child(cell)
		labels.append(cell)
	return labels

func _ready() -> void:
	horizontal_scroll_mode=ScrollContainer.SCROLL_MODE_DISABLED
	size_flags_vertical=Control.SIZE_EXPAND_FILL
	layout=VBoxContainer.new()
	layout.size_flags_horizontal=Control.SIZE_EXPAND_FILL
	layout.add_theme_constant_override("separation",6)
	add_child(layout)
	summary=terminal.game.hud.label("",14,"a5ddd0")
	summary.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
	layout.add_child(summary)
	var heading:=Control.new()
	heading.custom_minimum_size.y=24
	layout.add_child(heading)
	table_line(heading,["货物","首单位买 / 卖 CR","库存 / 供给","在船 / 成本"],12)
	market_nodes.append(heading)
	var table:=VBoxContainer.new()
	table.add_theme_constant_override("separation",4)
	layout.add_child(table)
	market_nodes.append(table)
	for good in Economy.GOODS:
		var row: Button=terminal.make_button("",false)
		row.custom_minimum_size.y=30
		for state in ["normal","hover","pressed","disabled","focus"]:
			var box: StyleBoxFlat=row.get_theme_stylebox(state).duplicate()
			box.content_margin_top=5
			box.content_margin_bottom=5
			row.add_theme_stylebox_override(state,box)
		row.add_theme_font_size_override("font_size",14)
		row.alignment=HORIZONTAL_ALIGNMENT_LEFT
		table.add_child(row)
		cells[good]=table_line(row,["","","",""],14)
		rows[good]=row
		row.pressed.connect(func(): selected=good; invalidate(); refresh(); call_deferred("reveal",buy_button))
	var controls:=HBoxContainer.new()
	controls.add_theme_constant_override("separation",10)
	layout.add_child(controls)
	market_nodes.append(controls)
	controls.add_child(terminal.game.hud.label("数量",14,"bdcdd1"))
	quantity=SpinBox.new()
	quantity.min_value=1
	quantity.max_value=24
	quantity.step=1
	quantity.value=1
	quantity.custom_minimum_size.x=90
	quantity.add_theme_font_override("font",terminal.game.hud.font)
	quantity.get_line_edit().add_theme_font_override("font",terminal.game.hud.title_font)
	controls.add_child(quantity)
	quantity.value_changed.connect(func(_v): invalidate(); refresh())
	buy_button=terminal.make_button("预览买入",false)
	sell_button=terminal.make_button("预览卖出",false)
	for button in [buy_button,sell_button]:
		button.size_flags_horizontal=Control.SIZE_EXPAND_FILL
		controls.add_child(button)
	buy_button.pressed.connect(func(): make_quote(true))
	sell_button.pressed.connect(func(): make_quote(false))
	preview=RichTextLabel.new()
	preview.add_theme_font_override("normal_font",terminal.game.hud.font)
	preview.add_theme_font_size_override("normal_font_size",15)
	preview.add_theme_color_override("default_color",Color("e4c698"))
	preview.custom_minimum_size.y=44
	preview.fit_content=true
	layout.add_child(preview)
	market_nodes.append(preview)
	confirm_button=terminal.make_button("先预览报价",true)
	layout.add_child(confirm_button)
	market_nodes.append(confirm_button)
	confirm_button.pressed.connect(execute_trade)
	ledger=RichTextLabel.new()
	ledger.add_theme_font_override("normal_font",terminal.game.hud.font)
	ledger.add_theme_font_size_override("normal_font_size",15)
	ledger.add_theme_color_override("default_color",Color("bdcdd1"))
	ledger.add_theme_constant_override("line_separation",7)
	ledger.fit_content=true
	layout.add_child(ledger)

func invalidate() -> void:
	quote_data={}

func refresh() -> void:
	var d: Dictionary=terminal.game.mission.data
	var e: Dictionary=d.economy
	var port: String=d.flight.dock if not d.flight.dock.is_empty() else d.economy.market.last_port
	var peer:=Economy.destination(d)
	var own:=Economy.units(e)
	var reserved:=Economy.reserved(d)
	quantity.max_value=Economy.capacity(e)
	summary.text="余舱 %d / %d U · 委托 %d U · 自营 %d U" % [Economy.capacity(e)-reserved-own,Economy.capacity(e),reserved,own]
	if mode=="ledger": summary.text+="\n自营货物成本 %d CR · 账户 %d CR" % [Economy.basis(e),int(d.credits)]
	if d.flight.dock.is_empty(): summary.text+="\n航行中 · 只读行情（显示出发站价格）"
	if mode=="market":
		summary.text+="\n%s → %s（参考目的地）· 预计紧缺%s" % [Economy.PORT_NAMES[port],Economy.PORT_NAMES[peer],Economy.NAMES[Economy.focus(Economy.projected_market(e,peer),peer)]]
		summary.tooltip_text="本站"+Economy.market_note(e,port)+"\n下站首单位参考差价："+Economy.route_margins(port,e,peer)+"\n已计到站供需，未扣货损与维修；批量成交价格会变化。\n"+Economy.Greenhouse.note(e)
	for node in market_nodes: node.visible=mode=="market"
	ledger.visible=mode=="ledger"
	if mode=="ledger":
		var profit:=0
		var freight:=0
		var maintenance:=0
		var investment:=0
		for entry in e.ledger:
			if entry.kind=="sell": profit+=int(entry.profit)
			if entry.kind=="contract": freight+=int(entry.delta)
			if entry.kind=="maintenance": maintenance-=int(entry.delta)
			if entry.kind=="upgrade": investment-=int(entry.delta)
		ledger.text="运输净收入 %d CR · 已实现贸易利润 %+d CR\n期初余额 %d CR\n\n最近交易（新 → 旧）\n" % [freight,profit,int(e.opening)]
		if maintenance>0: ledger.text="自由航次维护支出 %d CR · 经营净收益 %+d CR\n" % [maintenance,freight+profit-maintenance]+ledger.text
		if investment>0: ledger.text="船舶改装投入 %d CR\n" % investment+ledger.text
		ledger.text="利润已扣购货成本；维修另计，在船货物尚未兑现。\n"+ledger.text
		if e.ledger.is_empty(): ledger.text+="尚无交易。先接取无需垫资的委托，赚取第一笔本金。"
		for i in range(e.ledger.size()-1,maxi(-1,e.ledger.size()-21),-1):
			var item: Dictionary=e.ledger[i]
			if item.kind=="contract":
				ledger.text+="\n%s · %s  净收入 +%d CR\n" % [item.id,Economy.ORDERS[item.order].name,int(item.delta)]
				if item.has("rules"): ledger.text+="品质 %d%% · 部件费 %d · 货损扣款 %d\n" % [int(item.quality),int(item.parts),int(item.loss)]
			elif item.kind=="upgrade": ledger.text+="\n%s Mk.%d · 改装 −%d CR\n" % [Economy.UPGRADES[item.key].name,int(item.level),-int(item.delta)]
			elif item.kind=="maintenance": ledger.text+="\n自由航次 · 冷却泵芯  −120 CR\n"
			elif item.kind=="market_tick": ledger.text+="\n行情第 %d 轮 · 供需更新\n" % (int(item.cycle)+1)
			elif item.kind=="frontier_open":ledger.text+="\n麦穗站航线开放 · 温室减产\n"
			elif item.kind=="greenhouse_accept":ledger.text+="\n接下温室补给委托\n"
			elif item.kind=="market_open": ledger.text+="\n航线贸易开放\n"
			else: ledger.text+="\n%s · %s %d 单位%s  %+d CR%s\n" % [Economy.PORT_NAMES[item.port],"买入" if item.kind=="buy" else "卖出",int(item.qty),Economy.NAMES[item.good],int(item.delta)," · 利润 %+d" % int(item.profit) if item.kind=="sell" else ""]
		return
	for good in Economy.GOODS:
		var values: Array=[("› " if good==selected else "")+Economy.NAMES[good],"%d / %d" % [Economy.unit_price(e,port,good,true),Economy.unit_price(e,port,good,false)],"%d · %s" % [int(e.stocks[port][good]),Economy.availability(e,port,good)],"%d / %d CR" % [int(e.hold[good].units),int(e.hold[good].cost)]]
		for i in values.size():
			cells[good][i].text=values[i]
			cells[good][i].tooltip_text=values[i]
			cells[good][i].add_theme_color_override("font_color",Color("a5ddd0" if good==selected else "bdcdd1"))
	buy_button.disabled=terminal.game.mission.read_only or d.flight.dock.is_empty()
	sell_button.disabled=buy_button.disabled
	confirm_button.disabled=not quote_data.get("ok",false)
	preview.tooltip_text="批量成交价格会变化，总价以报价为准。到站更新供需，等待和读档不刷新。"
	if quote_data.is_empty():
		preview.text="%s · %s首单位预计收购 %d CR / U" % [Economy.NAMES[selected],Economy.PORT_NAMES[peer],Economy.unit_price(Economy.projected_market(e,peer),peer,selected,false)]
		preview.text+="\n整批价格请先预览 · 参考价按完好品质计算"
		if selected=="medicine":
			preview.text+="\n冷藏 2–8°C · 超温会折价"
			preview.tooltip_text+="\n首单位参考价不是整批均价。已损品质不可恢复；混装低品质存货会降低整批品质。"
			if int(e.hold.medicine.units)>0: preview.text+="\n在船品质 %.1f%% · %s现价 %.1f CR / U" % [float(e.hold.medicine.quality),Economy.PORT_NAMES[port],Economy.sell_price(d,port,selected)]
		confirm_button.text="先预览报价"
	elif not quote_data.ok:
		preview.text=quote_data.message
		confirm_button.text="条件不满足"
	else:
		var q:=quote_data
		preview.text="%s %d U %s · %s %d CR" % ["买入" if q.buying else "卖出",q.qty,Economy.NAMES[q.good],"共付" if q.buying else "共收",q.total]
		preview.tooltip_text+="\n本批均价 %.1f CR / U。" % (float(q.total)/int(q.qty))
		if q.buying:
			preview.text+="\n%s · 预计差价 %+d CR" % [Economy.PORT_NAMES[peer],int(q.profit)]
			preview.text+="\n未扣货损与维修 · 收益随行情变化"
			preview.tooltip_text+="\n预计差价已计到站供需与整批价格，按完好品质计算，不是保证收益。"
		else:
			preview.text+="\n%s · 成交后利润 %+d CR" % [Economy.PORT_NAMES[q.port],int(q.profit)]
			preview.text+="\n已扣购货成本 · 未扣维修"
			preview.tooltip_text+="\n本批购货成本 %d CR；部分出售按持货成本分摊。利润在确认成交后入账。" % int(q.cost)
		if q.good=="medicine" and q.buying:
			preview.text+="\n冷藏 2–8°C · 超温或混装会折价"
			var threshold:=Economy.break_even(Economy.projected_market(e,peer),peer,int(q.qty),int(q.total))
			preview.text+=("\n预计回本品质 %.1f%% · 换泵另计 120 CR" % threshold) if threshold>=0 else "\n完好品质也预计亏损 · 换泵另计 120 CR"
			preview.tooltip_text+="\n按新货 100% 品质预计；混装低品质存货会拉低整批品质。回本品质仅覆盖本批购货成本，未计维修。"
		elif q.good=="medicine":
			preview.text+="\n品质 %.1f%% · 冷藏 2–8°C，超温折价" % float(q.quality)
		if q.good=="medicine": preview.tooltip_text+="\n已损品质不可恢复；卖出报价已按当前品质折价。"
		preview.text+="\n成交后余额 %d CR · 余舱 %d U" % [int(d.credits)+(-int(q.total) if q.buying else int(q.total)),Economy.capacity(e)-reserved-own+(-int(q.qty) if q.buying else int(q.qty))]
		confirm_button.text="确认%s · %s%d CR" % ["买入" if q.buying else "卖出","−" if q.buying else "+",q.total]

func make_quote(buying: bool) -> void:
	quote_data=Economy.quote(terminal.game.mission.data,selected,int(quantity.value),buying)
	refresh()
	# The price/risk preview must be visible before the fixed confirmation button.
	call_deferred("reveal",preview)

func reveal(control: Control) -> void:
	# RichTextLabel fit_content and wrapped rows settle on the next layout pass.
	await get_tree().process_frame
	await get_tree().process_frame
	if is_instance_valid(control) and control.is_visible_in_tree(): ensure_control_visible(control)

func execute_trade() -> void:
	var result: Dictionary=terminal.game.perform_commerce("trade",quote_data)
	terminal.show_feedback(result)
	invalidate()
	terminal.refresh()
	scroll_vertical=0
	terminal.close_button.grab_focus()
