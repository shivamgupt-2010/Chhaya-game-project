shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_back;

// Dharagarh V2 — Cool Temperate Mountain Terrain (Vertex Biome Splat + Rain Wetness + Valley Mist)
uniform float u_rain_wetness = 0.25;
uniform vec3 u_mist_col : source_color = vec3(0.46, 0.56, 0.66);
uniform float u_time = 0.0;

varying vec3 wpos;
varying vec3 wnrm;
varying vec3 vcol;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vcol = COLOR.rgb;
}

void fragment() {
	// Micro surface variation breaks up chunk triangles cleanly at close range
	float n1 = sin(wpos.x * 0.42 + sin(wpos.z * 0.31) * 1.4) * sin(wpos.z * 0.37 + 0.5);
	float n2 = sin(wpos.x * 1.85 + wpos.z * 1.55) * 0.5 + 0.5;
	float micro = 0.88 + 0.14 * n1 + 0.08 * n2;

	// Steep rocky cliff sedimentary strata
	float cliff = smoothstep(0.66, 0.32, wnrm.y);
	float strata = 0.5 + 0.5 * sin(wpos.y * 0.62 + sin(wpos.x * 0.018 + wpos.z * 0.015) * 3.1);
	vec3 col = vcol * micro;
	col = mix(col, col * (0.76 + 0.34 * strata), cliff * 0.85);

	// Upward-facing velvet moss boost in cool humid valleys & crevices
	float moss = smoothstep(0.62, 0.90, wnrm.y) * smoothstep(0.2, 0.8, 0.5 + 0.5 * n1) * (1.0 - smoothstep(340.0, 430.0, wpos.y));
	col = mix(col, vec3(0.14, 0.28, 0.10) * micro, moss * 0.45);

	// Rain darkening & sheen (smoothly ramps via global u_rain_wetness)
	float wet = clamp(u_rain_wetness, 0.0, 1.0);
	col *= mix(1.0, 0.68, wet * (0.45 + 0.55 * cliff));

	// Cool blue-slate valley aerial perspective
	float dist = length(wpos - CAMERA_POSITION_WS);
	float aerial = smoothstep(190.0, 960.0, dist);
	col = mix(col, u_mist_col, clamp(aerial * 0.58, 0.0, 0.62));

	ALBEDO = col;
	ROUGHNESS = clamp(mix(mix(0.92, 0.72, cliff), 0.24, wet * 0.78), 0.18, 1.0);
	SPECULAR = mix(0.22, 0.62, wet);
	METALLIC = 0.0;
}
