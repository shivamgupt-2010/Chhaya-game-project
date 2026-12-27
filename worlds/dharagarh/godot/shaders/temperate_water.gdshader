shader_type spatial;
render_mode cull_disabled, depth_draw_opaque, diffuse_burley, specular_schlick_ggx;

// Dharagarh V2.1 — Flowing Alpine Rivers & Shivkund Lake
// Implements: Screen-space Water refraction, dual-layer Caustics, Beer-Lambert depth tint,
// Fresnel reflection, rain droplet ripples & foam banks.
uniform sampler2D u_screen_tex : hint_screen_texture, filter_linear_mipmap;
uniform sampler2D u_depth_tex : hint_depth_texture, filter_linear_mipmap;

uniform float u_time = 0.0;
uniform float u_flow_speed = 1.6;
uniform float u_rain_wetness = 0.25;
uniform vec3 u_deep_col : source_color = vec3(0.02, 0.13, 0.20);
uniform vec3 u_shallow_col : source_color = vec3(0.10, 0.36, 0.40);
uniform vec3 u_foam_col : source_color = vec3(0.88, 0.95, 0.98);
uniform float u_refract_strength = 0.028;

varying vec3 wpos;

float caustic_layer(vec2 p, float t) {
	float a = sin(p.x * 3.1 + t * 1.6 + sin(p.y * 2.4 - t * 1.1));
	float b = cos(p.y * 3.6 - t * 1.4 + cos(p.x * 2.8 + t * 0.9));
	return pow(clamp(0.5 + 0.5 * (a * b), 0.0, 1.0), 4.0);
}

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 fuv = vec2(UV.x * 4.0, UV.y * 2.5 - u_time * u_flow_speed);
	float r1 = sin(fuv.x * 6.2 + fuv.y * 4.5 + sin(wpos.z * 0.25) * 1.6);
	float r2 = cos(fuv.x * 11.0 - fuv.y * 7.8 + u_time * 1.4);
	float rain_rip = sin(length(fract(wpos.xz * 0.55) - 0.5) * 28.0 - u_time * 11.0) * u_rain_wetness * 0.38;
	vec3 n_ws = normalize(vec3((r1 * 0.065 + r2 * 0.04 + rain_rip * 0.055), 1.0, (r2 * 0.055 - r1 * 0.04 + rain_rip * 0.055)));

	// Depth-based Beer-Lambert absorption
	float raw_d = texture(u_depth_tex, SCREEN_UV).r;
	vec3 ndc = vec3(SCREEN_UV * 2.0 - 1.0, raw_d);
	vec4 view_b = INV_PROJECTION_MATRIX * vec4(ndc, 1.0);
	view_b.xyz /= max(view_b.w, 1e-4);
	float water_depth = max(0.0, -view_b.z - (-VERTEX.z));
	float absorb = 1.0 - exp(-water_depth * 0.28);

	// Screen-space Water Refraction distorted by ripple normal
	vec2 refr_uv = clamp(SCREEN_UV + n_ws.xz * u_refract_strength * clamp(water_depth * 0.4, 0.15, 1.0), vec2(0.002), vec2(0.998));
	vec3 bg_col = texture(u_screen_tex, refr_uv).rgb;

	// Dual-layer animated underwater Caustics on shallow riverbeds / lake banks
	float c1 = caustic_layer(wpos.xz * 0.45 + vec2(0.0, -u_time * 0.22), u_time);
	float c2 = caustic_layer(wpos.xz * 0.62 + vec2(u_time * 0.14, 0.2), -u_time * 0.85);
	float caust = (c1 + c2) * (1.0 - absorb * 0.85) * 0.45;
	bg_col += vec3(0.45, 0.82, 0.88) * caust;

	float bank = abs(UV.x - 0.5) * 2.0;
	float foam = smoothstep(0.60, 0.96, r1 * 0.4 + r2 * 0.3 + bank * 0.52 + (1.0 - clamp(water_depth * 0.8, 0.0, 1.0)) * 0.45);
	vec3 tint = mix(u_shallow_col, u_deep_col, absorb);
	vec3 col = mix(bg_col * mix(vec3(1.0), u_shallow_col * 2.2, 0.35), tint, clamp(absorb * 0.82 + 0.16, 0.0, 0.94));
	col = mix(col, u_foam_col, foam * 0.58);

	// Fresnel mirror-like Planar Reflection blend (makes Shivkund Lake & calm pools shine like Dal Lake!)
	float fres = 0.12 + 0.88 * pow(1.0 - max(dot(normalize(VIEW), normalize((VIEW_MATRIX * vec4(n_ws, 0.0)).xyz)), 0.0), 3.6);
	ALBEDO = mix(col, vec3(0.68, 0.78, 0.88), fres * 0.24 * (1.0 - foam));
	ROUGHNESS = mix(0.025, 0.34, foam);
	SPECULAR = mix(0.88, 1.0, fres);
	METALLIC = mix(0.18, 0.0, foam);
	NORMAL = normalize((VIEW_MATRIX * vec4(n_ws, 0.0)).xyz);
}
