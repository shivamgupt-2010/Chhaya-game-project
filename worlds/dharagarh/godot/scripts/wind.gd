extends Node
## Global wind + gust envelope (autoload "Wind").
## WeatherSystem feeds target values per beat (A calm .. C dust storm); foliage shaders, dust and
## leaf particles read these each frame. Moving air also pushes the dust particles' velocity.

var time := 0.0
var wind_strength := 0.3
var gust := 0.18
var target_wind := 0.3
var target_gust := 0.18
var wind_dir := Vector3(0.45, 0.0, 0.89)  # xz direction the wind blows toward (roughly SSE)


func _process(delta: float) -> void:
	time += delta
	var k := clampf(delta * 1.5, 0.0, 1.0)
	wind_strength = lerpf(wind_strength, target_wind, k)
	gust = lerpf(gust, target_gust, k)


func set_weather(wind: float, g: float) -> void:
	target_wind = wind
	target_gust = g


## Smooth noise-driven gust envelope at a world position, 0..~1.6.
func sample_gust(wx: float, wz: float) -> float:
	var slow := 0.5 + 0.5 * sin(time * 0.35 + wx * 0.05 + wz * 0.04)
	var fast := 0.5 + 0.5 * sin(time * 2.1 + wx * 0.31 + wz * 0.27)
	return clampf(
		wind_strength * (0.55 + 0.45 * slow) + gust * slow * slow + 0.04 * fast * wind_strength,
		0.0,
		1.6
	)
