shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

// Temperate forest canopy & fern breeze shader with rain gloss & sunbreak backlight
uniform vec3 u_tint : source_color = vec3(1.0, 1.0, 1.0);
uniform float u_time = 0.0;
uniform float u_wind = 0.32;
uniform float u_rain_wetness = 0.25;
uniform vec3 u_backlight : source_color = vec3(0.24, 0.36, 0.14);

varying float v_h;

void vertex() {
	vec3 o = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float ph = o.x * 0.13 + o.z * 0.11;
	float sway = sin(u_time * 1.45 + ph) * 0.5 + sin(u_time * 2.8 + ph * 1.6) * 0.25;
	v_h = clamp(VERTEX.y * 0.12, 0.0, 1.0);
	VERTEX.x += sway * u_wind * v_h * 0.42;
	VERTEX.z += cos(u_time * 1.15 + ph) * u_wind * v_h * 0.28;
}

void fragment() {
	ALBEDO = u_tint * mix(0.72, 1.12, v_h) * mix(1.0, 0.78, u_rain_wetness);
	ROUGHNESS = mix(0.84, 0.34, u_rain_wetness * 0.75);
	SPECULAR = mix(0.18, 0.55, u_rain_wetness);
	BACKLIGHT = u_backlight * (0.45 + 0.55 * v_h);
}
