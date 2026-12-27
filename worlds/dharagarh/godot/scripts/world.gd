extends Node3D
## Dharagarh (Earth kingdom) — World 0 runtime for Desktop Godot 4.5 Forward+.
## Features: SDFGI, Volumetric Fog, SSAO, SSIL, SSR, AgX, 4096 4-split shadows,
## ReflectionProbes, mossy prop weathering, waterfall gorge + mist, Archive god-rays,
## flapping circling birds, rigged Chhaya cast auto-loader, HUD zone toast, fly-through (C).
##
## Debug keys: 1..6 force beats A..F, 0 returns to zone-driven beats, C toggles fly-through, F3 perf.

const WORLD_JSON := "res://assets/world.json"
const HEIGHT_BIN := "res://assets/terrain/height_core.bin"
const TEX_DIR := "res://assets/textures/"
const GROUND_TEX_DIR := "res://assets/textures/ground/"
const MODELS_DIR := "res://assets/models/"
const TERRAIN_DIR := "res://assets/terrain/"
const SHADER_DIR := "res://godot/shaders/"

const WeatherSystem := preload("res://godot/scripts/weather.gd")
const PlayerScript := preload("res://godot/scripts/player.gd")

const MAX_LIGHTS := 8
const LIGHT_RANGE := 70.0
const BEAT_KEYS := ["A", "B", "C", "D", "E", "F"]

## Contact-shadow blob radii (world metres) keyed by model name — a cheap baked-AO
## substitute for SSAO on Mobile.
const BLOB_R := {
	"brazier": 1.05,
	"pots": 0.95,
	"stele": 1.15,
	"pedestal": 1.85,
	"well": 2.5,
	"pillar_ruin": 1.45,
	"ruin_arch": 2.5,
	"khejri": 2.6,
	"acacia_b": 2.4,
	"banyan": 5.2,
	"snag": 1.5,
	"door_frame": 2.0,
	"stair_ruin": 2.6,
	"shrine": 2.4,
	"stall_red": 3.0,
	"stall_ochre": 3.0,
	"stall_indigo": 3.0,
}
## Foliage-card materials that get the wind + alpha-scissor shader: [wind_amp, wind_freq].
const FOLIAGE_CARDS := {
	"leaf_acacia": [0.16, 1.5],
	"leaf_banyan": [0.14, 1.2],
	"shrub_card": [0.10, 1.9],
	"grass_card": [0.30, 2.2],
}
## Emissive materials whose energy is restrained for AgX (prevents white blowout on steles).
const GLOW := {"glyph_glow": 0.95, "orb_glow": 1.65, "rune_teal": 1.15, "coal": 1.85}
## Sandstone architectural props that receive Phase 3 world-space moss + base grime weathering.
const WEATHERED_PROPS := [
	"gate",
	"ruin_arch",
	"shrine",
	"archive",
	"wall",
	"court_wall",
	"house_w",
	"shelter_e",
	"pillar_ruin",
	"pedestal",
	"stair_ruin",
	"door_frame",
	"well",
	"altar_path",
	"stele",
]
## Scatter tints: [min rgb, max rgb, variation]. Mirrors the tintOf() calls in preview/app.js.
const SCATTER_TINT := {
	"grass": [Vector3(0.70, 0.74, 0.60), Vector3(0.98, 0.90, 0.74), 0.08],
	"shrub": [Vector3(0.70, 0.78, 0.62), Vector3(1.06, 0.98, 0.76), 0.07],
	"rock": [Vector3(0.82, 0.80, 0.76), Vector3(1.12, 1.06, 0.96), 0.06],
	"pebbles": [Vector3(0.62, 0.58, 0.52), Vector3(1.02, 0.94, 0.84), 0.05],
}

var world: Dictionary = {}
var hm: Dictionary = {}
var colliders: Array = []

var weather: RefCounted
var player: Node3D
var cam: Camera3D
var sun: DirectionalLight3D
var rim_light: OmniLight3D
var env: Environment
var sky_mat: ShaderMaterial
var water_mat: ShaderMaterial
var post_mat: ShaderMaterial
var blob_mat: StandardMaterial3D
var blob_mesh: QuadMesh
var dust_mat: StandardMaterial3D
var leaf_mat: StandardMaterial3D

var world_env: WorldEnvironment
var terrain_mats: Array[ShaderMaterial] = []
var foliage_mats: Array[ShaderMaterial] = []
var waterfall_mats: Array[ShaderMaterial] = []
var bird_nodes: Array[Node3D] = []

var lights: Array = []
var light_pool: Array[OmniLight3D] = []

var dust_particles: CPUParticles3D
var leaf_particles: CPUParticles3D

var _scene_cache: Dictionary = {}
var _mat_cache: Dictionary = {}
var _soft_tex: GradientTexture2D
var _clock := 0.0
var _zone_timer := 0.0
var _auto_beat := "A"
var _manual_beat := false
var _toast_label: Label
var _toast_alpha := 0.0
var _toast_hold := 0.0
var _last_zone_name := ""
var _flythrough := false
var _fly_t := 0.0
var _fly_cam: Camera3D


func _ready() -> void:
	_load_world()
	_soft_tex = _make_soft_texture()
	_build_environment()
	_build_terrain()
	_build_water()
	_build_waterfall_gorge()
	_build_props()
	_build_scatter()
	_build_lights()
	_build_archive_godrays()
	_build_birds()
	_build_reflection_probes()
	_build_chhaya_cast()
	_build_player()
	_build_hud()
	_build_particles()
	_build_post()
	weather = WeatherSystem.new()
	_auto_beat = _beat_for_position(
		float(world.get("spawn", {}).get("x", 0.0)), float(world.get("spawn", {}).get("z", 162.0))
	)
	weather.set_state(_auto_beat, true)
	_apply_state(weather.current)


# ================================================================== data
func _load_world() -> void:
	var txt := FileAccess.get_file_as_string(WORLD_JSON)
	var parsed: Variant = JSON.parse_string(txt)
	if typeof(parsed) != TYPE_DICTIONARY:
		push_error("Dharagarh: cannot parse " + WORLD_JSON)
		return
	world = parsed as Dictionary
	colliders = world.get("colliders", []) as Array
	var hcfg: Dictionary = world.get("height", {}) as Dictionary
	var bytes := FileAccess.get_file_as_bytes(HEIGHT_BIN)
	var data := bytes.to_float32_array()
	hm = {
		"nx": int(hcfg.get("nx", 201)),
		"nz": int(hcfg.get("nz", 191)),
		"x0": float(hcfg.get("x0", -200.0)),
		"x1": float(hcfg.get("x1", 200.0)),
		"z0": float(hcfg.get("z0", -200.0)),
		"z1": float(hcfg.get("z1", 180.0)),
		"data": data,
	}


## Bilinear sample of the baked 1 m height grid (same field as preview groundAt()).
func ground_at(x: float, z: float) -> float:
	if hm.is_empty():
		return 2.2
	var nx: int = int(hm["nx"])
	var nz: int = int(hm["nz"])
	var u: float = (x - float(hm["x0"])) / (float(hm["x1"]) - float(hm["x0"])) * float(nx - 1)
	var v: float = (z - float(hm["z0"])) / (float(hm["z1"]) - float(hm["z0"])) * float(nz - 1)
	u = clampf(u, 0.0, float(nx) - 1.001)
	v = clampf(v, 0.0, float(nz) - 1.001)
	var i := int(floor(u))
	var j := int(floor(v))
	var fu := u - float(i)
	var fv := v - float(j)
	var data: PackedFloat32Array = hm["data"]
	var a := data[j * nx + i]
	var b := data[j * nx + i + 1]
	var c := data[(j + 1) * nx + i]
	var d := data[(j + 1) * nx + i + 1]
	return (a * (1.0 - fu) + b * fu) * (1.0 - fv) + (c * (1.0 - fu) + d * fu) * fv


## Circle/box collider resolution in the XZ plane (same maths as resolveCollisions()
## in preview/app.js).
func resolve_collisions(px: float, pz: float, py: float, radius: float = 0.38) -> Vector2:
	var p := Vector2(px, pz)
	for _it in 2:
		for c_v in colliders:
			var c: Dictionary = c_v as Dictionary
			if absf(float(c.get("y", 0.0)) - py) > 4.5:
				continue
			if String(c.get("t", "c")) == "c":
				var dx: float = p.x - float(c["x"])
				var dz: float = p.y - float(c["z"])
				var rr: float = float(c["r"]) + radius
				var d2: float = dx * dx + dz * dz
				if d2 < rr * rr and d2 > 0.000001:
					var d: float = sqrt(d2)
					p = Vector2(float(c["x"]) + dx / d * rr, float(c["z"]) + dz / d * rr)
			else:
				var ry: float = float(c.get("ry", 0.0))
				var cs: float = cos(ry)
				var sn: float = sin(ry)
				var ox: float = p.x - float(c["x"])
				var oz: float = p.y - float(c["z"])
				var lx: float = ox * cs - oz * sn
				var lz: float = ox * sn + oz * cs
				var hx: float = float(c["hx"])
				var hz: float = float(c["hz"])
				var qx: float = clampf(lx, -hx, hx)
				var qz: float = clampf(lz, -hz, hz)
				var ddx: float = lx - qx
				var ddz: float = lz - qz
				var dd2: float = ddx * ddx + ddz * ddz
				if dd2 < radius * radius:
					var nlx: float = lx
					var nlz: float = lz
					if dd2 > 0.000001:
						var dd: float = sqrt(dd2)
						nlx = qx + ddx / dd * radius
						nlz = qz + ddz / dd * radius
					elif absf(lx) - hx > absf(lz) - hz:
						nlx = signf(lx if absf(lx) > 0.0001 else 1.0) * (hx + radius)
					else:
						nlz = signf(lz if absf(lz) > 0.0001 else 1.0) * (hz + radius)
					# local -> world (inverse of the world -> local rotation above)
					p = Vector2(
						float(c["x"]) + nlx * cs + nlz * sn, float(c["z"]) - nlx * sn + nlz * cs
					)
	return p


func _beat_for_position(x: float, z: float) -> String:
	var best := "A"
	var best_d := 1.0e9
	for z_v in world.get("zones", []):
		var zn: Dictionary = z_v as Dictionary
		var d: float = Vector2(x - float(zn["x"]), z - float(zn["z"])).length() - float(zn["r"])
		if d < best_d:
			best_d = d
			best = String(zn.get("beat", "A"))
	return best


# ================================================================== helpers
func _load_glb(path: String) -> Node3D:
	if _scene_cache.has(path):
		return _scene_cache[path] as Node3D
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	var err: int = doc.append_from_file(path, state)
	if err != OK:
		push_error("Dharagarh: GLB load failed %s (%d)" % [path, err])
		var empty := Node3D.new()
		_scene_cache[path] = empty
		return empty
	var scene := doc.generate_scene(state) as Node3D
	_scene_cache[path] = scene
	return scene


func _meshes_in(node: Node) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	if node is MeshInstance3D:
		out.append(node as MeshInstance3D)
	for ch in node.get_children():
		out.append_array(_meshes_in(ch))
	return out


func _hash1(i: float) -> float:
	var s: float = sin(i * 127.1 + 311.7) * 43758.5453
	return s - floor(s)


func _make_soft_texture() -> GradientTexture2D:
	var g := Gradient.new()
	g.set_color(0, Color(1.0, 1.0, 1.0, 1.0))
	g.set_color(1, Color(1.0, 1.0, 1.0, 0.0))
	g.add_point(0.45, Color(1.0, 1.0, 1.0, 0.42))
	var t := GradientTexture2D.new()
	t.gradient = g
	t.width = 64
	t.height = 64
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(1.0, 0.5)
	return t


# ================================================================== environment / sun
func _build_environment() -> void:
	sky_mat = ShaderMaterial.new()
	sky_mat.shader = load(SHADER_DIR + "sky.gdshader") as Shader
	var sky := Sky.new()
	sky.sky_material = sky_mat
	sky.radiance_size = Sky.RADIANCE_SIZE_128
	sky.process_mode = Sky.PROCESS_MODE_REALTIME

	env = Environment.new()
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_sky_contribution = 0.72
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_white = 8.0
	env.tonemap_exposure = 1.0
	# Desktop Forward+ GI / Occlusion / Reflections / Volumetrics
	env.sdfgi_enabled = true
	env.sdfgi_use_occlusion = true
	env.sdfgi_read_sky_light = true
	env.sdfgi_bounce_feedback = 0.65
	env.sdfgi_cascades = 4
	env.sdfgi_min_cell_size = 0.4
	env.sdfgi_energy = 1.1
	env.ssao_enabled = true
	env.ssao_radius = 1.25
	env.ssao_intensity = 1.8
	env.ssao_power = 1.5
	env.ssil_enabled = true
	env.ssil_radius = 4.5
	env.ssil_intensity = 0.85
	env.ssr_enabled = true
	env.ssr_max_steps = 48
	env.ssr_fade_in = 0.15
	env.ssr_fade_out = 2.0
	env.volumetric_fog_enabled = true
	env.volumetric_fog_density = 0.0045
	env.volumetric_fog_anisotropy = 0.62
	env.volumetric_fog_length = 220.0
	env.volumetric_fog_detail_spread = 2.0
	env.volumetric_fog_ambient_inject = 0.45
	env.volumetric_fog_sky_affect = 0.25
	env.glow_enabled = true
	env.glow_intensity = 0.36
	env.glow_strength = 0.90
	env.glow_bloom = 0.04
	env.glow_hdr_threshold = 1.15
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT
	env.fog_enabled = true
	env.fog_sky_affect = 0.0
	env.fog_sun_scatter = 0.24
	env.fog_aerial_perspective = 0.48
	env.fog_height = 2.5
	env.fog_height_density = 0.018
	env.adjustment_enabled = true
	env.adjustment_brightness = 1.0
	env.adjustment_contrast = 1.04
	env.adjustment_saturation = 1.04

	world_env = WorldEnvironment.new()
	world_env.environment = env
	add_child(world_env)

	sun = DirectionalLight3D.new()
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 180.0
	sun.directional_shadow_split_1 = 0.10
	sun.directional_shadow_split_2 = 0.24
	sun.directional_shadow_split_3 = 0.50
	sun.directional_shadow_blend_splits = true
	sun.directional_shadow_fade_start = 0.85
	sun.shadow_bias = 0.03
	sun.shadow_normal_bias = 1.1
	sun.shadow_blur = 1.4
	sun.light_angular_distance = 0.55
	sun.light_color = Color("#ffe2c2")
	sun.light_energy = 3.2
	add_child(sun)

	# subtle warm rim/back light behind the statue so its dark silhouette separates from
	# the shadowed shrine pillars
	rim_light = OmniLight3D.new()
	rim_light.position = Vector3(0.0, 7.6, -42.8)
	rim_light.light_color = Color("#ffd6a6")
	rim_light.omni_range = 13.0
	rim_light.omni_attenuation = 2.0
	rim_light.light_energy = 3.2
	rim_light.shadow_enabled = false
	add_child(rim_light)


# ================================================================== terrain / water
func _build_terrain() -> void:
	var specs := [["terrain_core", 0.0, 1.0, 1.0], ["terrain_far", 1.0, 0.55, 0.6]]
	for sp in specs:
		var name := String(sp[0])
		var is_far := float(sp[1])
		var node := _load_glb(TERRAIN_DIR + name + ".glb").duplicate() as Node3D
		add_child(node)
		var mat := _terrain_material(name, is_far, float(sp[2]), float(sp[3]))
		terrain_mats.append(mat)
		for mi in _meshes_in(node):
			mi.material_override = mat
			mi.cast_shadow = (
				GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				if is_far > 0.5
				else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			)
			mi.gi_mode = GeometryInstance3D.GI_MODE_STATIC
			mi.lod_bias = 1.0


func _terrain_material(
	name: String, is_far: float, detail_amt: float, normal_depth: float
) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load(SHADER_DIR + "terrain.gdshader") as Shader
	m.set_shader_parameter("albedo_tex", load(TERRAIN_DIR + name + "_albedo.jpg"))
	m.set_shader_parameter("normal_tex", load(TERRAIN_DIR + name + "_normal.jpg"))
	m.set_shader_parameter("orm_tex", load(TERRAIN_DIR + name + "_orm.jpg"))
	m.set_shader_parameter("detail_albedo", load(GROUND_TEX_DIR + "grain_albedo.jpg"))
	m.set_shader_parameter("detail_normal", load(GROUND_TEX_DIR + "grain_normal.jpg"))
	m.set_shader_parameter("detail_height", load(GROUND_TEX_DIR + "grain_height.jpg"))
	m.set_shader_parameter("is_far", is_far)
	m.set_shader_parameter("detail_amt", detail_amt)
	m.set_shader_parameter("detail_scale", 0.45)
	m.set_shader_parameter("detail_scale2", 1.37)
	m.set_shader_parameter("normal_scale", normal_depth)
	m.set_shader_parameter("tint", Color(0.97, 0.97, 0.99))
	return m


func _build_water() -> void:
	var w: Dictionary = world.get("water", {}) as Dictionary
	if w.is_empty():
		return
	var wc := Vector2(float(w["x"]), float(w["z"]))
	var r: float = float(w["r"]) * 1.12
	water_mat = ShaderMaterial.new()
	water_mat.shader = load(SHADER_DIR + "water.gdshader") as Shader
	water_mat.set_shader_parameter("u_center", wc)
	water_mat.set_shader_parameter("u_radius", r)
	var pm := PlaneMesh.new()
	pm.size = Vector2(r * 2.0, r * 2.0)
	pm.subdivide_width = 2
	pm.subdivide_depth = 2
	var mi := MeshInstance3D.new()
	mi.name = "LakeDharagarh"
	mi.mesh = pm
	mi.material_override = water_mat
	mi.position = Vector3(wc.x, float(w["y"]), wc.y)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


# ================================================================== props / blobs
func _process_material(src: Material, model: String = "", base_y: float = 0.0) -> Material:
	var nm := String(src.resource_name)
	var is_weathered := (
		WEATHERED_PROPS.has(model) and not FOLIAGE_CARDS.has(nm) and not GLOW.has(nm)
	)
	var key := str(src.get_instance_id()) + ("_w" + str(roundi(base_y)) if is_weathered else "")
	if _mat_cache.has(key):
		return _mat_cache[key] as Material
	var out: Material = src
	if src is StandardMaterial3D:
		var sm := src as StandardMaterial3D
		if FOLIAGE_CARDS.has(nm):
			var wc: Array = FOLIAGE_CARDS[nm] as Array
			out = _make_foliage_material(sm, float(wc[0]), float(wc[1]))
		elif GLOW.has(nm):
			sm.emission_enabled = true
			sm.emission_energy_multiplier = float(GLOW[nm])
		elif is_weathered and sm.albedo_texture != null:
			var wm := ShaderMaterial.new()
			wm.shader = load(SHADER_DIR + "prop_moss_wear.gdshader") as Shader
			wm.set_shader_parameter("albedo_tex", sm.albedo_texture)
			wm.set_shader_parameter("tint", sm.albedo_color)
			wm.set_shader_parameter("roughness_val", maxf(sm.roughness, 0.72))
			wm.set_shader_parameter("u_moss_strength", 0.56)
			wm.set_shader_parameter("u_base_y", base_y)
			if sm.normal_texture != null:
				wm.set_shader_parameter("normal_tex", sm.normal_texture)
				wm.set_shader_parameter("u_has_normal", 1.0)
				wm.set_shader_parameter("normal_scale", sm.normal_scale)
			out = wm
	_mat_cache[key] = out
	return out


func _make_foliage_material(
	sm: StandardMaterial3D, wind_amp: float, wind_freq: float
) -> ShaderMaterial:
	var fm := ShaderMaterial.new()
	fm.shader = load(SHADER_DIR + "foliage_wind.gdshader") as Shader
	fm.set_shader_parameter("albedo_tex", sm.albedo_texture)
	fm.set_shader_parameter("tint", sm.albedo_color)
	fm.set_shader_parameter("alpha_cut", 0.35)
	fm.set_shader_parameter("wind_amp", wind_amp)
	fm.set_shader_parameter("wind_freq", wind_freq)
	fm.set_shader_parameter("u_time", 0.0)
	fm.set_shader_parameter("u_wind", 0.3)
	fm.set_shader_parameter("u_gust", 0.18)
	foliage_mats.append(fm)
	return fm


func _init_blob_material() -> void:
	if blob_mat != null:
		return
	var g := Gradient.new()
	g.set_color(0, Color(0.0, 0.0, 0.0, 0.62))
	g.set_color(1, Color(0.0, 0.0, 0.0, 0.0))
	g.add_point(0.42, Color(0.0, 0.0, 0.0, 0.36))
	g.add_point(0.78, Color(0.0, 0.0, 0.0, 0.10))
	var tex := GradientTexture2D.new()
	tex.gradient = g
	tex.width = 128
	tex.height = 128
	tex.fill = GradientTexture2D.FILL_RADIAL
	tex.fill_from = Vector2(0.5, 0.5)
	tex.fill_to = Vector2(1.0, 0.5)
	blob_mat = StandardMaterial3D.new()
	blob_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	blob_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	blob_mat.albedo_texture = tex
	blob_mat.albedo_color = Color(0.14, 0.10, 0.07, 0.85)
	blob_mat.disable_receive_shadows = true
	blob_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	blob_mesh = QuadMesh.new()
	blob_mesh.size = Vector2(1.0, 1.0)
	blob_mesh.material = blob_mat


func _add_blob(pos: Vector3, model: String, sc: float) -> void:
	if not BLOB_R.has(model):
		return
	_init_blob_material()
	var br: float = float(BLOB_R[model])
	var mi := MeshInstance3D.new()
	mi.mesh = blob_mesh
	mi.position = Vector3(pos.x, pos.y + 0.035, pos.z)
	mi.rotation_degrees = Vector3(-90.0, 0.0, 0.0)
	mi.scale = Vector3(br * sc * 1.35, br * sc * 1.35, 1.0)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


func _build_props() -> void:
	for p_v in world.get("props", []):
		var p: Dictionary = p_v as Dictionary
		var model := String(p["model"])
		var src := _load_glb(MODELS_DIR + model + ".glb")
		var o := src.duplicate() as Node3D
		var pos: Array = p["pos"] as Array
		var px := float(pos[0])
		var py := float(pos[1])
		var pz := float(pos[2])
		# snap ground props to the walk height field so nothing hovers above / sinks under the sand
		var gy := ground_at(px, pz)
		if absf(gy - py) < 0.7:
			py = gy
		o.position = Vector3(px, py, pz)
		o.rotation.y = float(p.get("ry", 0.0))
		o.scale = Vector3.ONE * float(p.get("s", 1.0))
		add_child(o)
		for mi in _meshes_in(o):
			if mi.mesh == null:
				continue
			for s in mi.mesh.get_surface_count():
				var m: Material = mi.get_active_material(s)
				if m != null:
					mi.set_surface_override_material(s, _process_material(m, model, py))
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			mi.gi_mode = GeometryInstance3D.GI_MODE_STATIC
		_add_blob(o.position, model, float(p.get("s", 1.0)))


# ================================================================== scatter (MultiMesh)
func _extract_mesh_and_material(path: String) -> Array:
	var node := _load_glb(path).duplicate() as Node3D
	for mi in _meshes_in(node):
		if mi.mesh != null:
			var mat: Material = mi.get_active_material(0)
			node.queue_free()
			return [mi.mesh, mat]
	node.queue_free()
	return [null, null]


func _build_scatter() -> void:
	var grass_list: Array = world.get("grass", []) as Array
	_build_multimesh(
		"grass",
		grass_list,
		{
			"offset": -0.04,
			"wind": 0.30,
			"freq": 2.2,
			"tint_key": "grass",
			"no_shadow": true,
			"vis_end": 95.0,
		}
	)
	var shrub_list: Array = world.get("shrubs", []) as Array
	_build_multimesh(
		"shrub",
		shrub_list,
		{
			"offset": -0.07,
			"wind": 0.10,
			"freq": 1.9,
			"tint_key": "shrub",
			"no_shadow": false,
			"vis_end": 150.0,
		}
	)
	var rocks: Array = world.get("rocks", []) as Array
	for variant in 3:
		var part: Array = []
		for r_v in rocks:
			var r: Array = r_v as Array
			var vv: int = int(r[5]) if r.size() > 5 else 0
			if vv == variant:
				part.append(r)
		_build_multimesh(
			"boulder_" + String.chr(97 + variant),
			part,
			{
				"rock_sink": true,
				"tint_key": "rock",
				"no_shadow": false,
				"vis_end": 190.0,
			}
		)
	var pebbles: Array = world.get("pebbles", []) as Array
	_build_multimesh(
		"pebbles",
		pebbles,
		{
			"offset": -0.025,
			"tint_key": "pebbles",
			"no_shadow": true,
			"vis_end": 70.0,
			"mul": 0.70,
		}
	)


func _build_multimesh(model: String, list: Array, opts: Dictionary) -> void:
	if list.is_empty():
		return
	var pair := _extract_mesh_and_material(MODELS_DIR + model + ".glb")
	var mesh: Mesh = pair[0] as Mesh
	if mesh == null:
		return
	var src_mat: Material = pair[1] as Material
	var mat: Material = src_mat
	var wind: float = float(opts.get("wind", 0.0))
	if wind > 0.0 and src_mat is StandardMaterial3D:
		mat = _make_foliage_material(
			src_mat as StandardMaterial3D, wind, float(opts.get("freq", 2.0))
		)
	elif src_mat is StandardMaterial3D and opts.has("mul"):
		var dup := (src_mat as StandardMaterial3D).duplicate() as StandardMaterial3D
		dup.albedo_color = dup.albedo_color * float(opts["mul"])
		mat = dup

	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = mesh
	mm.instance_count = list.size()
	var tint: Array = SCATTER_TINT[String(opts["tint_key"])] as Array
	var ca: Vector3 = tint[0] as Vector3
	var cb: Vector3 = tint[1] as Vector3
	var cv: float = float(tint[2])
	var is_grass := model == "grass"
	var rock_sink: bool = bool(opts.get("rock_sink", false))
	var offset: float = float(opts.get("offset", 0.0))
	for i in list.size():
		var it: Array = list[i] as Array
		var ix := float(it[0])
		var iy := float(it[1])
		var iz := float(it[2])
		var s := float(it[3])
		var ry := float(it[4]) if it.size() > 4 else 0.0
		var gy := ground_at(ix, iz)
		if absf(gy - iy) < 2.5:
			iy = gy
		iy += (-0.34 * s) if rock_sink else offset
		var sc := Vector3(s * 1.02, s * 0.82, s * 1.02) if is_grass else Vector3.ONE * s
		var basis := Basis(Vector3.UP, ry) * Basis.from_scale(sc)
		mm.set_instance_transform(i, Transform3D(basis, Vector3(ix, iy, iz)))
		var u := _hash1(float(i))
		var v := _hash1(float(i) + 71.0)
		var col := Color(
			ca.x + (cb.x - ca.x) * u + cv * (v - 0.5),
			ca.y + (cb.y - ca.y) * u + cv * (v - 0.5),
			ca.z + (cb.z - ca.z) * u + cv * (v - 0.5)
		)
		mm.set_instance_color(i, col)

	var mmi := MultiMeshInstance3D.new()
	mmi.name = "scatter_" + model
	mmi.multimesh = mm
	mmi.material_override = mat
	mmi.cast_shadow = (
		GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if bool(opts.get("no_shadow", false))
		else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	)
	var vis_end: float = float(opts.get("vis_end", 0.0))
	if vis_end > 0.0:
		mmi.visibility_range_end = vis_end
		mmi.visibility_range_end_margin = 12.0
		mmi.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_DISABLED
	add_child(mmi)


# ================================================================== lights / fire particles
func _build_lights() -> void:
	for l_v in world.get("lights", []):
		var d: Dictionary = l_v as Dictionary
		var pos: Array = d["pos"] as Array
		(
			lights
			. append(
				{
					"pos": Vector3(float(pos[0]), float(pos[1]), float(pos[2])),
					"col": Color(String(d["color"])),
					"intensity": float(d["intensity"]),
					"dist": float(d["dist"]),
					"kind": String(d.get("kind", "")),
					"flicker": float(d.get("flicker", 0.0)),
					"phase": randf() * 10.0,
				}
			)
		)
	for i in MAX_LIGHTS:
		var l := OmniLight3D.new()
		l.light_color = Color("#ff9a4a")
		l.light_energy = 0.0
		l.omni_range = 10.0
		l.omni_attenuation = 2.0
		l.shadow_enabled = false
		l.visible = false
		l.position = Vector3(0.0, -100.0, 0.0)
		add_child(l)
		light_pool.append(l)
	# small flickering fire sprite cluster above every brazier bowl
	for d_v in lights:
		var d: Dictionary = d_v as Dictionary
		if String(d["kind"]) == "brazier":
			var fp := _make_fire_particles()
			fp.position = (d["pos"] as Vector3) + Vector3(0.0, 0.18, 0.0)
			add_child(fp)


func _make_fire_particles() -> CPUParticles3D:
	var p := CPUParticles3D.new()
	p.amount = 9
	p.lifetime = 0.85
	p.preprocess = 0.5
	p.local_coords = false
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	p.emission_sphere_radius = 0.14
	p.direction = Vector3.UP
	p.spread = 18.0
	p.gravity = Vector3(0.0, 0.9, 0.0)
	p.initial_velocity_min = 0.45
	p.initial_velocity_max = 1.15
	p.scale_amount_min = 0.22
	p.scale_amount_max = 0.55
	var ramp := Gradient.new()
	ramp.set_color(0, Color(1.0, 0.74, 0.30, 0.95))
	ramp.add_point(0.45, Color(1.0, 0.44, 0.12, 0.62))
	ramp.set_color(ramp.get_point_count() - 1, Color(0.5, 0.12, 0.02, 0.0))
	p.color_ramp = ramp
	var quad := QuadMesh.new()
	quad.size = Vector2(0.34, 0.42)
	var fm := StandardMaterial3D.new()
	fm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	fm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	fm.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	fm.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	fm.billboard_keep_scale = true
	fm.albedo_texture = _soft_tex
	fm.vertex_color_use_as_albedo = true
	fm.disable_receive_shadows = true
	quad.material = fm
	p.mesh = quad
	return p


# ================================================================== player / particles / post
# ================================================================== Phase 3-5 Forward+ landmarks & life
func _build_waterfall_gorge() -> void:
	var w: Dictionary = world.get("water", {}) as Dictionary
	if w.is_empty():
		return
	var lx := float(w["x"])
	var lz := float(w["z"])
	var lr := float(w["r"])
	var wy := float(w["y"])
	var fall_defs := [
		[lx - lr * 0.42, wy + 24.0, lz - lr * 0.96, 11.0, 50.0, 0.28],
		[lx - lr * 0.14, wy + 26.0, lz - lr * 1.00, 14.0, 54.0, 0.08],
		[lx + lr * 0.26, wy + 21.0, lz - lr * 0.95, 9.0, 44.0, -0.22],
	]
	for fd in fall_defs:
		var wm := ShaderMaterial.new()
		wm.shader = load(SHADER_DIR + "waterfall.gdshader") as Shader
		wm.set_shader_parameter("u_speed", 1.35 + randf() * 0.4)
		waterfall_mats.append(wm)
		var qm := QuadMesh.new()
		qm.size = Vector2(float(fd[3]), float(fd[4]))
		var mi := MeshInstance3D.new()
		mi.name = "WaterfallRibbon"
		mi.mesh = qm
		mi.material_override = wm
		mi.position = Vector3(float(fd[0]), float(fd[1]), float(fd[2]))
		mi.rotation.y = float(fd[5])
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
		var mist := CPUParticles3D.new()
		mist.position = Vector3(float(fd[0]), wy + 2.2, float(fd[2]) + 2.5)
		mist.amount = 28
		mist.lifetime = 4.2
		mist.preprocess = 2.0
		mist.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
		mist.emission_box_extents = Vector3(float(fd[3]) * 0.65, 1.5, 4.0)
		mist.direction = Vector3(0.0, 1.0, 0.35)
		mist.spread = 38.0
		mist.gravity = Vector3(0.0, 0.35, 0.0)
		mist.initial_velocity_min = 0.8
		mist.initial_velocity_max = 2.2
		mist.scale_amount_min = 4.5
		mist.scale_amount_max = 9.5
		var mm := StandardMaterial3D.new()
		mm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		mm.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
		mm.billboard_keep_scale = true
		mm.albedo_texture = _soft_tex
		mm.albedo_color = Color(0.84, 0.90, 0.96, 0.16)
		mm.disable_receive_shadows = true
		var mq := QuadMesh.new()
		mq.size = Vector2(1.0, 1.0)
		mq.material = mm
		mist.mesh = mq
		add_child(mist)


func _build_archive_godrays() -> void:
	var shafts := [
		Vector3(-4.5, 8.5, -96.0),
		Vector3(4.5, 8.5, -98.0),
		Vector3(0.0, 9.2, -108.0),
	]
	var gm := StandardMaterial3D.new()
	gm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	gm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	gm.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	gm.cull_mode = BaseMaterial3D.CULL_DISABLED
	gm.albedo_color = Color(1.0, 0.84, 0.56, 0.045)
	gm.disable_receive_shadows = true
	var cyl := CylinderMesh.new()
	cyl.top_radius = 0.65
	cyl.bottom_radius = 2.6
	cyl.height = 14.0
	cyl.radial_segments = 16
	cyl.cap_top = false
	cyl.cap_bottom = false
	cyl.material = gm
	for sp in shafts:
		var mi := MeshInstance3D.new()
		mi.name = "GodRayShaft"
		mi.mesh = cyl
		mi.position = sp
		mi.rotation_degrees = Vector3(14.0, 0.0, -18.0)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)


func _build_birds() -> void:
	var bm := StandardMaterial3D.new()
	bm.albedo_color = Color(0.08, 0.07, 0.06)
	bm.roughness = 0.9
	bm.cull_mode = BaseMaterial3D.CULL_DISABLED
	var wing := BoxMesh.new()
	wing.size = Vector3(0.65, 0.03, 0.22)
	wing.material = bm
	for i in 12:
		var pivot := Node3D.new()
		pivot.name = "Bird_" + str(i)
		pivot.set_meta(
			"center",
			Vector3(-20.0 if i > 6 else 0.0, 28.0 + float(i % 5) * 4.5, -55.0 - float(i % 4) * 38.0)
		)
		pivot.set_meta("radius", 18.0 + float(i % 4) * 9.0)
		pivot.set_meta("speed", 0.16 + float(i % 3) * 0.05)
		pivot.set_meta("phase", float(i) * 1.13)
		var lw := MeshInstance3D.new()
		lw.mesh = wing
		lw.position = Vector3(-0.32, 0.0, 0.0)
		var rw := MeshInstance3D.new()
		rw.mesh = wing
		rw.position = Vector3(0.32, 0.0, 0.0)
		pivot.add_child(lw)
		pivot.add_child(rw)
		add_child(pivot)
		bird_nodes.append(pivot)


func _build_reflection_probes() -> void:
	var w: Dictionary = world.get("water", {}) as Dictionary
	if not w.is_empty():
		var lp := ReflectionProbe.new()
		lp.name = "LakeProbe"
		lp.position = Vector3(float(w["x"]), float(w["y"]) + 10.0, float(w["z"]))
		lp.size = Vector3(220.0, 60.0, 220.0)
		lp.update_mode = ReflectionProbe.UPDATE_ONCE
		lp.box_projection = true
		add_child(lp)
	var ap := ReflectionProbe.new()
	ap.name = "ArchiveProbe"
	ap.position = Vector3(0.0, 6.0, -102.0)
	ap.size = Vector3(44.0, 16.0, 38.0)
	ap.update_mode = ReflectionProbe.UPDATE_ONCE
	ap.box_projection = true
	add_child(ap)


func _build_chhaya_cast() -> void:
	# Auto-loads our rigged 2K PBR CHHAYA characters if synced via pipeline/sync_cast_to_godot.py
	var cast := [
		[
			"res://assets/characters/guardians/dharagarh_guardian.glb",
			Vector3(0.0, ground_at(0.0, -34.0), -34.0),
			0.0,
			1.45,
			"Idle_Breathe"
		],
		[
			"res://assets/characters/guardians/jalmandal_guardian.glb",
			Vector3(-104.0, ground_at(-104.0, -214.0), -214.0),
			0.4,
			1.50,
			"Look_Around"
		],
		[
			"res://assets/characters/npcs/gatekeeper_npc.glb",
			Vector3(3.8, ground_at(3.8, 121.0), 121.0),
			-0.35,
			1.0,
			"Idle_Breathe"
		],
		[
			"res://assets/characters/npcs/archivist_npc.glb",
			Vector3(-4.2, ground_at(-4.2, -96.0), -96.0),
			0.45,
			1.0,
			"Talk_Gesture"
		],
		[
			"res://assets/characters/heroes/maya.glb",
			Vector3(-2.6, ground_at(-2.6, 152.0), 152.0),
			0.15,
			1.0,
			"Idle_Breathe"
		],
		[
			"res://assets/characters/heroes/devan.glb",
			Vector3(2.8, ground_at(2.8, 150.0), 150.0),
			-0.25,
			1.0,
			"Look_Around"
		],
	]
	for item in cast:
		var path := String(item[0])
		if not FileAccess.file_exists(path):
			continue
		var node := _load_glb(path).duplicate() as Node3D
		node.position = item[1] as Vector3
		node.rotation.y = float(item[2])
		node.scale = Vector3.ONE * float(item[3])
		add_child(node)
		for ch in node.find_children("*", "AnimationPlayer", true, false):
			var ap := ch as AnimationPlayer
			var clip := String(item[4])
			if ap.has_animation(clip):
				ap.play(clip)
				break


func _build_hud() -> void:
	var layer := CanvasLayer.new()
	layer.name = "HUD"
	layer.layer = 12
	_toast_label = Label.new()
	_toast_label.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	_toast_label.offset_top = 42.0
	_toast_label.offset_bottom = 96.0
	_toast_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_toast_label.add_theme_font_size_override("font_size", 28)
	_toast_label.add_theme_color_override("font_color", Color(0.98, 0.91, 0.78, 1.0))
	_toast_label.add_theme_color_override("font_shadow_color", Color(0.0, 0.0, 0.0, 0.75))
	_toast_label.add_theme_constant_override("shadow_offset_y", 2)
	_toast_label.modulate.a = 0.0
	layer.add_child(_toast_label)
	add_child(layer)


func _show_zone_toast(zname: String) -> void:
	if _toast_label == null or zname == _last_zone_name or zname.is_empty():
		return
	_last_zone_name = zname
	_toast_label.text = zname.to_upper()
	_toast_hold = 3.2
	_toast_alpha = 1.0


func _build_player() -> void:
	var sp: Dictionary = (
		world.get("spawn", {"x": 0.0, "y": 6.8, "z": 162.0, "yaw": 0.0}) as Dictionary
	)
	player = Node3D.new()
	player.name = "Player"
	player.set_script(PlayerScript)
	player.set("world", self)
	cam = Camera3D.new()
	cam.name = "Camera"
	cam.fov = 68.0
	cam.near = 0.1
	cam.far = 2600.0
	cam.current = true
	player.add_child(cam)
	add_child(player)
	player.call(
		"setup",
		cam,
		Vector3(float(sp["x"]), float(sp["y"]), float(sp["z"])),
		float(sp.get("yaw", 0.0))
	)


func _build_particles() -> void:
	# airborne dust motes around the camera (low near the ground; denser in the storm beat)
	dust_particles = CPUParticles3D.new()
	dust_particles.name = "DustMotes"
	dust_particles.amount = 110
	dust_particles.lifetime = 9.0
	dust_particles.preprocess = 9.0
	dust_particles.local_coords = false
	dust_particles.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	dust_particles.emission_box_extents = Vector3(22.0, 4.5, 22.0)
	dust_particles.direction = Vector3(0.45, -0.1, 0.89)
	dust_particles.spread = 55.0
	dust_particles.gravity = Vector3(0.06, 0.01, 0.10)
	dust_particles.initial_velocity_min = 0.08
	dust_particles.initial_velocity_max = 0.42
	dust_particles.scale_amount_min = 0.35
	dust_particles.scale_amount_max = 1.0
	dust_mat = StandardMaterial3D.new()
	dust_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	dust_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	dust_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	dust_mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	dust_mat.billboard_keep_scale = true
	dust_mat.albedo_texture = _soft_tex
	dust_mat.albedo_color = Color(0.88, 0.78, 0.62, 0.16)
	dust_mat.disable_receive_shadows = true
	var dq := QuadMesh.new()
	dq.size = Vector2(0.26, 0.26)
	dq.material = dust_mat
	dust_particles.mesh = dq
	dust_particles.position = Vector3(0.0, 0.4, 0.0)
	cam.add_child(dust_particles)

	# wind-blown dry leaves (storm / windy beats only)
	leaf_particles = CPUParticles3D.new()
	leaf_particles.name = "Leaves"
	leaf_particles.amount = 44
	leaf_particles.lifetime = 6.0
	leaf_particles.preprocess = 3.0
	leaf_particles.local_coords = false
	leaf_particles.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	leaf_particles.emission_box_extents = Vector3(16.0, 4.0, 16.0)
	leaf_particles.direction = Vector3(0.45, 0.25, 0.89)
	leaf_particles.spread = 42.0
	leaf_particles.gravity = Vector3(0.5, -0.9, 0.4)
	leaf_particles.initial_velocity_min = 0.4
	leaf_particles.initial_velocity_max = 1.3
	leaf_particles.scale_amount_min = 0.7
	leaf_particles.scale_amount_max = 1.5
	leaf_particles.angle_min = 0.0
	leaf_particles.angle_max = 360.0
	leaf_particles.angular_velocity_min = -160.0
	leaf_particles.angular_velocity_max = 160.0
	leaf_mat = StandardMaterial3D.new()
	leaf_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	leaf_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	leaf_mat.albedo_texture = _make_leaf_texture()
	leaf_mat.albedo_color = Color(1.0, 0.92, 0.78, 0.75)
	leaf_mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	leaf_mat.billboard_keep_scale = true
	leaf_mat.disable_receive_shadows = true
	var lq := QuadMesh.new()
	lq.size = Vector2(0.14, 0.10)
	lq.material = leaf_mat
	leaf_particles.mesh = lq
	leaf_particles.position = Vector3(0.0, 0.6, 0.0)
	cam.add_child(leaf_particles)


func _make_leaf_texture() -> GradientTexture2D:
	var g := Gradient.new()
	g.set_color(0, Color(0.86, 0.70, 0.38, 1.0))
	g.set_color(1, Color(0.46, 0.36, 0.18, 0.0))
	g.add_point(0.55, Color(0.74, 0.58, 0.28, 0.85))
	var t := GradientTexture2D.new()
	t.gradient = g
	t.width = 32
	t.height = 32
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(1.0, 0.5)
	return t


func _build_post() -> void:
	post_mat = ShaderMaterial.new()
	post_mat.shader = load(SHADER_DIR + "post_grade.gdshader") as Shader
	var layer := CanvasLayer.new()
	layer.name = "PostGrade"
	layer.layer = 10
	var rect := ColorRect.new()
	rect.name = "Grade"
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	rect.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	rect.material = post_mat
	layer.add_child(rect)
	add_child(layer)


# ================================================================== per-frame state
func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey:
		var k := event as InputEventKey
		if not k.pressed or k.echo:
			return
		if k.keycode >= KEY_1 and k.keycode <= KEY_6:
			if weather != null:
				_manual_beat = true
				weather.set_state(String(BEAT_KEYS[k.keycode - KEY_1]))
		elif k.keycode == KEY_0:
			_manual_beat = false
		elif k.keycode == KEY_C:
			_flythrough = not _flythrough
			_fly_t = 0.0
			if _fly_cam == null:
				_fly_cam = Camera3D.new()
				_fly_cam.fov = 62.0
				_fly_cam.near = 0.2
				_fly_cam.far = 2600.0
				add_child(_fly_cam)
			_fly_cam.current = _flythrough
			if cam != null:
				cam.current = not _flythrough
			_show_zone_toast("SHOWCASE FLY-THROUGH" if _flythrough else _last_zone_name)
		elif k.keycode == KEY_F3:
			print(
				(
					"Dharagarh perf: fps=%d draw_calls=%d objects=%d prims=%d"
					% [
						Engine.get_frames_per_second(),
						int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)),
						int(Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME)),
						int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)),
					]
				)
			)


func _process(delta: float) -> void:
	_clock += delta
	for wm in waterfall_mats:
		wm.set_shader_parameter("u_time", _clock)
	for b in bird_nodes:
		var c: Vector3 = b.get_meta("center") as Vector3
		var rr: float = float(b.get_meta("radius"))
		var sp: float = float(b.get_meta("speed"))
		var ph: float = float(b.get_meta("phase"))
		var ang := _clock * sp + ph
		b.position = c + Vector3(cos(ang) * rr, sin(ang * 2.1) * 1.8, sin(ang) * rr)
		b.rotation.y = -ang
		var flap := sin(_clock * 8.5 + ph * 3.0) * 0.42
		if b.get_child_count() >= 2:
			(b.get_child(0) as Node3D).rotation.z = flap
			(b.get_child(1) as Node3D).rotation.z = -flap
	if _toast_label != null:
		if _toast_hold > 0.0:
			_toast_hold -= delta
			_toast_label.modulate.a = lerpf(
				_toast_label.modulate.a, _toast_alpha, minf(1.0, delta * 3.5)
			)
		else:
			_toast_label.modulate.a = lerpf(_toast_label.modulate.a, 0.0, minf(1.0, delta * 2.2))
	if _flythrough and _fly_cam != null:
		_fly_t += delta * 0.045
		var pts := [
			Vector3(0.0, 12.0, 165.0),
			Vector3(8.0, 10.0, 95.0),
			Vector3(-6.0, 10.0, 20.0),
			Vector3(0.0, 12.0, -48.0),
			Vector3(0.0, 11.0, -102.0),
			Vector3(-96.0, 28.0, -210.0),
		]
		var look := [
			Vector3(0.0, 8.0, 118.0),
			Vector3(0.0, 6.0, 40.0),
			Vector3(0.0, 7.0, -34.0),
			Vector3(0.0, 7.0, -64.0),
			Vector3(0.0, 5.0, -116.0),
			Vector3(-150.0, 4.0, -290.0),
		]
		var u := fmod(_fly_t, float(pts.size()))
		var i0 := int(floor(u)) % pts.size()
		var i1 := (i0 + 1) % pts.size()
		var frac := u - floor(u)
		_fly_cam.position = (pts[i0] as Vector3).lerp(pts[i1] as Vector3, frac)
		_fly_cam.look_at((look[i0] as Vector3).lerp(look[i1] as Vector3, frac), Vector3.UP)
	if weather == null:
		return
	# zone-driven beat (Z0..Z6) unless the player forced one with the 1..6 keys
	_zone_timer -= delta
	if _zone_timer <= 0.0 and player != null and not _manual_beat:
		_zone_timer = 0.35
		var p := player.global_position
		var beat := _beat_for_position(p.x, p.z)
		if beat != _auto_beat:
			_auto_beat = beat
			weather.set_state(beat)
		for z_v in world.get("zones", []):
			var zn: Dictionary = z_v as Dictionary
			if Vector2(p.x - float(zn["x"]), p.z - float(zn["z"])).length() < float(zn["r"]):
				_show_zone_toast(String(zn.get("name", "")))
				break
	weather.advance(delta)
	_apply_state(weather.current)


func _apply_state(st: Dictionary) -> void:
	var el: float = deg_to_rad(float(st["sun_el"]))
	var az: float = deg_to_rad(float(st["sun_az"]))
	# compass bearing clockwise from north (-Z), same as preview/app.js
	var to_sun := Vector3(sin(az) * cos(el), sin(el), -cos(az) * cos(el))

	var cam_pos := Vector3.ZERO
	var fwd := Vector3(0.0, 0.0, -1.0)
	if cam != null:
		cam_pos = cam.global_position
		fwd = -cam.global_transform.basis.z
		fwd.y = 0.0
		if fwd.length() > 0.001:
			fwd = fwd.normalized()
	var target := Vector3(
		roundf((cam_pos.x + fwd.x * 20.0) / 6.0) * 6.0,
		ground_at(cam_pos.x + fwd.x * 20.0, cam_pos.z + fwd.z * 20.0),
		roundf((cam_pos.z + fwd.z * 20.0) / 6.0) * 6.0
	)

	if sun != null:
		sun.light_color = st["sun_color"] as Color
		sun.light_energy = float(st["sun_energy"])
		sun.position = target + to_sun * 240.0
		sun.look_at(target, Vector3.UP)

	if env != null:
		var hs: Color = st["hemi_sky"] as Color
		var hg: Color = st["hemi_gnd"] as Color
		env.ambient_light_color = hs.lerp(hg, 0.55)
		env.ambient_light_energy = float(st["hemi_energy"]) * 0.55
		env.fog_light_color = st["fog_color"] as Color
		env.fog_density = float(st["fog_density"]) * 1.15
		env.volumetric_fog_albedo = (st["fog_color"] as Color).lerp(st["sun_color"] as Color, 0.25)
		env.volumetric_fog_density = clampf(
			float(st["fog_density"]) * 1.65 + float(st["dust"]) * 0.008, 0.0022, 0.018
		)
		env.tonemap_exposure = float(st["exposure"])
		env.adjustment_saturation = float(st["sat"])
		env.adjustment_contrast = float(st["contrast"])

	if sky_mat != null:
		sky_mat.set_shader_parameter("top", st["sky_top"])
		sky_mat.set_shader_parameter("hor", st["sky_hor"])
		sky_mat.set_shader_parameter("fog_c", st["fog_color"])
		sky_mat.set_shader_parameter("sun_col", st["sun_color"])
		sky_mat.set_shader_parameter("sun_dir", to_sun)
		sky_mat.set_shader_parameter("sun_i", minf(1.0, float(st["sun_energy"]) / 2.2))
		sky_mat.set_shader_parameter("dust", float(st["dust"]))
		sky_mat.set_shader_parameter("u_time", _clock)

	if post_mat != null:
		var tint_v: Vector3 = st["tint"] as Vector3
		post_mat.set_shader_parameter("exposure", 1.0)
		post_mat.set_shader_parameter("saturation", 1.0)
		post_mat.set_shader_parameter("contrast", 1.0)
		post_mat.set_shader_parameter("tint", Color(tint_v.x, tint_v.y, tint_v.z))
		post_mat.set_shader_parameter("vignette", 0.22)
		post_mat.set_shader_parameter("grain", 0.022)

	# wind + foliage cards
	if Engine.has_singleton("Wind") or has_node("/root/Wind"):
		var wind := get_node("/root/Wind")
		wind.call("set_weather", float(st["wind"]), float(st["gust"]))
		var wt := float(wind.get("time"))
		var ws := float(wind.get("wind_strength"))
		var wg := float(wind.get("gust"))
		for fm in foliage_mats:
			fm.set_shader_parameter("u_time", wt)
			fm.set_shader_parameter("u_wind", ws)
			fm.set_shader_parameter("u_gust", wg)

	if water_mat != null:
		water_mat.set_shader_parameter("u_time", _clock)
		water_mat.set_shader_parameter("u_cam", cam_pos)
		water_mat.set_shader_parameter("u_sun_dir", to_sun)
		water_mat.set_shader_parameter("u_sun_col", st["sun_color"])
		water_mat.set_shader_parameter("u_sky", st["sky_top"])
		water_mat.set_shader_parameter("u_hor", st["sky_hor"])

	if rim_light != null:
		rim_light.light_energy = 3.2 * (0.9 + 0.1 * sin(_clock * 1.3))

	if dust_mat != null:
		dust_mat.albedo_color = Color(
			0.88, 0.78, 0.62, 0.05 + 0.24 * clampf(float(st["dust"]), 0.0, 1.0)
		)
	if leaf_mat != null:
		leaf_mat.albedo_color = Color(
			1.0, 0.92, 0.78, 0.10 + 0.70 * clampf(float(st["leaves"]), 0.0, 1.0)
		)
	if leaf_particles != null:
		leaf_particles.emitting = float(st["leaves"]) > 0.18
	if dust_particles != null:
		dust_particles.emitting = float(st["dust"]) > 0.04

	_update_light_pool(cam_pos, float(st["exposure"]))


func _update_light_pool(cam_pos: Vector3, exposure: float) -> void:
	# pick the nearest MAX_LIGHTS practicals within LIGHT_RANGE (same as preview app.js)
	var order: Array = []
	for i in lights.size():
		var d: Dictionary = lights[i] as Dictionary
		var lp: Vector3 = d["pos"] as Vector3
		var dist: float = lp.distance_squared_to(cam_pos)
		if dist < LIGHT_RANGE * LIGHT_RANGE:
			order.append([dist, i])
	order.sort_custom(func(a: Array, b: Array) -> bool: return float(a[0]) < float(b[0]))
	var near_strength := 0.35 + 0.65 * minf(1.0, exposure)
	for k in light_pool.size():
		var l := light_pool[k]
		if k >= order.size() or k >= lights.size():
			l.light_energy = 0.0
			l.visible = false
			continue
		var d: Dictionary = lights[int((order[k] as Array)[1])] as Dictionary
		var pos: Vector3 = d["pos"] as Vector3
		l.visible = true
		l.position = pos + Vector3(0.0, 0.42, 0.0)
		l.light_color = d["col"] as Color
		l.omni_range = minf(float(d["dist"]), 9.5 if String(d["kind"]) == "brazier" else 11.0)
		l.omni_attenuation = 2.0
		var ph: float = float(d["phase"])
		var flick := (
			1.0
			- (
				float(d["flicker"])
				* 0.22
				* (0.5 + 0.5 * sin(_clock * 11.0 + ph) * sin(_clock * 7.3 + ph * 2.1))
			)
		)
		l.light_energy = float(d["intensity"]) * flick * 1.22 * near_strength * 0.62
