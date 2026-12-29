shader_type sky;

uniform vec3 sky_top : source_color = vec3(0.05, 0.14, 0.30);
uniform vec3 sky_hor : source_color = vec3(0.85, 0.68, 0.52);
uniform vec3 fog_color : source_color = vec3(0.24, 0.33, 0.44);
uniform vec3 sun_dir = vec3(-0.96, 0.16, 0.24);
uniform vec3 sun_color : source_color = vec3(1.0, 0.75, 0.54);
uniform float sun_intensity = 1.0;
uniform float stars_amount = 0.45;
uniform float flash = 0.0;

float hash2(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash2(i);
	float b = hash2(i + vec2(1.0, 0.0));
	float c = hash2(i + vec2(0.0, 1.0));
	float d = hash2(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(vec2 p) {
	float s = 0.0;
	float a = 0.5;
	for (int i = 0; i < 4; i++) {
		s += a * noise2(p);
		p = p * 2.04 + vec2(17.1, 9.2);
		a *= 0.5;
	}
	return s;
}

void sky() {
	vec3 d = normalize(EYEDIR);
	float h = max(d.y, 0.0);
	vec3 col = mix(sky_top, sky_hor, pow(1.0 - h, 3.4));
	vec3 sd3 = normalize(sun_dir);
	float sd = max(dot(d, sd3), 0.0);
	col = mix(col, mix(fog_color, sky_hor, 0.50), (1.0 - smoothstep(-0.05, 0.40, d.y)) * 0.80);
	col += sun_color * (smoothstep(0.99905, 0.99962, sd) * 2.3 + pow(sd, 220.0) * 0.36 + pow(sd, 12.0) * 0.13) * sun_intensity;

	vec2 cuv = d.xz / (abs(d.y) + 0.22);
	float cov = fbm(cuv * 0.85 + vec2(TIME * 0.006, TIME * 0.002)) * 0.65
		+ fbm(cuv * 2.4 + vec2(-TIME * 0.01, 0.0)) * 0.35;
	float band = smoothstep(0.01, 0.10, d.y) * (1.0 - smoothstep(0.24, 0.56, d.y));
	float cum = smoothstep(0.47, 0.72, cov) * band;
	vec3 clit = mix(sky_hor * 1.02, vec3(0.86, 0.90, 1.0) * (0.62 + 0.28 * sun_intensity), 0.45 + 0.4 * pow(sd, 3.0));
	vec3 cshd = mix(fog_color * 0.72, mix(sky_hor, sky_top, 0.42) * 0.8, 0.45);
	col = mix(col, mix(cshd, clit, smoothstep(0.47, 0.78, cov)), cum * 0.78);

	if (stars_amount > 0.01) {
		vec2 sc = vec2(atan(d.z, d.x) * 1.9, d.y * 3.4) * 96.0;
		vec2 ci = floor(sc);
		vec2 cf = fract(sc) - 0.5;
		float h1 = hash2(ci);
		float pt = step(0.935, h1) * smoothstep(0.17, 0.02, length(cf));
		float star = pt * smoothstep(0.03, 0.28, d.y) * (1.0 - cum * 0.85);
		col += vec3(0.82, 0.90, 1.0) * star * stars_amount * 1.1;
	}
	col += vec3(0.55, 0.68, 0.95) * flash * 0.45;
	COLOR = col;
}
