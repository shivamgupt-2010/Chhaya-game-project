shader_type spatial;
render_mode cull_disabled, depth_draw_opaque, diffuse_burley, specular_schlick_ggx;

// Flowing cool alpine rivers & Shivkund Lake (SSR-ready Forward+ shader + rain ripples)
uniform float u_time = 0.0;
uniform float u_flow_speed = 1.6;
uniform float u_rain_wetness = 0.25;
uniform vec3 u_deep_col : source_color = vec3(0.03, 0.14, 0.20);
uniform vec3 u_shallow_col : source_color = vec3(0.11, 0.34, 0.38);
uniform vec3 u_foam_col : source_color = vec3(0.88, 0.94, 0.97);

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 fuv = vec2(UV.x * 4.0, UV.y * 2.5 - u_time * u_flow_speed);
	float r1 = sin(fuv.x * 6.2 + fuv.y * 4.5 + sin(wpos.z * 0.25) * 1.6);
	float r2 = cos(fuv.x * 11.0 - fuv.y * 7.8 + u_time * 1.4);
	// Rain droplet ring ripples when raining
	float rain_rip = sin(length(fract(wpos.xz * 0.55) - 0.5) * 28.0 - u_time * 11.0) * u_rain_wetness * 0.35;
	vec3 n_ws = normalize(vec3((r1 * 0.06 + r2 * 0.04 + rain_rip * 0.05), 1.0, (r2 * 0.05 - r1 * 0.04 + rain_rip * 0.05)));

	float bank = abs(UV.x - 0.5) * 2.0;
	float foam = smoothstep(0.62, 0.96, r1 * 0.4 + r2 * 0.3 + bank * 0.55);
	vec3 col = mix(u_deep_col, u_shallow_col, smoothstep(0.25, 0.85, bank));
	col = mix(col, u_foam_col, foam * 0.52);

	ALBEDO = col;
	ROUGHNESS = mix(0.06, 0.38, foam);
	SPECULAR = 0.88;
	METALLIC = 0.0;
	NORMAL = normalize((VIEW_MATRIX * vec4(n_ws, 0.0)).xyz);
}
