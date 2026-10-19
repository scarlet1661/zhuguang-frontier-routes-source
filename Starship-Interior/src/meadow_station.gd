extends RefCounted
## Original greenhouse bays attached to the existing freight core; no player chores.
var art: RefCounted
var mission: RefCounted
var glazing: Array[MeshInstance3D]=[]
var status: Label3D
var signature:=""
var lit: StandardMaterial3D
var dim: StandardMaterial3D

func _init(factory: RefCounted, campaign: RefCounted) -> void:
	art=factory;mission=campaign

func build() -> void:
	lit=StandardMaterial3D.new();lit.albedo_color=Color("657b60");lit.roughness=.48
	lit.emission_enabled=true;lit.emission=Color("c4b986");lit.emission_energy_multiplier=.55
	dim=lit.duplicate();dim.albedo_color=Color("35473e");dim.emission_energy_multiplier=.04
	# Three broad glazed roof bays, inset into continuous metal end frames.
	# All geometry stays inside the station's existing protected envelope.
	for i in 3:
		var z: float=-25+i*9
		var shell: Array=[[54,3.5,21,26],[57,4,21,28],[87,4,21,28],[90,3.5,21,26]]
		art.shell(shell,z,"port_shell")
		for side in [-1,1]:
			var left: Array=art.pressure_ring(57,4,21,28,z)
			var right: Array=art.pressure_ring(87,4,21,28,z)
			var edges: Array=[5,4,3] if side==1 else [5,6,7]
			for k in 2:
				var a: int=edges[k];var b: int=edges[k+1]
				var offset:=Vector3(0,.035,side*.025)
				var roof: MeshInstance3D=art.faces([[left[a]+offset,right[a]+offset,right[b]+offset,left[b]+offset]],"port_glass",Vector3(72,22,z))
				roof.material_override=lit
				roof.set_meta("greenhouse_bay",i+1)
				if i==2:glazing.append(roof)
		for x in [57,67,77,87]:art.rib(x,4.08,21,28.08,z,.13)
	status=art.port_sign("",Vector3(25.5,7.8,-6),-PI*.5,.008)
	status.name="MeadowStatus"
	art.port_sign("麦穗站 / 03\nAGRICULTURE · HOME",Vector3(17.65,3.1,0),-PI*.5,.0038)
	refresh()

func refresh() -> void:
	var e: Dictionary=mission.data.economy
	var next: String=mission.Economy.Greenhouse.note(e)
	if signature==next:return
	signature=next
	var recovered: bool=e.has("frontier") and e.frontier.phase=="recovered"
	for roof in glazing:roof.material_override=lit if recovered else dim
	status.text="麦穗站 · 三号温室\n"+("生产恢复 · 食品供应回升" if recovered else ("配件到齐 · 站员正在安装" if e.get("frontier",{}).get("phase")=="restoring" else "部分减产 · 等候循环泵配件"))
