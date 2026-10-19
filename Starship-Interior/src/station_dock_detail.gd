extends RefCounted
## Wall-integrated cargo equipment. All coordinates are local to the existing dock root.
var a: RefCounted
const WEAR_SHADER = """
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled;
uniform vec4 tint : source_color = vec4(.16,.18,.18,1.0);
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
void fragment(){
 vec2 p=UV;
 float edge=smoothstep(0.0,.15,p.x)*smoothstep(0.0,.15,1.0-p.x)*smoothstep(0.0,.20,p.y)*smoothstep(0.0,.20,1.0-p.y);
 float track=smoothstep(.35,.76,n(vec2(p.x*4.0,p.y*12.0)))*(.35+.65*n(vec2(p.x*8.0,p.y*4.0)));
 ALBEDO=tint.rgb;ROUGHNESS=.80;METALLIC=.15;SPECULAR=.25;
 ALPHA=edge*track*.30;
}
"""

static func palette(ship: Node3D) -> void:
	var shader:=Shader.new();shader.code=WEAR_SHADER
	var wear:=ShaderMaterial.new();wear.shader=shader
	ship.materials["dock_wear"]=wear

func _init(factory: RefCounted) -> void:
	a=factory

func build() -> void:
	var previous: Node3D=a.root
	var group:=Node3D.new();group.name="DockCargoFacilities";previous.add_child(group);a.root=group
	cargo_shutter();shore_services();pressure_door();contact_wear()
	a.root=previous

func plate(at: Vector3,width: float,height: float,depth: float,mat: String,cut: float=.16) -> MeshInstance3D:
	# 'at.x' is the front surface; the thickness embeds into the host wall toward +x.
	var w:=width*.5;var h:=height*.5
	var ring: Array=[Vector2(-w+cut,-h),Vector2(w-cut,-h),Vector2(w,-h+cut),Vector2(w,h-cut),Vector2(w-cut,h),Vector2(-w+cut,h),Vector2(-w,h-cut),Vector2(-w,-h+cut)]
	var front: Array=[];var back: Array=[]
	for p in ring:
		front.append(at+Vector3(0,p.y,p.x));back.append(at+Vector3(depth,p.y,p.x))
	var faces: Array=[front,back]
	for i in 8: faces.append([front[i],front[(i+1)%8],back[(i+1)%8],back[i]])
	return a.faces(faces,mat,at+Vector3(depth*.5,0,0))

func label(text: String,at: Vector3,scale: float=.005) -> void:
	a.port_sign(text,at,-PI*.5,scale)

func cargo_shutter() -> void:
	var z: float=-14
	var backing:=plate(Vector3(13.78,1.0,z),6.8,4.8,.25,"station_dark",.28)
	backing.name="CargoTransferShutter"
	# Five broad interlocking slats sit behind a continuous load-bearing frame.
	for i in 5:
		var y: float=-.72+i*.70
		plate(Vector3(13.70,y,z),5.8,.66,.10,"station_enamel",.06)
		a.beam(Vector3(13.67,y-.27,z-2.78),Vector3(13.67,y-.27,z+2.78),.055,"station_steel")
	for side in [-1,1]:
		a.beam(Vector3(13.58,-1.2,z+side*3.05),Vector3(13.58,3.15,z+side*3.05),.20,"station_steel")
		a.pipe(Vector3(13.55,-.6,z+side*3.04),Vector3(13.55,2.6,z+side*3.04),.06,"station_dark")
	a.beam(Vector3(13.58,3.15,z-3.05),Vector3(13.58,3.15,z+3.05),.20,"station_steel")
	plate(Vector3(13.43,3.15,z),3.8,.40,.28,"station_dark",.07)
	label("货运转运 / CARGO TRANSFER",Vector3(13.405,3.17,z),.0048)
	label("02   /   AUTO HANDLING",Vector3(13.685,1.25,z),.006)
	# A recessed threshold and broad sacrificial fender indicate where freight contacts the wall.
	a.box(Vector3(13.72,-1.34,z),Vector3(.55,.16,6.7),"station_steel")
	for dz in [-2.6,2.6]: a.beam(Vector3(14.02,-2.0,z+dz),Vector3(13.5,-1.42,z+dz),.12,"station_steel")
	for side in [-1,1]:
		plate(Vector3(13.36,-.55,z+side*3.35),.68,1.55,.67,"station_rubber",.12)
		plate(Vector3(13.33,-.55,z+side*3.35),.19,1.08,.04,"station_mark",.04)
		wear_patch(Vector3(13.315,-.55,z+side*3.35),Vector2(.56,1.25),false)
	# Flush identification paint remains within the original shoulder silhouette.
	label("货运区  /  保持净空",Vector3(13.90,4.55,z),.007)
	task_light(z,3.82)

func shore_services() -> void:
	var z: float=16
	var backing:=plate(Vector3(13.78,1.25,z),5.8,3.8,.25,"station_dark",.24)
	backing.name="ShoreServicePanel"
	label("岸电 / 冷媒   ·   STOWED",Vector3(13.90,3.42,z),.006)
	# Two continuous supply lines terminate in capped couplings, with all hoses stowed.
	for y in [2.55,2.88]:
		a.pipe(Vector3(13.56,y,z-2.4),Vector3(13.56,y,z+2.4),.065,"station_steel")
		for dz in [-2.4,-.8,.8,2.4]:
			a.beam(Vector3(14.02,y,z+dz),Vector3(13.56,y,z+dz),.10,"station_dark")
	for i in 2:
		var at:=Vector3(13.46,1.55-i*1.15,z+1.65)
		a.pipe(at+Vector3(.45,0,0),at,.21,"station_steel")
		a.pipe(at-Vector3(.015,0,0),at-Vector3(.09,0,0),.15,"station_dark")
		label("PWR" if i==0 else "COOL",at+Vector3(.285,.38,0),.0035)
	# A coiled shore cable and a hanging return hose are one coherent installation.
	for turn in 2:
		for i in 20:
			var t: float=i*TAU/20;var u: float=(i+1)*TAU/20
			var r: float=.59+turn*.10
			a.pipe(Vector3(13.46+turn*.035,1.1+cos(t)*r,z-1.35+sin(t)*r),Vector3(13.46+turn*.035,1.1+cos(u)*r,z-1.35+sin(u)*r),.047,"station_rubber")
	for dz in [-1.8,-.9]: a.beam(Vector3(14.02,1.8,z+dz),Vector3(13.43,1.8,z+dz),.09,"station_steel")
	var last:=Vector3(13.43,1.55,z+1.65)
	for i in range(1,17):
		var t: float=i/16.0
		var next:=Vector3(lerpf(13.43,13.56,t),lerpf(1.55,2.55,t)-sin(t*PI)*1.65,lerpf(z+1.65,z+.25,t))
		a.pipe(last,next,.045,"station_hose");last=next
	for dz in [-2.55,2.55]:
		plate(Vector3(13.40,.4,z+dz),.23,1.65,.63,"station_steel",.07)
		wear_patch(Vector3(13.39,.4,z+dz),Vector2(.20,1.4),false)
	# Existing grille becomes an upper exhaust slot, not another box on the facade.
	plate(Vector3(13.86,4.0,z),4.5,.40,.18,"station_dark",.06)
	for y in [3.89,4.01,4.13]: a.beam(Vector3(13.82,y,z-2.05),Vector3(13.82,y,z+2.05),.035,"station_steel")
	task_light(z,3.14)

func task_light(z: float,y: float) -> void:
	plate(Vector3(12.92,y,z),2.5,.18,1.11,"station_dark",.05)
	a.box(Vector3(12.90,y-.08,z),Vector3(.04,.025,1.8),"port_warm")
	a.lamp(Vector3(12.88,y-.14,z),Vector3(13.72,y-3.3,z),Color("f1dfba"),3.6,7,62)

func pressure_door() -> void:
	# Closed presentation only: no door animation, access change, or new interaction step.
	var frame:=plate(Vector3(17.79,1.40,0),3.20,3.0,.18,"station_steel",.24)
	frame.name="PressureDoorFrame"
	plate(Vector3(17.75,1.4,0),2.92,2.76,.10,"station_rubber",.21)
	for side in [-1,1]:
		plate(Vector3(17.70,1.4,side*.68),1.30,2.56,.12,"station_enamel",.16)
		# Recessed pull and three visible compression catches per leaf.
		a.box(Vector3(17.705,1.28,side*.42),Vector3(.03,.62,.14),"station_dark")
		a.beam(Vector3(17.65,1.05,side*.42),Vector3(17.65,1.50,side*.42),.035,"station_steel")
		for y in [.44,1.4,2.36]:
			a.pipe(Vector3(17.78,y,side*1.27),Vector3(17.60,y,side*1.27),.075,"station_steel")
			plate(Vector3(17.59,y,side*1.27),.28,.13,.06,"station_steel",.035)
			a.box(Vector3(17.58,y,side*1.27),Vector3(.012,.045,.10),"station_mark")
		wear_patch(Vector3(17.695,.42,side*.68),Vector2(1.05,.24),false)
	a.box(Vector3(17.66,.16,0),Vector3(.17,.12,2.5),"station_steel")
	label("PRESSURE SEAL  /  02",Vector3(17.685,.66,0),.0033)
	# Route markings and threshold wear lie flush on the existing walkway, without new colliders.
	for z in [-1.55,1.55]: a.box(Vector3(15,.017,z),Vector3(2.8,.012,.055),"station_mark")

func contact_wear() -> void:
	for side in [-1,1]:
		for at in [Vector2(1.8,-4.45),Vector2(3.7,8.25)]:
			wear_patch(Vector3(side*at.x,-1.618,at.y),Vector2(1.45,1.15),true)
	wear_patch(Vector3(15.8,.025,0),Vector2(2.3,1.4),true)

func wear_patch(at: Vector3,size: Vector2,ground: bool) -> void:
	var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for uv in [Vector2(0,0),Vector2(1,0),Vector2(1,1),Vector2(0,0),Vector2(1,1),Vector2(0,1)]:
		var p: Vector2=(uv-Vector2(.5,.5))*size
		st.set_uv(uv);st.set_normal(Vector3.UP if ground else Vector3.LEFT)
		st.add_vertex(Vector3(p.x,0,p.y) if ground else Vector3(0,p.y,p.x))
	var patch: MeshInstance3D=a.mesh(st.commit(),at,"dock_wear")
	patch.set_meta("contact_wear",true)
	patch.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
