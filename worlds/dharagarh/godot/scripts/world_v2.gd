extends Node3D
## CHHAYA — Dharagarh V2 (1.2 x 1.2 km Cool Temperate Mountain Earth Kingdom)
## Desktop Godot 4.5 Forward+ runtime with:
##   - 6x6 async lazy-loading chunks (chunk_manager.gd) targeting locked 60 FPS
##   - SDFGI, SSAO, SSIL, SSR, Volumetric Fog, AgX, 4096 4-split PSSM shadows
##   - 28 enterable exterior + interior architectures w/ trimesh collisions
##   - Strictly downhill rivers, Shivkund Lake, Eternal Falls & Yajna Falls
##   - Dynamic rain shell + global u_rain_wetness shader response (R toggle)
##   - Cool temperate spatial 3D soundscape (forest, river, waterfall, rain, cave, fire)
##   - Auto-spawned rigged 2K PBR CHHAYA cast + live chunk/elevation HUD + fly-through (C)

const WORLD_JSON := "res://assets/v2/world_v2.json"
const HEIGHT_BIN := "res://assets/v2/height_v2_512.bin"
const ARCH_DIR := "res://assets/v2/arch/"
const WATER_DIR := "res://assets/v2/water/"
const AUDIO_DIR := "res://assets/v2/audio/"
const SHADER_DIR := "res://godot/shaders/"

const ChunkManager := preload("res://godot/scripts/chunk_manager.gd")
const PlayerScript := preload("res://godot/scripts/player.gd")
const FaunaManager := preload("res://godot/scripts/fauna_manager.gd")

const BEATS := [
	{
		"name": "1 — MISTY MORNING",
		"el": 24.0,
		"az": 115.0,
		"sun": Color("#e8e4d8"),
		"sun_e": 2.2,
		"sky_top": Color("#546c88"),
		"sky_hor": Color("#b4c2cc"),
		"fog": Color("#8b9ba6"),
		"vfog": 0.0052,
		"rain": 0.0,
	},
	{
		"name": "2 — SUNBREAK AFTERNOON",
		"el": 34.0,
		"az": 225.0,
		"sun": Color("#ffebd0"),
		"sun_e": 3.4,
		"sky_top": Color("#3e6b9c"),
		"sky_hor": Color("#c8d6df"),
		"fog": Color("#8ea4b5"),
		"vfog": 0.0028,
		"rain": 0.0,
	},
	{
		"name": "3 — COOL RAIN SHOWER",
		"el": 28.0,
		"az": 190.0,
		"sun": Color("#c2ccd4"),
		"sun_e": 1.25,
		"sky_top": Color("#3a4854"),
		"sky_hor": Color("#7c8a92"),
		"fog": Color("#6e7e86"),
		"vfog": 0.0078,
		"rain": 1.0,
	},
	{
		"name": "4 — GOLDEN VALLEY DUSK",
		"el": 11.0,
		"az": 272.0,
		"sun": Color("#ffbe82"),
		"sun_e": 2.5,
		"sky_top": Color("#2d4368"),
		"sky_hor": Color("#d89c72"),
		"fog": Color("#7a7882"),
		"vfog": 0.0046,
		"rain": 0.0,
	},
	{
		"name": "5 — DEEP TEMPLE SANCTUM",
		"el": 18.0,
		"az": 210.0,
		"sun": Color("#c4c8d2"),
		"sun_e": 0.75,
		"sky_top": Color("#1d2634"),
		"sky_hor": Color("#3a4856"),
		"fog": Color("#2b3640"),
		"vfog": 0.0085,
		"rain": 0.0,
	},
	{
		"name": "6 — SACRED NIGHT",
		"el": 32.0,
		"az": 45.0,
		"sun": Color("#8fb0d8"),
		"sun_e": 0.52,
		"sky_top": Color("#0b1220"),
		"sky_hor": Color("#1e2e44"),
		"fog": Color("#162230"),
		"vfog": 0.0055,
		"rain": 0.0,
	},
]

var world_data: Dictionary = {}
var hgrid: PackedFloat32Array
var hres := 512

var env: Environment
var sun: DirectionalLight3D
var sky_mat: ShaderMaterial
var terrain_mat: ShaderMaterial
var water_mat: ShaderMaterial
var waterfall_mat: ShaderMaterial
var foliage_mat: ShaderMaterial
var chunks: Node3D
var fauna: Node3D
var player: Node3D
var cam: Camera3D
var rain_fx: CPUParticles3D
var rain_audio: AudioStreamPlayer
var forest_audio: AudioStreamPlayer
var hud_label: Label
var toast_label: Label

var _clock := 0.0
var _rain_target := 0.25
var _rain_wet := 0.25
var _beat_idx := 0
var _fly := false
var _fly_t := 0.0
var _fly_cam: Camera3D
var _toast_hold := 0.0
var _cur_chunk := "D3"


func _ready() -> void:
	_load_manifest()
	_build_materials()
	_build_environment()
	_build_backdrop()
	_build_water()
	_build_chunks()
	_build_architectures()
	_build_tier_b_hero_props()
	_build_chhaya_cast()
	_build_fauna()
	_build_audio()
	_build_player()
	_build_rain_and_mist()
	_build_hud()
	_apply_beat(0)
	_show_toast("DHARAGARH V4 — 1200×1200 m TEMPERATE KINGDOM")


func _load_manifest() -> void:
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(WORLD_JSON))
	if typeof(parsed) == TYPE_DICTIONARY:
		world_data = parsed as Dictionary
	hres = int(world_data.get("height_res", 512))
	hgrid = FileAccess.get_file_as_bytes(HEIGHT_BIN).to_float32_array()


func ground_at(x: float, z: float) -> float:
	if hgrid.is_empty():
		return 278.0
	var u := clampf((x + 600.0) / 1200.0 * float(hres - 1), 0.0, float(hres) - 1.001)
	var v := clampf((z + 600.0) / 1200.0 * float(hres - 1), 0.0, float(hres) - 1.001)
	var i := int(floor(u))
	var j := int(floor(v))
	var fu := u - float(i)
	var fv := v - float(j)
	var a := hgrid[j * hres + i]
	var b := hgrid[j * hres + i + 1]
	var c := hgrid[(j + 1) * hres + i]
	var d := hgrid[(j + 1) * hres + i + 1]
	return (a * (1.0 - fu) + b * fu) * (1.0 - fv) + (c * (1.0 - fu) + d * fu) * fv


func resolve_collisions(px: float, pz: float, _py: float, _r: float = 0.38) -> Vector2:
	return Vector2(clampf(px, -598.0, 598.0), clampf(pz, -598.0, 598.0))


func _build_materials() -> void:
	terrain_mat = ShaderMaterial.new()
	terrain_mat.shader = load(SHADER_DIR + "temperate_terrain.gdshader") as Shader
	water_mat = ShaderMaterial.new()
	water_mat.shader = load(SHADER_DIR + "temperate_water.gdshader") as Shader
	waterfall_mat = ShaderMaterial.new()
	waterfall_mat.shader = load(SHADER_DIR + "waterfall.gdshader") as Shader
	foliage_mat = ShaderMaterial.new()
	foliage_mat.shader = load(SHADER_DIR + "temperate_foliage.gdshader") as Shader


func _build_environment() -> void:
	sky_mat = ShaderMaterial.new()
	sky_mat.shader = load(SHADER_DIR + "sky.gdshader") as Shader
	var sky := Sky.new()
	sky.sky_material = sky_mat
	sky.radiance_size = Sky.RADIANCE_SIZE_256
	sky.process_mode = Sky.PROCESS_MODE_REALTIME

	env = Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_sky_contribution = 0.78
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_white = 8.0
	env.sdfgi_enabled = true
	env.sdfgi_use_occlusion = true
	env.sdfgi_read_sky_light = true
	env.sdfgi_bounce_feedback = 0.78
	env.sdfgi_energy = 1.2
	env.sdfgi_cascades = 4
	env.ssao_enabled = true
	env.ssao_radius = 1.5
	env.ssao_intensity = 1.85
	env.ssil_enabled = true
	env.ssil_intensity = 1.35
	env.ssr_enabled = true
	env.ssr_max_steps = 128
	env.ssr_fade_in = 0.08
	env.ssr_depth_tolerance = 0.25
	env.volumetric_fog_enabled = true
	env.volumetric_fog_anisotropy = 0.64
	env.volumetric_fog_length = 260.0
	env.glow_enabled = true
	env.glow_intensity = 0.34
	env.glow_hdr_threshold = 1.15
	env.fog_enabled = true
	env.fog_height = 185.0
	env.fog_height_density = 0.0085
	env.fog_aerial_perspective = 0.55
	# Subtle cinematic Color Grading (AgX + cool mountain contrast + lush greens)
	env.adjustment_enabled = true
	env.adjustment_brightness = 1.02
	env.adjustment_contrast = 1.08
	env.adjustment_saturation = 1.12

	var cam_attr := CameraAttributesPractical.new()
	cam_attr.dof_blur_far_enabled = true
	cam_attr.dof_blur_far_distance = 320.0
	cam_attr.dof_blur_far_transition = 280.0
	cam_attr.dof_blur_amount = 0.045

	var we := WorldEnvironment.new()
	we.environment = env
	we.camera_attributes = cam_attr
	add_child(we)

	sun = DirectionalLight3D.new()
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_blend_splits = true
	sun.directional_shadow_max_distance = 240.0
	sun.shadow_bias = 0.025
	sun.shadow_normal_bias = 1.2
	sun.shadow_blur = 2.4
	add_child(sun)
	_build_reflection_probes()
	_build_waterfall_mist_and_embers()


func _build_reflection_probes() -> void:
	# Mirror-sharp reflections on Shivkund Lake & the Stone Bridge river gorge
	var probes := [
		["ShivkundProbe", Vector3(-290.0, 344.0, -370.0), Vector3(190.0, 55.0, 160.0)],
		["GorgeProbe", Vector3(205.0, 206.0, -20.0), Vector3(140.0, 95.0, 220.0)],
		["CourtyardProbe", Vector3(0.0, 286.0, -40.0), Vector3(210.0, 48.0, 170.0)],
	]
	for p in probes:
		var rp := ReflectionProbe.new()
		rp.name = String(p[0])
		rp.position = p[1] as Vector3
		rp.size = p[2] as Vector3
		rp.update_mode = ReflectionProbe.UPDATE_ONCE
		rp.box_projection = true
		rp.enable_shadows = true
		rp.intensity = 1.15
		add_child(rp)


func _build_waterfall_mist_and_embers() -> void:
	# Eternal Falls & Yajna Falls roaring mist plume particles (Reel #9: Particles!)
	var falls := [
		["EternalMist", Vector3(240.0, 248.0, -425.0), 420, 28.0, 18.0],
		["YajnaMist", Vector3(-145.0, 148.0, 326.0), 220, 18.0, 10.0],
	]
	for f in falls:
		var pt := CPUParticles3D.new()
		pt.name = String(f[0])
		pt.position = f[1] as Vector3
		pt.amount = int(f[2])
		pt.lifetime = 3.8
		pt.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
		pt.emission_box_extents = Vector3(float(f[3]), 4.0, float(f[3]) * 0.45)
		pt.direction = Vector3(0.0, 1.0, 0.35)
		pt.spread = 38.0
		pt.initial_velocity_min = 3.5
		pt.initial_velocity_max = 9.0
		pt.gravity = Vector3(0.0, 0.8, 0.0)
		pt.scale_amount_min = 4.5
		pt.scale_amount_max = 11.5
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color(0.86, 0.93, 0.98, 0.24)
		mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
		var quad := QuadMesh.new()
		quad.size = Vector2(1.0, 1.0)
		quad.material = mat
		pt.mesh = quad
		add_child(pt)
	# Warm glowing ember motes rising over key temple braziers & Yajna Kund
	for ep in [
		Vector3(0.0, 281.0, 48.0), Vector3(-225.0, 155.0, 355.0), Vector3(85.0, 372.0, -342.0)
	]:
		var em := CPUParticles3D.new()
		em.position = ep
		em.amount = 48
		em.lifetime = 2.6
		em.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
		em.emission_box_extents = Vector3(6.5, 0.8, 6.5)
		em.direction = Vector3(0.0, 1.0, 0.0)
		em.spread = 22.0
		em.initial_velocity_min = 1.2
		em.initial_velocity_max = 3.4
		em.gravity = Vector3(0.0, 0.35, 0.0)
		var em_mat := StandardMaterial3D.new()
		em_mat.albedo_color = Color(1.0, 0.72, 0.26, 0.9)
		em_mat.emission_enabled = true
		em_mat.emission = Color(1.0, 0.65, 0.20)
		em_mat.emission_energy_multiplier = 3.2
		em_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		em_mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
		var eq := QuadMesh.new()
		eq.size = Vector2(0.18, 0.18)
		eq.material = em_mat
		em.mesh = eq
		add_child(em)


func _load_glb_scene(path: String) -> Node3D:
	if not FileAccess.file_exists(path):
		return null
	var doc := GLTFDocument.new()
	var st := GLTFState.new()
	if doc.append_from_file(path, st) != OK:
		return null
	return doc.generate_scene(st) as Node3D


func _build_backdrop() -> void:
	var bg := _load_glb_scene("res://assets/v2/backdrop_peaks.glb")
	if bg != null:
		add_child(bg)


func _build_water() -> void:
	for fn in ["main_river", "west_tributary", "shivkund_lake", "eternal_falls", "yajna_falls"]:
		var n := _load_glb_scene(WATER_DIR + fn + ".glb")
		if n == null:
			continue
		var is_fall := fn.ends_with("falls")
		for mi in n.find_children("*", "MeshInstance3D", true, false):
			var m := mi as MeshInstance3D
			m.material_override = waterfall_mat if is_fall else water_mat
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(n)


func _build_chunks() -> void:
	chunks = Node3D.new()
	chunks.name = "ChunkStreamer"
	chunks.set_script(ChunkManager)
	add_child(chunks)
	chunks.call("setup", terrain_mat, foliage_mat)


func _build_architectures() -> void:
	var pp := ARCH_DIR + "placements.json"
	if not FileAccess.file_exists(pp):
		return
	var arr: Variant = JSON.parse_string(FileAccess.get_file_as_string(pp))
	if typeof(arr) != TYPE_ARRAY:
		return
	var arch_sh := load(SHADER_DIR + "temperate_arch_pbr.gdshader") as Shader
	var cache: Dictionary = {}
	for it_v in arr as Array:
		var it: Dictionary = it_v as Dictionary
		var mdl := String(it["model"])
		if not cache.has(mdl):
			# Auto hot-swap Tier B sculpted 2K PBR when available from Kaggle T4.
			var tier_b_path := "res://assets/v2/arch_tierb/" + mdl + ".glb"
			var load_path := ARCH_DIR + mdl + ".glb"
			var is_tier_b := FileAccess.file_exists(tier_b_path)
			if is_tier_b:
				load_path = tier_b_path
			var loaded := _load_glb_scene(load_path)
			if loaded != null and not is_tier_b and arch_sh != null:
				_apply_arch_pbr(loaded, arch_sh)
			cache[mdl] = loaded
		var src := cache[mdl] as Node3D
		if src == null:
			continue
		var o := src.duplicate() as Node3D
		var p: Array = it["pos"] as Array
		o.position = Vector3(float(p[0]), float(p[1]), float(p[2]))
		o.rotation.y = float(it.get("ry", 0.0))
		add_child(o)
		for mi in o.find_children("*", "MeshInstance3D", true, false):
			var m := mi as MeshInstance3D
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			if m.mesh != null:
				m.create_trimesh_collision()


func _apply_arch_pbr(root: Node3D, sh: Shader) -> void:
	for mi in root.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		if m.mesh == null:
			continue
		for s in range(m.mesh.get_surface_count()):
			var base := m.mesh.surface_get_material(s) as StandardMaterial3D
			if base == null or base.emission_enabled:
				continue
			if base.albedo_color.a < 0.96:
				continue
			var sm := ShaderMaterial.new()
			sm.shader = sh
			sm.set_shader_parameter("u_base_color", base.albedo_color)
			sm.set_shader_parameter("u_roughness", base.roughness)
			sm.set_shader_parameter("u_metallic", base.metallic)
			sm.set_shader_parameter("u_rain_wetness", _rain_wet)
			m.set_surface_override_material(s, sm)


func _build_tier_b_hero_props() -> void:
	# Sculpted 2K PBR Hunyuan3D-2 hero accents from Tier B (assets/v2/arch_tierb/).
	# Placed beside/around landmarks so engineered enterable interiors stay intact.
	var placements := [
		["mossy_headless_guardian", -10.0, 56.0, 4.8, 0.25],
		["mossy_headless_guardian", 10.0, 56.0, 4.8, -0.25],
		["mossy_headless_guardian", 374.0, 42.0, 5.4, -0.7],
		["mossy_headless_guardian", 74.0, -346.0, 5.2, 0.2],
		["temple_dome_tower", 112.0, -365.0, 14.0, 0.4],
		["temple_dome_tower", -18.0, -118.0, 12.5, -0.3],
		["layered_cliff_buttress", 224.0, -408.0, 26.0, 0.15],
		["layered_cliff_buttress", 268.0, -412.0, 28.0, -0.35],
		["layered_cliff_buttress", 184.0, -28.0, 22.0, 1.45],
		["layered_cliff_buttress", 228.0, -14.0, 22.0, -1.65],
	]
	var cache: Dictionary = {}
	for it in placements:
		var slug := String(it[0])
		var path := "res://assets/v2/arch_tierb/" + slug + ".glb"
		if not cache.has(slug):
			cache[slug] = _load_glb_scene(path) if FileAccess.file_exists(path) else null
		var src := cache[slug] as Node3D
		if src == null:
			continue
		var o := src.duplicate() as Node3D
		var target_h := float(it[3])
		var min_y := INF
		var max_y := -INF
		for mi in o.find_children("*", "MeshInstance3D", true, false):
			var m := mi as MeshInstance3D
			if m.mesh == null:
				continue
			var ab := m.mesh.get_aabb()
			min_y = minf(min_y, ab.position.y)
			max_y = maxf(max_y, ab.position.y + ab.size.y)
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		var raw_h := maxf(max_y - min_y, 0.001)
		var sc := target_h / raw_h
		var x := float(it[1])
		var z := float(it[2])
		o.scale = Vector3.ONE * sc
		o.position = Vector3(x, ground_at(x, z) - min_y * sc - 0.15, z)
		o.rotation.y = float(it[4])
		add_child(o)


func _build_chhaya_cast() -> void:
	var cast := [
		[
			"res://assets/characters/guardians/dharagarh_guardian.glb",
			380.0,
			35.0,
			1.5,
			"Idle_Breathe"
		],
		["res://assets/characters/npcs/gatekeeper_npc.glb", 6.0, 62.0, 1.0, "Idle_Breathe"],
		["res://assets/characters/npcs/archivist_npc.glb", -8.0, -74.0, 1.0, "Talk_Gesture"],
		["res://assets/characters/npcs/mother_npc.glb", 152.0, 268.0, 1.0, "Idle_Breathe"],
		["res://assets/characters/heroes/arin.glb", -4.0, 86.0, 1.0, "Idle_Breathe"],
		["res://assets/characters/heroes/maya.glb", 4.0, 88.0, 1.0, "Look_Around"],
		["res://assets/characters/heroes/devan.glb", -24.0, -64.0, 1.0, "Inspect_Artifact"],
	]
	for item in cast:
		var path := String(item[0])
		var node := _load_glb_scene(path)
		if node == null:
			continue
		var x := float(item[1])
		var z := float(item[2])
		node.position = Vector3(x, ground_at(x, z), z)
		node.scale = Vector3.ONE * float(item[3])
		add_child(node)
		for ch in node.find_children("*", "AnimationPlayer", true, false):
			var ap := ch as AnimationPlayer
			var clip := String(item[4])
			if ap.has_animation(clip):
				ap.play(clip)
				break


func _build_fauna() -> void:
	var fm := FaunaManager.new()
	fm.name = "FaunaManager"
	add_child(fm)
	fauna = fm
	fm.call("setup", "res://assets/v2/fauna_manifest.json", Callable(self, "ground_at"))


func _build_audio() -> void:
	forest_audio = _make_loop_player(AUDIO_DIR + "amb_temperate_forest.wav", -11.0)
	if forest_audio != null:
		add_child(forest_audio)
	rain_audio = _make_loop_player(AUDIO_DIR + "amb_rain_gentle.wav", -40.0)
	if rain_audio != null:
		add_child(rain_audio)
	for em_v in world_data.get("audio_emitters", []):
		var em: Dictionary = em_v as Dictionary
		var p: Array = em["pos"] as Array
		var stream := load(AUDIO_DIR + String(em["file"])) as AudioStream
		if stream == null:
			continue
		var a := AudioStreamPlayer3D.new()
		a.stream = stream
		a.position = Vector3(float(p[0]), float(p[1]), float(p[2]))
		a.max_distance = float(em.get("dist", 140.0))
		a.volume_db = linear_to_db(maxf(float(em.get("vol", 0.6)), 0.05))
		a.autoplay = true
		add_child(a)


func _make_loop_player(path: String, db: float) -> AudioStreamPlayer:
	var stream := load(path) as AudioStream
	if stream == null:
		return null
	var p := AudioStreamPlayer.new()
	p.stream = stream
	p.volume_db = db
	p.autoplay = true
	return p


func _build_player() -> void:
	var sp: Array = world_data.get("spawn", [0.0, 280.0, 96.0]) as Array
	player = Node3D.new()
	player.name = "Player"
	player.set_script(PlayerScript)
	player.set("world", self)
	cam = Camera3D.new()
	cam.fov = 68.0
	cam.near = 0.15
	cam.far = 3200.0
	cam.current = true
	player.add_child(cam)
	add_child(player)
	player.call("setup", cam, Vector3(float(sp[0]), float(sp[1]), float(sp[2])), 0.0)


func _build_rain_and_mist() -> void:
	rain_fx = CPUParticles3D.new()
	rain_fx.amount = 420
	rain_fx.lifetime = 0.9
	rain_fx.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	rain_fx.emission_box_extents = Vector3(26.0, 2.0, 26.0)
	rain_fx.direction = Vector3(0.08, -1.0, 0.05)
	rain_fx.gravity = Vector3(0.0, -24.0, 0.0)
	rain_fx.initial_velocity_min = 16.0
	rain_fx.initial_velocity_max = 22.0
	rain_fx.emitting = false
	var rq := BoxMesh.new()
	rq.size = Vector3(0.025, 0.95, 0.025)
	var rm := StandardMaterial3D.new()
	rm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	rm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	rm.albedo_color = Color(0.78, 0.88, 0.96, 0.42)
	rq.material = rm
	rain_fx.mesh = rq
	rain_fx.position = Vector3(0.0, 14.0, 0.0)
	cam.add_child(rain_fx)


func _build_hud() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 12
	hud_label = Label.new()
	hud_label.position = Vector2(20, 16)
	hud_label.add_theme_font_size_override("font_size", 16)
	hud_label.add_theme_color_override("font_color", Color(0.92, 0.95, 0.92))
	hud_label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.75))
	layer.add_child(hud_label)
	toast_label = Label.new()
	toast_label.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	toast_label.offset_top = 48.0
	toast_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	toast_label.add_theme_font_size_override("font_size", 26)
	toast_label.add_theme_color_override("font_color", Color(0.96, 0.90, 0.74))
	toast_label.modulate.a = 0.0
	layer.add_child(toast_label)
	add_child(layer)


func _show_toast(msg: String) -> void:
	if toast_label == null:
		return
	toast_label.text = msg
	_toast_hold = 3.5


func _apply_beat(idx: int) -> void:
	_beat_idx = clampi(idx, 0, BEATS.size() - 1)
	var b: Dictionary = BEATS[_beat_idx] as Dictionary
	var el := deg_to_rad(float(b["el"]))
	var az := deg_to_rad(float(b["az"]))
	var to_sun := Vector3(sin(az) * cos(el), sin(el), -cos(az) * cos(el))
	sun.light_color = b["sun"] as Color
	sun.light_energy = float(b["sun_e"])
	sun.look_at_from_position(to_sun * 400.0, Vector3.ZERO, Vector3.UP)
	env.fog_light_color = b["fog"] as Color
	env.volumetric_fog_density = float(b["vfog"])
	sky_mat.set_shader_parameter("top", b["sky_top"])
	sky_mat.set_shader_parameter("hor", b["sky_hor"])
	sky_mat.set_shader_parameter("fog_c", b["fog"])
	sky_mat.set_shader_parameter("sun_dir", to_sun)
	_rain_target = float(b["rain"])
	if fauna != null:
		fauna.call("set_environment_state", _rain_target > 0.5, _beat_idx >= 5)
	_show_toast(String(b["name"]))


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey:
		var k := event as InputEventKey
		if not k.pressed or k.echo:
			return
		if k.keycode >= KEY_1 and k.keycode <= KEY_6:
			_apply_beat(k.keycode - KEY_1)
		elif k.keycode == KEY_R:
			_rain_target = 0.0 if _rain_target > 0.5 else 1.0
			if fauna != null:
				fauna.call("set_environment_state", _rain_target > 0.5, _beat_idx >= 5)
			_show_toast("RAIN ON" if _rain_target > 0.5 else "RAIN OFF")
		elif k.keycode == KEY_C:
			_fly = not _fly
			_fly_t = 0.0
			if _fly_cam == null:
				_fly_cam = Camera3D.new()
				_fly_cam.fov = 62.0
				_fly_cam.far = 3200.0
				add_child(_fly_cam)
			_fly_cam.current = _fly
			cam.current = not _fly


func _process(delta: float) -> void:
	_clock += delta
	_rain_wet = lerpf(_rain_wet, _rain_target, minf(1.0, delta * 0.45))
	rain_fx.emitting = _rain_target > 0.2
	if rain_audio != null:
		rain_audio.volume_db = lerpf(-40.0, -9.0, _rain_wet)
	terrain_mat.set_shader_parameter("u_rain_wetness", _rain_wet)
	terrain_mat.set_shader_parameter("u_time", _clock)
	water_mat.set_shader_parameter("u_time", _clock)
	water_mat.set_shader_parameter("u_rain_wetness", _rain_wet)
	waterfall_mat.set_shader_parameter("u_time", _clock)
	foliage_mat.set_shader_parameter("u_time", _clock)
	foliage_mat.set_shader_parameter("u_rain_wetness", _rain_wet)

	if _fly and _fly_cam != null:
		_fly_t += delta * 0.055
		var pts := [
			Vector3(0, 325, 130),
			Vector3(85, 415, -260),
			Vector3(240, 330, -340),
			Vector3(165, 268, 40),
			Vector3(380, 295, 115),
			Vector3(165, 195, 360),
			Vector3(-225, 200, 425),
			Vector3(-410, 365, -20),
			Vector3(-290, 385, -260),
		]
		var look := [
			Vector3(0, 282, -40),
			Vector3(85, 372, -360),
			Vector3(240, 310, -455),
			Vector3(205, 240, -20),
			Vector3(380, 258, 35),
			Vector3(165, 160, 285),
			Vector3(-225, 158, 355),
			Vector3(-410, 325, -85),
			Vector3(-290, 340, -370),
		]
		var u := fmod(_fly_t, float(pts.size()))
		var i0 := int(floor(u)) % pts.size()
		var i1 := (i0 + 1) % pts.size()
		var fr := u - floor(u)
		_fly_cam.position = (pts[i0] as Vector3).lerp(pts[i1] as Vector3, fr)
		_fly_cam.look_at((look[i0] as Vector3).lerp(look[i1] as Vector3, fr), Vector3.UP)

	var active_pos := (
		_fly_cam.global_position if (_fly and _fly_cam != null) else player.global_position
	)
	_cur_chunk = String(chunks.call("update_around", active_pos))
	if hud_label != null:
		hud_label.text = (
			"DHARAGARH V2  |  Chunk %s  |  Elev %.0fm  |  %d FPS  |  [1-6] Weather  [R] Rain  [C] Tour"
			% [_cur_chunk, ground_at(active_pos.x, active_pos.z), Engine.get_frames_per_second()]
		)
	if toast_label != null:
		if _toast_hold > 0.0:
			_toast_hold -= delta
			toast_label.modulate.a = lerpf(toast_label.modulate.a, 1.0, minf(1.0, delta * 4.0))
		else:
			toast_label.modulate.a = lerpf(toast_label.modulate.a, 0.0, minf(1.0, delta * 2.0))
