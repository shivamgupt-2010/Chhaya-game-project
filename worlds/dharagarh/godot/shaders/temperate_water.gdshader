shader_type spatial;
render_mode cull_disabled, depth_draw_opaque, diffuse_burley, specular_schlick_ggx;

// Dharagarh V2.3 — Physically Based Optical Water (Real Reflection + Snell Refraction)
// Implements:
//   - True Snell's Law vector refraction (n_air=1.000 -> n_water=1.333)
//   - RGB Chromatic Dispersion (1.329 / 1.333 / 1.340) for realistic shallow prism shimmer
//   - Exact dielectric Schlick Fresnel (F0 = ((n-1)/(n+1))^2 = 0.0204, METALLIC = 0.0!)
//   - Separate RGB Beer-Lambert exponential depth absorption (red absorbs first -> teal-blue!)
//   - Refracted dual-layer solar caustics + energy-conserving reflection (SSR/ReflectionProbe)
uniform sampler2D u_screen_tex : hint_screen_texture, filter_linear_mipmap;
uniform sampler2D u_depth_tex : hint_depth_texture, filter_linear_mipmap;

uniform float u_time = 0.0;
uniform float u_flow_speed = 1.6;
uniform float u_rain_wetness = 0.25;
uniform vec3 u_absorption_rgb = vec3(0.46, 0.16, 0.09); // Real glacial water extinction (m^-1)
uniform vec3 u_scatter_col : source_color = vec3(0.03, 0.18, 0.24);
uniform vec3 u_foam_col : source_color = vec3(0.90, 0.96, 0.99);
uniform float u_refract_scale = 0.048;

varying vec3 wpos;

float hash21(vec2 p) {
	p = fract(p * vec2(127.1, 311.7));
	p += dot(p, p + 34.5);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x),
		mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), f.x),
		f.y
	);
}

float wave_height(vec2 p, float t) {
	float w1 = sin(p.x * 0.62 + p.y * 0.44 - t * 1.9) * 0.34;
	float w2 = cos(p.x * 1.25 - p.y * 0.92 + t * 2.4) * 0.18;
	float w3 = vnoise(p * 0.72 + vec2(0.0, -t * u_flow_speed * 0.55)) * 0.48;
	float w4 = vnoise(p * 2.35 + vec2(t * 0.35, -t * u_flow_speed * 0.95)) * 0.22;
	float rain = sin(length(fract(p * 0.52) - 0.5) * 30.0 - t * 12.0) * u_rain_wetness * 0.28;
	return w1 + w2 + w3 + w4 + rain;
}

float caustic_layer(vec2 p, float t) {
	float a = sin(p.x * 3.1 + t * 1.6 + sin(p.y * 2.4 - t * 1.1));
	float b = cos(p.y * 3.6 - t * 1.4 + cos(p.x * 2.8 + t * 0.9));
	return pow(clamp(0.5 + 0.5 * (a * b), 0.0, 1.0), 5.0);
}

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	// True world-space finite-difference surface normal from multi-scale ripples
	float eps = 0.09;
	float h0 = wave_height(wpos.xz, u_time);
	float hx = wave_height(wpos.xz + vec2(eps, 0.0), u_time);
	float hz = wave_height(wpos.xz + vec2(0.0, eps), u_time);
	float slope = 0.26;
	vec3 n_ws = normalize(vec3((h0 - hx) / eps * slope, 1.0, (h0 - hz) / eps * slope));
	vec3 n_vs = normalize((VIEW_MATRIX * vec4(n_ws, 0.0)).xyz);
	vec3 v_vs = normalize(VIEW);
	vec3 v_ws = normalize(CAMERA_POSITION_WS - wpos);

	// Water column optical depth via depth buffer
	float raw_d = texture(u_depth_tex, SCREEN_UV).r;
	vec3 ndc = vec3(SCREEN_UV * 2.0 - 1.0, raw_d);
	vec4 view_b = INV_PROJECTION_MATRIX * vec4(ndc, 1.0);
	view_b.xyz /= max(view_b.w, 1e-4);
	float water_depth = max(0.0, -view_b.z - (-VERTEX.z));

	// True Snell's Law vector refraction (air n=1.000 -> water n=1.333) + subtle RGB dispersion
	vec3 r_r = refract(-v_ws, n_ws, 1.0 / 1.329);
	vec3 r_g = refract(-v_ws, n_ws, 1.0 / 1.333);
	vec3 r_b = refract(-v_ws, n_ws, 1.0 / 1.340);
	float d_fac = clamp(water_depth * 0.32, 0.08, 1.0) * u_refract_scale;
	vec2 uv_r = clamp(SCREEN_UV + (VIEW_MATRIX * vec4(r_r, 0.0)).xy * d_fac, vec2(0.002), vec2(0.998));
	vec2 uv_g = clamp(SCREEN_UV + (VIEW_MATRIX * vec4(r_g, 0.0)).xy * d_fac, vec2(0.002), vec2(0.998));
	vec2 uv_b = clamp(SCREEN_UV + (VIEW_MATRIX * vec4(r_b, 0.0)).xy * d_fac, vec2(0.002), vec2(0.998));

	vec3 bg_col = vec3(
		texture(u_screen_tex, uv_r).r,
		texture(u_screen_tex, uv_g).g,
		texture(u_screen_tex, uv_b).b
	);

	// Recompute refracted optical thickness & exact RGB Beer-Lambert transmittance T = exp(-sigma * d)
	vec3 trans = exp(-u_absorption_rgb * water_depth);

	// Refracted dual-layer solar caustics projected onto submerged riverbed/piers
	vec2 c_uv = wpos.xz + r_g.xz * min(water_depth, 8.0) * 0.45;
	float c1 = caustic_layer(c_uv * 0.48 + vec2(0.0, -u_time * 0.24), u_time);
	float c2 = caustic_layer(c_uv * 0.68 + vec2(u_time * 0.14, 0.2), -u_time * 0.90);
	vec3 caust = vec3(0.55, 0.92, 1.0) * (c1 + c2) * trans * 0.72;

	// Transmitted underwater radiance (refracted background attenuated by Beer-Lambert + in-scatter)
	vec3 transmitted = (bg_col + caust) * trans + u_scatter_col * (vec3(1.0) - trans);

	// Exact dielectric Schlick Fresnel for water (IOR = 1.333 -> F0 = 0.0204!)
	float ndv = max(dot(v_vs, n_vs), 0.0);
	float fres = 0.0204 + (1.0 - 0.0204) * pow(1.0 - ndv, 5.0);

	// Shoreline & shallow crest whitewater foam
	float bank = abs(UV.x - 0.5) * 2.0;
	float foam = smoothstep(0.66, 0.96, h0 * 0.55 + bank * 0.52 + (1.0 - clamp(water_depth * 0.9, 0.0, 1.0)) * 0.48);

	// Energy conservation:
	// - Pure water is a dielectric (METALLIC = 0.0, low ROUGHNESS = 0.022) so Godot SSR + ReflectionProbe
	//   deliver exact crisp mirror reflections at grazing angles!
	// - Transmitted refracted light goes into EMISSION weighted by (1.0 - fres)!
	ALBEDO = mix(vec3(0.01, 0.02, 0.03), u_foam_col, foam);
	EMISSION = mix(transmitted * (1.0 - fres), vec3(0.0), foam * 0.85);
	ROUGHNESS = mix(0.022, 0.38, foam);
	SPECULAR = mix(0.52, 0.25, foam);
	METALLIC = 0.0;
	NORMAL = n_vs;
}
