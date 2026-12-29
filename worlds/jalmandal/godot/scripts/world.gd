extends Node3D
## Runtime loader for Jalmandal — The Water Kingdom (Godot 4.5 Mobile).
## Mirrors preview/app.js: world.json, terrain GLBs, height_core.bin, decks, colliders,
## MultiMesh scatter (incl. broadleaf, shrubs, herbs, daisies, tall grass, hanging vines),
## tilted cliff waterfalls, pooled 8 OmniLight3Ds, animated water wheels, guardian rig, beats 1-8.

const WeatherClass = preload("res://godot/scripts/weather.gd")
const PlayerClass = preload("res://godot/scripts/player.gd")
const SKY_SHADER = preload("res://godot/shaders/sky.gdshader")
const WATER_SHADER = preload("res://godot/shaders/water.gdshader")
const FALL_SHADER = preload("res://godot/shaders/waterfall.gdshader")
const POST_SHADER = preload("res://godot/shaders/post_grade.gdshader")

const WORLD_JSON := "res://assets/world.json"
const HEIGHT_BIN := "res://assets/terrain/height_core.bin"
const MODELS_DIR := "res://assets/models/"
const POOL_LIGHTS := 8
const BEAT_KEYS: Array[String] = ["A", "B", "C", "D", "E", "F", "G", "H"]
const SCATTER_MAP := {
	"mangroves": "mangrove_a",
	"mangroves_b": "mangrove_b",
	"cypress": "cypress",
	"willow": "willow",
	"broadleaf": "broadleaf",
	"reeds": "reed_tuft",
	"lotus_pad": "lotus_pad",
	"lotus_flower": "lotus_flower",
	"fern": "fern",
	"grass": "grass_tuft",
	"shrub": "shrub",
	"shrub_flower": "shrub_flower",
	"herb_clump": "herb_clump",
	"tall_grass": "tall_grass",
	"daisy_patch": "daisy_patch",
	"vines": "vine",
	"spires": "cliff_spire",
	"driftwood": "driftwood",
	"far_trees": "cypress",
}

var world_data: Dictionary = {}
var height_meta: Dictionary = {}
var height_data: PackedFloat32Array = PackedFloat32Array()
var decks: Array = []
var colliders: Array = []
var light_defs: Array = []
var light_pool: Array[OmniLight3D] = []
var wheels: Array = []
var model_cache: Dictionary = {}
var fall_mats: Array[ShaderMaterial] = []

var weather = null
var player: Node3D = null
var sun: DirectionalLight3D = null
var env: Environment = null
var sky_mat: ShaderMaterial = null
var water_mat: ShaderMaterial = null
var post_mat: ShaderMaterial = null
var hud_label: Label = null
var auto_beat := false
var auto_timer := 0.0
var show_perf := false
var sim_time := 0.0
var flash := 0.0
var flash_timer := 0.0
var pool_idx := 0


func _ready() -> void:
	weather = WeatherClass.new()
	_load_world_data()
	_setup_environment()
	_load_terrain()
	_setup_water()
	_load_props()
	_load_scatter()
	_setup_waterfalls()
	_setup_wheels()
	_setup_guardian()
	_setup_light_pool()
	_setup_player()
	_setup_hud()
	_apply_weather(0.016)


func _load_world_data() -> void:
	var raw := FileAccess.get_file_as_string(WORLD_JSON)
	if raw.is_empty():
		push_error("Missing " + WORLD_JSON)
		return
	var parsed = JSON.parse_string(raw)
	if parsed is Dictionary:
		world_data = parsed
		height_meta = world_data.get("height", {})
		decks = world_data.get("decks", [])
		colliders = world_data.get("colliders", [])
		light_defs = world_data.get("lights", [])
	var hf := FileAccess.open(HEIGHT_BIN, FileAccess.READ)
	if hf != null:
		height_data = hf.get_buffer(hf.get_length()).to_float32_array()


func _setup_environment() -> void:
	sky_mat = ShaderMaterial.new()
	sky_mat.shader = SKY_SHADER
	var sky := Sky.new()
	sky.sky_material = sky_mat
	env = Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.fog_enabled = true
	env.fog_density = 0.00195
	env.fog_light_color = Color("#3d536f")
	env.fog_aerial_perspective = 0.45
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 1.24
	env.glow_enabled = true
	env.glow_intensity = 0.28
	env.glow_bloom = 0.12
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)

	sun = DirectionalLight3D.new()
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 135.0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	add_child(sun)


func _load_terrain() -> void:
	for fname in ["terrain_core.glb", "terrain_far.glb"]:
		var path := "res://assets/terrain/" + fname
		var inst := _instantiate_glb(path)
		if inst != null:
			add_child(inst)


func _setup_water() -> void:
	water_mat = ShaderMaterial.new()
	water_mat.shader = WATER_SHADER
	var mesh := PlaneMesh.new()
	mesh.size = Vector2(2600.0, 2600.0)
	mesh.subdivide_width = 48
	mesh.subdivide_depth = 48
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = water_mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var wy := float(world_data.get("water", {}).get("y", 0.0))
	mi.position = Vector3(0.0, wy, -20.0)
	add_child(mi)


func _load_props() -> void:
	var root := Node3D.new()
	root.name = "Props"
	add_child(root)
	for p in world_data.get("props", []):
		var model_name := str(p.get("model", ""))
		var inst := _instantiate_glb(MODELS_DIR + model_name + ".glb")
		if inst == null:
			continue
		var pos: Array = p.get("pos", [0, 0, 0])
		inst.position = Vector3(float(pos[0]), float(pos[1]), float(pos[2]))
		inst.rotation_order = EULER_ORDER_YXZ
		inst.rotation = Vector3(
			float(p.get("rx", 0.0)), float(p.get("ry", 0.0)), float(p.get("rz", 0.0))
		)
		var sc := float(p.get("s", 1.0))
		inst.scale = Vector3(sc, sc, sc)
		root.add_child(inst)


func _load_scatter() -> void:
	var sc_dict: Dictionary = world_data.get("scatter", {})
	var root := Node3D.new()
	root.name = "Scatter"
	add_child(root)
	for key in SCATTER_MAP.keys():
		var items: Array = sc_dict.get(key, [])
		if items.is_empty():
			continue
		var model_name: String = SCATTER_MAP[key]
		var mult := 1.55 if key == "far_trees" else 1.0
		_build_multimesh(root, model_name, items, mult, key)
	var rocks: Array = sc_dict.get("rocks", [])
	for v in range(3):
		var sub: Array = []
		for it in rocks:
			if it.size() >= 6 and int(it[5]) == v:
				sub.append(it)
		if not sub.is_empty():
			_build_multimesh(root, "boulder_" + ["a", "b", "c"][v], sub, 1.0, "rocks")


func _build_multimesh(
	parent: Node3D, model_name: String, items: Array, scale_mul: float, label: String
) -> void:
	var proto := _instantiate_glb(MODELS_DIR + model_name + ".glb")
	if proto == null:
		return
	var meshes: Array[MeshInstance3D] = []
	_collect_meshes(proto, meshes)
	for src in meshes:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = false
		mm.mesh = src.mesh
		mm.instance_count = items.size()
		for i in range(items.size()):
			var it: Array = items[i]
			var s := float(it[3]) * scale_mul if it.size() > 3 else scale_mul
			var ry := float(it[4]) if it.size() > 4 else 0.0
			var basis := Basis.from_euler(Vector3(0.0, ry, 0.0)).scaled(Vector3(s, s, s))
			mm.set_instance_transform(
				i, Transform3D(basis, Vector3(float(it[0]), float(it[1]), float(it[2])))
			)
		var mmi := MultiMeshInstance3D.new()
		mmi.name = label + "_" + model_name
		mmi.multimesh = mm
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parent.add_child(mmi)
	proto.queue_free()


func _collect_meshes(node: Node, out: Array[MeshInstance3D]) -> void:
	if node is MeshInstance3D and node.mesh != null:
		out.append(node)
	for c in node.get_children():
		_collect_meshes(c, out)


func _setup_waterfalls() -> void:
	for f in world_data.get("falls", []):
		var mat := ShaderMaterial.new()
		mat.shader = FALL_SHADER
		mat.set_shader_parameter("turbulence", float(f.get("turb", 1.0)))
		mat.set_shader_parameter("seed", fmod(float(f.get("x", 0.0)) * 0.37, 9.0) + 9.0)
		var q := QuadMesh.new()
		q.size = Vector2(float(f.get("w", 4.0)), float(f.get("h", 8.0)))
		var mi := MeshInstance3D.new()
		mi.mesh = q
		mi.material_override = mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var fall_h := float(f.get("fall_h", f.get("h", 8.0)))
		mi.position = Vector3(
			float(f.get("x", 0.0)), float(f.get("y", 8.0)) - fall_h * 0.5, float(f.get("z", 0.0))
		)
		mi.rotation_order = EULER_ORDER_YXZ
		mi.rotation = Vector3(float(f.get("rx", 0.0)), float(f.get("ry", 0.0)), 0.0)
		add_child(mi)
		fall_mats.append(mat)


func _setup_wheels() -> void:
	for d in world_data.get("wheels", []):
		var inst := _instantiate_glb(MODELS_DIR + "waterwheel.glb")
		if inst == null:
			continue
		var pivot := Node3D.new()
		var pos: Array = d.get("pos", [0, 0, 0])
		pivot.position = Vector3(float(pos[0]), float(pos[1]), float(pos[2]))
		pivot.rotation.y = float(d.get("ry", 0.0))
		var sc := float(d.get("s", 1.0))
		inst.scale = Vector3(sc, sc, sc)
		pivot.add_child(inst)
		add_child(pivot)
		wheels.append({"node": inst, "speed": float(d.get("speed", 0.6))})


func _setup_guardian() -> void:
	var g: Dictionary = world_data.get("guardian", {})
	var inst := _instantiate_glb(MODELS_DIR + "guardian.glb")
	if inst == null:
		return
	var pos: Array = g.get("pos", [-3.3, 8.6, 130.6])
	var sc := float(g.get("scale", 1.0))
	# guardian.glb origin sits at waist/chest (yMin = -0.9988); lift to stand on terrace
	inst.position = Vector3(float(pos[0]), float(pos[1]) + 1.0 * sc, float(pos[2]))
	inst.rotation.y = float(g.get("ry", 0.42))
	inst.scale = Vector3(sc, sc, sc)
	add_child(inst)
	var ap := inst.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if ap != null:
		var anim_name := str(g.get("anim", "Idle_Breathe"))
		if ap.has_animation(anim_name):
			ap.play(anim_name)
		elif ap.get_animation_list().size() > 0:
			ap.play(ap.get_animation_list()[0])


func _setup_light_pool() -> void:
	for _i in range(POOL_LIGHTS):
		var l := OmniLight3D.new()
		l.shadow_enabled = false
		l.omni_attenuation = 1.6
		l.visible = false
		add_child(l)
		light_pool.append(l)


func _setup_player() -> void:
	player = PlayerClass.new()
	player.world_ref = self
	var sp: Dictionary = world_data.get("spawn", {"x": 0.0, "z": 132.6, "yaw": 0.0})
	var sx := float(sp.get("x", 0.0))
	var sz := float(sp.get("z", 132.6))
	player.position = Vector3(sx, surface_y(sx, sz), sz)
	player.yaw = float(sp.get("yaw", 0.0))
	player.rotation.y = player.yaw
	add_child(player)


func _setup_hud() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var rect := ColorRect.new()
	rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	post_mat = ShaderMaterial.new()
	post_mat.shader = POST_SHADER
	rect.material = post_mat
	layer.add_child(rect)
	hud_label = Label.new()
	hud_label.position = Vector2(18.0, 14.0)
	hud_label.add_theme_font_size_override("font_size", 14)
	layer.add_child(hud_label)


func _instantiate_glb(path: String) -> Node3D:
	if model_cache.has(path):
		var cached: PackedScene = model_cache[path]
		return cached.instantiate() as Node3D if cached != null else null
	if not ResourceLoader.exists(path):
		return null
	var res = ResourceLoader.load(path)
	if res is PackedScene:
		model_cache[path] = res
		return (res as PackedScene).instantiate() as Node3D
	return null


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		var kc: int = event.keycode
		if kc >= KEY_1 and kc <= KEY_8:
			auto_beat = false
			weather.set_beat(BEAT_KEYS[kc - KEY_1])
		elif kc == KEY_0:
			auto_beat = not auto_beat
			auto_timer = 0.0
		elif kc == KEY_M:
			var pools: Array = world_data.get("memory_pools", [])
			if not pools.is_empty() and player != null:
				pool_idx = (pool_idx + 1) % pools.size()
				var mp: Dictionary = pools[pool_idx]
				player.position = Vector3(float(mp["x"]), float(mp["y"]), float(mp["z"]))
				weather.set_beat(str(mp.get("beat", "A")))
		elif kc == KEY_F3:
			show_perf = not show_perf


func _process(delta: float) -> void:
	sim_time += delta
	if auto_beat:
		auto_timer += delta
		if auto_timer >= 14.0:
			auto_timer = 0.0
			var idx := (BEAT_KEYS.find(weather.key) + 1) % BEAT_KEYS.size()
			weather.set_beat(BEAT_KEYS[idx])
	weather.step(delta)
	_apply_weather(delta)
	var cur: Dictionary = weather.current
	var wind_node := get_node_or_null("/root/Wind")
	if wind_node != null:
		wind_node.set_weather(float(cur["wind"]), float(cur["gust"]))
	for w in wheels:
		(w["node"] as Node3D).rotation.z -= float(w["speed"]) * delta * float(cur["wind"])
	_update_light_pool()
	if hud_label != null:
		var txt := "CHHAYA · JALMANDAL | %s | Keys 1-8 beats · 0 auto · F lamp" % str(cur["name"])
		if show_perf:
			txt += (
				" | FPS %d | Draw %d"
				% [
					Engine.get_frames_per_second(),
					Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
				]
			)
		hud_label.text = txt


func _apply_weather(delta: float) -> void:
	var cur: Dictionary = weather.current
	var el := deg_to_rad(float(cur["sun_el"]))
	var az := deg_to_rad(float(cur["sun_az"]))
	var to_sun := Vector3(sin(az) * cos(el), sin(el), -cos(az) * cos(el)).normalized()
	sun.light_color = cur["sun_color"]
	sun.light_energy = float(cur["sun_energy"]) * 0.55
	sun.look_at_from_position(to_sun * 180.0, Vector3.ZERO, Vector3.UP)
	env.fog_light_color = cur["fog_color"]
	env.fog_density = float(cur["fog_density"])
	env.ambient_light_energy = float(cur["hemi_energy"]) * 1.15
	flash = maxf(0.0, flash - delta * 2.4)
	if float(cur["lightning"]) > 0.2:
		flash_timer -= delta
		if flash_timer <= 0.0 and randf() < delta * 0.5:
			flash = 1.0
			flash_timer = 0.22
	sky_mat.set_shader_parameter("sky_top", cur["sky_top"])
	sky_mat.set_shader_parameter("sky_hor", cur["sky_hor"])
	sky_mat.set_shader_parameter("fog_color", cur["fog_color"])
	sky_mat.set_shader_parameter("sun_dir", to_sun)
	sky_mat.set_shader_parameter("sun_color", cur["sun_color"])
	sky_mat.set_shader_parameter("sun_intensity", minf(1.0, float(cur["sun_energy"]) / 2.2))
	sky_mat.set_shader_parameter("stars_amount", float(cur["stars"]))
	sky_mat.set_shader_parameter("flash", flash)
	water_mat.set_shader_parameter("sky_horizon", cur["sky_hor"])
	water_mat.set_shader_parameter("sun_dir", to_sun)
	water_mat.set_shader_parameter("sun_color", cur["sun_color"])
	water_mat.set_shader_parameter("rain_amount", float(cur["rain"]))
	for fm in fall_mats:
		fm.set_shader_parameter("flash", flash)
	post_mat.set_shader_parameter("exposure", float(cur["exposure"]) * 1.08)
	post_mat.set_shader_parameter("saturation", float(cur["sat"]))
	post_mat.set_shader_parameter("contrast", float(cur["contrast"]))
	var t_vec: Vector3 = cur["tint"]
	post_mat.set_shader_parameter("tint", Color(t_vec.x, t_vec.y, t_vec.z))
	post_mat.set_shader_parameter("flash", flash)


func _update_light_pool() -> void:
	if player == null or light_defs.is_empty():
		return
	var ppos := player.global_position
	var ranked: Array = []
	for d in light_defs:
		var lp: Array = d.get("pos", [0, 0, 0])
		var v := Vector3(float(lp[0]), float(lp[1]), float(lp[2]))
		ranked.append({"dist": v.distance_squared_to(ppos), "def": d, "pos": v})
	ranked.sort_custom(func(a, b): return float(a["dist"]) < float(b["dist"]))
	for i in range(POOL_LIGHTS):
		var l := light_pool[i]
		if i >= ranked.size():
			l.visible = false
			continue
		var d: Dictionary = ranked[i]["def"]
		var kind := str(d.get("kind", "lantern"))
		l.visible = true
		l.position = ranked[i]["pos"]
		l.light_color = Color(str(d.get("color", "#ffb36b")))
		l.omni_range = minf(28.0, float(d.get("dist", 14.0)))
		var flick := (
			1.0 + sin(sim_time * 7.2 + float(i) * 1.9) * 0.08 * float(d.get("flicker", 0.5))
		)
		var base_e := float(d.get("intensity", 12.0)) * 0.14
		l.light_energy = base_e * flick * (1.25 if kind == "brazier" else 1.0)


func ground_y(x: float, z: float) -> float:
	if height_data.is_empty() or height_meta.is_empty():
		return 0.0
	var nx := int(height_meta.get("nx", 1))
	var nz := int(height_meta.get("nz", 1))
	var x0 := float(height_meta.get("x0", -1.0))
	var x1 := float(height_meta.get("x1", 1.0))
	var z0 := float(height_meta.get("z0", -1.0))
	var z1 := float(height_meta.get("z1", 1.0))
	var u := clampf((x - x0) / (x1 - x0) * float(nx - 1), 0.0, float(nx) - 1.001)
	var v := clampf((z - z0) / (z1 - z0) * float(nz - 1), 0.0, float(nz) - 1.001)
	var ix := int(floor(u))
	var iz := int(floor(v))
	var fu := u - float(ix)
	var fv := v - float(iz)
	var a := height_data[iz * nx + ix]
	var b := height_data[iz * nx + ix + 1]
	var c := height_data[(iz + 1) * nx + ix]
	var d := height_data[(iz + 1) * nx + ix + 1]
	return lerpf(lerpf(a, b, fu), lerpf(c, d, fu), fv)


func surface_y(x: float, z: float) -> float:
	var best := ground_y(x, z)
	for d in decks:
		var t := str(d.get("t", ""))
		if t == "box":
			var dx := x - float(d["x"])
			var dz := z - float(d["z"])
			if absf(dx) <= float(d["hx"]) and absf(dz) <= float(d["hz"]):
				best = maxf(best, float(d["y"]))
		elif t == "disc":
			var dx2 := x - float(d["x"])
			var dz2 := z - float(d["z"])
			if dx2 * dx2 + dz2 * dz2 <= float(d["r"]) * float(d["r"]):
				best = maxf(best, float(d["y"]))
		elif t == "ramp":
			if absf(x - float(d["x"])) <= float(d["hx"]):
				var z0 := float(d["z0"])
				var z1 := float(d["z1"])
				var lo := minf(z0, z1)
				var hi := maxf(z0, z1)
				if z >= lo and z <= hi:
					var k := clampf((z - z0) / (z1 - z0), 0.0, 1.0)
					best = maxf(best, lerpf(float(d["y0"]), float(d["y1"]), k))
	return best


func can_walk(x: float, z: float, y: float, radius: float) -> bool:
	if surface_y(x, z) < -0.55:
		return false
	for c in colliders:
		if absf(float(c.get("y", y)) - y) > 4.5:
			continue
		if str(c.get("t", "")) == "c":
			var dx := x - float(c["x"])
			var dz := z - float(c["z"])
			var rr := float(c["r"]) + radius
			if dx * dx + dz * dz < rr * rr:
				return false
	return true
