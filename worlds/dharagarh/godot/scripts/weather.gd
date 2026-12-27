extends RefCounted
## Beat-driven lighting / atmosphere states (A..F), identical numbers to preview/app.js STATES.
## Cross-fades the current state toward the target over BLEND_TIME seconds (smoothstep).

const BLEND_TIME := 3.5

const COLOR_KEYS: Array[String] = [
	"sun_color",
	"sky_top",
	"sky_hor",
	"fog_color",
	"hemi_sky",
	"hemi_gnd",
]
const NUM_KEYS: Array[String] = [
	"sun_el",
	"sun_az",
	"sun_energy",
	"fog_density",
	"hemi_energy",
	"wind",
	"gust",
	"exposure",
	"dust",
	"leaves",
	"sat",
	"contrast",
]
const VEC_KEYS: Array[String] = ["grade", "tint"]

var states: Dictionary = {}
var current: Dictionary = {}
var target: Dictionary = {}
var prev: Dictionary = {}
var blend := 1.0
var key := "A"


func _init() -> void:
	_build()
	current = _clone(states["A"])
	target = _clone(current)
	prev = _clone(current)


func _build() -> void:
	states = {
		"A":
		{
			"name": "A — ARRIVAL",
			"sun_el": 26.0,
			"sun_az": 232.0,
			"sun_color": Color("#ffe2c2"),
			"sun_energy": 3.05,
			"sky_top": Color("#4a78ad"),
			"sky_hor": Color("#f0d3ad"),
			"fog_color": Color("#c6bcae"),
			"fog_density": 0.00095,
			"hemi_sky": Color("#b9cdea"),
			"hemi_gnd": Color("#b29574"),
			"hemi_energy": 1.32,
			"wind": 0.30,
			"gust": 0.18,
			"exposure": 1.0,
			"dust": 0.14,
			"leaves": 0.22,
			"grade": Vector3(1.0, 1.0, 0.995),
			"sat": 1.03,
			"contrast": 1.03,
			"tint": Vector3(1.0, 1.0, 1.0),
		},
		"B":
		{
			"name": "B — UNEASE",
			"sun_el": 15.0,
			"sun_az": 240.0,
			"sun_color": Color("#ffdcb8"),
			"sun_energy": 2.6,
			"sky_top": Color("#4d6c9a"),
			"sky_hor": Color("#e8c197"),
			"fog_color": Color("#bcb2a3"),
			"fog_density": 0.00130,
			"hemi_sky": Color("#afc1dc"),
			"hemi_gnd": Color("#a89276"),
			"hemi_energy": 1.26,
			"wind": 0.45,
			"gust": 0.30,
			"exposure": 1.02,
			"dust": 0.30,
			"leaves": 0.45,
			"grade": Vector3(1.0, 0.995, 0.99),
			"sat": 0.955,
			"contrast": 1.03,
			"tint": Vector3(1.0, 0.995, 0.99),
		},
		"C":
		{
			"name": "C — DUST STORM",
			"sun_el": 16.0,
			"sun_az": 245.0,
			"sun_color": Color("#f0c898"),
			"sun_energy": 1.5,
			"sky_top": Color("#7c6f5c"),
			"sky_hor": Color("#cdac84"),
			"fog_color": Color("#b59a78"),
			"fog_density": 0.0068,
			"hemi_sky": Color("#b8aa93"),
			"hemi_gnd": Color("#88745a"),
			"hemi_energy": 1.10,
			"wind": 1.0,
			"gust": 0.85,
			"exposure": 1.0,
			"dust": 1.0,
			"leaves": 1.0,
			"grade": Vector3(1.0, 0.97, 0.92),
			"sat": 0.92,
			"contrast": 1.02,
			"tint": Vector3(1.0, 0.97, 0.93),
		},
		"D":
		{
			"name": "D — ROYAL ARCHIVE",
			"sun_el": 18.0,
			"sun_az": 250.0,
			"sun_color": Color("#ffd6a6"),
			"sun_energy": 2.4,
			"sky_top": Color("#3f5c88"),
			"sky_hor": Color("#d9b58e"),
			"fog_color": Color("#928b81"),
			"fog_density": 0.0020,
			"hemi_sky": Color("#9aabc8"),
			"hemi_gnd": Color("#8b7960"),
			"hemi_energy": 1.14,
			"wind": 0.18,
			"gust": 0.10,
			"exposure": 1.02,
			"dust": 0.35,
			"leaves": 0.12,
			"grade": Vector3(1.0, 0.995, 0.985),
			"sat": 1.02,
			"contrast": 1.04,
			"tint": Vector3(1.0, 0.995, 0.985),
		},
		"E":
		{
			"name": "E — FALSE DEVAN",
			"sun_el": 3.0,
			"sun_az": 255.0,
			"sun_color": Color("#9aa6c0"),
			"sun_energy": 0.35,
			"sky_top": Color("#0e131d"),
			"sky_hor": Color("#232d3d"),
			"fog_color": Color("#111722"),
			"fog_density": 0.0075,
			"hemi_sky": Color("#3a475e"),
			"hemi_gnd": Color("#201c18"),
			"hemi_energy": 0.42,
			"wind": 0.12,
			"gust": 0.05,
			"exposure": 1.12,
			"dust": 0.08,
			"leaves": 0.0,
			"grade": Vector3(0.96, 0.99, 1.05),
			"sat": 0.95,
			"contrast": 1.04,
			"tint": Vector3(0.94, 0.98, 1.05),
		},
		"F":
		{
			"name": "F — LAKE VISTA",
			"sun_el": 11.0,
			"sun_az": 282.0,
			"sun_color": Color("#ffcf9e"),
			"sun_energy": 2.25,
			"sky_top": Color("#36527f"),
			"sky_hor": Color("#f0bc8c"),
			"fog_color": Color("#aea59c"),
			"fog_density": 0.0027,
			"hemi_sky": Color("#9fb0cf"),
			"hemi_gnd": Color("#93816a"),
			"hemi_energy": 1.38,
			"wind": 0.32,
			"gust": 0.22,
			"exposure": 1.02,
			"dust": 0.16,
			"leaves": 0.28,
			"grade": Vector3(1.0, 0.995, 0.985),
			"sat": 1.03,
			"contrast": 1.03,
			"tint": Vector3(1.0, 0.995, 0.985),
		},
	}


func _clone(s: Dictionary) -> Dictionary:
	var o := {}
	for k in s.keys():
		var v: Variant = s[k]
		if v is Color:
			o[k] = (v as Color)
		elif v is Vector3:
			o[k] = (v as Vector3)
		else:
			o[k] = v
	return o


func set_state(k: String, instant: bool = false) -> void:
	if not states.has(k):
		return
	if k == key and not instant:
		return
	prev = _clone(current)
	target = _clone(states[k])
	key = k
	if instant:
		current = _clone(target)
		blend = 1.0
	else:
		blend = 0.0


## Queue a state change that overrides the zone-driven beat until `seconds` elapse.
func advance(delta: float) -> void:
	if blend < 1.0:
		blend = minf(1.0, blend + delta / BLEND_TIME)
		var t := smoothstep(0.0, 1.0, blend)
		current = _lerp_state(prev, target, t)


func _lerp_state(a: Dictionary, b: Dictionary, t: float) -> Dictionary:
	var o := {}
	for k in COLOR_KEYS:
		o[k] = (a[k] as Color).lerp(b[k], t)
	for k in NUM_KEYS:
		o[k] = lerpf(float(a[k]), float(b[k]), t)
	for k in VEC_KEYS:
		o[k] = (a[k] as Vector3).lerp(b[k], t)
	o["name"] = b["name"] if t > 0.5 else a["name"]
	return o
