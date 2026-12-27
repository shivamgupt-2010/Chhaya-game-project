shader_type sky;

// Dharagarh procedural sky — same model as preview/app.js: top/horizon gradient, broad horizon haze tinted
// with the scene fog so distant ranges dissolve into the sky band, restrained sun disc + corona, stretched
// cirrus + broken stratocumulus with eroded edges, and a low dust veil for the storm beat.

uniform vec3 top : source_color = vec3(0.29, 0.47, 0.68);
uniform vec3 hor : source_color = vec3(0.94, 0.83, 0.68);
uniform vec3 fog_c : source_color = vec3(0.78, 0.74, 0.68);
uniform vec3 sun_col : source_color = vec3(1.0, 0.89, 0.76);
uniform vec3 sun_dir = vec3(0.0, 0.4, -0.9);
uniform float sun_i = 1.0;
uniform float dust = 0.14;
uniform float u_time = 0.0;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash(i);
	float b = hash(i + vec2(1.0, 0.0));
	float c = hash(i + vec2(0.0, 1.0));
	float d = hash(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(vec2 p) {
	float a = 0.5;
	float s = 0.0;
	for (int i = 0; i < 5; i++) {
		s += a * vnoise(p);
		p = p * 2.03 + vec2(17.1, 9.2);
		a *= 0.5;
	}
	return s;
}

void sky() {
	vec3 d = normalize(EYEDIR);
	float h = max(d.y, 0.0);
	float t = pow(1.0 - h, 3.6);
	vec3 col = mix(top, hor, t);

	vec3 sd3 = normalize(sun_dir);
	float sd = max(dot(d, sd3), 0.0);

	// broad horizon haze up to ~20 deg, fog colour warmed toward the horizon colour
	col = mix(col, mix(fog_c, hor, 0.55), (1.0 - smoothstep(-0.05, 0.42, d.y)) * 0.78);

	// sun disc + restrained corona
	col += sun_col * (pow(sd, 1800.0) * 9.0 + pow(sd, 64.0) * 0.32 + pow(sd, 6.0) * 0.16) * sun_i;

	// cloud layers: stretched cirrus + broken stratocumulus with eroded edges
	vec2 cuv = d.xz / (abs(d.y) + 0.22);
	float w1 = fbm(cuv * 0.85 + vec2(u_time * 0.006, u_time * 0.002));
	float w2 = fbm(cuv * 2.3 + vec2(-u_time * 0.010, u_time * 0.003) + 11.0);
	float w3 = fbm(cuv * 6.2 + 3.0 + vec2(u_time * 0.012, 0.0));
	float cov = w1 * 0.58 + w2 * 0.29 + w3 * 0.13;
	vec2 suv = vec2(cuv.x * 0.34, cuv.y * 1.9);
	float cir = fbm(suv * 1.1 + vec2(u_time * 0.009, 0.0)) * 0.7 + fbm(suv * 3.3 + 4.0) * 0.3;
	float cirrus = smoothstep(0.50, 0.76, cir) * (1.0 - smoothstep(0.30, 0.85, d.y));
	float band = smoothstep(0.012, 0.11, d.y) * (1.0 - smoothstep(0.26, 0.58, d.y));
	float cum = smoothstep(0.49, 0.70, cov) * band;
	float lit = smoothstep(0.49, 0.78, cov);
	vec3 cloud_lit = mix(hor * 1.02, vec3(1.0, 0.985, 0.96) * (0.84 + 0.20 * sun_i), 0.55 + 0.35 * pow(sd, 3.0));
	vec3 cloud_shade = mix(fog_c * 0.74, mix(hor, top, 0.35) * 0.86, 0.45) + vec3(0.015, 0.018, 0.030);
	vec3 ccol = mix(cloud_shade, cloud_lit, lit);
	ccol += sun_col * pow(sd, 7.0) * 0.26 * sun_i * (0.35 + 0.65 * lit);
	col = mix(col, hor * 1.04 + sun_col * 0.05, cirrus * 0.40);
	col = mix(col, ccol, cum * 0.80);

	// dust veil in the storm beat, thickest low on the horizon
	float veil = dust * (0.20 + 0.55 * (1.0 - smoothstep(0.0, 0.55, d.y)));
	col = mix(col, fog_c * (0.90 + 0.14 * vnoise(cuv * 2.2 + u_time * 0.05)), clamp(veil, 0.0, 0.92));

	// below horizon fades into ground haze
	col = mix(col, fog_c * 0.86, smoothstep(0.0, -0.10, d.y));

	COLOR = col;
}
