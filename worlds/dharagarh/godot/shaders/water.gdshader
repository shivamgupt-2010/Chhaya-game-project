shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_opaque;

// Lake Dharagarh: deep teal body, sky/horizon fresnel, fine animated ripple normal, tight sun-glitter path.
// Scene exponential fog is applied by the engine on top (same fog colour/density as the rest of the world).

uniform float u_time = 0.0;
uniform vec3 u_cam = vec3(0.0);
uniform vec3 u_sun_dir = vec3(0.0, 0.3, -0.9);
uniform vec3 u_sun_col : source_color = vec3(1.0, 0.81, 0.62);
uniform vec3 u_hor : source_color = vec3(0.94, 0.74, 0.55);
uniform vec3 u_sky : source_color = vec3(0.21, 0.32, 0.50);
uniform vec2 u_center = vec2(-150.0, -290.0);
uniform float u_radius = 87.36;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 dp = wpos.xz - u_center;
	if (dot(dp, dp) > u_radius * u_radius) {
		discard;
	}
	vec2 p = wpos.xz;
	float wx = 0.50 * cos(p.x * 0.95 + p.y * 0.63 + u_time * 1.1)
		+ 0.32 * cos(p.x * 2.3 - p.y * 1.55 - u_time * 1.7)
		+ 0.22 * sin(p.x * 5.7 + p.y * 4.4 + u_time * 2.6);
	float wz = 0.50 * cos(p.y * 1.08 - p.x * 0.54 - u_time * 1.0)
		+ 0.32 * cos(p.y * 2.6 + p.x * 1.85 + u_time * 1.6)
		+ 0.22 * sin(p.y * 5.1 - p.x * 4.2 + u_time * 2.4);
	vec3 n = normalize(vec3(wx * 0.034, 1.0, wz * 0.034));
	vec3 v = normalize(u_cam - wpos);
	float ndv = clamp(dot(n, v), 0.0, 1.0);
	float fres = 0.03 + 0.97 * pow(1.0 - ndv, 5.0);
	vec3 r = reflect(-v, n);
	// sky reflection leans toward the darker upper sky + is dimmed/cooled by the water body so the lake stays teal
	vec3 refl = mix(u_hor, u_sky, clamp(0.30 + 0.70 * pow(clamp(r.y, 0.0, 1.0), 0.5), 0.0, 1.0));
	refl *= vec3(0.60, 0.72, 0.80);
	vec3 deep = vec3(0.014, 0.058, 0.072) * (0.88 + 0.12 * sin(p.x * 0.11 + p.y * 0.13));
	vec3 col = mix(deep, refl, clamp(fres, 0.0, 0.60));
	// sun glitter: tight sparkles along the sun path plus a faint broad sheen
	vec3 h = normalize(u_sun_dir + v);
	float nh = clamp(dot(n, h), 0.0, 1.0);
	col += u_sun_col * (pow(nh, 520.0) * 0.50 + pow(nh, 34.0) * 0.028);
	ALBEDO = col;
}
