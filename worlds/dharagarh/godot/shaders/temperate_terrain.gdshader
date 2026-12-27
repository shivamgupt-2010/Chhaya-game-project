shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_back;

// Dharagarh V2.1 — Cool Temperate Mountain Terrain
// Implements: Noise displacement detail, PBR weathering, Crevice AO, Strata cliffs, Rain wetness & Aerial haze
uniform float u_rain_wetness = 0.25;
uniform vec3 u_mist_col : source_color = vec3(0.44, 0.54, 0.65);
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
	float a = hash21(i);
	float b = hash21(i + vec2(1.0, 0.0));
	float c = hash21(i + vec2(0.0, 1.0));
	float d = hash21(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

void vertex() {
	vec3 wp0 = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	// Subtle procedural noise micro-displacement along normal for natural organic rock/soil feel
	float nd = vnoise(wp0.xz * 0.18) * 2.0 - 1.0;
	VERTEX += NORMAL * nd * u_disp_amp * 0.35;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vcol = COLOR.rgb;
}

void fragment() {
	float n1 = vnoise(wpos.xz * 0.14);
	float n2 = vnoise(wpos.xz * 0.68);
	float n3 = vnoise(wpos.xy * 0.28 + wpos.z * 0.22);
	float micro = 0.80 + 0.24 * n1 + 0.14 * n2;

	// Sedimentary rock strata weathering on steep cliffs
	float cliff = smoothstep(0.68, 0.30, wnrm.y);
	float strata = 0.5 + 0.5 * sin(wpos.y * 0.58 + n1 * 3.4 + sin(wpos.x * 0.02 + wpos.z * 0.018) * 2.6);
	vec3 col = vcol * micro;
	col = mix(col, col * (0.72 + 0.42 * strata), cliff * 0.88);

	// Weathering: velvet moss on upward cool humid ledges + damp darkening near river gorge waterline
	float moss = smoothstep(0.58, 0.90, wnrm.y) * smoothstep(0.25, 0.82, n1) * (1.0 - smoothstep(340.0, 430.0, wpos.y));
	col = mix(col, vec3(0.13, 0.28, 0.09) * micro, moss * 0.48);
	float waterline = 1.0 - smoothstep(186.0, 204.0, wpos.y);
	col *= mix(1.0, 0.62, waterline * (0.4 + 0.6 * cliff));

	// Crevice / micro Ambient Occlusion
	float ao = clamp(0.62 + 0.38 * n2 - cliff * (1.0 - strata) * 0.22, 0.35, 1.0);

	// Dynamic rain wetness response
	float wet = clamp(u_rain_wetness, 0.0, 1.0);
	col *= mix(1.0, 0.66, wet * (0.45 + 0.55 * cliff));

	// Cool blue-slate valley aerial perspective (matches global volumetric haze)
	float dist = length(wpos - CAMERA_POSITION_WS);
	float aerial = smoothstep(190.0, 980.0, dist);
	col = mix(col, u_mist_col, clamp(aerial * 0.55, 0.0, 0.60));

	// Finite-difference procedural Normal Map (crisp cliff cracks & soil relief!)
	float h0 = n1 * 0.65 + n2 * 0.35;
	float hx = vnoise((wpos.xz + vec2(0.45, 0.0)) * 0.14) * 0.65 + vnoise((wpos.xz + vec2(0.45, 0.0)) * 0.68) * 0.35;
	float hz = vnoise((wpos.xz + vec2(0.0, 0.45)) * 0.14) * 0.65 + vnoise((wpos.xz + vec2(0.0, 0.45)) * 0.68) * 0.35;
	vec3 nmap = vec3((h0 - hx) * (1.2 + cliff * 1.4), 0.0, (h0 - hz) * (1.2 + cliff * 1.4));
	NORMAL = normalize(NORMAL + nmap);

	// Spatially varying Roughness Map (glossy rain puddles on flat ground vs matte velvet moss!)
	float puddle = smoothstep(0.68, 0.84, n1) * smoothstep(0.86, 0.96, wnrm.y) * wet;
	col = mix(col, col * 0.58, puddle * 0.72);

	ALBEDO = col;
	AO = ao;
	ROUGHNESS = clamp(mix(mix(mix(0.92, 0.70, cliff), 0.20, max(wet * 0.82, waterline * 0.65)), 0.05, puddle), 0.05, 1.0);
	SPECULAR = mix(0.24, 0.92, max(max(wet, waterline * 0.7), puddle));
	METALLIC = 0.0;
}
