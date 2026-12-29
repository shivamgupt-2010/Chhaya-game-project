// JALMANDAL — The Water Kingdom · CHHAYA cinematic world preview (Three.js r170)
// Drowned caldera-lake city at blue hour: heavy SSAO, PMREM IBL, depth/caustic/foam water, rain, mist, god-rays, rigged guardian.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { createFaunaSystem } from './fauna.js';

// ------------------------------------------------------------------ height-aware exponential fog (lake mist hugs the water, cliffs rise out of it)
THREE.ShaderChunk.fog_pars_vertex = `#ifdef USE_FOG
	varying float vFogDepth;
	varying float vFogY;
#endif`;
THREE.ShaderChunk.fog_vertex = `#ifdef USE_FOG
	vFogDepth = - mvPosition.z;
	#ifdef USE_INSTANCING
		vFogY = (modelMatrix * instanceMatrix * vec4(transformed, 1.0)).y;
	#else
		vFogY = (modelMatrix * vec4(transformed, 1.0)).y;
	#endif
#endif`;
THREE.ShaderChunk.fog_pars_fragment = `#ifdef USE_FOG
	uniform vec3 fogColor;
	varying float vFogDepth;
	varying float vFogY;
	#ifdef FOG_EXP2
		uniform float fogDensity;
	#else
		uniform float fogNear;
		uniform float fogFar;
	#endif
#endif`;
THREE.ShaderChunk.fog_fragment = `#ifdef USE_FOG
	{
		float fogDist = max(vFogDepth, 0.0);
		float fogK = 0.052;
		float fogDen = fogDensity * 1.20;
		float dyF = vFogY - cameraPosition.y;
		float eC = exp(-fogK * max(cameraPosition.y, 0.0));
		float eF = exp(-fogK * max(vFogY, 0.0));
		float integ = abs(dyF) < 0.08 ? fogDen * eF * fogDist : fogDen * fogDist * (eC - eF) / (fogK * dyF);
		#ifdef FOG_EXP2
			float fogFactor = 1.0 - exp(-(fogDensity * fogDensity * fogDist * fogDist * 0.56 + integ));
		#else
			float fogFactor = smoothstep(fogNear, fogFar, fogDist);
		#endif
		gl_FragColor.rgb = mix(gl_FragColor.rgb, fogColor, clamp(fogFactor, 0.0, 1.0));
	}
#endif`;

const $ = s => document.querySelector(s);
const params = new URLSearchParams(location.search);
const IS_SHOT = !!params.get('shot');
if (IS_SHOT) document.body.classList.add('shot');
const Q = params.get('q') || 'high';
const LOWQ = Q === 'low' || Q === 'min';
const MINQ = Q === 'min';
const FIX_W = parseInt(params.get('w') || '0', 10), FIX_H = parseInt(params.get('h') || '0', 10);
const errBox = $('#err');
window.__ERRORS = [];
function showErr(e) {
  const t = (e && e.stack) || String(e);
  window.__ERRORS.push(t);
  if (errBox) errBox.textContent = window.__ERRORS.slice(-3).join('\n');
  console.error(e);
}
window.addEventListener('error', ev => showErr(ev.error || ev.message));
window.addEventListener('unhandledrejection', ev => showErr(ev.reason));

// ------------------------------------------------------------------ renderer
const renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'default', failIfMajorPerformanceCaveat: false, preserveDrawingBuffer: IS_SHOT });
if (FIX_W && FIX_H) { renderer.setPixelRatio(1); renderer.setSize(FIX_W, FIX_H, false); renderer.domElement.style.width = '100%'; renderer.domElement.style.height = '100%'; }
else { renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2)); renderer.setSize(window.innerWidth, window.innerHeight); }
renderer.shadowMap.enabled = !MINQ;
renderer.shadowMap.type = LOWQ ? THREE.PCFShadowMap : THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.NoToneMapping;
renderer.outputColorSpace = THREE.SRGBColorSpace;
$('#app').appendChild(renderer.domElement);
const MAX_ANISO = Math.min(16, renderer.capabilities.getMaxAnisotropy() || 4);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(66, (FIX_W && FIX_H) ? FIX_W / FIX_H : window.innerWidth / window.innerHeight, 0.08, 5200);
window.__T = { THREE, scene, camera, renderer };

// ------------------------------------------------------------------ post-processing (HDR target + heavy multi-tap SSAO + ACES grade/vignette/grain)
const rtSize = () => { const s = new THREE.Vector2(); renderer.getDrawingBufferSize(s); return s; };
const AO_ON = !LOWQ && !MINQ;
const depthTex = new THREE.DepthTexture(1, 1, THREE.UnsignedIntType);
depthTex.minFilter = THREE.NearestFilter; depthTex.magFilter = THREE.NearestFilter;
let rt = new THREE.WebGLRenderTarget(rtSize().x, rtSize().y, { type: THREE.HalfFloatType, samples: AO_ON ? 4 : 0, depthBuffer: true });
if (AO_ON) rt.depthTexture = depthTex;
const aoU = {
  tDepth: { value: depthTex }, uInvProj: { value: new THREE.Matrix4() }, uProj: { value: new THREE.Matrix4() },
  uRes: { value: new THREE.Vector2(2, 2) }, uSeed: { value: 0 }, uRadius: { value: 1.15 }, uStrength: { value: 1.35 },
};
let aoRT = new THREE.WebGLRenderTarget(2, 2, { type: THREE.UnsignedByteType, depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
const aoScene = new THREE.Scene(), aoCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const aoMat = new THREE.ShaderMaterial({
  uniforms: aoU, depthTest: false, depthWrite: false,
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`,
  fragmentShader: `
    varying vec2 vUv; uniform sampler2D tDepth; uniform mat4 uInvProj, uProj; uniform vec2 uRes; uniform float uSeed, uRadius, uStrength;
    float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
    vec3 vpos(vec2 uv){ float d = texture2D(tDepth, uv).x; vec4 p = uInvProj * vec4(uv * 2.0 - 1.0, d * 2.0 - 1.0, 1.0); return p.xyz / p.w; }
    void main(){
      float d = texture2D(tDepth, vUv).x;
      if (d >= 0.99999) { gl_FragColor = vec4(1.0); return; }
      vec3 p = vpos(vUv);
      vec2 px = 1.0 / uRes;
      vec3 pr = vpos(vUv + vec2(px.x, 0.0)), pu = vpos(vUv + vec2(0.0, px.y));
      vec3 n = normalize(cross(pr - p, pu - p));
      if (dot(n, p) > 0.0) n = -n;
      vec3 t1 = normalize(abs(n.y) < 0.9 ? cross(n, vec3(0.0, 1.0, 0.0)) : cross(n, vec3(1.0, 0.0, 0.0)));
      vec3 t2 = cross(n, t1);
      float dist = -p.z;
      float fade = 1.0 - smoothstep(60.0, 120.0, dist);
      float rot = hash(gl_FragCoord.xy + uSeed) * 6.2831;
      float occ = 0.0, occClose = 0.0;
      for (int i = 0; i < 18; i++) {
        float fi = float(i);
        float a = fi * 2.399963 + rot;
        float rr = hash(vec2(fi * 7.13, uSeed + 1.0));
        float r = uRadius * (0.14 + 0.86 * rr * rr);
        vec3 sdir = t1 * cos(a) + t2 * sin(a);
        float lift = 0.10 + 0.70 * hash(vec2(fi * 3.71, uSeed + 5.0));
        vec3 sp = p + (sdir * 0.92 + n * lift) * r;
        vec4 clip = uProj * vec4(sp, 1.0);
        vec2 suv = clip.xy / clip.w * 0.5 + 0.5;
        if (suv.x < 0.0 || suv.x > 1.0 || suv.y < 0.0 || suv.y > 1.0) continue;
        float od = texture2D(tDepth, suv).x;
        if (od >= 0.99999) continue;
        float oz = vpos(suv).z;
        float dz = oz - sp.z;
        float range = smoothstep(0.0, 0.55, uRadius * 2.0 - abs(oz - p.z));
        float wgt = 1.0 - rr * 0.55;
        if (dz > 0.03 && dz < uRadius * 2.4) occ += range * wgt;
        if (dz > 0.03 && dz < uRadius * 0.55) occClose += range;
      }
      float ao = 1.0 - (occ / 18.0) * 2.6 * uStrength - (occClose / 18.0) * 2.2 * uStrength;
      ao = mix(1.0, clamp(ao, 0.16, 1.0), fade);
      gl_FragColor = vec4(ao, ao, ao, 1.0);
    }`
});
aoScene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), aoMat));

const postScene = new THREE.Scene();
const postCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const postUniforms = {
  tDiffuse: { value: rt.texture }, tAO: { value: aoRT.texture }, uAO: { value: AO_ON ? 0.92 : 0.0 }, uAOPx: { value: new THREE.Vector2(1, 1) },
  uExposure: { value: 1.0 }, uGrade: { value: new THREE.Vector3(1.0, 1.0, 1.0) },
  uVignette: { value: 0.24 }, uTime: { value: 0 }, uGrain: { value: 0.022 }, uSat: { value: 1.05 }, uContrast: { value: 1.05 },
  uTint: { value: new THREE.Color(1, 1, 1) }, uFlash: { value: 0.0 },
};
const postMat = new THREE.ShaderMaterial({
  uniforms: postUniforms, depthTest: false, depthWrite: false,
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`,
  fragmentShader: `
    varying vec2 vUv; uniform sampler2D tDiffuse, tAO; uniform float uExposure, uVignette, uTime, uGrain, uSat, uContrast, uAO, uFlash; uniform vec2 uAOPx; uniform vec3 uGrade, uTint;
    vec3 aces(vec3 x){ return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0); }
    float hash(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
    void main(){
      vec3 c = texture2D(tDiffuse, vUv).rgb * uExposure * uTint;
      if (uAO > 0.001) {
        // 9-tap softened half-res AO, weighted to keep contact shadows crisp without banding
        float ao = texture2D(tAO, vUv).r * 0.28
                 + texture2D(tAO, vUv + vec2(uAOPx.x, 0.0)).r * 0.13 + texture2D(tAO, vUv - vec2(uAOPx.x, 0.0)).r * 0.13
                 + texture2D(tAO, vUv + vec2(0.0, uAOPx.y)).r * 0.13 + texture2D(tAO, vUv - vec2(0.0, uAOPx.y)).r * 0.13
                 + texture2D(tAO, vUv + uAOPx * vec2(1.6, 1.6)).r * 0.05 + texture2D(tAO, vUv - uAOPx * vec2(1.6, 1.6)).r * 0.05
                 + texture2D(tAO, vUv + uAOPx * vec2(-1.6, 1.6)).r * 0.05 + texture2D(tAO, vUv + uAOPx * vec2(1.6, -1.6)).r * 0.05;
        float aoc = clamp(pow(ao, 1.18) + 0.06, 0.22, 1.0);
        // AO deepens crevices in the cool ambient; warm emissive light (lanterns) partially bypasses it
        c *= mix(1.0, aoc, uAO);
      }
      c = aces(c);
      c = c * 0.94 + 0.010;
      float l = dot(c, vec3(0.299, 0.587, 0.114));
      c = mix(c, vec3(l), smoothstep(0.78, 1.0, l) * 0.55);
      c = mix(vec3(l), c, uSat);
      c = (c - 0.5) * uContrast + 0.5;
      c *= uGrade;
      // split tone: cool teal shadows, faint warm highlights (blue-hour cinema look)
      c += vec3(0.020, 0.010, -0.004) * smoothstep(0.5, 1.0, l);
      float sh = 1.0 - smoothstep(0.04, 0.42, l);
      c += vec3(-0.004, 0.012, 0.028) * sh;
      c = mix(c, vec3(dot(c, vec3(0.299, 0.587, 0.114))), 0.12 * sh);
      c += vec3(0.5, 0.62, 0.86) * uFlash * 0.20;
      vec2 q = vUv - 0.5;
      float vig = 1.0 - uVignette * smoothstep(0.28, 0.92, dot(q, q) * 2.2);
      c *= vig;
      c += (hash(vUv * 1000.0 + fract(uTime) * 37.0) - 0.5) * uGrain;
      c = clamp(c, 0.0, 1.0);
      gl_FragColor = vec4(pow(c, vec3(1.0 / 2.2)), 1.0);
    }`
});
postScene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), postMat));

// ------------------------------------------------------------------ image-based lighting: bake each beat's sky/water palette into a PMREM env
const pmrem = new THREE.PMREMGenerator(renderer);
const envCache = new Map();
function envForState(key) {
  if (envCache.has(key)) return envCache.get(key);
  const s = STATES[key], W = 48, H = 24, data = new Float32Array(W * H * 4);
  const top = new THREE.Color(s.skyTop), hor = new THREE.Color(s.skyHor), fog = new THREE.Color(s.fogColor), gnd = new THREE.Color(s.hemiGnd), sunC = new THREE.Color(s.sunColor);
  const el = s.sunEl * Math.PI / 180, az = s.sunAz * Math.PI / 180;
  const sx = Math.sin(az) * Math.cos(el), sy = Math.sin(el), sz = -Math.cos(az) * Math.cos(el);
  const sunK = Math.min(1.25, s.sunEnergy / 2.0);
  const c = new THREE.Color();
  for (let j = 0; j < H; j++) {
    const phi = ((j + 0.5) / H - 0.5) * Math.PI, dy = Math.sin(phi), cy = Math.cos(phi);
    for (let i = 0; i < W; i++) {
      const th = ((i + 0.5) / W - 0.5) * Math.PI * 2;
      const dx = cy * Math.sin(th), dz = -cy * Math.cos(th);
      if (dy >= 0) {
        c.copy(top).lerp(hor, Math.pow(1 - dy, 3.0));
        c.lerp(fog, (1 - Math.min(1, dy / 0.45)) * 0.50);
        const sd = Math.max(0, dx * sx + dy * sy + dz * sz);
        const glow = (Math.pow(sd, 46) * 2.4 + Math.pow(sd, 7) * 0.42) * sunK;
        c.r += sunC.r * glow; c.g += sunC.g * glow; c.b += sunC.b * glow;
        c.multiplyScalar(1.15);
      } else {
        // lower hemisphere: lake + wet rock bounce, much darker than the desert
        const k = Math.min(1, -dy / 0.55);
        c.copy(hor).lerp(gnd, 0.50 + 0.50 * k).multiplyScalar(0.62 - 0.22 * k);
        c.lerp(fog, 0.32 * (1 - k));
      }
      const o = (j * W + i) * 4;
      data[o] = c.r; data[o + 1] = c.g; data[o + 2] = c.b; data[o + 3] = 1;
    }
  }
  const dt = new THREE.DataTexture(data, W, H, THREE.RGBAFormat, THREE.FloatType);
  dt.mapping = THREE.EquirectangularReflectionMapping; dt.minFilter = dt.magFilter = THREE.LinearFilter; dt.needsUpdate = true;
  const envRT = pmrem.fromEquirectangular(dt);
  dt.dispose();
  envCache.set(key, envRT.texture);
  return envRT.texture;
}

// ------------------------------------------------------------------ texture helpers
const texLoader = new THREE.TextureLoader();
const assetUrl = (u) => (typeof u === 'string' && u.startsWith('/assets/')) ? ('..' + u) : u;
function tex(url, { srgb = true, repeat = null, flipY = true } = {}) {
  url = assetUrl(url);
  const t = texLoader.load(url, undefined, undefined, e => showErr('tex ' + url + ' ' + (e.message || '')));
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  if (repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(repeat[0], repeat[1]); }
  if (!flipY) t.flipY = false;
  t.anisotropy = MAX_ANISO;
  return t;
}

// ------------------------------------------------------------------ world beats A..H (blue-hour weather states)
const STATES = {
  A: { name: 'A — BLUE HOUR · ARRIVAL', sunEl: 11, sunAz: 256, sunColor: '#ffc08a', sunEnergy: 3.15, skyTop: '#0e244c', skyHor: '#d8ad84', fogColor: '#3d536f', fogDensity: 0.00095,
       hemiSky: '#6a92c4', hemiGnd: '#3e3832', hemiEnergy: 1.28, wind: 0.28, gust: 0.20, exposure: 1.18, rain: 0.0, fireflies: 0.30, stars: 0.45, glow: 1.0, halo: 0.85, rays: 0.24, mist: 0.42, lightning: 0,
       grade: [0.97, 1.0, 1.05], sat: 1.06, contrast: 1.04, tint: [0.96, 1.0, 1.04] },
  B: { name: 'B — LANTERN DUSK', sunEl: 7, sunAz: 264, sunColor: '#ffaa76', sunEnergy: 2.80, skyTop: '#122242', skyHor: '#e2ab7e', fogColor: '#464e66', fogDensity: 0.00110,
       hemiSky: '#7088b8', hemiGnd: '#42372c', hemiEnergy: 1.18, wind: 0.36, gust: 0.26, exposure: 1.20, rain: 0.0, fireflies: 0.75, stars: 0.55, glow: 1.15, halo: 1.05, rays: 0.24, mist: 0.50, lightning: 0,
       grade: [1.0, 0.995, 1.02], sat: 1.08, contrast: 1.05, tint: [1.0, 0.99, 1.02] },
  C: { name: 'C — MONSOON DRIZZLE', sunEl: 18, sunAz: 248, sunColor: '#c4d3e6', sunEnergy: 2.25, skyTop: '#203248', skyHor: '#889db0', fogColor: '#55697b', fogDensity: 0.00145,
       hemiSky: '#7f9cb8', hemiGnd: '#3c444a', hemiEnergy: 1.24, wind: 0.72, gust: 0.55, exposure: 1.15, rain: 0.48, fireflies: 0.0, stars: 0.0, glow: 1.25, halo: 1.15, rays: 0.14, mist: 0.72, lightning: 0,
       grade: [0.96, 1.0, 1.04], sat: 0.96, contrast: 1.03, tint: [0.96, 1.0, 1.04] },
  D: { name: 'D — MOONRISE OVER JAL MAHAL', sunEl: 26, sunAz: 8, sunColor: '#c4dcff', sunEnergy: 3.15, skyTop: '#0b1c3a', skyHor: '#5a82b6', fogColor: '#304e70', fogDensity: 0.00090,
       hemiSky: '#749cd0', hemiGnd: '#424f5e', hemiEnergy: 1.52, wind: 0.26, gust: 0.16, exposure: 1.26, rain: 0.0, fireflies: 1.0, stars: 0.95, glow: 1.2, halo: 1.15, rays: 0.55, mist: 0.44, lightning: 0,
       grade: [0.97, 1.0, 1.05], sat: 1.05, contrast: 1.03, tint: [0.96, 0.995, 1.05] },
  E: { name: 'E — SANCTUM MIST', sunEl: 20, sunAz: 350, sunColor: '#c2dff4', sunEnergy: 2.50, skyTop: '#0e2238', skyHor: '#6a90a6', fogColor: '#486878', fogDensity: 0.00140,
       hemiSky: '#7aa6bc', hemiGnd: '#2e3c42', hemiEnergy: 1.28, wind: 0.20, gust: 0.10, exposure: 1.22, rain: 0.10, fireflies: 1.3, stars: 0.55, glow: 1.4, halo: 1.35, rays: 0.50, mist: 0.72, lightning: 0,
       grade: [0.96, 1.02, 1.04], sat: 1.07, contrast: 1.04, tint: [0.96, 1.02, 1.04] },
  F: { name: 'F — BAZAAR NIGHT', sunEl: 38, sunAz: 36, sunColor: '#adc6f0', sunEnergy: 2.00, skyTop: '#09152b', skyHor: '#304c72', fogColor: '#223650', fogDensity: 0.00105,
       hemiSky: '#5274a8', hemiGnd: '#38302a', hemiEnergy: 1.16, wind: 0.30, gust: 0.20, exposure: 1.26, rain: 0.0, fireflies: 0.85, stars: 1.0, glow: 1.5, halo: 1.45, rays: 0.38, mist: 0.45, lightning: 0,
       grade: [0.99, 0.985, 1.04], sat: 1.09, contrast: 1.05, tint: [0.98, 0.98, 1.04] },
  G: { name: 'G — STORM & SLUICE', sunEl: 20, sunAz: 238, sunColor: '#a2b6d2', sunEnergy: 1.75, skyTop: '#152234', skyHor: '#5a6c7e', fogColor: '#3f5260', fogDensity: 0.00175,
       hemiSky: '#6884a0', hemiGnd: '#343d44', hemiEnergy: 1.22, wind: 1.0, gust: 0.9, exposure: 1.22, rain: 1.0, fireflies: 0.0, stars: 0.0, glow: 1.35, halo: 1.25, rays: 0.14, mist: 0.82, lightning: 1,
       grade: [0.96, 0.995, 1.05], sat: 0.94, contrast: 1.05, tint: [0.95, 0.99, 1.05] },
  H: { name: 'H — DROWNED ECLIPSE', sunEl: 15, sunAz: 356, sunColor: '#a2c6e8', sunEnergy: 1.55, skyTop: '#08121d', skyHor: '#254a5c', fogColor: '#1a3240', fogDensity: 0.00165,
       hemiSky: '#46768c', hemiGnd: '#223238', hemiEnergy: 1.14, wind: 0.36, gust: 0.26, exposure: 1.34, rain: 0.16, fireflies: 1.5, stars: 1.0, glow: 1.65, halo: 1.55, rays: 0.52, mist: 0.72, lightning: 0,
       grade: [0.94, 1.0, 1.05], sat: 1.09, contrast: 1.05, tint: [0.94, 1.0, 1.05] },
};
const COLOR_KEYS = ['sunColor', 'skyTop', 'skyHor', 'fogColor', 'hemiSky', 'hemiGnd'];
const NUM_KEYS = ['sunEl', 'sunAz', 'sunEnergy', 'fogDensity', 'hemiEnergy', 'wind', 'gust', 'exposure', 'rain', 'fireflies', 'stars', 'glow', 'halo', 'rays', 'mist', 'lightning', 'sat', 'contrast'];
function cloneState(s) { const o = { ...s }; for (const k of COLOR_KEYS) o[k] = new THREE.Color(s[k]); o.grade = [...s.grade]; o.tint = [...s.tint]; return o; }
let cur = cloneState(STATES.A), target = cloneState(STATES.A), stateKey = 'A', blend = 1.0, prev = cloneState(STATES.A);
let flash = 0, flashT = 0;
function setState(k, instant = false) {
  if (!STATES[k]) return;
  stateKey = k;
  if (instant) { cur = cloneState(STATES[k]); target = cloneState(STATES[k]); prev = cloneState(STATES[k]); blend = 1.0; }
  else { prev = cloneState(cur); target = cloneState(STATES[k]); blend = 0.0; }
  const el = $('#beat'); if (el) el.textContent = STATES[k].name;
  scene.environment = envForState(k);
}
function blendState(dt) {
  if (blend >= 1.0) return;
  blend = Math.min(1.0, blend + dt / 1.8);
  const t = blend * blend * (3 - 2 * blend);
  for (const k of NUM_KEYS) cur[k] = prev[k] + (target[k] - prev[k]) * t;
  for (const k of COLOR_KEYS) cur[k].copy(prev[k]).lerp(target[k], t);
  for (let i = 0; i < 3; i++) { cur.grade[i] = prev.grade[i] + (target.grade[i] - prev.grade[i]) * t; cur.tint[i] = prev.tint[i] + (target.tint[i] - prev.tint[i]) * t; }
  cur.name = target.name;
}

// ------------------------------------------------------------------ lights + sky
const sun = new THREE.DirectionalLight('#ffb078', 2.0);
sun.castShadow = !MINQ;
sun.shadow.mapSize.set(LOWQ ? 1024 : (MINQ ? 1024 : 4096), LOWQ ? 1024 : (MINQ ? 1024 : 4096));
sun.shadow.camera.near = 10; sun.shadow.camera.far = 520;
sun.shadow.camera.left = -62; sun.shadow.camera.right = 62; sun.shadow.camera.top = 62; sun.shadow.camera.bottom = -62;
sun.shadow.bias = -0.0005; sun.shadow.normalBias = 0.55; sun.shadow.radius = 2.2;
scene.add(sun, sun.target);
const hemi = new THREE.HemisphereLight('#5b82b4', '#2b2723', 0.9);
scene.add(hemi);
// cool water bounce from below lights up undersides of arches, eaves and cliffs (no shadows, cheap fill)
const bounce = new THREE.DirectionalLight('#4f8ea6', 0.35);
scene.add(bounce, bounce.target);
// hero rim light behind the guardian on the arrival terrace
const rimLight = new THREE.PointLight('#ffd2a0', 12, 10, 2.0);
rimLight.position.set(-2.0, 10.5, 131.6);
scene.add(rimLight);
const lamp = new THREE.SpotLight('#ffd9b0', 0, 32, 0.6, 0.55, 1.3);
lamp.position.set(0.25, -0.15, 0.1); camera.add(lamp); scene.add(camera);
lamp.target.position.set(0, -0.1, -1); camera.add(lamp.target);
let lampOn = false, boatMode = false, poolIdx = 0;

const skyUniforms = {
  top: { value: new THREE.Color('#0d2145') }, hor: { value: new THREE.Color('#e8a26c') }, fogC: { value: new THREE.Color('#33465f') },
  sunDir: { value: new THREE.Vector3(0, 0.4, -1) }, sunCol: { value: new THREE.Color('#ffb078') },
  sunI: { value: 1.0 }, mist: { value: 0.2 }, uTime: { value: 0 }, uStars: { value: 0.4 }, uFlash: { value: 0 },
};
const sky = new THREE.Mesh(new THREE.SphereGeometry(4200, 48, 24), new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false, fog: false, uniforms: skyUniforms,
  vertexShader: `varying vec3 vDir; void main(){ vDir = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
  fragmentShader: `
    varying vec3 vDir; uniform vec3 top, hor, sunDir, sunCol, fogC; uniform float sunI, mist, uTime, uStars, uFlash;
    float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7))) * 43758.5453); }
    float noise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
      return mix(mix(hash(i),hash(i+vec2(1,0)),f.x), mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x), f.y); }
    float fbm(vec2 p){ float a=0.5, s=0.0; for(int i=0;i<5;i++){ s+=a*noise(p); p=p*2.03+vec2(17.1,9.2); a*=0.5; } return s; }
    void main(){
      vec3 d = normalize(vDir);
      float h = max(d.y, 0.0);
      float t = pow(1.0 - h, 3.4);
      vec3 col = mix(top, hor, t);
      vec3 sd3 = normalize(sunDir);
      float sd = max(dot(d, sd3), 0.0);
      // horizon haze band matches the scene fog so distant cliffs dissolve into the sky
      col = mix(col, mix(fogC, hor, 0.50), (1.0 - smoothstep(-0.05, 0.40, d.y)) * 0.80);
      // moon / low sun disc + crisp soft corona (no white blowout)
      col += sunCol * (smoothstep(0.99905, 0.99962, sd) * 2.3 + pow(sd, 220.0) * 0.36 + pow(sd, 12.0) * 0.13) * sunI;
      // cloud layers: stretched cirrus + broken stratocumulus with eroded edges
      vec2 cuv = d.xz / (abs(d.y) + 0.22);
      float w1 = fbm(cuv * 0.85 + vec2(uTime * 0.006, uTime * 0.002));
      float w2 = fbm(cuv * 2.3 + vec2(-uTime * 0.010, uTime * 0.003) + 11.0);
      float w3 = fbm(cuv * 6.2 + 3.0 + vec2(uTime * 0.012, 0.0));
      float cov = w1 * 0.58 + w2 * 0.29 + w3 * 0.13;
      vec2 suv = vec2(cuv.x * 0.34, cuv.y * 1.9);
      float cir = fbm(suv * 1.1 + vec2(uTime * 0.009, 0.0)) * 0.7 + fbm(suv * 3.3 + 4.0) * 0.3;
      float cirrus = smoothstep(0.50, 0.76, cir) * (1.0 - smoothstep(0.30, 0.85, d.y));
      float band = smoothstep(0.010, 0.10, d.y) * (1.0 - smoothstep(0.24, 0.55, d.y));
      float cum = smoothstep(0.47, 0.70, cov) * band;
      float lit = smoothstep(0.47, 0.78, cov);
      vec3 cloudLit = mix(hor * 1.02, vec3(0.86, 0.90, 1.0) * (0.62 + 0.28 * sunI), 0.45 + 0.40 * pow(sd, 3.0));
      vec3 cloudShade = mix(fogC * 0.72, mix(hor, top, 0.42) * 0.80, 0.45) + vec3(0.008, 0.012, 0.022);
      vec3 ccol = mix(cloudShade, cloudLit, lit);
      ccol += sunCol * pow(sd, 7.0) * 0.28 * sunI * (0.35 + 0.65 * lit);
      col = mix(col, hor * 1.02 + sunCol * 0.04, cirrus * 0.38);
      col = mix(col, ccol, cum * 0.82);
      // night stars (twinkling, occluded by cloud)
      if (uStars > 0.01) {
        vec3 dn = normalize(d);
        vec2 sc = vec2(atan(dn.z, dn.x) * 1.9, dn.y * 3.4) * 96.0;
        vec2 ci = floor(sc), cf = fract(sc) - 0.5;
        float h1 = hash(ci), h2 = hash(ci + 31.7), h3 = hash(ci + 7.1);
        vec2 off = (vec2(h2, h3) - 0.5) * 0.62;
        float pt = step(0.935, h1) * smoothstep(0.17, 0.02, length(cf - off));
        float tw = 0.62 + 0.38 * sin(uTime * (1.1 + h2 * 3.2) + h1 * 40.0);
        float star = pt * tw * (0.30 + 0.70 * h3);
        star *= smoothstep(0.03, 0.28, d.y) * (1.0 - cum * 0.85) * (1.0 - cirrus * 0.55);
        col += vec3(0.82, 0.90, 1.0) * star * uStars * 1.15;
      }
      // low mist veil (rain / drizzle beats)
      float veil = mist * (0.16 + 0.50 * (1.0 - smoothstep(0.0, 0.45, d.y)));
      col = mix(col, fogC * (0.92 + 0.12 * noise(cuv * 2.2 + uTime * 0.05)), clamp(veil, 0.0, 0.9));
      // lightning flash across the cloud deck
      col += vec3(0.50, 0.62, 0.88) * uFlash * (0.30 + 0.70 * (1.0 - smoothstep(0.05, 0.75, d.y)));
      col = mix(col, fogC * 0.86, smoothstep(0.0, -0.10, d.y));
      gl_FragColor = vec4(col, 1.0);
    }`
}));
sky.frustumCulled = false; sky.renderOrder = -10;
scene.add(sky);

// ------------------------------------------------------------------ wind uniforms + material patching
const windU = { uTime: { value: 0 }, uWind: { value: 0.3 }, uGust: { value: 0.18 } };
function patchWind(mat, amp, freq, instanced) {
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = windU.uTime; sh.uniforms.uWind = windU.uWind; sh.uniforms.uGust = windU.uGust;
    sh.vertexShader = 'uniform float uTime; uniform float uWind; uniform float uGust;\n' + sh.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      {
        vec3 wp = ${instanced ? '(instanceMatrix * vec4(0.0,0.0,0.0,1.0)).xyz' : '(modelMatrix * vec4(0.0,0.0,0.0,1.0)).xyz'};
        float ph = wp.x * 0.21 + wp.z * 0.17;
        float sway = sin(uTime * ${freq.toFixed(2)} + ph) * 0.6 + sin(uTime * ${(freq * 2.3).toFixed(2)} + ph * 1.7) * 0.3;
        float gust = sin(uTime * 0.55 + wp.x * 0.05 + wp.z * 0.04) * 0.5 + 0.5;
        float bend = (uWind * 0.55 + gust * uGust) * ${amp.toFixed(3)};
        float k = uv.y * uv.y;
        transformed.x += (sway * 0.55 + 0.8) * bend * k;
        transformed.z += (cos(uTime * ${(freq * 0.8).toFixed(2)} + ph) * 0.4 + 0.3) * bend * k * 0.6;
      }`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
      #if NUM_DIR_LIGHTS > 0
      {
        float bkL = pow(clamp(dot(-normal, directionalLights[0].direction), 0.0, 1.0), 1.5);
        float bk2 = 0.25 + 0.75 * clamp(dot(normal, vec3(0.0, 0.0, 1.0)) * 0.5 + 0.5, 0.0, 1.0);
        reflectedLight.directDiffuse += diffuseColor.rgb * directionalLights[0].color * bkL * bk2 * 0.30;
      }
      #endif`);
  };
  mat.customProgramCacheKey = () => 'wind' + amp + '_' + freq + '_' + instanced;
  mat.needsUpdate = true;
}
const FOLIAGE_WIND = {
  leaf_mangrove: [0.10, 1.2], leaf_willow: [0.14, 1.1], leaf_cypress: [0.06, 0.9], leaf_broadleaf: [0.11, 1.15],
  reed_card: [0.42, 2.4], fern_card: [0.16, 1.8], grass_blade: [0.30, 2.2], lotus_pad: [0.035, 1.1],
  bush_card: [0.12, 1.6], vine_card: [0.22, 1.35],
  sp_branch: [0.09, 1.1], sp_canopy: [0.11, 1.2], sp_shrub: [0.13, 1.65], sp_herb: [0.18, 1.95], sp_grass: [0.28, 2.25],
  fabric: [0.05, 1.7], cloth_teal: [0.05, 1.7], cloth_ochre: [0.05, 1.7], cloth_red: [0.05, 1.7], cloth_cream: [0.05, 1.7],
};
const WIND_NAMES = Object.keys(FOLIAGE_WIND);
const GLOW = { lantern_glow: 0.96, window_glow: 0.72, rune_cyan: 1.05, orb_glow: 1.65, coal: 1.0, glass_stained: 0.65 };
const glowMats = [];

// ------------------------------------------------------------------ loaders + geometry merge (each GLB ships dozens of tiny primitives -> merge by material)
const loader = new GLTFLoader();
const loadGLB = url => new Promise((res, rej) => loader.load(assetUrl(url), g => res(g.scene), undefined, e => rej(new Error('glb ' + url + ' ' + (e?.message || e)))));
function mergeByMaterial(root) {
  root.updateMatrixWorld(true);
  const inv = new THREE.Matrix4().copy(root.matrixWorld).invert();
  const buckets = new Map();
  root.traverse(o => {
    if (!o.isMesh || o.isSkinnedMesh) return;
    const key = o.material.uuid;
    let b = buckets.get(key);
    if (!b) { b = { mat: o.material, items: [] }; buckets.set(key, b); }
    const m4 = new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld);
    b.items.push({ geo: o.geometry, m4 });
  });
  const out = new THREE.Group();
  out.name = root.name || 'merged';
  for (const b of buckets.values()) {
    let total = 0, hasCol = false;
    const parts = [];
    for (const { geo, m4 } of b.items) {
      const p = geo.getAttribute('position'); if (!p) continue;
      const idx = geo.getIndex();
      const n = idx ? idx.count : p.count;
      if (!n) continue;
      if (geo.getAttribute('color')) hasCol = true;
      parts.push({ geo, m4, n }); total += n;
    }
    if (!total) continue;
    const P = new Float32Array(total * 3), N = new Float32Array(total * 3), U = new Float32Array(total * 2);
    const C = hasCol ? new Float32Array(total * 3) : null;
    const nm = new THREE.Matrix3(), v = new THREE.Vector3();
    let o = 0;
    for (const { geo, m4, n } of parts) {
      const p = geo.getAttribute('position'), na = geo.getAttribute('normal'), ua = geo.getAttribute('uv'), ca = geo.getAttribute('color');
      const idx = geo.getIndex();
      nm.getNormalMatrix(m4);
      for (let k = 0; k < n; k++) {
        const i = idx ? idx.getX(k) : k;
        v.fromBufferAttribute(p, i).applyMatrix4(m4);
        P[o * 3] = v.x; P[o * 3 + 1] = v.y; P[o * 3 + 2] = v.z;
        if (na) { v.fromBufferAttribute(na, i).applyMatrix3(nm).normalize(); N[o * 3] = v.x; N[o * 3 + 1] = v.y; N[o * 3 + 2] = v.z; } else { N[o * 3 + 1] = 1; }
        if (ua) { U[o * 2] = ua.getX(i); U[o * 2 + 1] = ua.getY(i); }
        if (C) { if (ca) { C[o * 3] = ca.getX(i); C[o * 3 + 1] = ca.getY(i); C[o * 3 + 2] = ca.getZ(i); } else { C[o * 3] = C[o * 3 + 1] = C[o * 3 + 2] = 1; } }
        o++;
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(P, 3));
    geo.setAttribute('normal', new THREE.BufferAttribute(N, 3));
    geo.setAttribute('uv', new THREE.BufferAttribute(U, 2));
    if (C) geo.setAttribute('color', new THREE.BufferAttribute(C, 3));
    else if (b.mat.vertexColors) b.mat.vertexColors = false;
    geo.computeBoundingSphere();
    out.add(new THREE.Mesh(geo, b.mat));
  }
  return out;
}
const modelCache = new Map();
async function getModel(name) {
  if (modelCache.has(name)) return modelCache.get(name);
  const p = loadGLB(`/assets/models/${name}.glb`).then(src => {
    const root = mergeByMaterial(src);
    root.traverse(o => {
      if (!o.isMesh) return;
      const m = o.material;
      const isMetal = m.name === 'bronze' || m.name === 'bronze_gold' || m.name === 'iron';
      m.envMapIntensity = isMetal ? 0.72 : 0.24;
      if (GLOW[m.name]) {
        m.emissiveIntensity = GLOW[m.name];
        m.userData.baseGlow = GLOW[m.name];
        if (m.emissive && m.emissive.getHex() === 0) m.emissive.set(m.color ? m.color.getHex() : 0xffffff);
        glowMats.push(m);
        o.castShadow = false;
      } else if (m.emissive && (m.emissive.r + m.emissive.g + m.emissive.b) > 0.02) {
        // stone lotus sculptures & stained glass carry a faint emissive in the GLB; keep it as a gentle inner light
        if (m.name === 'lotus_petal') { m.emissive.set('#a04a70'); m.emissiveIntensity = 0.5; }
        else if (m.name === 'lotus_petal_outer') { m.emissive.set('#3c5e7c'); m.emissiveIntensity = 0.42; }
        else { m.emissiveIntensity = 0.3; }
      }
      if (m.aoMap) m.aoMapIntensity = 1.45;
      if (m.normalMap) m.normalScale.set(1.60, 1.60);
      if (FOLIAGE_WIND[m.name]) {
        patchWind(m, FOLIAGE_WIND[m.name][0], FOLIAGE_WIND[m.name][1], false);
        m.alphaTest = Math.max(0.32, m.alphaTest || 0);
        m.side = THREE.DoubleSide;
        o.castShadow = false;
      } else {
        o.castShadow = !MINQ;
        // Procedural weathering (grime streaks, lichen, micro-roughness) + realistic matte wetline
        if (!GLOW[m.name] && !m.userData.wetPatched) {
          m.userData.wetPatched = true;
          const keepMetal = isMetal ? 1.0 : 0.0;
          m.onBeforeCompile = (sh) => {
            sh.uniforms.uIsMetal = { value: keepMetal };
            sh.vertexShader = 'varying vec3 vWetP;\n' + sh.vertexShader.replace(
              '#include <begin_vertex>',
              '#include <begin_vertex>\n  vWetP = (modelMatrix * vec4(transformed, 1.0)).xyz;'
            );
            sh.fragmentShader = 'varying vec3 vWetP; uniform float uIsMetal;\n' + sh.fragmentShader
              .replace('#include <map_fragment>', `#include <map_fragment>
                float wn = sin(vWetP.x * 0.41 + sin(vWetP.z * 0.37) * 1.4) * cos(vWetP.z * 0.43) * 0.32;
                float streak = 0.5 + 0.5 * sin(vWetP.x * 1.9 + vWetP.z * 1.7 + sin(vWetP.y * 0.35) * 1.6);
                float macro = 0.5 + 0.5 * sin(vWetP.x * 0.23 - vWetP.z * 0.19) * cos(vWetP.y * 0.29 + 0.8);
                float grit = 0.5 + 0.5 * sin(vWetP.x * 7.3 + vWetP.y * 6.7 + vWetP.z * 7.1);
                float grime = smoothstep(0.45, 0.92, streak * 0.65 + macro * 0.35) * (1.0 - uIsMetal * 0.65);
                diffuseColor.rgb *= mix(1.0, 0.78 + 0.10 * grit, grime * 0.55);
                float lich = smoothstep(0.66, 0.92, macro * 0.7 + grit * 0.3) * smoothstep(0.6, 5.5, vWetP.y) * (1.0 - uIsMetal);
                diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(0.76, 0.90, 0.72), lich * 0.42);
                float damp = 1.0 - smoothstep(-0.15, 1.45 + wn, vWetP.y);
                float sub = 1.0 - smoothstep(-0.8, 0.05, vWetP.y);
                diffuseColor.rgb *= mix(1.0, 0.54, damp);
                diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(0.66, 0.88, 0.76), damp * 0.52);
                diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(0.40, 0.66, 0.70), sub * 0.60);`)
              .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
                float wnR = sin(vWetP.x * 0.41) * cos(vWetP.z * 0.43) * 0.32;
                float rGrit = (sin(vWetP.x * 6.1 + vWetP.y * 5.7 + vWetP.z * 6.3) * 0.5 + 0.5 - 0.5) * 0.12;
                float dampR = 1.0 - smoothstep(-0.15, 1.35 + wnR, vWetP.y);
                roughnessFactor = mix(max(roughnessFactor, 0.74) + rGrit, roughnessFactor, uIsMetal);
                roughnessFactor = mix(roughnessFactor, 0.50, dampR * 0.72 * (1.0 - uIsMetal));
                roughnessFactor = clamp(roughnessFactor, uIsMetal > 0.5 ? 0.30 : 0.46, 0.98);`);
          };
        }
      }
      o.receiveShadow = true;
      for (const k of ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'emissiveMap']) {
        if (m[k]) { m[k].anisotropy = MAX_ANISO; m[k].needsUpdate = true; }
      }
    });
    return root;
  });
  modelCache.set(name, p);
  return p;
}

// ------------------------------------------------------------------ height sampler, decks (platforms/ramps/discs) + colliders
let HM = null, DECKS = [];
function groundAt(x, z) {
  if (!HM) return 2.2;
  const { nx, nz, x0, x1, z0, z1, data } = HM;
  let u = (x - x0) / (x1 - x0) * (nx - 1), v = (z - z0) / (z1 - z0) * (nz - 1);
  u = Math.max(0, Math.min(nx - 1.001, u)); v = Math.max(0, Math.min(nz - 1.001, v));
  const i = Math.floor(u), j = Math.floor(v), fu = u - i, fv = v - j;
  const a = data[j * nx + i], b = data[j * nx + i + 1], c = data[(j + 1) * nx + i], d = data[(j + 1) * nx + i + 1];
  return (a * (1 - fu) + b * fu) * (1 - fv) + (c * (1 - fu) + d * fu) * fv;
}
function deckAt(x, z) {
  let best = null;
  for (const d of DECKS) {
    if (d.t === 'box') {
      if (Math.abs(x - d.x) <= d.hx && Math.abs(z - d.z) <= d.hz) { if (!best || d.y > best.y) best = { y: d.y, d, t: 'box' }; }
    } else if (d.t === 'disc') {
      const dx = x - d.x, dz = z - d.z;
      if (dx * dx + dz * dz <= d.r * d.r) { if (!best || d.y > best.y) best = { y: d.y, d, t: 'disc' }; }
    } else if (d.t === 'ramp') {
      if (Math.abs(x - d.x) <= d.hx) {
        const za = Math.min(d.z0, d.z1), zb = Math.max(d.z0, d.z1);
        if (z >= za && z <= zb) {
          const t = Math.max(0, Math.min(1, (z - d.z0) / (d.z1 - d.z0)));
          const y = d.y0 + (d.y1 - d.y0) * t;
          if (!best || y > best.y) best = { y, d, t: 'ramp' };
        }
      }
    }
  }
  return best;
}
function surfaceAt(x, z) {
  const g = groundAt(x, z);
  const d = deckAt(x, z);
  if (d && d.y > g - 2.2) {
    let y = d.y;
    if (g > y && g < y + 0.55) y = g;
    return { y, deck: d, ground: g };
  }
  return { y: g, deck: null, ground: g };
}
let COLL = [];
function resolveCollisions(px, pz, py, radius = 0.38) {
  for (let it = 0; it < 2; it++) {
    for (const c of COLL) {
      if (Math.abs(c.y - py) > 4.5) continue;
      if (c.t === 'c') {
        const dx = px - c.x, dz = pz - c.z, rr = c.r + radius, d2 = dx * dx + dz * dz;
        if (d2 < rr * rr && d2 > 1e-6) { const d = Math.sqrt(d2); px = c.x + dx / d * rr; pz = c.z + dz / d * rr; }
      } else {
        const cs = Math.cos(c.ry), sn = Math.sin(c.ry);
        let lx = (px - c.x) * cs - (pz - c.z) * sn, lz = (px - c.x) * sn + (pz - c.z) * cs;
        const qx = Math.max(-c.hx, Math.min(c.hx, lx)), qz = Math.max(-c.hz, Math.min(c.hz, lz));
        let dx = lx - qx, dz = lz - qz, d2 = dx * dx + dz * dz;
        if (d2 < radius * radius) {
          if (d2 > 1e-6) { const d = Math.sqrt(d2); lx = qx + dx / d * radius; lz = qz + dz / d * radius; }
          else {
            const ex = c.hx - Math.abs(lx), ez = c.hz - Math.abs(lz);
            if (ex < ez) lx = Math.sign(lx || 1) * (c.hx + radius); else lz = Math.sign(lz || 1) * (c.hz + radius);
          }
          px = c.x + lx * cs + lz * sn; pz = c.z - lx * sn + lz * cs;
        }
      }
    }
  }
  return [px, pz];
}

// ------------------------------------------------------------------ world state
const world = { props: [], lights: [], zones: [], colliders: [], decks: [], falls: [], scatter: {}, wheels: [], spawn: { x: 0, z: 132.6, yaw: 0 }, water: { y: 0 } };
let waterMesh = null, terrainCore = null, fauna = null;
const waterU = {
  uTime: { value: 0 }, uFogD: { value: 0.0026 }, uCam: { value: new THREE.Vector3() },
  uSunDir: { value: new THREE.Vector3(0, 0.3, -1) }, uSunCol: { value: new THREE.Color('#ffb078') },
  uHor: { value: new THREE.Color('#e8a26c') }, uSky: { value: new THREE.Color('#0d2145') }, uFogC: { value: new THREE.Color('#33465f') },
  uDepthTex: { value: null }, uCaustics: { value: null }, uBox: { value: new THREE.Vector4(-150, -160, 1 / 300, 1 / 300) },
  uWaterY: { value: 0.0 }, uRain: { value: 0 }, uFlash: { value: 0 },
};
const lightPool = [], lightDefs = [];
let flamePoints = null, dustPoints = null, haloPoints = null, rainPoints = null, fireflyPoints = null, godRays = [], mistSprites = [], fallSprites = [], fallMats = [];
const flameU = { uTime: { value: 0 }, uWind: windU.uWind, uScale: { value: 1 } };
const haloU = { uTime: { value: 0 }, uHalo: { value: 1.0 }, uCam: { value: new THREE.Vector3() } };
const rainU = { uTime: { value: 0 }, uRain: { value: 0 }, uWind: windU.uWind, uCam: { value: new THREE.Vector3() } };
const fireflyU = { uTime: { value: 0 }, uFire: { value: 0.5 }, uCam: { value: new THREE.Vector3() } };
const rayU = { uTime: { value: 0 }, uCol: { value: new THREE.Color('#9fc4e8') }, uStr: { value: 0.3 } };
const mistU = { uTime: { value: 0 } };
const fallU = { uTime: { value: 0 }, uFogD: { value: 0.003 }, uFogC: { value: new THREE.Color('#33465f') }, uCam: { value: new THREE.Vector3() }, uFlash: { value: 0 } };

async function loadTerrain() {
  // bathymetry depth (10 m = 1.0) baked from height_core.bin; 0 on land -> water fragment discards there
  const depthTex = tex('/assets/terrain/lake_depth.png', { srgb: false, flipY: false });
  depthTex.wrapS = depthTex.wrapT = THREE.ClampToEdgeWrapping; depthTex.generateMipmaps = false; depthTex.minFilter = THREE.LinearFilter; depthTex.magFilter = THREE.LinearFilter;
  waterU.uDepthTex.value = depthTex;
  const meta = world.height;
  waterU.uBox.value.set(meta.x0, meta.z0, 1 / (meta.x1 - meta.x0), 1 / (meta.z1 - meta.z0));
  const caust = tex('/assets/textures/world/caustics.png', { srgb: false, repeat: [1, 1] });
  caust.wrapS = caust.wrapT = THREE.RepeatWrapping;
  waterU.uCaustics.value = caust;
  const chunkGroup = new THREE.Group();
  let chunkMeta = [];
  if (world.chunks) {
    try {
      const cj = await fetch(assetUrl(world.chunks)).then(r => r.json());
      chunkMeta = cj.chunks || [];
      const loadedChunks = await Promise.all(chunkMeta.map(ch => loadGLB(ch.file).then(g => ({ ch, g }))));
      loadedChunks.forEach(({ ch, g }) => { g.userData.chunk = ch; chunkGroup.add(g); });
    } catch (e) { showErr(e); }
  }
  const coreFallback = chunkMeta.length ? chunkGroup : await loadGLB('/assets/terrain/terrain_core.glb');
  const far = await loadGLB('/assets/terrain/terrain_far.glb');
  window.__CHUNKS = chunkGroup;
  for (const t of [coreFallback, far]) {
    const isCore = t === coreFallback;
    t.traverse(o => {
      if (!o.isMesh) return;
      o.receiveShadow = true; o.castShadow = isCore && !MINQ;
      const m = o.material;
      m.metalness = 0; m.roughness = 1.0; m.envMapIntensity = 0.34;
      if (m.aoMap) m.aoMapIntensity = 1.25;
      for (const k of ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap']) {
        if (m[k]) { m[k].anisotropy = MAX_ANISO; m[k].needsUpdate = true; }
      }
      if (m.normalMap) m.normalScale.set(isCore ? 1.45 : 0.85, isCore ? 1.45 : 0.85);
      m.onBeforeCompile = (sh) => {
        sh.uniforms.uIsFar = { value: isCore ? 0.0 : 1.0 };
        sh.uniforms.uWaterY = { value: 0.0 };
        sh.vertexShader = 'varying vec3 vWPos;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vWPos = (modelMatrix * vec4(position,1.0)).xyz;');
        sh.fragmentShader = `varying vec3 vWPos; uniform float uIsFar; uniform float uWaterY; uniform float uWetAll;
        ` + sh.fragmentShader
          .replace('#include <map_fragment>', `#include <map_fragment>
            float hgt = vWPos.y;
            // wet, algae-darkened waterline band on the basalt (glossy in the roughness chunk below)
            float wet = (1.0 - smoothstep(uWaterY + 0.10, uWaterY + 2.1, hgt)) * (1.0 - uIsFar * 0.55);
            diffuseColor.rgb *= mix(1.0, 0.46, wet);
            diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(0.70, 0.94, 0.88), wet * 0.62);
            float under = 1.0 - smoothstep(uWaterY - 0.30, uWaterY + 0.05, hgt);
            diffuseColor.rgb *= mix(1.0, 0.68, under);
            // large-scale macro variation so the baked map never reads as tiled
            float m1 = sin(vWPos.x * 0.043 + sin(vWPos.z * 0.029 + 0.7) * 1.8) * sin(vWPos.z * 0.051 + 1.3);
            float m2 = sin(vWPos.x * 0.19 + vWPos.z * 0.157 + 0.4) * sin(vWPos.z * 0.131 - vWPos.x * 0.073);
            float m3 = sin(vWPos.x * 0.021 - vWPos.z * 0.017 + 1.9);
            diffuseColor.rgb *= 1.0 + (0.16 * m1 + 0.08 * m2 + 0.10 * m3) * mix(0.45, 1.0, 1.0 - uIsFar);
            // damp moss patches on ledges
            float moss = smoothstep(0.25, 0.85, m2 * 0.6 + m3 * 0.5) * smoothstep(0.4, 3.5, hgt) * (1.0 - 0.5 * uIsFar);
            diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(0.74, 1.04, 0.80), moss * 0.55);
            // distant cliffs: basalt strata bands + cool aerial desaturation
            float strata = 0.5 + 0.5 * sin(vWPos.y * 0.40 + sin(vWPos.x * 0.0105 + vWPos.z * 0.008) * 3.0 + sin(vWPos.z * 0.06) * 0.6);
            diffuseColor.rgb *= mix(1.0, 0.80 + 0.26 * strata, 0.72 * uIsFar);
            float flum = dot(diffuseColor.rgb, vec3(0.299, 0.587, 0.114));
            diffuseColor.rgb = mix(diffuseColor.rgb, vec3(flum) * vec3(0.90, 0.96, 1.04), 0.22 * uIsFar);`)
          .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
            roughnessFactor = clamp(roughnessFactor, 0.55, 1.0);
            roughnessFactor = mix(roughnessFactor, 0.44, wet * 0.75);       // damp basalt sheen without glossy plastic
            roughnessFactor = clamp(roughnessFactor + 0.05 * (m2 - 0.5) - 0.10 * moss, 0.10, 1.0);
            roughnessFactor = mix(roughnessFactor, max(roughnessFactor, 0.78), uIsFar);`);
      };
      m.needsUpdate = true;
    });
  }
  scene.add(coreFallback, far);
  terrainCore = coreFallback;
  // lake water: full 2,100 x 2,100 m Mandala caldera basin
  waterU.uFogC.value.set(0x33465f); waterU.uHor.value.set(0xe8a26c); waterU.uSky.value.set(0x0d2145);
  waterMesh = new THREE.Mesh(new THREE.CircleGeometry(1180, 96), new THREE.ShaderMaterial({
    uniforms: waterU, fog: false, transparent: false, depthWrite: true,
    vertexShader: `varying vec3 vW; void main(){ vec4 wp = modelMatrix * vec4(position, 1.0); vW = wp.xyz; gl_Position = projectionMatrix * viewMatrix * wp; }`,
    fragmentShader: `
      varying vec3 vW;
      uniform float uTime, uFogD, uWaterY, uRain, uFlash; uniform vec3 uCam, uSunDir, uSunCol, uHor, uSky, uFogC;
      uniform sampler2D uDepthTex, uCaustics; uniform vec4 uBox;
      void main(){
        vec2 p = vW.xz;
        vec2 uv = (p - uBox.xy) * uBox.zw;
        if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) discard;
        float depthM = texture2D(uDepthTex, uv).r * 10.0;
        if (depthM < 0.015) discard;
        // slowly warped crossing ripple trains -> perturbed normal (shimmer, not stripes)
        vec2 pw = p + 2.8 * vec2(sin(p.y * 0.063 + p.x * 0.041 + uTime * 0.19), cos(p.x * 0.055 - p.y * 0.047 - uTime * 0.15));
        float wx = 0.42 * cos(pw.x * 0.36 + pw.y * 0.29 + uTime * 0.62) + 0.30 * cos(pw.x * 1.07 - pw.y * 0.81 - uTime * 1.05)
                 + 0.20 * sin(pw.x * 2.7 + pw.y * 2.2 + uTime * 1.7) + 0.11 * sin(pw.x * 6.3 - pw.y * 5.2 - uTime * 2.4);
        float wz = 0.42 * cos(pw.y * 0.41 - pw.x * 0.27 - uTime * 0.58) + 0.30 * cos(pw.y * 1.21 + pw.x * 0.91 + uTime * 1.0)
                 + 0.20 * sin(pw.y * 2.4 - pw.x * 2.0 + uTime * 1.6) + 0.11 * sin(pw.y * 5.9 + pw.x * 4.7 - uTime * 2.2);
        vec3 n = normalize(vec3(wx * 0.050, 1.0, wz * 0.050));
        vec3 v = normalize(uCam - vW);
        float ndv = clamp(dot(n, v), 0.0, 1.0);
        float fres = 0.02 + 0.98 * pow(1.0 - ndv, 5.0);
        vec3 R = reflect(-v, n);
        vec3 refl = mix(uHor, uSky, clamp(0.22 + 0.78 * pow(clamp(R.y, 0.0, 1.0), 0.45), 0.0, 1.0));
        refl *= vec3(0.66, 0.76, 0.88);
        float shallow = 1.0 - smoothstep(0.0, 2.8, depthM);
        float shore = 1.0 - smoothstep(0.0, 0.55, depthM);
        // water body: abyssal teal -> shallow jade -> lit shelving bed
        vec3 deep = vec3(0.010, 0.050, 0.076) * (0.86 + 0.14 * sin(p.x * 0.09 + p.y * 0.11 + uTime * 0.2));
        vec3 shal = vec3(0.050, 0.215, 0.200);
        vec3 body = mix(deep, shal, pow(shallow, 1.35) * 0.68);
        body = mix(body, vec3(0.16, 0.20, 0.16), smoothstep(0.85, 1.0, shallow) * 0.45);
        vec3 col = mix(body, refl, clamp(fres, 0.0, 0.74) * (1.0 - 0.30 * shore));
        // caustic light web shimmering through the shallows
        vec2 cuv = p * 0.046;
        float c1 = texture2D(uCaustics, cuv + vec2(uTime * 0.016, uTime * 0.011)).r;
        float c2 = texture2D(uCaustics, cuv * 1.33 - vec2(uTime * 0.013, -uTime * 0.018)).g;
        float ca = pow(clamp(c1 * c2 * 2.6, 0.0, 1.6), 1.5);
        col += vec3(0.10, 0.44, 0.42) * ca * (0.22 + 0.78 * shallow) * (0.50 + 0.50 * sin(uTime * 0.7 + p.x * 0.2 + p.y * 0.17)) * 0.36;
        // moon / sun glitter
        vec3 hv = normalize(uSunDir + v);
        float nh = clamp(dot(n, hv), 0.0, 1.0);
        col += uSunCol * (pow(nh, 360.0) * 0.62 + pow(nh, 24.0) * 0.040);
        // shoreline foam: broken lapping line hugging the depth contour
        float lap = 0.5 + 0.5 * sin(uTime * 1.05 + (p.x + p.y) * 0.19 + sin(p.x * 0.37 + p.y * 0.31) * 2.0);
        float fnoise = 0.55 + 0.45 * sin(p.x * 2.7 + sin(p.y * 2.0 + uTime * 0.6) * 1.8) * sin(p.y * 2.3 - uTime * 0.45);
        float foam = smoothstep(0.62, 0.08, depthM) * smoothstep(0.02, 0.16, depthM);
        foam = clamp(foam * (0.30 + 0.70 * lap) * (0.45 + 0.55 * fnoise) * 0.85, 0.0, 0.62);
        col = mix(col, vec3(0.70, 0.79, 0.82), foam);
        // rain pock rings
        if (uRain > 0.01) {
          vec2 rp = p * 1.6; vec2 ri = floor(rp); vec2 rf = fract(rp) - 0.5;
          float rh = fract(sin(dot(ri, vec2(41.3, 289.1))) * 43758.5);
          float rr = fract(rh + uTime * (0.6 + rh * 0.8));
          float ring = smoothstep(0.035, 0.0, abs(length(rf) - rr * 0.36)) * (1.0 - rr) * step(0.58, rh);
          col += vec3(0.52, 0.66, 0.74) * ring * uRain * 0.6;
        }
        col += vec3(0.45, 0.58, 0.85) * uFlash * (0.18 + 0.45 * fres);
        // height-aware exponential fog (matches the material fog chunk)
        float d = length(uCam - vW);
        float fogK = 0.052, fogDen = uFogD * 1.20;
        float dyF = vW.y - uCam.y;
        float eC = exp(-fogK * max(uCam.y, 0.0)), eF = exp(-fogK * max(vW.y, 0.0));
        float integ = abs(dyF) < 0.08 ? fogDen * eF * d : fogDen * d * (eC - eF) / (fogK * dyF);
        float ff = 1.0 - exp(-(uFogD * uFogD * d * d * 0.56 + integ));
        gl_FragColor = vec4(mix(col, uFogC, clamp(ff, 0.0, 1.0)), 1.0);
      }`,
  }));
  waterMesh.rotation.x = -Math.PI / 2; waterMesh.position.set(0, 0.0, 0.0);
  scene.add(waterMesh);
}

// ---- contact-shadow blobs (soft baked-AO style dark discs where props meet stone or ground)
let blobTex = null, blobGeo = null, blobMat = null;
function initBlobs() {
  if (blobGeo) return;
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const g = c.getContext('2d');
  const grd = g.createRadialGradient(64, 64, 4, 64, 64, 62);
  grd.addColorStop(0.0, 'rgba(0,0,0,0.70)'); grd.addColorStop(0.42, 'rgba(0,0,0,0.40)');
  grd.addColorStop(0.78, 'rgba(0,0,0,0.11)'); grd.addColorStop(1.0, 'rgba(0,0,0,0.0)');
  g.fillStyle = grd; g.fillRect(0, 0, 128, 128);
  blobTex = new THREE.CanvasTexture(c);
  blobGeo = new THREE.PlaneGeometry(1, 1); blobGeo.rotateX(-Math.PI / 2);
  blobMat = new THREE.MeshBasicMaterial({ map: blobTex, transparent: true, depthWrite: false, color: 0x04101a, opacity: 0.85, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
}
const BLOB_R = { brazier: 1.0, pots: 0.9, crate: 0.85, lantern_post: 0.42, lantern_iron: 0.4, banner: 0.4, statue_guardian: 2.1, pillar_ruin: 1.0, pillar_broken: 0.9, broken_arch: 2.0,
  village_house_a: 5.2, village_house_b: 6.6, village_house_c: 5.4, watchtower: 3.0, shrine_small: 2.3, market_umbrella: 1.3, cypress: 0.9, willow: 2.0, boat: 2.2, boat_small: 1.4, rock_small: 0.9 };
function addBlob(o, p) {
  const br = BLOB_R[p.model]; if (!br || !blobGeo || MINQ) return;
  const sc = (p.s || 1);
  const b = new THREE.Mesh(blobGeo, blobMat);
  b.position.set(p.pos[0], o.position.y + 0.035, p.pos[2]);
  b.scale.set(br * sc * 1.25, 1, br * sc * 1.25);
  b.renderOrder = 1;
  scene.add(b);
}
function placeProp(p) {
  return getModel(p.model).then(src => {
    const o = src.clone(true);
    let yy = p.pos[1];
    if (p.snap) { const gy = groundAt(p.pos[0], p.pos[2]); if (Math.abs(gy - p.pos[1]) < 1.5) yy = gy; }
    o.position.set(p.pos[0], yy, p.pos[2]);
    o.rotation.order = 'YXZ';
    o.rotation.set(p.rx || 0, p.ry || 0, p.rz || 0);
    o.scale.setScalar(p.s || 1);
    if (p.tag) o.userData.tag = p.tag;
    scene.add(o);
    addBlob(o, p);
    return o;
  });
}
async function buildInstanced(name, list, opts = {}) {
  if (!list || !list.length) return;
  const src = await getModel(name);
  const parts = []; src.traverse(o => { if (o.isMesh) parts.push(o); });
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), pos = new THREE.Vector3(), scl = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0), col = new THREE.Color();
  for (const part of parts) {
    const mat = part.material.clone();
    if (opts.windAmp > 0) patchWind(mat, opts.windAmp, opts.windFreq || 2.0, true);
    if (opts.colorMul) mat.color.multiplyScalar(opts.colorMul);
    const im = new THREE.InstancedMesh(part.geometry, mat, list.length);
    list.forEach((it, i) => {
      pos.set(it[0], it[1], it[2]); q.setFromAxisAngle(up, it[4] || 0);
      const sc = (it[3] || 1) * (opts.scale || 1);
      scl.setScalar(sc);
      m4.compose(pos, q, scl); im.setMatrixAt(i, m4);
      if (opts.tint) { opts.tint(i, col, it, name); im.setColorAt(i, col); }
    });
    im.instanceMatrix.needsUpdate = true;
    if (im.instanceColor) im.instanceColor.needsUpdate = true;
    im.castShadow = !!opts.castShadow && !MINQ; im.receiveShadow = true;
    im.frustumCulled = false;
    scene.add(im);
  }
}
function hash1(i) { const s = Math.sin(i * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }
function tintOf(i, col, a, b, c) {
  const u = hash1(i), v = hash1(i + 71);
  col.setRGB(a[0] + (b[0] - a[0]) * u + c[0] * (v - 0.5), a[1] + (b[1] - a[1]) * u + c[1] * (v - 0.5), a[2] + (b[2] - a[2]) * u + c[2] * (v - 0.5));
}

// ------------------------------------------------------------------ waterfalls (cliff falls, mill sluices, aqueduct spout)
let mistTex = null;
function buildFalls() {
  mistTex = tex('/assets/textures/world/mist.png', { srgb: true });
  mistTex.wrapS = mistTex.wrapT = THREE.ClampToEdgeWrapping;
  fallU.uTime.value = 12;
  const geo = new THREE.PlaneGeometry(1, 1, 1, 6);
  for (const f of world.falls) {
    const mat = new THREE.ShaderMaterial({
      uniforms: { uTime: fallU.uTime, uFogD: fallU.uFogD, uFogC: fallU.uFogC, uCam: fallU.uCam, uFlash: fallU.uFlash, uSeed: { value: (f.x * 0.37 + f.z * 0.13) % 9.0 + 9.0 }, uTurb: { value: f.turb || 1.0 } },
      transparent: true, depthWrite: false, side: THREE.DoubleSide, fog: false,
      vertexShader: `varying vec2 vUv; varying vec3 vW; void main(){ vUv = uv; vec4 wp = modelMatrix * vec4(position, 1.0); vW = wp.xyz; gl_Position = projectionMatrix * viewMatrix * wp; }`,
      fragmentShader: `
        varying vec2 vUv; varying vec3 vW; uniform float uTime, uSeed, uTurb, uFogD, uFlash; uniform vec3 uFogC, uCam;
        float h21(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
        float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
          return mix(mix(h21(i), h21(i + vec2(1, 0)), f.x), mix(h21(i + vec2(0, 1)), h21(i + vec2(1, 1)), f.x), f.y); }
        void main(){
          float x = vUv.x, y = vUv.y;
          float flow = uTime * (1.5 + 0.8 * uTurb);
          float s1 = vn(vec2(x * (18.0 + 10.0 * uTurb) + uSeed, y * 1.6 + flow));
          float s2 = vn(vec2(x * (46.0 + 16.0 * uTurb) + uSeed * 2.0, y * 3.4 + flow * 1.7));
          float s3 = vn(vec2(x * 9.0 + uSeed, y * 0.9 + flow * 0.55));
          float streak = clamp(s1 * 0.45 + s2 * 0.35 + s3 * 0.35, 0.0, 1.0);
          streak = smoothstep(0.22, 0.82, streak);
          float edge = smoothstep(0.0, 0.20, x) * smoothstep(1.0, 0.80, x);
          float topF = smoothstep(1.0, 0.93, y);
          float botF = smoothstep(0.0, 0.07, y);
          float body = (0.42 + 0.58 * streak) * (0.70 + 0.42 * smoothstep(0.1, 0.95, 1.0 - y));
          vec3 col = mix(vec3(0.16, 0.30, 0.38), vec3(0.62, 0.76, 0.84), streak);
          col += vec3(0.45, 0.62, 0.74) * pow(1.0 - s3, 4.0) * 0.30;
          col += vec3(0.45, 0.58, 0.85) * uFlash * 0.35;
          float a = edge * topF * botF * clamp(body * (0.55 + 0.45 * uTurb), 0.0, 1.0) * 0.72;
          float d = length(uCam - vW);
          float fogK = 0.052, fogDen = uFogD * 1.20;
          float ff = 1.0 - exp(-(uFogD * uFogD * d * d * 0.56 + fogDen * d * exp(-fogK * max(vW.y, 0.0))));
          gl_FragColor = vec4(mix(col, uFogC, clamp(ff, 0.0, 1.0)), a);
        }`,
    });
    const mesh = new THREE.Mesh(geo, mat);
    const fallH = f.fall_h || f.h;
    mesh.position.set(f.x, f.y - fallH * 0.5, f.z);
    mesh.rotation.order = 'YXZ';
    mesh.rotation.y = f.ry || 0;
    mesh.rotation.x = f.rx || 0;
    mesh.scale.set(f.w, f.h, 1);
    mesh.renderOrder = 3;
    scene.add(mesh);
    fallMats.push(mat);
    // splash mist at the base
    const sm = new THREE.SpriteMaterial({ map: mistTex, color: 0xcfe4ee, transparent: true, opacity: 0.44, depthWrite: false, fog: true });
    const sp = new THREE.Sprite(sm);
    const outDist = f.rx ? Math.sin(-f.rx) * f.h * 0.5 + 1.0 : 0.8;
    sp.position.set(f.x + Math.sin(f.ry || 0) * outDist, Math.max(0.65, f.y - fallH + 0.9), f.z + Math.cos(f.ry || 0) * outDist);
    const base = Math.max(1.6, f.h * 0.30);
    sp.scale.set(f.w * 2.2 + 2.0, base + 1.4, 1);
    sp.userData = { baseOp: 0.40 + 0.18 * (f.turb || 1), ph: Math.random() * 6.28, y0: sp.position.y, dy: 0.0 };
    scene.add(sp); fallSprites.push(sp);
  }
}

// ------------------------------------------------------------------ volumetric mist bank + god-rays
function buildMist() {
  const r = (() => { let s = 1234567; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; })();
  const N = LOWQ ? 14 : 30;
  for (let i = 0; i < N; i++) {
    const a = r() * 6.283, rad = 18 + r() * 108;
    const x = Math.cos(a) * rad, z = -22 + Math.sin(a) * rad * 0.86;
    const g = groundAt(x, z); if (g > 4.5) continue;
    const m = new THREE.SpriteMaterial({ map: mistTex, color: 0xa9c4d6, transparent: true, opacity: 0.1, depthWrite: false, fog: true });
    const sp = new THREE.Sprite(m);
    const w = 26 + r() * 34, h = 4.2 + r() * 4.5;
    sp.position.set(x, 1.4 + r() * 2.4 + Math.max(g, 0) * 0.4, z);
    sp.scale.set(w, h, 1);
    sp.userData = { baseOp: 0.07 + r() * 0.085, ph: r() * 6.28, sp: 0.3 + r() * 0.7, x0: x, z0: z, h: h };
    scene.add(sp); mistSprites.push(sp);
  }
}
function buildGodRays() {
  const RAYS = [[0, -92, 15, 64, 1.0], [-2, -8, 19, 72, 0.85], [-72, -106, 13, 58, 0.8], [0, 36, 15, 56, 0.7], [88, -22, 15, 52, 0.6], [-74, 24, 13, 48, 0.55], [0, 130, 15, 52, 0.6]];
  const geo = new THREE.PlaneGeometry(1, 1, 1, 1); geo.translate(0, 0.5, 0);
  for (const [x, z, w, h, k] of RAYS) {
    const grp = new THREE.Group(); grp.position.set(x, 0.5, z);
    const mat = new THREE.ShaderMaterial({
      uniforms: { uTime: rayU.uTime, uCol: rayU.uCol, uStr: rayU.uStr, uK: { value: k }, uSeed: { value: Math.abs(x * 0.7 + z * 0.13) % 6.0 } },
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false,
      vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `varying vec2 vUv; uniform float uTime, uStr, uK, uSeed; uniform vec3 uCol;
        void main(){
          float x = vUv.x * 2.0 - 1.0; float y = vUv.y;
          float wob = sin(uTime * 0.17 + y * 2.6 + uSeed) * 0.14 + sin(uTime * 0.31 + uSeed * 2.0) * 0.05;
          float core = exp(-pow((x + wob) * 2.4, 2.0));
          float streak = 0.52 + 0.48 * sin(x * 8.0 + uTime * 0.12 + y * 1.4 + uSeed) * sin(x * 4.6 - uTime * 0.08 + y * 2.2 + uSeed * 1.7);
          float fade = smoothstep(0.0, 0.32, y) * (1.0 - smoothstep(0.62, 1.0, y));
          float a = core * max(streak, 0.0) * fade * uStr * uK * 0.55;
          gl_FragColor = vec4(uCol * a, a);
        }`,
    });
    for (let k2 = 0; k2 < 2; k2++) {
      const m = new THREE.Mesh(geo, mat); m.scale.set(w, h, 1); m.rotation.y = k2 * Math.PI / 2; m.renderOrder = 4; grp.add(m);
    }
    scene.add(grp); godRays.push(grp);
  }
}

// ------------------------------------------------------------------ guardian (rigged hero), water wheels, orb halo
let guardian = null, guardianMixer = null, guardianActs = {}, guardianDef = null;
const wheelObjs = [];
async function loadGuardian() {
  const gltf = await new Promise((res, rej) => loader.load(assetUrl('/assets/models/guardian.glb'), res, undefined, e => rej(new Error('guardian ' + (e?.message || e)))));
  guardian = gltf.scene;
  guardian.traverse(o => {
    if (!o.isMesh) return;
    o.castShadow = !MINQ; o.receiveShadow = true; o.frustumCulled = false;
    const m = o.material; if (m) { m.envMapIntensity = 0.85; m.roughness = m.roughness ?? 0.85; m.metalness = m.metalness ?? 0.0; }
  });
  const g = world.guardian || { pos: [-3.3, 8.6, 130.6], ry: 0.42, scale: 1.0, anim: 'Idle_Breathe' };
  guardianDef = g;
  // guardian.glb origin is at waist/chest (yMin = -0.9988) -> raise by +1.0*scale so feet rest on the terrace
  const gScale = g.scale || 1;
  guardian.position.set(g.pos[0], g.pos[1] + 1.0 * gScale, g.pos[2]);
  guardian.rotation.y = g.ry || 0; guardian.scale.setScalar(gScale);
  scene.add(guardian);
  guardianMixer = new THREE.AnimationMixer(guardian);
  for (const clip of gltf.animations) guardianActs[clip.name] = guardianMixer.clipAction(clip);
  const a = guardianActs[g.anim || 'Idle_Breathe'] || guardianActs.Idle_Breathe || Object.values(guardianActs)[0];
  if (a) { a.reset(); a.setLoop(THREE.LoopRepeat, Infinity); a.play(); }
  guardianMixer.update(0.6);
  COLL.push({ t: 'c', x: g.pos[0], z: g.pos[2], r: 0.62, y: g.pos[1] });
}
async function buildWheels() {
  const src = await getModel('waterwheel');
  for (const d of (world.wheels || [])) {
    const pivot = new THREE.Group(); pivot.position.set(d.pos[0], d.pos[1], d.pos[2]); pivot.rotation.y = d.ry || 0;
    const w = src.clone(true); w.scale.setScalar(d.s || 1);
    w.traverse(o => { if (o.isMesh) { o.castShadow = !MINQ; } });
    pivot.add(w); scene.add(pivot);
    wheelObjs.push({ obj: w, speed: d.speed || 0.5 });
  }
}

// ------------------------------------------------------------------ lights, flames, embers, lantern halos, rain, fireflies, birds
let birdMesh = null; const birdData = [];
function buildBirds() {
  const N = MINQ ? 0 : 16;
  if (!N) return;
  const g = new THREE.BufferGeometry();
  const v = new Float32Array([-0.46, 0.13, -0.02, 0, 0, 0.05, 0, 0, -0.12, 0, 0, 0.05, 0.46, 0.13, -0.02, 0, 0, -0.12]);
  g.setAttribute('position', new THREE.BufferAttribute(v, 3)); g.computeVertexNormals();
  birdMesh = new THREE.InstancedMesh(g, new THREE.MeshBasicMaterial({ color: '#0a121c', side: THREE.DoubleSide }), N);
  birdMesh.frustumCulled = false; scene.add(birdMesh);
  const h = i => { const x = Math.sin(i * 91.7 + 13.1) * 43758.5453; return x - Math.floor(x); };
  for (let i = 0; i < N; i++) {
    birdData.push({
      cx: -4 + (h(i) - 0.5) * 150, cz: -36 + (h(i + 3) - 0.5) * 130, cy: 18 + h(i + 5) * 24,
      r: 14 + h(i + 7) * 46, sp: (0.07 + h(i + 11) * 0.09) * (h(i + 15) > 0.5 ? 1 : -1),
      ph: h(i + 13) * 6.28, s: 0.95 + h(i + 19) * 1.1,
    });
  }
}
const _bm = new THREE.Matrix4(), _bq = new THREE.Quaternion(), _bp = new THREE.Vector3(), _bs = new THREE.Vector3(), _bu = new THREE.Vector3(0, 1, 0), _bq2 = new THREE.Quaternion(), _bz = new THREE.Vector3(0, 0, 1);
function updateBirds(t) {
  if (!birdMesh) return;
  for (let i = 0; i < birdData.length; i++) {
    const b = birdData[i], dir = b.sp >= 0 ? 1 : -1, a = t * Math.abs(b.sp) + b.ph;
    _bp.set(b.cx + Math.cos(a) * b.r, b.cy + Math.sin(t * 0.37 + b.ph) * 2.2 + Math.sin(a * 2.0) * 1.6, b.cz + Math.sin(a) * b.r * 0.72);
    _bq.setFromAxisAngle(_bu, Math.atan2(-Math.sin(a) * dir, Math.cos(a) * dir * 0.72));
    _bq2.setFromAxisAngle(_bz, Math.sin(t * 0.6 + b.ph) * 0.25 * dir); _bq.multiply(_bq2);
    const flap = 0.28 + 0.72 * Math.abs(Math.sin(t * 7.0 + b.ph * 3.0));
    _bs.set(b.s, b.s * flap, b.s);
    _bm.compose(_bp, _bq, _bs); birdMesh.setMatrixAt(i, _bm);
  }
  birdMesh.instanceMatrix.needsUpdate = true;
}
function buildLights() {
  for (const d of world.lights) lightDefs.push({ ...d, col: new THREE.Color(d.color), phase: Math.random() * 10 });
  for (let i = 0; i < 8; i++) { const l = new THREE.PointLight('#ff9a4a', 0, 16, 1.7); l.position.set(0, -100, 0); scene.add(l); lightPool.push(l); }
  // ---- flames + embers from braziers
  const br = world.lights.filter(l => l.kind === 'brazier');
  const N = br.length * 6, pos = new Float32Array(N * 3), col = new Float32Array(N * 3), ph = new Float32Array(N), sz = new Float32Array(N);
  let k = 0;
  for (const b of br) {
    const c = new THREE.Color(b.color);
    for (let j = 0; j < 6; j++) {
      pos[k * 3] = b.pos[0] + (Math.random() - 0.5) * 0.30; pos[k * 3 + 1] = b.pos[1] - 0.25 + (j === 0 ? 0.0 : 0.05 + Math.random() * 0.28); pos[k * 3 + 2] = b.pos[2] + (Math.random() - 0.5) * 0.30;
      const hot = j === 0 ? 1.0 : 0.75;
      col[k * 3] = c.r * hot + (j === 0 ? 0.3 : 0); col[k * 3 + 1] = c.g * hot + (j === 0 ? 0.2 : 0); col[k * 3 + 2] = c.b * hot * 0.6;
      ph[k] = Math.random(); sz[k] = j === 0 ? 1.6 : 0.36 + Math.random() * 0.36; k++;
    }
  }
  const fg = new THREE.BufferGeometry();
  fg.setAttribute('position', new THREE.BufferAttribute(pos, 3)); fg.setAttribute('aColor', new THREE.BufferAttribute(col, 3));
  fg.setAttribute('aPhase', new THREE.BufferAttribute(ph, 1)); fg.setAttribute('aSize', new THREE.BufferAttribute(sz, 1));
  flamePoints = new THREE.Points(fg, new THREE.ShaderMaterial({
    uniforms: flameU, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute vec3 aColor; attribute float aPhase; attribute float aSize; uniform float uTime, uWind; varying vec3 vCol; varying float vA;
      void main(){ vec3 p = position; float t = uTime * 2.6 + aPhase * 6.28;
        p.y += 0.12 + 0.16 * sin(t) + 0.06 * sin(t * 2.7);
        p.x += sin(t * 1.3 + aPhase * 9.0) * 0.05 + uWind * 0.24 * (0.5 + 0.5 * sin(t * 0.7));
        p.z += cos(t * 1.1 + aPhase * 5.0) * 0.05;
        vec4 mv = modelViewMatrix * vec4(p, 1.0); float depth = max(-mv.z, 0.5);
        gl_PointSize = min(aSize * (220.0 / depth), 52.0); gl_Position = projectionMatrix * mv;
        vCol = aColor; vA = (0.6 + 0.4 * sin(t * 1.7 + aPhase * 3.0)) * smoothstep(0.7, 2.6, depth); }`,
    fragmentShader: `varying vec3 vCol; varying float vA; void main(){ vec2 q = gl_PointCoord - 0.5; float d = length(q); float a = smoothstep(0.5, 0.0, d); a = a * a; gl_FragColor = vec4(vCol * a * vA * 1.7, a * vA); }`
  }));
  flamePoints.frustumCulled = false; scene.add(flamePoints);
  const EN = Math.min(140, br.length * 4), ep = new Float32Array(EN * 3), eph = new Float32Array(EN), esz = new Float32Array(EN);
  for (let i = 0; i < EN; i++) {
    const b = br[i % br.length];
    ep[i * 3] = b.pos[0] + (Math.random() - 0.5) * 0.3; ep[i * 3 + 1] = b.pos[1] - 0.2; ep[i * 3 + 2] = b.pos[2] + (Math.random() - 0.5) * 0.3;
    eph[i] = Math.random(); esz[i] = 1.1 + Math.random() * 1.5;
  }
  const eg = new THREE.BufferGeometry();
  eg.setAttribute('position', new THREE.BufferAttribute(ep, 3)); eg.setAttribute('aPhase', new THREE.BufferAttribute(eph, 1)); eg.setAttribute('aSize', new THREE.BufferAttribute(esz, 1));
  const emberPoints = new THREE.Points(eg, new THREE.ShaderMaterial({
    uniforms: flameU, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute float aPhase; attribute float aSize; uniform float uTime, uWind; varying float vA;
      void main(){
        float rise = mod(uTime * (0.75 + aPhase * 0.55) + aPhase * 5.0, 4.4);
        vec3 p = position; p.y += 0.10 + rise;
        p.x += sin(uTime * 1.9 + aPhase * 23.0) * 0.16 * rise + uWind * 0.45 * rise * (0.4 + aPhase);
        p.z += cos(uTime * 1.6 + aPhase * 17.0) * 0.16 * rise;
        vec4 mv = modelViewMatrix * vec4(p, 1.0); float depth = max(-mv.z, 0.5);
        gl_PointSize = min(aSize * (120.0 / depth) * (1.0 - rise * 0.12), 14.0); gl_Position = projectionMatrix * mv;
        vA = (1.0 - smoothstep(1.2, 4.4, rise)) * smoothstep(0.5, 1.8, depth) * (0.65 + 0.35 * sin(uTime * 15.0 + aPhase * 40.0));
      }`,
    fragmentShader: `void main(){ vec2 q = gl_PointCoord - 0.5; float a = smoothstep(0.5, 0.05, length(q)); gl_FragColor = vec4(vec3(1.0, 0.52, 0.16) * a * vA * 1.9, a * vA); }`
  }));
  emberPoints.frustumCulled = false; scene.add(emberPoints);
  // ---- soft additive halos on every registered light (lantern bloom, rune wash, orb corona, waterfall spray)
  const HS = { orb: 9.5, brazier: 2.5, lantern: 1.55, window: 1.35, rune: 3.2, emissive: 1.15, spray: 3.4 };
  const L = world.lights;
  const hp = new Float32Array(L.length * 3), hc = new Float32Array(L.length * 3), hs = new Float32Array(L.length), hph = new Float32Array(L.length);
  L.forEach((l, i) => {
    hp[i * 3] = l.pos[0]; hp[i * 3 + 1] = l.pos[1] + (l.kind === 'brazier' ? -0.28 : 0.0); hp[i * 3 + 2] = l.pos[2];
    const c = new THREE.Color(l.color);
    hc[i * 3] = c.r; hc[i * 3 + 1] = c.g; hc[i * 3 + 2] = c.b;
    hs[i] = (HS[l.kind] || 1.5) * (0.72 + Math.min(1.6, l.intensity / 55)); hph[i] = Math.random();
  });
  const hg = new THREE.BufferGeometry();
  hg.setAttribute('position', new THREE.BufferAttribute(hp, 3)); hg.setAttribute('aColor', new THREE.BufferAttribute(hc, 3));
  hg.setAttribute('aSize', new THREE.BufferAttribute(hs, 1)); hg.setAttribute('aPhase', new THREE.BufferAttribute(hph, 1));
  haloPoints = new THREE.Points(hg, new THREE.ShaderMaterial({
    uniforms: haloU, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute vec3 aColor; attribute float aSize; attribute float aPhase; uniform float uTime, uHalo; uniform vec3 uCam; varying vec3 vCol; varying float vA;
      void main(){
        vec4 mv = modelViewMatrix * vec4(position, 1.0); float depth = max(-mv.z, 0.5);
        float flick = 0.82 + 0.18 * sin(uTime * (5.0 + aPhase * 4.0) + aPhase * 31.0) * sin(uTime * (2.7 + aPhase * 2.0) + aPhase * 11.0);
        gl_PointSize = min(aSize * (340.0 / depth) * (0.90 + 0.10 * sin(uTime * 1.3 + aPhase * 6.28)), 240.0);
        gl_Position = projectionMatrix * mv;
        float dist = length(position - uCam);
        vCol = aColor; vA = uHalo * flick * smoothstep(0.7, 3.2, depth) * (1.0 - smoothstep(95.0, 160.0, dist));
      }`,
    fragmentShader: `varying vec3 vCol; varying float vA;
      void main(){ vec2 q = gl_PointCoord - 0.5; float d = length(q) * 2.0; if (d > 1.0) discard;
        float g = exp(-d * d * 7.5) * 0.40 + exp(-d * d * 42.0) * 0.90; g *= 1.0 - smoothstep(0.72, 1.0, d);
        gl_FragColor = vec4(vCol * g * vA * 1.55, g * vA); }`
  }));
  haloPoints.frustumCulled = false; scene.add(haloPoints);
  // ---- rain sheets (elongated point sprites wrapped in a box around the camera)
  const RN = LOWQ ? 520 : 1400;
  const rp = new Float32Array(RN * 3), rph = new Float32Array(RN), rsp = new Float32Array(RN);
  for (let i = 0; i < RN; i++) { rp[i * 3] = Math.random() * 44; rp[i * 3 + 1] = Math.random() * 30; rp[i * 3 + 2] = Math.random() * 44; rph[i] = Math.random(); rsp[i] = 0.7 + Math.random() * 0.6; }
  const rg = new THREE.BufferGeometry();
  rg.setAttribute('position', new THREE.BufferAttribute(rp, 3)); rg.setAttribute('aPhase', new THREE.BufferAttribute(rph, 1)); rg.setAttribute('aSpeed', new THREE.BufferAttribute(rsp, 1));
  rainPoints = new THREE.Points(rg, new THREE.ShaderMaterial({
    uniforms: rainU, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute float aPhase; attribute float aSpeed; uniform float uTime, uRain, uWind; uniform vec3 uCam; varying float vA;
      void main(){
        vec3 box = vec3(44.0, 30.0, 44.0);
        vec3 p = position;
        p.y -= uTime * (20.0 + aSpeed * 10.0) + aPhase * 60.0;
        p.x += uTime * (1.0 + uWind * 6.0);
        p = mod(p - uCam + box * 0.5, box) - box * 0.5 + uCam;
        vec4 mv = viewMatrix * vec4(p, 1.0); float depth = max(-mv.z, 0.4);
        gl_PointSize = clamp((1.1 + aSpeed * 0.8) * (100.0 / depth), 2.0, 30.0);
        gl_Position = projectionMatrix * mv;
        vA = uRain * smoothstep(0.35, 1.5, depth) * (1.0 - smoothstep(15.0, 22.0, length(p - uCam))) * (0.55 + 0.45 * aSpeed);
      }`,
    fragmentShader: `varying float vA; void main(){ vec2 q = gl_PointCoord - 0.5; float a = smoothstep(0.11, 0.0, abs(q.x)) * smoothstep(0.50, 0.28, abs(q.y)); gl_FragColor = vec4(0.66, 0.78, 0.90, a * vA * 0.42); }`
  }));
  rainPoints.frustumCulled = false; scene.add(rainPoints);
  // ---- fireflies / drifting lotus spores over the water
  const FN = LOWQ ? 140 : 320;
  const fp = new Float32Array(FN * 3), fph = new Float32Array(FN), fsz = new Float32Array(FN);
  for (let i = 0; i < FN; i++) { fp[i * 3] = (Math.random() - 0.5) * 52; fp[i * 3 + 1] = 0.4 + Math.random() * 5.5; fp[i * 3 + 2] = (Math.random() - 0.5) * 52; fph[i] = Math.random(); fsz[i] = 1.2 + Math.random() * 1.8; }
  const ffg = new THREE.BufferGeometry();
  ffg.setAttribute('position', new THREE.BufferAttribute(fp, 3)); ffg.setAttribute('aPhase', new THREE.BufferAttribute(fph, 1)); ffg.setAttribute('aSize', new THREE.BufferAttribute(fsz, 1));
  fireflyPoints = new THREE.Points(ffg, new THREE.ShaderMaterial({
    uniforms: fireflyU, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute float aPhase; attribute float aSize; uniform float uTime, uFire; uniform vec3 uCam; varying float vA; varying vec3 vCol;
      void main(){
        vec3 box = vec3(52.0, 7.0, 52.0);
        vec3 p = position;
        p.x += sin(uTime * (0.22 + aPhase * 0.35) + aPhase * 50.0) * 2.4 + uTime * 0.30;
        p.z += cos(uTime * (0.19 + aPhase * 0.30) + aPhase * 31.0) * 2.4;
        p.y += sin(uTime * (0.45 + aPhase * 0.5) + aPhase * 17.0) * 0.9;
        p = mod(p - uCam + box * 0.5, box) - box * 0.5 + uCam;
        vec4 mv = viewMatrix * vec4(p, 1.0); float depth = max(-mv.z, 0.5);
        gl_PointSize = min(aSize * (150.0 / depth), 20.0);
        gl_Position = projectionMatrix * mv;
        float blink = smoothstep(0.30, 0.95, 0.5 + 0.5 * sin(uTime * (1.3 + aPhase * 2.6) + aPhase * 60.0));
        vA = uFire * blink * smoothstep(0.4, 1.6, depth) * (1.0 - smoothstep(18.0, 26.0, length(p - uCam)));
        vCol = mix(vec3(1.0, 0.62, 0.22), vec3(0.42, 1.0, 0.86), step(0.55, fract(aPhase * 7.3)));
      }`,
    fragmentShader: `varying float vA; varying vec3 vCol; void main(){ vec2 q = gl_PointCoord - 0.5; float d = length(q) * 2.0; float a = exp(-d * d * 6.0) * (1.0 - smoothstep(0.8, 1.0, d)); gl_FragColor = vec4(vCol * a * vA * 2.2, a * vA); }`
  }));
  fireflyPoints.frustumCulled = false; scene.add(fireflyPoints);
}
function updateLights(dt, t) {
  const cp = camera.position;
  const sorted = lightDefs.map(d => ({ d, dist: (d.pos[0] - cp.x) ** 2 + (d.pos[1] - cp.y) ** 2 + (d.pos[2] - cp.z) ** 2 })).sort((a, b) => a.dist - b.dist);
  for (let i = 0; i < lightPool.length; i++) {
    const l = lightPool[i], s = sorted[i];
    if (!s || s.dist > 62 * 62) { l.intensity = 0; continue; }
    const d = s.d;
    l.position.set(d.pos[0], d.pos[1] + (d.kind === 'brazier' ? 0.30 : 0.0), d.pos[2]);
    l.color.copy(d.col);
    const dd = d.kind === 'orb' ? 62.0 : d.kind === 'brazier' ? 12.0 : d.kind === 'rune' ? 24.0 : d.kind === 'window' ? 12.0 : 13.5;
    l.distance = Math.min(d.dist, dd); l.decay = d.kind === 'orb' ? 1.55 : 2.0;
    const fl = 0.86 + 0.14 * Math.sin(t * 9.3 + d.phase) * Math.sin(t * 5.7 + d.phase * 2.1) + 0.07 * Math.sin(t * 17.0 + d.phase * 3.3);
    let k = d.kind === 'brazier' ? 1.25 : d.kind === 'rune' ? 0.95 : d.kind === 'orb' ? 1.0 + 0.14 * Math.sin(t * 1.7) : 1.05;
    l.intensity = d.intensity * fl * k * (0.40 + 0.60 * Math.min(1, cur.exposure));
  }
}

// ------------------------------------------------------------------ player, POIs, lake fly-through
const player = { x: 0, y: 8.6, z: 132.6, yaw: 0, pitch: 0, vy: 0, onGround: true, eye: 1.7 };
let autoBeat = true, autoBeatLock = 0, curZone = null, pointerLocked = false, started = false, toastTimer = 0;
const keys = {};
const POIS = [
  { x: 0, z: 130, r: 13, text: 'The Arrival Terrace. A stone guardian keeps watch over the drowned kingdom of Jalmandal.' },
  { x: 0, z: 88, r: 12, text: 'The Causeway of Bells. Lanterns burn along the flooded road to the Water Palace.' },
  { x: 0, z: 34, r: 13, text: 'The Great Ghats. Once ten thousand pilgrims descended these steps into the sacred lake.' },
  { x: 0, z: 14, r: 13, text: 'Jal Mahal rises from the water — five tiers of sandstone and silver, lit by lamps no hand tends.' },
  { x: 0, z: -74, r: 14, text: 'The Lotus Sanctum. The lake stars bloom around an orb that hums like a slow heartbeat.' },
  { x: -74, z: 22, r: 13, text: 'The Drowned Bazaar. Stalls stand knee-deep in black water, their wares still waiting for buyers.' },
  { x: 88, z: -22, r: 15, text: 'The Aqueduct Mill. The great wheels have never stopped turning.' },
  { x: -72, z: -106, r: 12, text: 'The Sunken Shikhara. Only the tower’s crown still breaks the surface. Something glows within.' },
  { x: 92, z: 98, r: 15, text: 'The eastern cliff village. Lamps in the windows — but no one answers a knock.' },
  { x: -110, z: -60, r: 12, text: 'The North-West Outlook. From here the whole caldera lake lies before you.' },
];
const poiSeen = new Map();
// Auto-Play ON by default for interactive web viewing across the full 2,100 x 2,100 m world!
let flyMode = !IS_SHOT, flyT = 0, stepPhase = 0, bobDip = 0, fovCur = 64, beatCycleIdx = 0;
const flyStops = [
  { cam: [0, 12, 140],      look: [0, 11, -12],       zone: 'Arrival Terrace · The Approach', beat: 'A' },
  { cam: [0, 18, 250],      look: [0, 32, 650],       zone: 'Shattered South Sea-Causeway', beat: 'A' },
  { cam: [0, 30, 470],      look: [0, 46, 660],       zone: 'Mahadwara · Twin Broken Gopurams', beat: 'A' },
  { cam: [110, 42, 420],    look: [0, 14, -10],       zone: 'Makara Guardians · Royal Axis', beat: 'B' },
  { cam: [0, 6.5, 58],      look: [0, 9.5, -6],       zone: 'The Great Ghats (Submerged)', beat: 'C' },
  { cam: [28, 13, 46],      look: [-2, 14, -8],       zone: 'Jal Mahal · Flooded Palace', beat: 'D' },
  { cam: [34, 15, -60],     look: [0, 5.5, -92],      zone: 'Lotus Sanctum · Sacred Orb', beat: 'E' },
  { cam: [0, 36, -425],     look: [0, 54, -660],      zone: 'Varunesh Colossus · Twin Falls (113 m)', beat: 'E' },
  { cam: [-250, 48, -460],  look: [-510, 18, -430],   zone: 'Naga Sarovar · Sheshanaga Arches', beat: 'H' },
  { cam: [-490, 32, -160],  look: [-670, 22, -55],    zone: 'Trishul Shallows · Fallen Trident (54 m)', beat: 'C' },
  { cam: [-365, 34, 240],   look: [-490, 16, 380],    zone: 'Kurma Island · Sudarshan Chakra', beat: 'E' },
  { cam: [160, 72, 340],    look: [460, 2, 370],      zone: 'Crossing the 2.1 km Caldera', beat: 'B' },
  { cam: [460, 52, 275],    look: [460, -2, 378],     zone: 'Chand-Baori · Grand Memory Stepwell', beat: 'F' },
  { cam: [515, 20, 145],    look: [580, 6, -30],      zone: 'Broken Ratha Chariot Pavilion', beat: 'G' },
  { cam: [395, 34, -225],   look: [500, 34, -390],    zone: 'Surya Colossus · Waist-Deep (82 m)', beat: 'B' },
  { cam: [120, 24, -120],   look: [0, 14, -8],        zone: 'Returning to Jal Mahal Citadel', beat: 'D' },
  { cam: [-102, 10, 44],    look: [-74, 3, 22],       zone: 'The Drowned Bazaar (Flooded)', beat: 'F' },
  { cam: [-62, 14, -76],    look: [-72, 5, -106],     zone: 'The Sunken Shikhara', beat: 'E' },
];
let flyCurve = null, flyLookCurve = null, lastTourIdx = -1;
function showToast(txt, dur = 5.0) { const el = $('#toast'); if (!el) return; el.textContent = txt; el.style.opacity = '1'; toastTimer = dur; }
function syncHudButtons() {
  const bAuto = $('#btn-auto'), bBoat = $('#btn-boat'), bLamp = $('#btn-lamp'), lk = $('#lock'), hint = $('#hint');
  if (bAuto) { bAuto.textContent = flyMode ? '⏸ Auto-Play' : '▶ Auto-Play'; bAuto.classList.toggle('active', flyMode); }
  if (bBoat) bBoat.classList.toggle('active', boatMode);
  if (bLamp) bLamp.classList.toggle('active', lampOn);
  if (lk) lk.style.display = (IS_SHOT || flyMode || pointerLocked) ? 'none' : 'block';
  if (hint) hint.textContent = flyMode ? 'Auto-play tour active · drag/click buttons anytime' : (boatMode ? 'Boat mode · WASD glide · Shift boost' : 'WASD move · Shift sprint · V auto-play');
}

function tryMove(nx, nz, curY) {
  const s = surfaceAt(nx, nz);
  if (!s.deck && s.ground < -1.15) return null;
  if (s.y - curY > 1.25) return null;
  // causeway side rails: never let a step leave the ramp strip
  return s;
}
function updatePlayer(dt) {
  if (IS_SHOT) return;
  if (flyMode) {
    if (!flyCurve) {
      flyCurve = new THREE.CatmullRomCurve3(flyStops.map(s => new THREE.Vector3(...s.cam)), true, 'centripetal', 0.5);
      flyLookCurve = new THREE.CatmullRomCurve3(flyStops.map(s => new THREE.Vector3(...s.look)), true, 'centripetal', 0.5);
    }
    flyT = (flyT + dt * 0.0085) % 1;
    const p = flyCurve.getPointAt(flyT), l = flyLookCurve.getPointAt(flyT);
    const bobF = Math.sin(simTime * 0.65) * 0.14;
    camera.position.set(p.x, p.y + bobF, p.z);
    camera.rotation.order = 'YXZ';
    camera.lookAt(l.x, l.y + bobF * 0.4, l.z);
    fovCur += (60 - fovCur) * Math.min(1, dt * 2.0); camera.fov = fovCur; camera.updateProjectionMatrix();
    const sIdx = Math.floor(flyT * flyStops.length) % flyStops.length;
    if (sIdx !== lastTourIdx) {
      lastTourIdx = sIdx;
      const stp = flyStops[sIdx];
      const ze = $('#zone'); if (ze) ze.textContent = stp.zone;
      showToast(stp.zone, 3.0);
      if (autoBeat && stp.beat) setState(stp.beat);
    }
    return;
  }
  const running = !!keys['shift'];
  const sp = boatMode ? (running ? 26.0 : 15.0) : (running ? 7.6 : 4.3);
  let mx = 0, mz = 0;
  if (keys['w'] || keys['arrowup']) mz -= 1; if (keys['s'] || keys['arrowdown']) mz += 1;
  if (keys['a'] || keys['arrowleft']) mx -= 1; if (keys['d'] || keys['arrowright']) mx += 1;
  const isMoving = mx !== 0 || mz !== 0;
  const len = Math.hypot(mx, mz) || 1; mx /= len; mz /= len;
  const cs = Math.cos(player.yaw), sn = Math.sin(player.yaw);
  const wx = mx * cs + mz * sn, wz = -mx * sn + mz * cs;
  const stepX = wx * sp * dt, stepZ = wz * sp * dt;
  const LIM = 995;
  let nx = Math.max(-LIM, Math.min(LIM, player.x + stepX)), nz = Math.max(-LIM, Math.min(LIM, player.z + stepZ));
  if (boatMode) {
    // smooth rowing across the full 2.1 x 2.1 km open water!
    const hNext = groundAt(nx, nz);
    if (hNext < 0.35) { player.x = nx; player.z = nz; }
    player.y = 0.25 + Math.sin(simTime * 1.4) * 0.06;
    player.eye = player.y + 1.85;
    camera.position.set(player.x, player.eye, player.z);
    camera.rotation.order = 'YXZ'; camera.rotation.y = player.yaw; camera.rotation.x = player.pitch;
    return;
  }
  [nx, nz] = resolveCollisions(nx, nz, player.y, 0.38);
  let s = tryMove(nx, nz, player.y);
  if (!s) {
    // slide along X or Z
    let nx2 = Math.max(-LIM, Math.min(LIM, player.x + stepX)), nz2 = player.z;
    [nx2, nz2] = resolveCollisions(nx2, nz2, player.y, 0.38);
    let s2 = tryMove(nx2, nz2, player.y);
    if (s2) { nx = nx2; nz = nz2; s = s2; }
    else {
      nx = player.x; nz = Math.max(-LIM, Math.min(LIM, player.z + stepZ));
      [nx, nz] = resolveCollisions(nx, nz, player.y, 0.38);
      s = tryMove(nx, nz, player.y);
      if (!s) { nx = player.x; nz = player.z; s = surfaceAt(nx, nz); }
    }
  }
  player.x = nx; player.z = nz;
  const gy = s.y;
  if (keys[' '] && player.onGround) { player.vy = 5.0; player.onGround = false; }
  player.vy -= 16.0 * dt;
  player.y += player.vy * dt;
  if (player.y <= gy || (player.onGround && gy < player.y && player.y - gy < 0.45)) {
    if (!player.onGround && player.vy < -5.5) bobDip = 0.07;
    player.y = gy; player.vy = 0; player.onGround = true;
  }
  player.eye += ((player.y + 1.7) - player.eye) * Math.min(1, dt * 12);
  if (isMoving && player.onGround) stepPhase += dt * (running ? 11.0 : 7.8);
  bobDip += (0 - bobDip) * Math.min(1, dt * 9.0);
  const bobAmt = (isMoving && player.onGround) ? (running ? 0.045 : 0.030) : 0;
  const bobY = Math.sin(stepPhase) * bobAmt;
  const swayX = Math.cos(stepPhase * 0.5) * bobAmt * 0.45;
  fovCur += ((running && isMoving ? 70 : 66) - fovCur) * Math.min(1, dt * 4.5);
  camera.fov = fovCur; camera.updateProjectionMatrix();
  camera.position.set(player.x + Math.cos(player.yaw) * swayX, player.eye + bobY - bobDip, player.z - Math.sin(player.yaw) * swayX);
  camera.rotation.order = 'YXZ';
  camera.rotation.y = player.yaw; camera.rotation.x = player.pitch;
  camera.rotation.z = Math.sin(stepPhase * 0.5) * 0.006 * (isMoving && player.onGround ? 1 : 0);
  // zone detection
  let best = null, bd = 1e9;
  for (const z of (world.zones || [])) { const d = Math.hypot(player.x - z.x, player.z - z.z) - z.r; if (d < bd) { bd = d; best = z; } }
  if (best && best !== curZone && bd < 0) {
    curZone = best;
    const ze = $('#zone'); if (ze) ze.textContent = best.name;
    showToast(best.name, 2.4);
    if (autoBeat && performance.now() > autoBeatLock) { setState(best.beat); autoBeatLock = performance.now() + 4000; }
  }
  const now = performance.now();
  for (const p of POIS) {
    const d = Math.hypot(player.x - p.x, player.z - p.z);
    if (d < p.r && (now - (poiSeen.get(p) || -1e9)) > 16000) { poiSeen.set(p, now); showToast(p.text, 5.5); }
  }
  // shield the walker from the guardian's inner ring
  const gd = Math.hypot(player.x - (world.guardian?.pos[0] ?? -3.3), player.z - (world.guardian?.pos[2] ?? 130.6));
  if (gd < 1.35) {
    const a = Math.atan2(player.z - (world.guardian?.pos[2] ?? 130.6), player.x - (world.guardian?.pos[0] ?? -3.3));
    player.x = (world.guardian?.pos[0] ?? -3.3) + Math.cos(a) * 1.35; player.z = (world.guardian?.pos[2] ?? 130.6) + Math.sin(a) * 1.35;
  }
}

// ------------------------------------------------------------------ shots (QA tour)
const SHOTS = {
  arrival_hero:    { cam: [1.6, 10.65, 138.6], look: [-2.8, 9.8, 130.0], state: 'A', fov: 62 },
  gate_lake:       { cam: [0, 11.8, 135.5], look: [0, 8.8, 56], state: 'A', fov: 64 },
  causeway:        { cam: [0, 10.0, 114], look: [0, 4.6, 52], state: 'A', fov: 64 },
  causeway_side:   { cam: [28, 11.0, 82], look: [-1, 4.2, 74], state: 'B', fov: 58 },
  ghats:           { cam: [0, 3.6, 54], look: [0, 5.2, 18], state: 'C', fov: 66 },
  palace_hero:     { cam: [19, 6.4, 34], look: [-2, 13.5, -6], state: 'D', fov: 62 },
  palace_front:    { cam: [0, 3.8, 44], look: [0, 13.5, -8], state: 'D', fov: 64 },
  palace_moon:     { cam: [24, 6.4, 62], look: [0, 13.0, -10], state: 'D', fov: 58 },
  palace_interior: { cam: [0, 3.4, 9.2], look: [0, 3.2, -13.0], state: 'B', fov: 68 },
  aerial:          { cam: [110, 72, 135], look: [0, 8, -30], state: 'A', fov: 56 },
  world_overview:  { cam: [0, 620, 880], look: [0, 12, -80], state: 'A', fov: 58 },
  varunesh:        { cam: [0, 34, -445], look: [0, 56, -660], state: 'E', fov: 56 },
  varunesh_wide:   { cam: [190, 65, -390], look: [0, 46, -650], state: 'A', fov: 56 },
  gopuram:         { cam: [0, 26, 470], look: [0, 44, 660], state: 'A', fov: 58 },
  naga:            { cam: [-425, 18, -345], look: [-510, 16, -430], state: 'H', fov: 60 },
  surya:           { cam: [410, 24, -275], look: [500, 32, -390], state: 'B', fov: 58 },
  kurma:           { cam: [-390, 32, 275], look: [-490, 16, 380], state: 'E', fov: 58 },
  trishul:         { cam: [-585, 16, 20], look: [-670, 22, -55], state: 'C', fov: 60 },
  stepwell:        { cam: [460, 48, 286], look: [460, -2, 376], state: 'F', fov: 62 },
  chariot:         { cam: [535, 12, 12], look: [580, 6, -30], state: 'G', fov: 60 },
  makara:          { cam: [0, 16, 215], look: [0, 12, 345], state: 'A', fov: 66 },
  sanctum:         { cam: [13, 3.8, -70], look: [0, 4.4, -93], state: 'E', fov: 64 },
  sanctum_wide:    { cam: [38, 12, -58], look: [0, 3.2, -92], state: 'E', fov: 60 },
  sunken:          { cam: [-48, 4.8, -88], look: [-72, 6.2, -106], state: 'E', fov: 62 },
  bazaar_flooded:  { cam: [-98, 4.2, 26], look: [-72, 2.5, 22], state: 'F', fov: 64 },
  sunken_submerged:{ cam: [-53, 2.8, -96], look: [-72, 4.5, -106], state: 'E', fov: 64 },
  mill:            { cam: [70, 6.2, -4], look: [90, 4.8, -26], state: 'G', fov: 62 },
  village:         { cam: [110, 15.0, 98.2], look: [82, 13.8, 97.6], state: 'B', fov: 62 },
  outlook:         { cam: [-107, 19.6, -54], look: [-70, 6, -98], state: 'E', fov: 62 },
  topdown:         { cam: [0, 1480, 40], look: [0, 0, -20], state: 'A', fov: 60 },
};
function applyShot(name) {
  const s = SHOTS[name]; if (!s) return false;
  camera.position.set(s.cam[0], s.cam[1], s.cam[2]);
  camera.fov = s.fov || 66; camera.updateProjectionMatrix();
  camera.rotation.order = 'YXZ'; camera.lookAt(s.look[0], s.look[1], s.look[2]);
  setState(s.state || 'A', true);
  windU.uTime.value = 12.0; flameU.uTime.value = 12.0; skyUniforms.uTime.value = 12.0;
  updateWorld(0.016, 12.0);
  return true;
}
window.__applyShot = applyShot;
window.__setShot = async function (name) {
  window.__SHOT_READY = false;
  try {
    if (!applyShot(name)) return { ok: false, err: 'unknown shot ' + name };
    renderFrame(0.016, 12.0);
    const dataUrl = renderer.domElement.toDataURL('image/jpeg', 0.92);
    const blob = await (await fetch(dataUrl)).blob();
    await fetch('/save?name=' + encodeURIComponent(name + '.jpg'), { method: 'POST', body: blob });
    window.__SHOT_READY = true;
    return { ok: true, w: renderer.domElement.width, h: renderer.domElement.height, errs: window.__ERRORS.slice(-3) };
  } catch (e) { showErr(e); return { ok: false, err: String(e) }; }
};
window.__PERF = () => ({ calls: renderer.info.render.calls, tris: renderer.info.render.triangles, geos: renderer.info.memory.geometries, tex: renderer.info.memory.textures, errs: window.__ERRORS.length });
window.__snap = async function (name) {
  renderFrame(0.016, 12.0);
  const blob = await (await fetch(renderer.domElement.toDataURL('image/jpeg', 0.92))).blob();
  await fetch('/save?name=' + encodeURIComponent(name + '.jpg'), { method: 'POST', body: blob });
  return { ok: true, errs: window.__ERRORS.slice(-3) };
};
window.__SHOTS = SHOTS;
// debug helper: place camera freely, pick beat, wait ms, save
window.__view = async function (name, cx, cy, cz, lx, ly, lz, st = 'A', fov = 66) {
  camera.position.set(cx, cy, cz); camera.fov = fov; camera.updateProjectionMatrix();
  camera.rotation.order = 'YXZ'; camera.lookAt(lx, ly, lz); setState(st, true);
  return window.__snap(name);
};

// ------------------------------------------------------------------ world update
const _toSun = new THREE.Vector3(), _fwd = new THREE.Vector3(), _cS = new THREE.Color(), _cB = new THREE.Color();
function updateWorld(dt, t) {
  blendState(dt);
  const el = cur.sunEl * Math.PI / 180, az = cur.sunAz * Math.PI / 180;
  _toSun.set(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el));
  sun.color.copy(cur.sunColor); sun.intensity = cur.sunEnergy;
  skyUniforms.sunDir.value.copy(_toSun);
  skyUniforms.top.value.copy(cur.skyTop); skyUniforms.hor.value.copy(cur.skyHor);
  skyUniforms.sunCol.value.copy(cur.sunColor); skyUniforms.sunI.value = Math.min(1.0, cur.sunEnergy / 2.2);
  skyUniforms.mist.value = cur.mist; skyUniforms.uTime.value = t; skyUniforms.uStars.value = cur.stars;
  skyUniforms.fogC.value.copy(cur.fogColor);
  flash = Math.max(0, flash - dt * 2.4);
  skyUniforms.uFlash.value = flash;
  waterU.uTime.value = t; waterU.uFogD.value = cur.fogDensity; waterU.uCam.value.copy(camera.position);
  waterU.uSunDir.value.copy(_toSun); waterU.uSunCol.value.copy(cur.sunColor).multiplyScalar(Math.min(1.0, cur.sunEnergy / 2.2));
  waterU.uSky.value.copy(cur.skyTop); waterU.uHor.value.copy(cur.skyHor); waterU.uFogC.value.copy(cur.fogColor);
  waterU.uRain.value = cur.rain; waterU.uFlash.value = flash;
  hemi.color.copy(cur.hemiSky); hemi.groundColor.copy(cur.hemiGnd); hemi.intensity = cur.hemiEnergy * 1.50;
  scene.environmentIntensity = 1.18 * (0.86 + 0.14 * Math.min(1.0, cur.exposure));
  if (!scene.fog) scene.fog = new THREE.FogExp2(cur.fogColor, cur.fogDensity);
  scene.fog.color.copy(cur.fogColor); scene.fog.density = cur.fogDensity;
  sky.position.copy(camera.position);
  // Distance-cull terrain chunks outside streaming radius (all 49 chunks remain ready)
  if (window.__CHUNKS && window.__CHUNKS.children.length) {
    const cx = camera.position.x, cz = camera.position.z;
    for (const cg of window.__CHUNKS.children) {
      const ch = cg.userData.chunk;
      if (ch) cg.visible = IS_SHOT || (Math.hypot(ch.cx - cx, ch.cz - cz) < 1350);
    }
  }
  camera.getWorldDirection(_fwd); _fwd.y = 0; _fwd.normalize();
  const sx = Math.round((camera.position.x + _fwd.x * 20) / 8) * 8, sz = Math.round((camera.position.z + _fwd.z * 20) / 8) * 8;
  const sy = Math.max(0, groundAt(sx, sz));
  sun.target.position.set(sx, sy, sz); sun.target.updateMatrixWorld();
  sun.position.copy(sun.target.position).addScaledVector(_toSun, 260);
  bounce.color.copy(cur.skyHor).lerp(_cS.set('#4f8ea6'), 0.6);
  bounce.intensity = cur.sunEnergy * 0.20;
  bounce.target.position.copy(sun.target.position); bounce.target.updateMatrixWorld();
  bounce.position.set(sx + _fwd.x * 6.0, sy - 14.0, sz + _fwd.z * 6.0);
  // rim light behind the guardian
  const gm = 0.85 + 0.15 * Math.sin(t * 1.3);
  rimLight.intensity = 12.0 * gm * (0.6 + 0.4 * cur.glow);
  // fire glows scale with beat
  for (const m of glowMats) m.emissiveIntensity = m.userData.baseGlow * (0.55 + 0.55 * cur.glow) * (1.0 + 0.08 * Math.sin(t * 3.1 + m.id));
  // wind / particles
  windU.uTime.value = t; windU.uWind.value = cur.wind; windU.uGust.value = cur.gust;
  flameU.uTime.value = t; flameU.uScale.value = 0.7 + 0.4 * cur.glow;
  haloU.uTime.value = t; haloU.uHalo.value = cur.halo; haloU.uCam.value.copy(camera.position);
  rainU.uTime.value = t; rainU.uRain.value = cur.rain; rainU.uCam.value.copy(camera.position);
  fireflyU.uTime.value = t; fireflyU.uFire.value = cur.fireflies; fireflyU.uCam.value.copy(camera.position);
  rayU.uTime.value = t; rayU.uStr.value = cur.rays; rayU.uCol.value.copy(cur.sunColor).lerp(_cS.set('#b8daf0'), 0.55).multiplyScalar(0.55 + 0.5 * cur.halo);
  fallU.uTime.value = t; fallU.uFogD.value = cur.fogDensity; fallU.uFogC.value.copy(cur.fogColor); fallU.uCam.value.copy(camera.position); fallU.uFlash.value = flash;
  // waterfall splash sprites pulse with weather
  for (const sp of fallSprites) {
    sp.material.opacity = sp.userData.baseOp * (0.55 + 0.55 * cur.mist) * (0.90 + 0.10 * Math.sin(t * 3.0 + sp.userData.ph));
    sp.scale.y = sp.userData.baseY ? sp.userData.baseY * (1 + 0.06 * Math.sin(t * 2.3 + sp.userData.ph)) : sp.scale.y;
    if (!sp.userData.baseY) sp.userData.baseY = sp.scale.y;
  }
  // drifting mist banks
  for (const sp of mistSprites) {
    const u = sp.userData;
    sp.position.x = u.x0 + Math.sin(t * 0.045 * u.sp + u.ph) * 6.0 + Math.sin(t * 0.13 + u.ph) * 1.5;
    sp.position.z = u.z0 + Math.cos(t * 0.037 * u.sp + u.ph) * 5.0;
    sp.material.opacity = u.baseOp * (0.35 + 0.95 * cur.mist);
  }
  // guardian animation + water wheels + flash lightning
  if (guardianMixer) guardianMixer.update(dt);
  for (const w of wheelObjs) w.obj.rotation.z -= w.speed * dt * cur.wind;
  if (cur.lightning > 0.2 && flashT <= 0 && Math.random() < dt * 0.55) { flash = 1.0; flashT = 0.16 + Math.random() * 0.3; }
  flashT -= dt;
  // post
  postUniforms.uExposure.value = cur.exposure * 1.20; postUniforms.uGrade.value.set(...cur.grade); postUniforms.uTime.value = t;
  postUniforms.uSat.value = cur.sat; postUniforms.uContrast.value = cur.contrast; postUniforms.uTint.value.setRGB(...cur.tint);
  postUniforms.uFlash.value = flash;
  postUniforms.uAO.value = AO_ON ? (0.58 + 0.10 * Math.min(1.2, cur.mist)) : 0.0;
  lamp.intensity = lampOn ? 24 : 0;
  if (fauna) fauna.update(dt, t, camera.position, stateKey, cur.wind, cur.rain);
  updateBirds(t);
  updateLights(dt, t);
}

function sizeAO() {
  const s = rtSize();
  const aw = Math.max(2, Math.floor(s.x / 2)), ah = Math.max(2, Math.floor(s.y / 2));
  aoRT.setSize(aw, ah); aoU.uRes.value.set(aw, ah);
  postUniforms.uAOPx.value.set(1.0 / aw, 1.0 / ah);
  if (AO_ON) { rt.depthTexture.image.width = s.x; rt.depthTexture.image.height = s.y; }
}
sizeAO();
let frames = 0, simTime = 0;
function renderFrame(dt, fixedT) {
  const t = fixedT !== undefined ? fixedT : simTime;
  updateWorld(dt, t);
  renderer.setRenderTarget(rt); renderer.render(scene, camera);
  if (AO_ON) {
    aoU.uInvProj.value.copy(camera.projectionMatrixInverse);
    aoU.uProj.value.copy(camera.projectionMatrix);
    aoU.uSeed.value = (Math.floor(t * 7.0) % 97) * 0.37;
    renderer.setRenderTarget(aoRT); renderer.render(aoScene, aoCam);
  }
  renderer.setRenderTarget(null);
  renderer.render(postScene, postCam);
  frames++;
}
const clock = new THREE.Clock();
function tick() {
  requestAnimationFrame(tick);
  const dt = Math.min(clock.getDelta(), 0.05);
  simTime += dt;
  if (!IS_SHOT) updatePlayer(dt);
  if (toastTimer > 0) { toastTimer -= dt; if (toastTimer <= 0) { const el = $('#toast'); if (el) el.style.opacity = '0'; } }
  renderFrame(dt);
}

// ------------------------------------------------------------------ input
function bindInput() {
  const cv = renderer.domElement;
  cv.addEventListener('click', () => { if (!IS_SHOT && !flyMode && !pointerLocked) cv.requestPointerLock?.(); });
  document.addEventListener('pointerlockchange', () => {
    pointerLocked = document.pointerLockElement === cv;
    syncHudButtons();
    if (pointerLocked && !started) { started = true; }
  });
  // HUD touch-friendly buttons
  $('#btn-auto')?.addEventListener('click', (e) => {
    e.stopPropagation();
    flyMode = !flyMode;
    if (!flyMode) document.exitPointerLock?.();
    syncHudButtons();
    showToast(flyMode ? 'Auto-Play tour resumed' : 'Manual control — click scene or use WASD / Boat', 2.4);
  });
  $('#btn-next')?.addEventListener('click', (e) => {
    e.stopPropagation();
    if (flyMode) {
      flyT = ((Math.floor(flyT * flyStops.length) + 1) % flyStops.length) / flyStops.length;
      lastTourIdx = -1;
    } else if ((world.memory_pools || []).length) {
      poolIdx = (poolIdx + 1) % world.memory_pools.length;
      const mp = world.memory_pools[poolIdx];
      player.x = mp.x; player.z = mp.z; player.y = mp.y; player.eye = mp.y + 1.7;
      if (mp.beat) setState(mp.beat);
      showToast('Memory Pool: ' + mp.name, 2.8);
    }
  });
  $('#btn-boat')?.addEventListener('click', (e) => {
    e.stopPropagation();
    flyMode = false; boatMode = !boatMode; syncHudButtons();
    showToast(boatMode ? 'Boat mode — glide across the 2.1 km sacred lake' : 'Foot mode', 2.4);
  });
  $('#btn-beat')?.addEventListener('click', (e) => {
    e.stopPropagation();
    autoBeat = false;
    beatCycleIdx = (beatCycleIdx + 1) % 8;
    const b = 'ABCDEFGH'[beatCycleIdx];
    setState(b);
    showToast('Weather Beat ' + STATES[b].name, 2.2);
  });
  $('#btn-lamp')?.addEventListener('click', (e) => {
    e.stopPropagation();
    lampOn = !lampOn; syncHudButtons();
    showToast('Lamp ' + (lampOn ? 'on' : 'off'), 1.1);
  });
  $('#btn-sound')?.addEventListener('click', (e) => {
    e.stopPropagation();
    if (!fauna) return;
    const on = fauna.toggleSound();
    e.currentTarget.textContent = on ? '🔊 Sound' : '🔇 Sound';
    e.currentTarget.classList.toggle('active', on);
    showToast(on ? 'Spatial audio ON (wind, waterfalls, bells, frogs, crickets, peafowl)' : 'Audio muted', 2.4);
  });
  syncHudButtons();
  document.addEventListener('mousemove', e => {
    if (!pointerLocked) return;
    player.yaw -= e.movementX * 0.0022; player.pitch -= e.movementY * 0.0022;
    player.pitch = Math.max(-1.45, Math.min(1.45, player.pitch));
  });
  window.addEventListener('keydown', e => {
    if (e.target && e.target.tagName === 'INPUT') return;
    const k = e.key.toLowerCase(); keys[k] = true;
    if (k === 'f') { lampOn = !lampOn; showToast('Lamp ' + (lampOn ? 'on' : 'off'), 1.0); }
    if (k === 'b') {
      boatMode = !boatMode;
      showToast(boatMode ? 'Boat mode — glide across the 2.1 km sacred lake (B to exit)' : 'Foot mode', 2.4);
    }
    if (k === 'm' && (world.memory_pools || []).length) {
      poolIdx = (poolIdx + 1) % world.memory_pools.length;
      const mp = world.memory_pools[poolIdx];
      player.x = mp.x; player.z = mp.z; player.y = mp.y; player.eye = mp.y + 1.7;
      if (mp.beat) setState(mp.beat);
      showToast('Memory Pool: ' + mp.name, 2.8);
    }
    if (k >= '1' && k <= '8') { autoBeat = false; const b = 'ABCDEFGH'[+k - 1]; setState(b); showToast('Beat ' + STATES[b].name + ' (auto-beat off — press T)', 2.5); }
    if (k === 't') { autoBeat = !autoBeat; showToast('Auto-beat ' + (autoBeat ? 'on' : 'off'), 1.5); }
    if (k === 'v') {
      flyMode = !flyMode;
      if (flyMode) { flyT = 0; showToast('Cinematic lake tour — press V to return to walking', 3.2); }
      else { camera.fov = 66; fovCur = 66; camera.updateProjectionMatrix(); showToast('Walking', 1.4); }
    }
    if (k === ' ') e.preventDefault();
  });
  window.addEventListener('keyup', e => { keys[e.key.toLowerCase()] = false; });
  window.addEventListener('resize', () => {
    if (FIX_W && FIX_H) return;
    camera.aspect = window.innerWidth / window.innerHeight; camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
    const s = rtSize(); rt.setSize(s.x, s.y); sizeAO();
  });
}

// ------------------------------------------------------------------ boot
(async () => {
  try {
    const setLoadSub = (t) => { const el = $('#load-sub'); if (el) el.textContent = t; };
    window.__STATUS = 'loading world'; setLoadSub('Loading world layout & bathymetry…');
    const [wj, hbuf] = await Promise.all([
      fetch(assetUrl('/assets/world.json')).then(r => r.json()),
      fetch(assetUrl('/assets/terrain/height_core.bin')).then(r => r.arrayBuffer()),
    ]);
    Object.assign(world, wj);
    HM = { ...wj.height, data: new Float32Array(hbuf) };
    COLL = (wj.colliders || []).slice();
    DECKS = wj.decks || [];
    window.__STATUS = 'loading terrain'; setLoadSub('Streaming 49 terrain chunks…');
    await loadTerrain();
    window.__STATUS = 'loading props'; setLoadSub('Placing colossal monuments & ruined temples…');
    initBlobs();
    buildFalls();
    buildMist();
    buildGodRays();
    const uniq = [...new Set(world.props.map(p => p.model))];
    await Promise.all(uniq.map(getModel));
    await Promise.all(world.props.map(placeProp));
    window.__STATUS = 'instancing';
    const SC = world.scatter || {};
    const snapY = (list, offFn) => list.map(it => {
      const g = groundAt(it[0], it[2]); const dy = Math.abs(g - it[1]) < 3.5 ? g : it[1];
      return [it[0], dy + (typeof offFn === 'function' ? offFn(it) : offFn), it[2], it[3], it[4]];
    });
    const windOf = (name) => { const w = FOLIAGE_WIND[name] || [0.08, 1.5]; return { windAmp: w[0], windFreq: w[1] }; };
    const tints = {
      green: (i, col) => tintOf(i, col, [0.72, 0.80, 0.62], [1.06, 1.02, 0.80], [0.07, 0.08, 0.05]),
      willow: (i, col) => tintOf(i, col, [0.76, 0.82, 0.58], [1.05, 1.0, 0.78], [0.06, 0.08, 0.05]),
      reed: (i, col) => tintOf(i, col, [0.68, 0.76, 0.56], [1.08, 1.0, 0.76], [0.08, 0.08, 0.06]),
      lotus: (i, col) => tintOf(i, col, [0.72, 0.84, 0.62], [1.02, 1.04, 0.82], [0.06, 0.08, 0.05]),
      rock: (i, col) => tintOf(i, col, [0.74, 0.78, 0.82], [1.04, 1.02, 0.98], [0.06, 0.06, 0.07]),
      wood: (i, col) => tintOf(i, col, [0.72, 0.68, 0.62], [1.02, 0.96, 0.88], [0.06, 0.05, 0.05]),
    };
    const flowerY = list => list.map(it => [it[0], 0.04, it[2], it[3], it[4]]);
    const rockVariants = [0, 1, 2].map(k => (SC.rocks || []).filter(it => (it[5] | 0) === k));
    await Promise.all([
      buildInstanced('mangrove_a', snapY(SC.mangroves || [], -0.05), { ...windOf('leaf_mangrove'), castShadow: false, tint: tints.green }),
      buildInstanced('mangrove_b', snapY(SC.mangroves_b || [], -0.05), { ...windOf('leaf_mangrove'), castShadow: false, tint: tints.green }),
      buildInstanced('cypress', snapY(SC.cypress || [], -0.25), { ...windOf('leaf_cypress'), castShadow: true, tint: tints.green }),
      buildInstanced('willow', snapY(SC.willow || [], -0.25), { ...windOf('leaf_willow'), castShadow: true, tint: tints.willow }),
      buildInstanced('broadleaf', snapY(SC.broadleaf || [], -0.20), { ...windOf('sp_canopy'), castShadow: true, tint: tints.green }),
      buildInstanced('reed_tuft', snapY(SC.reeds || [], -0.04), { ...windOf('reed_card'), castShadow: false, tint: tints.reed }),
      buildInstanced('lotus_pad', (SC.lotus_pad || []).map(it => [it[0], 0.025, it[2], it[3], it[4]]), { ...windOf('lotus_pad'), castShadow: false, tint: tints.lotus }),
      buildInstanced('lotus_flower', flowerY(SC.lotus_flower || []), { windAmp: 0.05, windFreq: 1.2, castShadow: false, tint: tints.lotus }),
      buildInstanced('fern', snapY(SC.fern || [], -0.06), { ...windOf('fern_card'), castShadow: false, tint: tints.green }),
      buildInstanced('grass_tuft', snapY(SC.grass || [], -0.03), { ...windOf('grass_blade'), castShadow: false, tint: tints.green }),
      buildInstanced('shrub', snapY(SC.shrub || [], -0.05), { ...windOf('sp_shrub'), castShadow: false, tint: tints.green }),
      buildInstanced('shrub_flower', snapY(SC.shrub_flower || [], -0.05), { ...windOf('sp_shrub'), castShadow: false, tint: (i, col) => tintOf(i, col, [0.82, 0.86, 0.78], [1.08, 1.04, 0.96], [0.06, 0.06, 0.06]) }),
      buildInstanced('herb_clump', snapY(SC.herb_clump || [], -0.04), { ...windOf('sp_herb'), castShadow: false, tint: tints.green }),
      buildInstanced('tall_grass', snapY(SC.tall_grass || [], -0.04), { ...windOf('sp_grass'), castShadow: false, tint: tints.reed }),
      buildInstanced('daisy_patch', snapY(SC.daisy_patch || [], -0.04), { ...windOf('sp_herb'), castShadow: false, tint: (i, col) => tintOf(i, col, [0.84, 0.88, 0.80], [1.08, 1.05, 0.98], [0.06, 0.06, 0.05]) }),
      buildInstanced('vine', SC.vines || [], { ...windOf('vine_card'), castShadow: false, tint: tints.green }),
      buildInstanced('boulder_a', snapY(rockVariants[0], it => -0.24 * it[3]), { castShadow: true, tint: tints.rock }),
      buildInstanced('boulder_b', snapY(rockVariants[1], it => -0.24 * it[3]), { castShadow: true, tint: tints.rock }),
      buildInstanced('boulder_c', snapY(rockVariants[2], it => -0.24 * it[3]), { castShadow: true, tint: tints.rock }),
      buildInstanced('cliff_spire', snapY(SC.spires || [], -0.2), { castShadow: true, tint: tints.rock }),
      buildInstanced('driftwood', snapY(SC.driftwood || [], -0.05), { castShadow: false, tint: tints.wood }),
      buildInstanced('cypress', snapY(SC.far_trees || [], -0.5), { ...windOf('leaf_cypress'), castShadow: false, scale: 1.55, tint: (i, col) => tintOf(i, col, [0.55, 0.66, 0.60], [0.82, 0.86, 0.74], [0.05, 0.06, 0.05]) }),
    ]);
    window.__STATUS = 'lights';
    buildLights();
    buildBirds();
    fauna = createFaunaSystem(THREE, scene);
    await buildWheels();
    await loadGuardian();
    bindInput();
    const st = params.get('state') || 'A';
    setState(st, true);
    if (IS_SHOT) {
      const sname = params.get('shotName') || 'arrival_hero';
      if (!applyShot(sname)) applyShot('arrival_hero');
      renderFrame(0.016, 12.0);
      window.__APP_READY = true;
    } else {
      const sp = world.spawn || { x: 0, z: 132.6, yaw: 0 };
      player.x = sp.x; player.z = sp.z; player.yaw = sp.yaw || 0;
      player.y = surfaceAt(player.x, player.z).y; player.eye = player.y + 1.7;
      camera.position.set(player.x, player.eye, player.z);
      camera.rotation.order = 'YXZ'; camera.rotation.y = player.yaw;
      syncHudButtons();
      const ld = $('#loading'); if (ld) { ld.classList.add('hide'); setTimeout(() => ld.remove(), 650); }
      updatePlayer(0.016);
      tick();
      window.__APP_READY = true;
    }
    window.__STATUS = 'ready';
  } catch (e) { showErr(e); window.__STATUS = 'ERR ' + (e && e.message); }
})();
