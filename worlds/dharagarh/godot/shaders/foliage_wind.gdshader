shader_type spatial;
render_mode cull_disabled, depth_prepass_alpha, diffuse_burley, specular_schlick_ggx;

// Alpha-scissor foliage cards (dry grass tussocks, thorny shrubs, acacia/banyan leaf cards) with wind sway.
// Works for both MultiMesh scatter (per-instance COLOR tint) and GLB tree cards. Mirrors patchWind in preview/app.js.

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform vec3 tint : source_color = vec3(1.0, 1.0, 1.0);
uniform float alpha_cut = 0.35;
uniform float wind_amp = 0.3;
uniform float wind_freq = 2.2;
uniform float u_time = 0.0;
uniform float u_wind = 0.3;
uniform float u_gust = 0.18;
uniform vec3 backlight_col : source_color = vec3(0.22, 0.18, 0.09);

varying vec3 v_tint;

void vertex() {
	vec3 origin = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float ph = origin.x * 0.21 + origin.z * 0.17;
	float sway = sin(u_time * wind_freq + ph) * 0.6 + sin(u_time * wind_freq * 2.3 + ph * 1.7) * 0.3;
	float gust = sin(u_time * 0.55 + origin.x * 0.05 + origin.z * 0.04) * 0.5 + 0.5;
	float bend = (u_wind * 0.55 + gust * u_gust) * wind_amp;
	float k = UV.y * UV.y;
	VERTEX.x += (sway * 0.55 + 0.8) * bend * k;
	VERTEX.z += (cos(u_time * wind_freq * 0.8 + ph) * 0.4 + 0.3) * bend * k * 0.6;
	// per-instance tint (MultiMesh instance colour arrives in COLOR; white for plain GLB meshes)
	v_tint = COLOR.rgb;
}

void fragment() {
	vec4 c = texture(albedo_tex, UV);
	ALBEDO = c.rgb * tint * v_tint;
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = alpha_cut;
	ROUGHNESS = 0.92;
	SPECULAR = 0.08;
	BACKLIGHT = backlight_col;
}
