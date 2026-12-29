shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

// Dharagarh V4 — Alpha-Cutout Fractal Foliage, Ferns & Meadow Grass
// Implements: RGBA alpha-cutout botanical cards, Dual-wave Wind simulation, SSS translucency, AO & Rain gloss
uniform vec3 u_tint : source_color = vec3(1.0, 1.0, 1.0);
uniform bool u_use_albedo_tex = false;
uniform sampler2D u_albedo_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform float u_alpha_cutoff = 0.40;
uniform float u_time = 0.0;
uniform float u_wind = 0.36;
uniform float u_rain_wetness = 0.25;
uniform vec3 u_backlight : source_color = vec3(0.32, 0.50, 0.16);

varying float v_h;
varying float v_ao;

void vertex() {
	vec3 o = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float ph = o.x * 0.13 + o.z * 0.11;
	// Gust envelope + rapid leaf flutter (multi-octave wind simulation)
	float gust = 0.65 + 0.35 * sin(u_time * 0.48 + o.x * 0.025 + o.z * 0.018);
	float sway = sin(u_time * 1.45 + ph) * 0.52 + sin(u_time * 2.95 + ph * 1.7 + VERTEX.y * 0.4) * 0.26;
	v_h = clamp(VERTEX.y * 0.10, 0.0, 1.0);
	v_ao = clamp(0.55 + 0.45 * smoothstep(0.0, 0.85, v_h), 0.45, 1.0);
	VERTEX.x += sway * gust * u_wind * v_h * 0.46;
	VERTEX.z += cos(u_time * 1.18 + ph) * gust * u_wind * v_h * 0.30;
}

void fragment() {
	vec3 base_c = u_tint;
	float a = 1.0;
	if (u_use_albedo_tex) {
		vec4 tx = texture(u_albedo_tex, UV);
		base_c *= tx.rgb;
		a = tx.a;
		ALPHA = a;
		ALPHA_SCISSOR_THRESHOLD = u_alpha_cutoff;
	}
	vec3 col = base_c * mix(0.72, 1.18, v_h) * mix(1.0, 0.78, u_rain_wetness);
	ALBEDO = col;
	AO = v_ao;
	ROUGHNESS = mix(0.78, 0.26, u_rain_wetness * 0.80);
	SPECULAR = mix(0.22, 0.62, u_rain_wetness);
	// Warm-green Subsurface Scattering / sunlit leaf translucency
	BACKLIGHT = u_backlight * (0.45 + 0.85 * v_h);
	RIM = 0.28 * v_h;
	RIM_TINT = 0.55;
}
