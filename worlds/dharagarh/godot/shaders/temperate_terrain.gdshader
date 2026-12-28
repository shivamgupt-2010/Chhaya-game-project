shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_back;

// Dharagarh V2.3 — Cool Temperate Mountain Terrain (True Triplanar PBR + View-Space Normals)
// Fixes vertical cliff UV stretching and view-space normal lighting error!
uniform float u_rain_wetness = 0.25;
uniform vec3 u_mist_col : source_color = vec3(0.42, 0.54, 0.68);
uniform float u_time = 0.0;
uniform float u_disp_amp = 0.18;

varying vec3 wpos;
varying vec3 wnrm;
varying vec3 vcol;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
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

float fbm(vec2 p) {
	return 0.52 * vnoise(p) + 0.30 * vnoise(p * 2.13) + 0.18 * vnoise(p * 4.6);
}

// World-space triplanar heightfield so steep cliffs & flat meadows BOTH have crisp rock/soil relief!
float tri_height(vec3 wp, vec3 wn) {
	vec3 blend = pow(abs(wn), vec3(4.0));
	blend /= max(blend.x + blend.y + blend.z, 1e-4);
	float hx = fbm(vec2(wp.z * 0.18, wp.y * 0.42));
	float hy = fbm(wp.xz * 0.22);
	float hz = fbm(vec2(wp.x * 0.18, wp.y * 0.42));
	return hx * blend.x + hy * blend.y + hz * blend.z;
}

void vertex() {
	vec3 wp0 = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float nd = vnoise(wp0.xz * 0.18) * 2.0 - 1.0;
	VERTEX += NORMAL * nd * u_disp_amp * 0.32;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vcol = COLOR.rgb;
}

void fragment() {
	vec3 n_w = normalize(wnrm);
	float h0 = tri_height(wpos, n_w);
	float n_macro = fbm(wpos.xz * 0.07);
	float n_micro = fbm(wpos.xz * 0.65);

	// True triplanar rock strata on steep cliffs (zero stretching!)
	float cliff = smoothstep(0.72, 0.32, n_w.y);
	float strata = 0.5 + 0.5 * sin(wpos.y * 0.68 + h0 * 3.8 + sin(wpos.x * 0.025 + wpos.z * 0.02) * 2.8);
	vec3 rock_col = mix(vec3(0.18, 0.17, 0.15), vec3(0.38, 0.34, 0.28), strata * 0.72 + h0 * 0.28);
	vec3 grass_col = mix(vcol * 0.85, vec3(0.14, 0.29, 0.10), n_macro * 0.62) * (0.76 + 0.42 * n_micro);
	vec3 col = mix(grass_col, rock_col, cliff * 0.92);

	// Cool humid moss caps on upward ledges & wet waterline darkening
	float moss = smoothstep(0.60, 0.90, n_w.y) * smoothstep(0.32, 0.78, n_macro) * (1.0 - smoothstep(345.0, 430.0, wpos.y));
	col = mix(col, vec3(0.12, 0.27, 0.09) * (0.8 + 0.36 * n_micro), moss * 0.45);
	float waterline = 1.0 - smoothstep(186.0, 206.0, wpos.y);
	col *= mix(1.0, 0.54, waterline * (0.45 + 0.55 * cliff));

	// Dynamic rain wetness + flat puddle mirror reflections
	float wet = clamp(u_rain_wetness, 0.0, 1.0);
	float puddle = smoothstep(0.66, 0.82, n_macro) * smoothstep(0.88, 0.97, n_w.y) * wet;
	col *= mix(1.0, 0.62, max(wet * (0.45 + 0.55 * cliff), puddle * 0.7));

	// Subtle world-space finite-difference normal map rotated properly into VIEW SPACE!
	float eps = 0.28;
	float hx = tri_height(wpos + vec3(eps, 0.0, 0.0), n_w);
	float hy = tri_height(wpos + vec3(0.0, eps, 0.0), n_w);
	float hz = tri_height(wpos + vec3(0.0, 0.0, eps), n_w);
	vec3 grad = vec3(h0 - hx, h0 - hy, h0 - hz) * (1.25 + cliff * 1.65);
	vec3 n_pert_ws = normalize(n_w + grad * (1.0 - puddle * 0.92));

	// Crevice Ambient Occlusion
	float ao = clamp(0.55 + 0.45 * h0 - cliff * (1.0 - strata) * 0.25, 0.30, 1.0);

	// Cool blue-slate valley aerial perspective
	float dist = length(wpos - CAMERA_POSITION_WS);
	float aerial = smoothstep(200.0, 1050.0, dist);
	col = mix(col, u_mist_col, clamp(aerial * 0.52, 0.0, 0.56));

	ALBEDO = col;
	AO = ao;
	ROUGHNESS = clamp(mix(mix(mix(0.92, 0.66, cliff), 0.18, max(wet * 0.85, waterline * 0.72)), 0.03, puddle), 0.03, 1.0);
	SPECULAR = mix(0.28, 0.85, max(max(wet, waterline * 0.75), puddle));
	METALLIC = 0.0;
	NORMAL = normalize((VIEW_MATRIX * vec4(n_pert_ws, 0.0)).xyz);
}
