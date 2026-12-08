extends Node3D
## Installed hardware is permanent; payload is a read-only view of actual loaded units.
const Economy=preload("res://src/economy.gd")
const Cold=preload("res://src/cold_chain.gd")
var ship: Node3D
var c: Node3D
var w: Node3D
var modules: Dictionary={"hold":[],"insulation":[],"reliability":[]}
var payload: Array=[]
var rack_labels: Array[Label3D]=[]
var control_lights: Array[MeshInstance3D]=[]
var control_labels: Array[Label3D]=[]
var capacity_label: Label3D

func setup(s: Node3D) -> void:
	ship=s;c=s.cabin;w=s.workbay;name="InstalledHardware"
	for tier in 2:
		modules.hold.append(rack(tier))
		modules.insulation.append(insulation(tier))
		modules.reliability.append(controller(tier))
	for key in modules:
		for part in modules[key]: set_installed(part,false)

func snapshot() -> Array:
	return ship.get_children()+c.get_children()

func collect(before: Array, title: String) -> Node3D:
	var group:=Node3D.new();group.name=title;add_child(group)
	for child in snapshot():
		if not child in before: child.reparent(group,true)
	return group

func rack(tier: int) -> Node3D:
	var before:=snapshot()
	var side: float=-1.0 if tier==0 else 1.0
	var center:=Vector3(side*2.16,1.84,3.8)
	# Four metal stanchions, feet, folded tray, diagonal back bracing and tie-downs.
	# Inner edge stays outside the crew aisle; outer edge clears the coolant lines.
	for x in [1.48,2.82]:
		for z in [3.02,4.58]:
			ship.box(Vector3(side*x,1.35,z),Vector3(.065,2.12,.065),"service_metal",true)
			c.slab(Vector3(side*x,.30,z),Vector2(.18,.18),.065,.02,"cabin_edge")
			for y in [.43,1.75,2.32]:
				ship.box(Vector3(side*x,y,z),Vector3(.10,.035,.11),"cabin_seal",false)
			ship.box(Vector3(side*x,2.42,z),Vector3(.09,.06,.09),"cabin_accent",false)
	c.slab(center,Vector2(1.43,1.68),.09,.035,"cabin_slate")
	c.collision(center,Vector3(1.43,.09,1.68))
	for z in [3.01,4.59]:
		ship.box(Vector3(side*2.16,1.90,z),Vector3(1.43,.15,.035),"cabin_edge",false)
		ship.beam(Vector3(side*1.48,2.4,z),Vector3(side*2.82,2.4,z),.035,"service_metal")
	ship.beam(Vector3(side*2.82,1.94,3.04),Vector3(side*2.82,2.38,4.56),.028,"cabin_edge")
	for z in [3.18,3.62,4.06,4.42]:
		if z in [3.62,4.06]:c.slab(Vector3(side*2.16,1.897,z),Vector2(1.23,.045),.012,.01,"cabin_seal")
		w.collar(Vector3(side*1.47,1.92,z),Vector3.RIGHT,.04,.028,"cabin_accent")
	w.side_panel(Vector3(side*1.435,1.78,3.8),Vector2(.18,.84),"cabin_seal",side,.035)
	var label: Label3D=c.label("",Vector3(side*1.412,1.78,3.8),-side*PI*.5,.00135)
	rack_labels.append(label)
	var group:=collect(before,"CargoRack"+str(tier+1))
	# Standard upper payloads are created by mission_props; no miniature duplicates.
	return group

func insulation(tier: int) -> Node3D:
	var before:=snapshot()
	var z: float=5.60+.88*tier
	# Replaceable vacuum jacket cassettes connect to the existing cold plant.
	# Above floor containers and aft of the new rack; no extra battery or cooling claim.
	w.side_panel(Vector3(-3.015,2.02,z),Vector2(.68,.79),"cabin_edge",-1,.08)
	w.side_panel(Vector3(-2.957,2.02,z),Vector2(.61,.72),"cabin_seal",-1,.075)
	w.side_panel(Vector3(-2.898,2.02,z),Vector2(.54,.65),"cabin_ivory",-1,.065)
	for offset in [-.16,0,.16]:
		w.side_panel(Vector3(-2.858,2.02+offset,z),Vector2(.10,.50),"cabin_fabric",-1,.025)
	for y in [1.80,2.24]:
		w.side_panel(Vector3(-2.835,y,z),Vector2(.025,.62),"service_metal",-1,.022)
		for offset in [-.25,.25]: w.collar(Vector3(-2.817,y,z+offset),Vector3.RIGHT,.022,.025,"cabin_accent")
	# The existing upper return pipe gains a thick insulating sleeve and end clamps.
	w.collar(Vector3(-2.90,2.57,z),Vector3.BACK,.063,.70,"cabin_seal")
	for offset in [-.34,.34]: w.collar(Vector3(-2.90,2.57,z+offset),Vector3.BACK,.075,.045,"service_metal")
	w.pipe([Vector3(-2.97,2.38,z),Vector3(-2.82,2.38,z),Vector3(-2.82,2.30,z)],.025,"cabin_seal")
	c.label("INSUL / "+("I" if tier==0 else "II")+"  隔热",Vector3(-2.813,1.71,z),PI*.5,.00105)
	return collect(before,"InsulationCassette"+str(tier+1))

func controller(tier: int) -> Node3D:
	var before:=snapshot()
	var x: float=-.43 if tier==0 else .43
	var rot:=Vector3(PI*.5,0,0)
	# Compact overhead electronics leave every original DC/PWR service cover exposed.
	c.slab(Vector3(x,2.11,9.36),Vector2(.76,.57),.14,.035,"cabin_edge",rot)
	c.slab(Vector3(x,2.11,9.25),Vector2(.67,.49),.10,.025,"cabin_slate",rot)
	c.slab(Vector3(x,2.13,9.18),Vector2(.45,.26),.065,.02,"cabin_ivory",rot)
	for dx in [-.26,.26]:
		w.pipe([Vector3(x+dx,2.01,9.17),Vector3(x+dx,2.01,9.08),Vector3(x+dx,2.29,9.08),Vector3(x+dx,2.29,9.17)],.018,"service_metal")
	for y in [2.10,2.17]:
		ship.box(Vector3(x,y,9.137),Vector3(.32,.025,.025),"cabin_seal",false)
	c.slab(Vector3(x,1.93,9.16),Vector2(.47,.10),.07,.02,"cabin_seal",rot)
	for dx in [-.16,0,.16]:
		w.collar(Vector3(x+dx,1.93,9.10),Vector3.FORWARD,.024,.06,"cabin_accent")
		var edge: float=x+signf(x)*(.34+(dx+.16)*.12)
		w.pipe([Vector3(x+dx,1.93,9.07),Vector3(edge,1.93,9.07),Vector3(edge,2.48,9.29)],.013,"cabin_seal")
	w.pipe([Vector3(x,2.40,9.30),Vector3(x*2,2.50,9.30)],.027,"cabin_seal")
	for dx in [-.19,.19]: ship.box(Vector3(x+dx,2.30,9.17),Vector3(.06,.05,.025),"cabin_accent",false)
	control_lights.append(ship.box(Vector3(x,2.30,9.115),Vector3(.13,.025,.025),"cyan",false))
	control_labels.append(c.label("CTRL / "+("A" if tier==0 else "B"),Vector3(x,1.77,9.095),PI,.00095))
	return collect(before,"ReliabilityController"+str(tier+1))

func set_installed(part: Node3D, installed: bool) -> void:
	part.visible=installed
	set_collision(part,installed)

func set_collision(node: Node, installed: bool) -> void:
	if node is CollisionShape3D: node.set_deferred("disabled",not installed)
	for child in node.get_children(): set_collision(child,installed)

func sync(d: Dictionary) -> void:
	for key in modules:
		var grade:=Economy.level(d.economy,key)
		for i in 2:
			var part: Node3D=modules[key][i]
			if part.visible!=(i<grade): set_installed(part,i<grade)
	for i in 2:
		var used: int=preload("res://src/cargo_standard.gd").plan(d)[2 if i==0 else 4].units
		rack_labels[i].text="R-%02d / +4U · %d/4 已装" % [i+1,used]
	var broken: bool=d.stage=="fault" or Cold.broken(d)
	for i in 2:
		control_lights[i].material_override=ship.materials["amber" if broken else "cyan"]
		control_labels[i].text=("CTRL / A" if i==0 else "CTRL / B")+" · "+("CHECK C-02" if broken else "LINKED")
	if is_instance_valid(capacity_label): capacity_label.text="03 / CARGO • %dU" % Economy.capacity(d.economy)

