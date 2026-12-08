extends Node3D
## K-01 cockpit / single-crew habitat. All furniture stays inside the established walkways.
const Detail=preload("res://src/kestrel_art.gd")
var ship: Node3D
var displays: Dictionary={}
var refresh_clock:=0.0

func setup(s: Node3D) -> void:
	ship=s
	name="CabinDetail"
	for entry in [["cabin_slate","485b65",.24,.69],["cabin_ivory","b6b7aa",.1,.74],["cabin_edge","667477",.68,.52],["cabin_seal","182428",.05,.88],["cabin_top","77786a",.05,.72],["cabin_insert","303e43",.12,.82],["cabin_accent","9e703c",.12,.76]]:
		var m: StandardMaterial3D=ship.material(entry[0],entry[1],entry[2],entry[3])
		m.normal_enabled=true
		m.normal_texture=ship.materials.hull.normal_texture
		m.normal_scale=.18
		m.roughness_texture=null
		m.uv1_triplanar=true
		m.uv1_scale=Vector3.ONE*1.2
		m.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	for entry in [["cabin_pad","58676a"],["cabin_fabric","9a9180"],["cabin_curtain","747c76"]]:
		var m: StandardMaterial3D=ship.materials.cushion.duplicate()
		m.albedo_color=Color(entry[1])
		m.albedo_texture=null
		m.uv1_scale=Vector3.ONE*5
		ship.materials[entry[0]]=m
	for entry in [["cabin_panel","53636a",.81],["cabin_ceramic","a7ada4",.84]]:
		var m: StandardMaterial3D=ship.materials.cabin_ivory.duplicate()
		m.albedo_color=Color(entry[1])
		m.roughness=entry[2]
		m.metallic=.05
		m.normal_scale=.08
		ship.materials[entry[0]]=m

func collision(at: Vector3, size: Vector3) -> void:
	var mesh: MeshInstance3D=ship.box(at,size,"cabin_seal")
	mesh.visible=false

func outline(size: Vector2, r: float) -> Array:
	var points: Array=[]
	var half:=size*.5
	r=minf(r,minf(half.x,half.y)*.9)
	for quadrant in 4:
		var angle:=float(quadrant)*PI*.5
		var center:=Vector2(half.x-r,half.y-r)
		if quadrant in [1,2]: center.x=-center.x
		if quadrant in [2,3]: center.y=-center.y
		for i in 7:
			var a: float=angle+float(i)/6*PI*.5
			points.append(center+Vector2(cos(a),sin(a))*r)
	return points

func tri(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3) -> void:
	var n: Vector3=(b-a).cross(c-a).normalized()
	if n.length_squared()<.5: return
	for p in [a,c,b]:
		st.set_normal(n)
		st.set_uv(Vector2(p.x+p.z,p.y+p.z))
		st.add_vertex(p)

func form(at: Vector3, profiles: Array, mat: String) -> MeshInstance3D:
	# Profiles are [height, width, depth, local Z offset, corner radius].
	# Tapered sections and rolled corners replace constant rectangular furniture bodies.
	var rings: Array=[]
	var soft: bool=mat in ["cabin_pad","cabin_fabric","cabin_curtain","cushion","blanket","cargo_webbing"]
	for p in profiles:
		var ring: Array=[]
		var corner: float=p[4] if soft else minf(p[4]*.28,.035)
		for v in outline(Vector2(p[1],p[2]),corner): ring.append(Vector3(v.x,p[0],v.y+p[3]))
		rings.append(ring)
	var st:=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(0)
	for j in range(rings.size()-1):
		st.set_smooth_group(0 if soft else j)
		for i in rings[j].size():
			var k: int=(i+1)%rings[j].size()
			tri(st,rings[j][i],rings[j+1][i],rings[j+1][k])
			tri(st,rings[j][i],rings[j+1][k],rings[j][k])
	# Cap normals remain planar; averaging them into the rolled rim creates an X-shaped sheen.
	st.set_smooth_group(100)
	for j in [0,rings.size()-1]:
		var center:=Vector3(0,profiles[j][0],profiles[j][3])
		for i in rings[j].size():
			var k: int=(i+1)%rings[j].size()
			if j==0: tri(st,center,rings[j][i],rings[j][k])
			else: tri(st,center,rings[j][k],rings[j][i])
	st.generate_normals()
	st.generate_tangents()
	var item:=MeshInstance3D.new()
	item.mesh=st.commit()
	item.material_override=ship.materials[mat]
	add_child(item)
	item.position=at
	ship.finish_mesh(item)
	return item

func slab(at: Vector3, size: Vector2, thickness: float, radius: float, mat: String, rotation_value: Vector3=Vector3.ZERO) -> MeshInstance3D:
	var soft: bool=mat in ["cabin_pad","cabin_fabric","cabin_curtain","cushion","blanket","cargo_webbing"]
	var rim:=minf(.025,thickness*.26) if soft else minf(.006,thickness*.16)
	var obj:=form(at,[[-thickness*.5,size.x-rim*2,size.y-rim*2,0,radius],[rim-thickness*.5,size.x,size.y,0,radius],[thickness*.5-rim,size.x,size.y,0,radius],[thickness*.5,size.x-rim*2,size.y-rim*2,0,radius]],mat)
	obj.rotation=rotation_value
	return obj

func tube(points: Array, radius: float, mat: String) -> void:
	Detail.tube(ship,points,radius,mat)

func label(text: String, at: Vector3, yaw: float=0, scale_value: float=.0025) -> Label3D:
	var result: Label3D=ship.sign_text(text,at,28,Color("c7cec4"),yaw)
	result.pixel_size=scale_value
	return result

func wall_panel(side: float, z: float) -> void:
	var rot:=Vector3(0,0,side*PI*.5)
	slab(Vector3(side*3.16,1.45,z),Vector2(1.65,1.42),.075,.12,"cabin_seal",rot)
	slab(Vector3(side*3.11,1.45,z),Vector2(1.56,1.32),.048,.11,"cabin_ivory",rot)
	for dz in [-.54,.54]:
		slab(Vector3(side*3.077,1.96,z+dz),Vector2(.13,.055),.02,.02,"cabin_edge",rot)

func screen(id: String, at: Vector3, width: float, height: float, angles: Vector3) -> void:
	var mount:=Node3D.new()
	mount.set_meta("read_only_instrument",id)
	add_child(mount)
	mount.position=at
	mount.rotation=angles
	var frame:=slab(Vector3.ZERO,Vector2(width+.13,height+.13),.095,.09,"cabin_edge",Vector3(PI*.5,0,0))
	frame.reparent(mount,false)
	frame.set_meta("instrument_surround",id in ["helm","cargo"])
	var seal:=slab(Vector3(0,0,.055),Vector2(width+.055,height+.055),.035,.065,"cabin_seal",Vector3(PI*.5,0,0))
	seal.reparent(mount,false)
	# Recessed screen with a shallow glare hood, edge grips and captive fasteners.
	for side in [-1,1]:
		var grip:=slab(Vector3(side*(width*.5+.042),0,.077),Vector2(.028,height*.55),.025,.012,"cabin_insert",Vector3(PI*.5,0,0))
		grip.reparent(mount,false)
		for y in [-height*.5,height*.5]:
			var screw: MeshInstance3D=ship.cylinder(Vector3(side*(width*.5+.035),y,.061),.011,.012,"cabin_seal")
			screw.rotation.x=PI*.5
			screw.reparent(mount,false)
	var hood:=slab(Vector3(0,height*.5+.042,.10),Vector2(width+.07,.16),.025,.018,"cabin_slate")
	hood.reparent(mount,false)
	hood.set_meta("instrument_surround",id in ["helm","cargo"])
	var vp:=SubViewport.new()
	vp.name="Display_"+id
	vp.size=Vector2i(768,384)
	vp.disable_3d=true
	vp.gui_disable_input=true
	vp.render_target_update_mode=SubViewport.UPDATE_ONCE
	add_child(vp)
	var bg:=ColorRect.new()
	bg.color=Color("0a171d")
	bg.size=Vector2(768,384)
	bg.mouse_filter=Control.MOUSE_FILTER_IGNORE
	vp.add_child(bg)
	for y in [60,286]:
		var rule:=ColorRect.new()
		rule.color=Color("34515a")
		rule.position=Vector2(28,y)
		rule.size=Vector2(712,2)
		bg.add_child(rule)
	var texts: Array=[]
	for row in [[Vector2(28,14),22,"8fb5be"],[Vector2(28,76),48,"d0e7de"],[Vector2(30,157),24,"a8c2c0"],[Vector2(30,221),25,"c9ad7a"],[Vector2(30,308),22,"91a9ac"]]:
		var t:=Label.new()
		t.position=row[0]
		t.add_theme_font_override("font",ship.font)
		t.add_theme_font_size_override("font_size",row[1])
		t.add_theme_color_override("font_color",Color(row[2]))
		t.mouse_filter=Control.MOUSE_FILTER_IGNORE
		bg.add_child(t)
		texts.append(t)
	var quad:=QuadMesh.new()
	quad.size=Vector2(width,height)
	var face:=MeshInstance3D.new()
	face.mesh=quad
	var m:=StandardMaterial3D.new()
	m.albedo_texture=vp.get_texture()
	m.emission_enabled=true
	m.emission_texture=vp.get_texture()
	m.emission=Color.WHITE
	m.emission_energy_multiplier=.28
	m.emission_operator=BaseMaterial3D.EMISSION_OP_MULTIPLY
	m.roughness=.8
	m.metallic_specular=.15
	face.material_override=m
	mount.add_child(face)
	face.position.z=.081
	displays[id]={"viewport":vp,"labels":texts,"last":[],"face":face,"frame":frame,"hood":hood}

func write_display(id: String, lines: Array) -> void:
	var display: Dictionary=displays[id]
	if display.last==lines: return
	for i in 5: display.labels[i].text=lines[i]
	display.last=lines.duplicate()
	display.viewport.render_target_update_mode=SubViewport.UPDATE_ONCE

func _process(delta: float) -> void:
	refresh_clock+=delta
	if refresh_clock<.4 or not is_instance_valid(ship): return
	refresh_clock=0
	refresh_displays()

func refresh_displays() -> void:
	var game: Node=ship.get_parent()
	if not is_instance_valid(game.get("flight")) or displays.size()<3: return
	var flight: Node3D=game.flight
	var d: Dictionary=game.mission.data
	var mode: String="自动泊靠" if flight.docking else ("自动巡航" if flight.cruise else ("已停靠" if not flight.dock.is_empty() else "太空悬停" if absf(flight.speed)<1 else "手动航行"))
	var port: String=game.mission.PORTS[flight.dock].name if not flight.dock.is_empty() else "航行中"
	var carried: int=0 if d.stage in ["available","delivered","settled"] else int(d.loaded)*4
	var units: int=carried+game.mission.Economy.units(d.economy)
	var cold: bool=game.mission.Cold.has_cargo(d)
	var fault: bool=game.mission.Cold.broken(d)
	# Contract quality and self-traded medicine quality are independent cargo ledgers.
	# Keep their owners explicit; a shared cabinet temperature is not a shared quality.
	var quality: Array[String]=[]
	if game.mission.Cold.has_contract(d):quality.append("委托 %.1f%%" % d.voyage.quality)
	if d.economy.hold.medicine.units>0:quality.append("自营药品 %.1f%%" % d.economy.hold.medicine.quality)
	var cargo_note: String="实际载货 / "+str(units)+" U"
	if cold:
		cargo_note+=" · 设备待修，见维修区" if fault else (" · 超温仍有货损" if game.mission.Cold.active(d) and d.voyage.temperature>8 else " · 已损品质不恢复")
	write_display("helm",["航行仪表 · 只读 / FLIGHT",str(int(absf(flight.speed)))+" m/s   ·   "+mode,"位置  /  "+port,"货舱  "+str(units)+" / "+str(preload("res://src/economy.gd").capacity(d.economy))+" U    ·    单人值航","驾驶操作  /  入座后使用驾驶界面"])
	write_display("cargo",["船务监测 · 只读 / SYSTEMS",game.mission.Cold.status(d) if cold else "常温货运",("柜温 %.1f°C · 安全 2–8°C" % d.voyage.temperature) if cold else "无需主动制冷","品质  "+" · ".join(quality) if cold else "常规船务自动运行",cargo_note])
	write_display("desk",["船员摘要 · 只读 / CREW",str(d.credits)+" CR","当前载货  "+str(units)+" / "+str(preload("res://src/economy.gd").capacity(d.economy))+" U","冷链待处理" if cold and fault else "值航状态  /  "+mode,"订单与市场  /  对面委托终端 [E]"])

func cockpit() -> void:
	# Preserve established physical envelopes while replacing their visible block models.
	collision(Vector3(0,.52,-7.25),Vector3(.72,.18,.72))
	collision(Vector3(0,1.03,-6.94),Vector3(.73,.92,.19))
	collision(Vector3(0,1.62,-6.94),Vector3(.5,.32,.22))
	collision(Vector3(0,.14,-8.45),Vector3(1.35,.25,.72))
	collision(Vector3(0,.5,-8.57),Vector3(1.08,.7,.47))
	# Suspension pedestal, bucket shell, segmented cushions and shoulder wings.
	ship.cylinder(Vector3(0,.17,-7.25),.27,.3,"cabin_edge")
	for y in [.13,.22,.31]: ship.Art.ring(ship,Vector3(0,y,-7.25),.18,.23,"cabin_seal")
	form(Vector3(0,0,-7.2),[[.36,.62,.59,0,.16],[.45,.86,.84,.02,.2],[.58,.82,.8,.06,.18]],"cabin_slate")
	slab(Vector3(0,.63,-7.23),Vector2(.68,.66),.10,.065,"cabin_pad").set_meta("seat_surface","fabric")
	# One shaped back carries the lumbar, shoulder and head pads; no separate head block.
	var back:=form(Vector3(0,0,-6.96),[[.45,.56,.22,-.05,.08],[.64,.72,.19,-.02,.075],[.95,.72,.19,-.02,.075],[1.23,.78,.19,-.02,.08],[1.47,.62,.19,-.02,.07],[1.54,.54,.16,.03,.065],[1.79,.52,.14,.085,.06],[1.82,.42,.10,.085,.05]],"cabin_slate")
	back.name="PilotSeatShell";back.set_meta("cockpit_structure","seat_shell")
	for row in [[.84,.56,.3],[1.15,.62,.27],[1.38,.53,.18]]:
		slab(Vector3(0,row[0],-7.1025),Vector2(row[1],row[2]),.055,.035,"cabin_pad",Vector3(PI*.5,0,0)).set_meta("seat_surface","fabric")
	slab(Vector3(0,1.64,-7.0),Vector2(.46,.28),.12,.045,"cabin_pad",Vector3(PI*.5,0,0)).set_meta("seat_surface","fabric")
	# A tapered rear spine follows the shell instead of a square panel pasted to its back.
	var spine:=form(Vector3(0,0,-6.86),[[.57,.24,.065,-.015,.03],[.80,.36,.065,0,.035],[1.20,.34,.065,0,.035],[1.42,.20,.065,0,.03]],"cabin_insert")
	spine.name="PilotSeatSpine";spine.set_meta("cockpit_structure","seat_spine")
	label("驾驶座 · [E] 入座\nPILOT / SEAT 01",Vector3(0,1.2,-6.825),0,.00135)
	for side in [-1,1]:
		collision(Vector3(side*.46,.82,-7.22),Vector3(.12,.12,.66))
		slab(Vector3(side*.46,.84,-7.22),Vector2(.16,.64),.15,.035,"cabin_pad").set_meta("seat_surface","rubber")
		seat_restraint(side)
		tube([Vector3(side*.34,.44,-7.12),Vector3(side*.44,.58,-7.07),Vector3(side*.46,.78,-7.07)],.032,"cabin_edge")
	slab(Vector3(0,.7,-7.15),Vector2(.11,.09),.035,.025,"cabin_edge")
	# The command desk is a tapered pedestal with a curved wraparound control edge.
	form(Vector3(0,0,-8.45),[[.03,1.12,.6,0,.14],[.14,1.2,.68,0,.16],[.63,.87,.47,-.12,.12],[.85,1.47,.77,0,.2]],"cabin_slate")
	cockpit_console_bridge()
	# A thin replaceable insert sits inside the common shell; its old working height stays fixed.
	var center_insert:=slab(Vector3(0,.9525,-8.39),Vector2(1.44,.78),.045,.16,"cabin_insert")
	center_insert.name="ConsoleCenterInsert";center_insert.set_meta("console_insert",0)
	# Keep the lower display edge above the desk's glare pad from the seated eye.
	screen("helm",Vector3(0,1.28,-8.57),1.3,.65,Vector3(deg_to_rad(-20),0,0))
	for side in [-1,1]:
		var x: float=side*1.3
		collision(Vector3(x,.94,-8.1),Vector3(1.05,.23,1.05))
		collision(Vector3(side*2.03,.55,-6.4),Vector3(.55,1.1,2.2))
		var wing_insert:=slab(Vector3(x,1.047,-8.05),Vector2(.86,.83),.045,.16,"cabin_insert")
		wing_insert.name="ConsoleInsertLeft" if side<0 else "ConsoleInsertRight";wing_insert.set_meta("console_insert",side)
		for z in [-7.85,-7.68]:
			for dx in [.13,.26]:
				slab(Vector3(x+side*dx,1.082,z),Vector2(.08,.065),.026,.018,"cabin_accent" if dx==.13 else "cabin_edge")
		# Protected switches and encoder knobs, separate from the read-only instruments.
		for dx in [-.22,0,.22]:
			ship.cylinder(Vector3(x+dx,1.1,-8.3),.046,.07,"cabin_edge")
			ship.box(Vector3(x+dx,1.137,-8.3),Vector3(.006,.004,.034),"ivory",false)
		form(Vector3(side*2.03,0,-6.4),[[.06,.45,2.03,0,.16],[.18,.55,2.2,0,.19],[.9,.52,2.16,0,.18],[1.07,.44,2.0,0,.16]],"cabin_slate").set_meta("cockpit_enclosure_support",side)
		# Broad returns seat on the existing side cabinets, outside the crew passage.
		cockpit_junction_shoulder(side)
		var rot:=Vector3(0,0,side*PI*.5)
		for z in [-6.91,-5.91]:
			slab(Vector3(side*1.755,.58,z),Vector2(.66,.94),.04,.055,"cabin_seal",rot)
			slab(Vector3(side*1.725,.58,z),Vector2(.59,.87),.035,.045,"cabin_panel",rot).set_meta("console_service_cover",true)
			tube([Vector3(side*1.7,.75,z-.09),Vector3(side*1.66,.75,z-.07),Vector3(side*1.66,.75,z+.07),Vector3(side*1.7,.75,z+.09)],.012,"cabin_edge")
		# Short padded grab rail behind the seat stays outside the dispatch approach.
		tube([Vector3(side*2.18,1.35,-5.6),Vector3(side*2.08,1.45,-5.6),Vector3(side*2.08,1.9,-5.6),Vector3(side*2.18,2,-5.6)],.035,"cabin_accent")
	# Copilot-height systems screen is small enough to keep the panoramic sight line.
	screen("cargo",Vector3(-1.28,1.27,-8.43),.67,.34,Vector3(-.45,.23,0))
	for i in 6: ship.box(Vector3(.88+i*.13,1.07,-8.16),Vector3(.06,.012,.18),"cabin_seal",false)
	label("驾驶舱 / FLIGHT",Vector3(0,2.32,-7.7),PI,.0028)
	# Formed wall returns carry the headliner; the front corners follow the canopy opening.
	cockpit_enclosure()
	for side in [-1,1]:cockpit_junction_rib(side)
	cockpit_window_head()
	for side in [-1,1]:
		for z in [-6.98,-4.93]:
			var latch: MeshInstance3D=ship.cylinder(Vector3(side*1.46,2.42,z),.024,.012,"cabin_edge")
			ship.box(latch.position-Vector3(0,.008,0),Vector3(.026,.003,.004),"cabin_seal",false)
	slab(Vector3(0,2.425,-5.4),Vector2(.8,.85),.05,.12,"cabin_seal")
	for side in [-1,1]:
		slab(Vector3(side*1.25,2.424,-6.05),Vector2(.05,1.9),.025,.02,"warm_light").set_meta("cockpit_enclosure_diffuser",true)
		for z in [-5.65,-5.4,-5.15]: ship.box(Vector3(side*.23,2.387,z),Vector3(.2,.024,.045),"cabin_edge",false)
	ship.point_light(Vector3(0,2.3,-6.6),Color("c5d9d8"),.6,4)
	ship.point_light(Vector3(0,1.45,-8.4),Color("8cbbc6"),.13,1.8)
	for side in [-1,1]:
		# Seat each 8 mm latch shank 1 mm into the inner liner face at |x|=2.212.
		fasteners(Vector3(side*2.209,1.55,-6.25),Vector2(.65,2.84))
	label("MANEUVER / AUX",Vector3(1.3,1.105,-7.55),0,.0014).rotation.x=-PI*.5
	label("COMMS / SYSTEMS",Vector3(-1.3,1.105,-7.55),0,.0014).rotation.x=-PI*.5
	flight_controls()
	upholstery()

func cockpit_junction_shoulder(side: int) -> void:
	# A low continuous shoulder joins the console wing to the cabinet, with a small seated lip.
	var stations: Array=[[1.72,-7.87,-7.60,.71,1.032],[1.82,-7.87,-7.40,.70,1.032],[2.04,-7.82,-7.30,.72,1.075],[2.25,-7.55,-7.30,.80,1.075]]
	var rings: Array=[]
	for p in stations:
		var x: float=side*p[0];var front: float=p[1];var rear: float=p[2];var low: float=p[3];var top: float=p[4]
		rings.append([Vector3(x,low+.035,front+.035),Vector3(x,low,front+.07),Vector3(x,low,rear-.07),Vector3(x,low+.05,rear),Vector3(x,top-.012,rear),Vector3(x,top,rear-.012),Vector3(x,top,front+.012),Vector3(x,top-.012,front)])
	var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j in range(rings.size()-1):
		for i in 8:
			var k: int=(i+1)%8
			if side>0:
				tri(st,rings[j][i],rings[j+1][i],rings[j+1][k]);tri(st,rings[j][i],rings[j+1][k],rings[j][k])
			else:
				tri(st,rings[j][i],rings[j+1][k],rings[j+1][i]);tri(st,rings[j][i],rings[j][k],rings[j+1][k])
	for j in [0,rings.size()-1]:
		var center:=Vector3.ZERO
		for p in rings[j]:center+=p
		center/=8.0
		for i in 8:
			var k: int=(i+1)%8
			if (j==0)==(side>0):tri(st,center,rings[j][i],rings[j][k])
			else:tri(st,center,rings[j][k],rings[j][i])
	st.generate_tangents()
	var shoulder:=MeshInstance3D.new();shoulder.mesh=st.commit();shoulder.material_override=ship.materials.cabin_slate
	shoulder.name="ConsoleReturnLeft" if side<0 else "ConsoleReturnRight"
	shoulder.set_meta("cockpit_structure","console_return");shoulder.set_meta("cockpit_junction","shoulder")
	add_child(shoulder);ship.finish_mesh(shoulder)

func cockpit_junction_rib(side: int) -> void:
	# The formed edge lives on the wall/window return, not across the clear canopy.
	# Its lower end is buried in the console shoulder; its upper end seats into the headliner.
	# The 42 mm lip stands only at the window edge and tapers flat into the wall over 100 mm,
	# so the post reads as part of the lining instead of a strip with a stepped back face.
	var section: Array=[[2.035,1.035,-7.55],[2.035,1.125,-7.55],[2.17,1.285,-7.55],[2.17,1.856,-7.40],[1.96,2.164,-7.13],[1.62,2.397,-7.05],[1.66,2.446,-7.05],[2.02,2.214,-7.13],[2.25,1.883,-7.40],[2.25,1.255,-7.55],[2.115,1.095,-7.55],[2.115,1.035,-7.55]]
	# Rear ends of the six lip points: the wall's own inner profile, set 4-5 mm into the lining.
	var flush: Array=[[2.079,1.035],[2.0788,1.1087],[2.2158,1.2687],[2.216,1.872],[1.993,2.194],[1.643,2.43]]
	var polygon:=PackedVector2Array();var front: Array=[];var back: Array=[]
	for i in section.size():
		var p: Array=section[i];var rear: Array=flush[i] if i<flush.size() else [p[0],p[1]]
		polygon.append(Vector2(p[0],p[1]));front.append(Vector3(side*p[0],p[1],p[2]-.025));back.append(Vector3(side*rear[0],rear[1],p[2]+.10))
	var rib:=cockpit_enclosure_solid("CockpitJunctionRibLeft" if side<0 else "CockpitJunctionRibRight",polygon,front,back,"cabin_slate")
	rib.remove_meta("cockpit_enclosure");rib.set_meta("cockpit_junction","rib")

func cockpit_window_head() -> void:
	# One header carries the post lip across the windscreen, following the headliner's real
	# front edge. Same section as the posts: a 42 mm lip at the opening, tapering flat into
	# the ceiling, with both ends buried in the formed wall coves beside the post heads.
	var crease: Array=[Vector2(-1.74,-6.99),Vector2(-1.10,-7.47),Vector2(1.10,-7.47),Vector2(1.74,-6.99)]
	var lip: Array=cockpit_offset_path(crease,-.003);var rear: Array=cockpit_offset_path(crease,-.131)
	var top:=2.4305;var low:=2.3835
	var rings: Array=[]
	for i in crease.size():
		rings.append([Vector3(lip[i].x,top,lip[i].y),Vector3(lip[i].x,low,lip[i].y),Vector3(rear[i].x,top,rear[i].y)])
	var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j in range(rings.size()-1):
		var center:=Vector3.ZERO
		for p in rings[j]+rings[j+1]:center+=p/6.0
		for i in 3:
			var k: int=(i+1)%3
			cockpit_outward_quad(st,[rings[j][i],rings[j][k],rings[j+1][k],rings[j+1][i]],center)
	for end in [[0,1],[rings.size()-1,rings.size()-2]]:
		var cap: Array=rings[end[0]];var away: Vector3=cap[0]-rings[end[1]][0]
		var a: Vector3=cap[0];var b: Vector3=cap[1];var c: Vector3=cap[2]
		if (b-a).cross(c-a).dot(away)<0:cockpit_console_tri(st,a,c,b)
		else:cockpit_console_tri(st,a,b,c)
	st.generate_tangents()
	var head:=MeshInstance3D.new();head.mesh=st.commit();head.material_override=ship.materials.cabin_slate
	head.name="CockpitWindowHead";head.set_meta("cockpit_junction","window_head")
	add_child(head);ship.finish_mesh(head)

func cockpit_offset_path(points: Array, distance: float) -> Array:
	# Offset an XZ polyline toward the cabin (+Z side of each segment), mitred at the corners.
	var normals: Array=[]
	for i in points.size()-1:
		var d: Vector2=(points[i+1]-points[i]).normalized();normals.append(Vector2(d.y,-d.x) if Vector2(d.y,-d.x).y>0 else Vector2(-d.y,d.x))
	var result: Array=[points[0]-normals[0]*distance]
	for i in range(1,points.size()-1):
		var hit=Geometry2D.line_intersects_line(points[i-1]-normals[i-1]*distance,points[i]-points[i-1],points[i]-normals[i]*distance,points[i+1]-points[i])
		result.append(hit if hit is Vector2 else points[i]-normals[i]*distance)
	result.append(points.back()-normals.back()*distance)
	return result

func cockpit_outward_quad(st: SurfaceTool, quad: Array, inside: Vector3) -> void:
	var a: Vector3=quad[0];var b: Vector3=quad[1];var c: Vector3=quad[2];var d: Vector3=quad[3]
	if (b-a).cross(c-a).dot((a+b+c+d)*.25-inside)<0:
		a=quad[3];b=quad[2];c=quad[1];d=quad[0]
	cockpit_console_tri(st,a,b,c);cockpit_console_tri(st,a,c,d)

func cockpit_enclosure() -> void:
	# Each wall is one thin formed lining: cabinet landing, vertical service face, roof cove.
	# [inner/outer X, Y, front Z]. The rear edge stays ahead of the moving door pocket.
	var section: Array=[[2.075,1.045,-7.55],[2.075,1.11,-7.55],[2.212,1.27,-7.55],[2.212,1.87,-7.40],[1.99,2.19,-7.13],[1.64,2.4255,-7.05],[1.64,2.49,-7.05],[2.055,2.245,-7.13],[2.29,1.91,-7.40],[2.29,1.22,-7.55],[2.25,1.045,-7.55]]
	for side in [-1,1]:
		var outline_xy:=PackedVector2Array();var front: Array=[];var rear: Array=[]
		for p in section:
			outline_xy.append(Vector2(p[0],p[1]))
			front.append(Vector3(side*p[0],p[1],p[2]));rear.append(Vector3(side*p[0],p[1],-4.60))
		var wall:=cockpit_enclosure_solid("CockpitWallReturnLeft" if side<0 else "CockpitWallReturnRight",outline_xy,front,rear,"cabin_slate")
		wall.set_meta("cockpit_side_liner",true)
		# Both halves meet on the centreline: one continuous ceiling field, no exposed backing slot.
		var footprint:=PackedVector2Array([Vector2(0,-7.47),Vector2(1.10,-7.47),Vector2(1.66,-7.05),Vector2(1.66,-4.60),Vector2(0,-4.60)])
		var lower: Array=[];var upper: Array=[]
		for p in footprint:
			lower.append(Vector3(side*p.x,2.4255,p.y));upper.append(Vector3(side*p.x,2.4605,p.y))
		var roof:=cockpit_enclosure_solid("CockpitRoofLeft" if side<0 else "CockpitRoofRight",footprint,lower,upper,"cabin_panel")
		roof.set_meta("cockpit_headliner",true)
	# The continuous backing above still seats both headliners; it no longer shows between them.
	var edge:=PackedVector2Array([Vector2(-1.75,-4.60),Vector2(-1.75,-7.0),Vector2(-1.12,-7.5),Vector2(1.12,-7.5),Vector2(1.75,-7.0),Vector2(1.75,-4.60)])
	var lower: Array=[];var upper: Array=[]
	for p in edge:
		lower.append(Vector3(p.x,2.458,p.y));upper.append(Vector3(p.x,2.515,p.y))
	cockpit_enclosure_solid("CockpitRoofBacking",edge,lower,upper,"cabin_seal")

func cockpit_enclosure_solid(id: String, polygon: PackedVector2Array, a: Array, b: Array, mat: String) -> MeshInstance3D:
	# Dedicated enclosure loft: closed caps and shared perimeter, including concave returns.
	if Geometry2D.is_polygon_clockwise(polygon):
		polygon.reverse();a.reverse();b.reverse()
	var indices:=Geometry2D.triangulate_polygon(polygon)
	var faces: Array=[]
	for j in range(0,indices.size(),3):
		var i: int=indices[j];var k: int=indices[j+1];var l: int=indices[j+2]
		faces.append([a[i],a[l],a[k]]);faces.append([b[i],b[k],b[l]])
	for i in a.size():
		var j: int=(i+1)%a.size()
		faces.append([a[i],a[j],b[j]]);faces.append([a[i],b[j],b[i]])
	var reverse: bool=(a[indices[1]]-a[indices[0]]).cross(a[indices[2]]-a[indices[0]]).dot(b[0]-a[0])<0
	var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for f in faces:
		tri(st,f[0],f[2],f[1]) if reverse else tri(st,f[0],f[1],f[2])
	st.generate_tangents()
	var mesh:=MeshInstance3D.new();mesh.name=id;mesh.mesh=st.commit();mesh.material_override=ship.materials[mat]
	mesh.set_meta("cockpit_enclosure",true)
	add_child(mesh);ship.finish_mesh(mesh)
	return mesh

func cockpit_console_bridge() -> void:
	# One formed shell carries three thin inserts. Flat wing bearings cover the entire control pads.
	# Station: X, forward edge, aft edge, underside, top. The seated leg well stays open.
	var stations: Array=[[-1.82,-8.42,-7.59,.78,1.03],[-.86,-8.70,-7.59,.78,1.03],[-.74,-8.78,-7.99,.78,.94],[0,-8.92,-7.99,.78,.94],[.74,-8.78,-7.99,.78,.94],[.86,-8.70,-7.59,.78,1.03],[1.82,-8.42,-7.59,.78,1.03]]
	var rings: Array=[]
	for p in stations:
		var x: float=p[0];var front: float=p[1];var rear: float=p[2];var low: float=p[3];var top: float=p[4]
		rings.append([Vector3(x,low+.05,front+.05),Vector3(x,low,front+.10),Vector3(x,low,rear-.10),Vector3(x,low+.08,rear),Vector3(x,top-.012,rear),Vector3(x,top,rear-.012),Vector3(x,top,front+.012),Vector3(x,top-.012,front)])
	var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j in range(rings.size()-1):
		for i in 8:
			var k: int=(i+1)%8
			cockpit_console_tri(st,rings[j][i],rings[j+1][i],rings[j+1][k])
			cockpit_console_tri(st,rings[j][i],rings[j+1][k],rings[j][k])
	for j in [0,rings.size()-1]:
		var center:=Vector3.ZERO
		for p in rings[j]:center+=p
		center/=8.0
		for i in 8:
			var k: int=(i+1)%8
			if j==0:cockpit_console_tri(st,center,rings[j][i],rings[j][k])
			else:cockpit_console_tri(st,center,rings[j][k],rings[j][i])
	st.generate_tangents()
	var beam:=MeshInstance3D.new();beam.mesh=st.commit();beam.material_override=ship.materials.cabin_slate
	beam.name="ConsoleBridge";beam.set_meta("cockpit_structure","console_bridge")
	beam.set_meta("cockpit_junction","console_bridge")
	add_child(beam);ship.finish_mesh(beam)

func cockpit_console_tri(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3) -> void:
	# Dominant-plane UVs keep the 45-degree rear lip from collapsing under y+z projection.
	# This is local to the console; positions, winding and flat outward normals match tri().
	var normal: Vector3=(b-a).cross(c-a).normalized()
	if normal.length_squared()<.5:return
	var axis: int=normal.abs().max_axis_index()
	for p in [a,c,b]:
		var uv: Vector2=Vector2(p.y,p.z) if axis==0 else (Vector2(p.x,p.z) if axis==1 else Vector2(p.x,p.y))
		st.set_normal(normal);st.set_uv(uv);st.add_vertex(p)

func living() -> void:
	collision(Vector3(-2.45,.3,-2.15),Vector3(1.25,.6,2.5))
	collision(Vector3(-2.4,.68,-2.15),Vector3(1.14,.2,2.3))
	form(Vector3(-2.45,0,-2.15),[[.035,1.05,2.3,0,.16],[.14,1.2,2.48,0,.2],[.53,1.25,2.5,0,.23],[.64,1.16,2.42,0,.21]],"cabin_slate")
	slab(Vector3(-2.4,.7,-2.15),Vector2(1.12,2.3),.21,.2,"cabin_fabric")
	Detail.bedding(ship)
	for z in [-2.9,-1.72]:
		slab(Vector3(-1.807,.33,z),Vector2(.38,1.02),.048,.09,"cabin_seal",Vector3(0,0,-PI*.5))
		slab(Vector3(-1.776,.33,z),Vector2(.32,.93),.035,.07,"cabin_slate",Vector3(0,0,-PI*.5))
		tube([Vector3(-1.75,.37,z-.14),Vector3(-1.71,.37,z-.12),Vector3(-1.71,.37,z+.12),Vector3(-1.75,.37,z+.14)],.016,"cabin_edge")
	for z in [-3.0,-2.35,-1.7]:
		slab(Vector3(-3.015,1.27,z),Vector2(.68,.59),.16,.13,"cabin_pad",Vector3(0,0,-PI*.5))
		for y in [1.08,1.46]: tube([Vector3(-2.923,y,z-.19),Vector3(-2.92,y,z+.19)],.006,"stitch")
	# Reading shelf, retained books, a framed personal print, and a pocket for a small tablet.
	slab(Vector3(-2.86,1.83,-2.48),Vector2(.45,1.35),.06,.09,"cabin_top")
	for i in 4:
		var book: MeshInstance3D=ship.box(Vector3(-2.84,1.99,-2.92+i*.09),Vector3(.22,.24,.065),"cabin_accent" if i==0 else "cabin_fabric",false)
		book.rotation.x=.05*(i-1)
	tube([Vector3(-2.64,1.87,-3.08),Vector3(-2.64,1.97,-3.08),Vector3(-2.64,1.97,-1.87),Vector3(-2.64,1.87,-1.87)],.012,"cabin_edge")
	slab(Vector3(-3.04,1.73,-1.15),Vector2(.32,.38),.055,.04,"cabin_edge",Vector3(0,0,-PI*.5))
	slab(Vector3(-3.002,1.73,-1.15),Vector2(.25,.31),.018,.02,"cabin_insert",Vector3(0,0,-PI*.5))
	label("HOME\nORBIT 07",Vector3(-2.987,1.74,-1.15),PI*.5,.0014)
	tube([Vector3(-3.02,1.8,-1.42),Vector3(-2.82,1.93,-1.42),Vector3(-2.65,1.87,-1.42)],.018,"cabin_edge")
	slab(Vector3(-2.62,1.86,-1.42),Vector2(.18,.28),.07,.06,"cabin_seal")
	slab(Vector3(-2.62,1.82,-1.42),Vector2(.12,.21),.018,.035,"warm_light")
	ship.point_light(Vector3(-2.57,1.74,-1.42),Color("ffd7a0"),.26,1.7)
	curtain()
	galley()
	desk()
	label("02 生活区 · 休息\nHABITAT / REST",Vector3(-3.02,2.17,-2.15),PI*.5,.0025)
	# Reuse the former habitat sign on the fixed door pocket, clear of the moving leaf.
	var route:=label("01 驾驶舱\nFLIGHT · 船首",Vector3(-1.46,1.95,-4.057),0,.0032)
	route.name="RouteFlight";route.set_meta("wayfinding","flight")
	ship.point_light(Vector3(-1.4,2.4,-1),Color("ffd5a0"),.6,4)
	for z in [.24,1.04]:
		fasteners(Vector3(-1.914,.55,z),Vector2(.68,.64))
		fasteners(Vector3(-2.13,1.86,z),Vector2(.4,.61))
	for z in [-2.9,-1.72]: fasteners(Vector3(-1.752,.33,z),Vector2(.32,.93))
	# Wrist-height grab points and cable strain reliefs make daily-use pieces look installed.
	tube([Vector3(-2.15,1.61,.65),Vector3(-2.04,1.61,.65),Vector3(-1.96,1.6,.65)],.018,"cabin_edge")
	tube([Vector3(-2.96,2.03,-2.3),Vector3(-2.8,2.03,-2.3),Vector3(-2.8,1.68,-2.3),Vector3(-1.92,1.68,-2.3)],.018,"cabin_edge")
	habitat_finish()

func fasteners(at: Vector3, dimensions: Vector2) -> void:
	for y in [-.37,.37]:
		for z in [-.37,.37]:
			var screw: MeshInstance3D=ship.cylinder(at+Vector3(0,y*dimensions.x,z*dimensions.y),.012,.008,"cabin_edge")
			screw.rotation.z=PI*.5

func curtain() -> void:
	tube([Vector3(-2.98,2.38,-3.52),Vector3(-1.9,2.38,-3.52),Vector3(-1.73,2.38,-3.35),Vector3(-1.73,2.38,-.9)],.024,"cabin_edge")
	# A folded textile sheet, with depth and a rolled hem, rather than cylindrical strips.
	var st:=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for y in 18:
		for z in 32:
			var pts: Array=[]
			for uv in [Vector2(z/32.0,y/18.0),Vector2((z+1)/32.0,y/18.0),Vector2((z+1)/32.0,(y+1)/18.0),Vector2(z/32.0,(y+1)/18.0)]:
				pts.append(Vector3(-1.78+.045*sin(uv.x*TAU*6),2.32-uv.y*1.68,-3.42+uv.x*.48+.018*sin(uv.y*PI)))
			tri(st,pts[0],pts[1],pts[2])
			tri(st,pts[0],pts[2],pts[3])
	st.generate_tangents()
	var mesh:=MeshInstance3D.new()
	mesh.mesh=st.commit()
	mesh.material_override=ship.materials.cabin_curtain.duplicate()
	mesh.material_override.cull_mode=BaseMaterial3D.CULL_DISABLED
	add_child(mesh)
	for z in [-3.38,-3.28,-3.18,-3.08,-2.98]: ship.Art.ring(ship,Vector3(-1.73,2.38,z),.034,.045,"cabin_edge",Vector3(PI*.5,0,0))
	slab(Vector3(-1.707,1.17,-3.18),Vector2(.065,.46),.025,.02,"cabin_accent",Vector3(0,0,-PI*.5))

func galley() -> void:
	collision(Vector3(-2.55,.5,.65),Vector3(1.15,1,1.65))
	collision(Vector3(-2.5,1.04,.65),Vector3(1.35,.08,1.75))
	collision(Vector3(-2.62,1.85,.65),Vector3(.85,.62,1.55))
	form(Vector3(-2.55,0,.65),[[.045,.96,1.43,0,.16],[.13,1.12,1.6,0,.2],[.89,1.15,1.65,0,.21],[1.0,1.07,1.58,0,.18]],"cabin_slate")
	# Four counter strips leave a true hole, with a recessed metal basin underneath.
	for item in [[Vector3(-2.98,1.04,.65),Vector2(.37,1.75)],[Vector3(-1.997,1.04,.65),Vector2(.345,1.75)],[Vector3(-2.5,1.04,-.1),Vector2(.65,.25)],[Vector3(-2.5,1.04,1.01),Vector2(.65,1.04)]]:
		slab(item[0],item[1],.08,.055,"cabin_top")
	# Bowl has an open top: the dark inside lies below the counter surface.
	basin(Vector3(-2.5,1.055,.3))
	tube([Vector3(-2.9,1.09,.3),Vector3(-2.9,1.34,.3),Vector3(-2.84,1.43,.3),Vector3(-2.64,1.43,.3),Vector3(-2.58,1.36,.3)],.024,"cabin_edge")
	ship.cylinder(Vector3(-2.9,1.095,.51),.04,.035,"cabin_edge")
	for z in [.24,1.04]:
		slab(Vector3(-1.967,.55,z),Vector2(.75,.7),.035,.10,"cabin_seal",Vector3(0,0,-PI*.5))
		slab(Vector3(-1.939,.55,z),Vector2(.68,.64),.035,.085,"cabin_ivory",Vector3(0,0,-PI*.5))
		tube([Vector3(-1.91,.78,z-.14),Vector3(-1.87,.78,z-.12),Vector3(-1.87,.78,z+.12),Vector3(-1.91,.78,z+.14)],.016,"cabin_edge")
	for z in [.91,1.01,1.11,1.21]: ship.box(Vector3(-1.914,.3,z),Vector3(.012,.13,.018),"cabin_seal",false)
	form(Vector3(-2.62,0,.65),[[1.55,.72,1.42,0,.14],[1.65,.85,1.55,0,.19],[2.1,.85,1.55,0,.19],[2.19,.73,1.44,0,.15]],"cabin_slate")
	for z in [.24,1.04]:
		slab(Vector3(-2.181,1.86,z),Vector2(.45,.67),.04,.075,"cabin_seal",Vector3(0,0,-PI*.5))
		slab(Vector3(-2.153,1.86,z),Vector2(.4,.61),.03,.065,"cabin_ivory",Vector3(0,0,-PI*.5))
		tube([Vector3(-2.13,1.74,z-.12),Vector3(-2.09,1.74,z-.1),Vector3(-2.09,1.74,z+.1),Vector3(-2.13,1.74,z+.12)],.013,"cabin_edge")
	slab(Vector3(-2.26,1.54,.65),Vector2(.055,1.15),.025,.02,"warm_light")
	ship.point_light(Vector3(-2.07,1.48,.65),Color("ffdcab"),.28,1.8)
	# Secured kettle, drinking vessel and small food containers on a retaining tray.
	slab(Vector3(-2.5,1.10,1.04),Vector2(.6,.65),.035,.1,"cabin_seal")
	form(Vector3(-2.66,1.13,1.11),[[0,.19,.19,0,.09],[.05,.25,.25,0,.12],[.27,.22,.22,0,.1],[.31,.16,.16,0,.07]],"cabin_edge")
	ship.Art.ring(ship,Vector3(-2.66,1.45,1.11),.06,.09,"cabin_seal")
	tube([Vector3(-2.55,1.38,1.11),Vector3(-2.43,1.39,1.11),Vector3(-2.43,1.19,1.11),Vector3(-2.55,1.19,1.11)],.018,"cabin_seal")
	ship.Art.cup(ship,Vector3(-2.33,1.13,.94))
	tube([Vector3(-2.16,1.12,.73),Vector3(-2.16,1.2,.73),Vector3(-2.16,1.2,1.36),Vector3(-2.16,1.12,1.36)],.013,"cabin_edge")
	label("GALLEY / 01",Vector3(-2.124,1.66,1.04),PI*.5,.0014).modulate=Color("354447")

func basin(at: Vector3) -> void:
	var outside:=outline(Vector2(.64,.46),.1)
	var inside:=outline(Vector2(.55,.37),.09)
	var bottom:=outline(Vector2(.4,.24),.07)
	var st:=SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in outside.size():
		var k: int=(i+1)%outside.size()
		var a:=Vector3(outside[i].x,.025,outside[i].y)
		var b:=Vector3(outside[k].x,.025,outside[k].y)
		var c:=Vector3(inside[k].x,.022,inside[k].y)
		var d:=Vector3(inside[i].x,.022,inside[i].y)
		tri(st,a,d,c); tri(st,a,c,b)
		var e:=Vector3(bottom[i].x,-.16,bottom[i].y)
		var f:=Vector3(bottom[k].x,-.16,bottom[k].y)
		tri(st,d,e,f); tri(st,d,f,c)
		tri(st,Vector3(0,-.16,0),f,e)
	st.generate_tangents()
	var mesh:=MeshInstance3D.new()
	mesh.mesh=st.commit()
	mesh.material_override=ship.materials.cabin_edge
	mesh.position=at
	add_child(mesh)
	ship.cylinder(at+Vector3(0,-.155,0),.038,.008,"cabin_seal")

func desk() -> void:
	collision(Vector3(2.55,.82,-2.35),Vector3(1.1,.1,1.4))
	collision(Vector3(2.55,.42,-2.35),Vector3(.8,.65,.75))
	collision(Vector3(3.04,1.55,-3.2),Vector3(.15,1.8,.8))
	slab(Vector3(2.55,.82,-2.35),Vector2(1.1,1.4),.095,.19,"cabin_top")
	for z in [-2.84,-1.86]:
		tube([Vector3(3.03,.35,z),Vector3(2.23,.75,z),Vector3(3.03,.75,z)],.026,"cabin_edge")
	# Soft holdall replaces the solid luggage cube: tapered sides, straps, zipper and handle.
	form(Vector3(2.55,0,-2.35),[[.1,.6,.62,0,.16],[.2,.79,.77,0,.21],[.63,.74,.72,.02,.22],[.73,.56,.6,.02,.18]],"cabin_fabric")
	for z in [-2.58,-2.12]:
		tube([Vector3(2.17,.22,z),Vector3(2.17,.57,z),Vector3(2.31,.73,z),Vector3(2.75,.73,z),Vector3(2.92,.57,z),Vector3(2.92,.22,z)],.023,"cabin_accent")
	tube([Vector3(2.43,.73,-2.35),Vector3(2.43,.78,-2.35),Vector3(2.68,.78,-2.35),Vector3(2.68,.73,-2.35)],.018,"cabin_edge")
	screen("desk",Vector3(2.95,1.24,-2.42),.72,.36,Vector3(-.12,-PI*.5,0))
	slab(Vector3(2.39,.884,-2.38),Vector2(.38,.5),.018,.025,"cabin_insert")
	slab(Vector3(2.39,.897,-2.38),Vector2(.32,.43),.008,.018,"ivory")
	for i in 5: ship.box(Vector3(2.39,.903,-2.54+i*.065),Vector3(.22,.004,.008),"ink",false)
	tube([Vector3(2.19,.916,-2.56),Vector3(2.19,.916,-2.28)],.007,"cabin_accent")
	slab(Vector3(3.0,1.55,-3.2),Vector2(1.8,.8),.14,.12,"cabin_seal",Vector3(0,0,PI*.5))
	slab(Vector3(2.91,1.55,-3.2),Vector2(1.65,.68),.055,.1,"cabin_ivory",Vector3(0,0,PI*.5))
	label("水 / 空气\nAIR & WATER",Vector3(2.874,1.85,-3.2),-PI*.5,.0024)
	for z in [-3.4,-3.25,-3.1]: ship.box(Vector3(2.87,1.13,z),Vector3(.012,.14,.028),"cabin_seal",false)
	tube([Vector3(2.87,1.52,-3.42),Vector3(2.82,1.52,-3.42),Vector3(2.82,1.76,-3.42),Vector3(2.87,1.76,-3.42)],.016,"cabin_edge")
	# Tie-down webbing and wall pockets keep personal objects away from the passage.
	slab(Vector3(3.02,1.5,-1.4),Vector2(.6,.5),.07,.09,"cabin_pad",Vector3(0,0,PI*.5))
	for z in [-1.58,-1.4,-1.22]: tube([Vector3(2.972,1.26,z),Vector3(2.955,1.71,z)],.009,"stitch")

func piping(at: Vector3, size: Vector2, radius: float, rotation_value: Vector3=Vector3.ZERO) -> void:
	var path: Array=[]
	var basis:=Basis.from_euler(rotation_value)
	for p in outline(size,radius): path.append(at+basis*Vector3(p.x,0,p.y))
	path.append(path[0])
	tube(path,.0025,"stitch")

func seat_restraint(side: float) -> void:
	# Flat woven restraint emerges from the upper cushion and rests against the pads.
	var path: Array=[Vector3(side*.18,1.435,-7.125),Vector3(side*.18,1.40,-7.133),Vector3(side*.20,1.17,-7.133),Vector3(side*.16,.82,-7.133),Vector3(side*.025,.76,-7.133),Vector3(side*.025,.70,-7.133)]
	var rings: Array=[]
	for i in path.size():
		var tangent: Vector3=(path[min(i+1,path.size()-1)]-path[max(i-1,0)]).normalized()
		var width: Vector3=tangent.cross(Vector3.FORWARD).normalized()
		var depth: Vector3=width.cross(tangent).normalized()
		var p: Vector3=path[i]
		rings.append([p-width*.0225-depth*.003,p+width*.0225-depth*.003,p+width*.0225+depth*.003,p-width*.0225+depth*.003])
	var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in range(rings.size()-1):
		for j in 4:
			var k: int=(j+1)%4
			tri(st,rings[i][j],rings[i+1][j],rings[i+1][k])
			tri(st,rings[i][j],rings[i+1][k],rings[i][k])
	for i in [0,rings.size()-1]:
		var q: Array=rings[i].duplicate()
		if i==0:q.reverse()
		tri(st,q[0],q[1],q[2]);tri(st,q[0],q[2],q[3])
	st.generate_tangents()
	var strap:=MeshInstance3D.new();strap.mesh=st.commit();strap.material_override=ship.materials.cargo_webbing
	strap.set_meta("seat_surface","webbing");strap.set_meta("restraint_path",path)
	add_child(strap);ship.finish_mesh(strap)

func upholstery() -> void:
	piping(Vector3(0,.681,-7.23),Vector2(.56,.54),.05)
	piping(Vector3(0,1.64,-7.0615),Vector2(.37,.19),.03,Vector3(PI*.5,0,0))
	for row in [[.84,.56,.3],[1.15,.62,.27],[1.38,.53,.18]]:
		piping(Vector3(0,row[0],-7.1315),Vector2(row[1]-.075,row[2]-.065),.025,Vector3(PI*.5,0,0))
	# Rubber armrests and the continuous seat shell do not need textile piping or overlays.

func flight_controls() -> void:
	# Cosmetic controls: input remains the existing light-flight model.
	var stick:=Vector3(1.13,1.08,-7.82)
	slab(stick,Vector2(.24,.31),.035,.06,"cabin_edge")
	form(stick,[[.025,.19,.23,0,.055],[.07,.17,.2,0,.05],[.14,.09,.11,.015,.04]],"cabin_seal")
	for y in [.04,.065,.09]:
		slab(stick+Vector3(0,y,.006),Vector2(.19-y*.7,.21-y*.7),.013,.04,"cabin_insert")
	tube([stick+Vector3(0,.12,.015),stick+Vector3(0,.21,.04),stick+Vector3(0,.32,.08)],.026,"cabin_edge")
	form(stick+Vector3(0,.2,.045),[[0,.09,.11,0,.04],[.13,.10,.14,.035,.045],[.19,.16,.13,.018,.055]],"cabin_seal")
	slab(stick+Vector3(0,.397,.06),Vector2(.13,.10),.028,.035,"cabin_panel")
	ship.cylinder(stick+Vector3(-.035,.418,.065),.021,.012,"cabin_accent")
	tube([stick+Vector3(0,.25,-.018),stick+Vector3(0,.33,-.045)],.013,"cabin_accent")
	var throttle:=Vector3(-1.13,1.08,-7.84)
	slab(throttle,Vector2(.24,.37),.03,.055,"cabin_edge")
	slab(throttle+Vector3(0,.018,0),Vector2(.16,.29),.018,.035,"cabin_seal")
	for side in [-1,1]:
		tube([throttle+Vector3(side*.072,.035,-.12),throttle+Vector3(side*.072,.06,.04),throttle+Vector3(side*.072,.04,.12)],.012,"cabin_edge")
		for z in [-.1,-.05,0,.05,.1]: ship.box(throttle+Vector3(side*.105,.02,z),Vector3(.025,.004,.006),"ivory",false)
	tube([throttle+Vector3(0,.03,.02),throttle+Vector3(0,.16,-.015)],.026,"cabin_edge")
	slab(throttle+Vector3(0,.17,-.015),Vector2(.22,.095),.08,.04,"cabin_pad")
	for x in [-.07,-.035,0,.035,.07]: ship.box(throttle+Vector3(x,.213,-.015),Vector3(.008,.006,.062),"cabin_seal",false)
	# A guarded switch panel fills the central wrist rest without obstructing the screen.
	slab(Vector3(0,.986,-8.03),Vector2(.74,.18),.025,.045,"cabin_panel")
	for x in [-.25,0,.25]:
		ship.cylinder(Vector3(x,1.008,-8.03),.033,.018,"cabin_seal")
		tube([Vector3(x,1.017,-8.03),Vector3(x,1.06,-8.047)],.009,"cabin_edge")
		for dx in [-.048,.048]: tube([Vector3(x+dx,1.0,-8.08),Vector3(x+dx,1.075,-8.08),Vector3(x+dx,1.075,-7.99),Vector3(x+dx,1.0,-7.99)],.008,"cabin_seal")
	for side in [-1,1]:
		# One replaceable non-slip working surface, without a row of raised slats.
		slab(Vector3(side*2.03,1.084,-6.4),Vector2(.36,1.88),.03,.045,"cabin_insert").set_meta("console_worktop",true)

func habitat_finish() -> void:
	# Mattress welt and bound padded panels give textile edges a distinct construction.
	piping(Vector3(-2.4,.758,-2.15),Vector2(1.13,2.30),.18)
	for z in [-3.0,-2.35,-1.7]:
		piping(Vector3(-2.93,1.27,z),Vector2(.57,.48),.10,Vector3(0,0,-PI*.5))
	# Washable splashback split into replaceable plates behind the open basin.
	for z in [.12,.64,1.16]:
		slab(Vector3(-3.07,1.32,z),Vector2(.39,.49),.045,.045,"cabin_ceramic",Vector3(0,0,-PI*.5))
	# Towelling drapes over a retained side rail, entirely inside the galley footprint.
	tube([Vector3(-2.87,.86,-.18),Vector3(-2.87,.91,-.27),Vector3(-2.25,.91,-.27),Vector3(-2.25,.86,-.18)],.016,"cabin_edge")
	form(Vector3(-2.56,0,-.28),[[.48,.33,.025,-.015,.01],[.62,.35,.03,.012,.01],[.86,.36,.038,0,.015],[.94,.34,.05,.03,.02]],"cabin_fabric")
	for x in [-2.69,-2.43]: tube([Vector3(x,.51,-.315),Vector3(x,.68,-.29),Vector3(x,.88,-.31)],.005,"stitch")
	# Cabinet hinges, drawer latches and kick-space lights break broad uniform faces.
	for z in [.24,1.04]:
		for y in [.35,.72]:
			var hinge: MeshInstance3D=ship.cylinder(Vector3(-1.913,y,z+.265),.021,.105,"cabin_edge")
		slab(Vector3(-1.914,.54,z-.20),Vector2(.12,.075),.015,.025,"cabin_seal",Vector3(0,0,-PI*.5))
	for z in [-2.9,-1.72]:
		slab(Vector3(-1.746,.26,z+.27),Vector2(.045,.16),.014,.012,"cabin_edge",Vector3(0,0,-PI*.5))
	label("PERSONAL / 01",Vector3(-1.727,.48,-1.72),PI*.5,.0012)
	for z in [-2.9,-1.6]:
		slab(Vector3(-1.87,.14,z),Vector2(.018,.22),.025,.01,"warm_light")
	ship.point_light(Vector3(-1.55,.22,-2.2),Color("f8bb73"),.12,1.6)

func task_terminal(parent: Node3D, title: String, caption: String) -> void:
	# Same E interaction points; replace fictitious graphs with clear purpose labels.
	parent.set_meta("operable_terminal",true)
	for item in [[Vector3.ZERO,Vector2(.55,.37),.10,.07,"cabin_slate"],[Vector3(0,0,.059),Vector2(.49,.31),.025,.055,"cabin_seal"],[Vector3(0,.022,.077),Vector2(.41,.21),.012,.025,"screen"]]:
		var part:=slab(item[0],item[1],item[2],item[3],item[4],Vector3(PI*.5,0,0))
		part.reparent(parent,false)
	for row in [[title,.063,.00145,"b2d7d8"],[caption,-.015,.00105,"83a3a5"],["[ E ] 操作 / USE",-.119,.0009,"d4b57c"]]:
		var text: Label3D=label(row[0],Vector3(0,row[1],.091),0,row[2])
		text.modulate=Color(row[3])
		text.reparent(parent,false)
	for side in [-1,1]:
		var bezel:=slab(Vector3(side*.242,0,.075),Vector2(.022,.19),.018,.009,"cabin_edge",Vector3(PI*.5,0,0))
		bezel.reparent(parent,false)
