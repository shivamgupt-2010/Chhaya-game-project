shader_type spatial;
render_mode cull_disabled, depth_draw_opaque, diffuse_burley, specular_schlick_ggx;

// Lake Dharagarh Forward+ water shader:
//   - Bathymetry-based turquoise shallows -> deep emerald-teal abyss
//   - Animated multi-octave flowing ripple normal + SSR-compatible roughness/specular
//   - Crisp animated shoreline foam ring & waterfall plunge agitation

uniform float u_time = 0.0;
uniform vec3 u_cam = vec3(0.0);
uniform vec3 u_sun_dir = vec3(0.0, 0.3, -0.9);
uniform vec3 u_sun_col : source_color = vec3(1.0, 0.85, 0.64);
uniform vec3 u_hor : source_color = vec3(0.76, 0.80, 0.86);
uniform vec3 u_sky : source_color = vec3(0.18, 0.33, 0.55);
uniform vec2 u_center = vec2(-150.0, -290.0);
uniform float u_radius = 87.36;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 dp = wpos.xz - u_center;
	float dist_c = length(dp);
	if (dist_c > u_radius) {
		discard;
	}
	float shore = clamp((dist_c - u_radius * 0.70) / (u_radius * 0.30), 0.0, 1.0);
	vec2 p = wpos.xz;
	float wx = 0.50 * cos(p.x * 0.92 + p.y * 0.61 + u_time * 1.15)
		+ 0.32 * cos(p.x * 2.4 - p.y * 1.65 - u_time * 1.8)
		+ 0.22 * sin(p.x * 5.8 + p.y * 4.5 + u_time * 2.8);
	float wz = 0.50 * cos(p.y * 1.06 - p.x * 0.52 - u_time * 1.05)
		+ 0.32 * cos(p.y * 2.7 + p.x * 1.85 + u_time * 1.7)
		+ 0.22 * sin(p.y * 5.2 - p.x * 4.1 + u_time * 2.5);
	vec3 n = normalize(vec3(wx * 0.042, 1.0, wz * 0.042));
	vec3 v = normalize(u_cam - wpos);
	float ndv = clamp(dot(n, v), 0.0, 1.0);
	float fres = 0.04 + 0.96 * pow(1.0 - ndv, 4.5);

	// Turquoise shallows -> deep emerald-teal water body
	vec3 shallow_col = vec3(0.055, 0.28, 0.26);
	vec3 deep_col = vec3(0.012, 0.068, 0.095) * (0.88 + 0.12 * sin(p.x * 0.12 + p.y * 0.14));
	vec3 body = mix(deep_col, shallow_col, smoothstep(0.15, 0.92, shore));

	vec3 r = reflect(-v, n);
	vec3 refl = mix(u_hor, u_sky, clamp(0.28 + 0.72 * pow(clamp(r.y, 0.0, 1.0), 0.45), 0.0, 1.0));
	refl *= vec3(0.68, 0.78, 0.88);
	vec3 col = mix(body, refl, clamp(fres * 0.82, 0.0, 0.72));

	// Animated shoreline foam bands
	float wave = sin(dist_c * 1.65 - u_time * 2.1 + sin(p.x * 0.35 + p.y * 0.29) * 1.8);
	float foam = smoothstep(0.76, 0.97, shore) * smoothstep(0.15, 0.85, wave + 0.45);
	col = mix(col, vec3(0.86, 0.91, 0.94), foam * 0.72);

	// Tight golden sun glints
	vec3 h = normalize(u_sun_dir + v);
	float nh = clamp(dot(n, h), 0.0, 1.0);
	col += u_sun_col * (pow(nh, 680.0) * 0.75 + pow(nh, 42.0) * 0.04);

	ALBEDO = col;
	ROUGHNESS = mix(0.06, 0.42, foam);
	METALLIC = 0.0;
	SPECULAR = 0.85;
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
}
