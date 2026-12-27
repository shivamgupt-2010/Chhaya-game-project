// DHARAGARH playtest preview — Three.js r170. Shares assets + layout (assets/world.json) with the Godot project.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

// ------------------------------------------------------------------ height-aware exponential fog (overrides three's uniform fog in every built-in material)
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
		float fogK = 0.038;
		float fogDen = fogDensity * 1.18;
		float dyF = vFogY - cameraPosition.y;
		float eC = exp(-fogK * max(cameraPosition.y, 0.0));
		float eF = exp(-fogK * max(vFogY, 0.0));
		float integ = abs(dyF) < 0.08 ? fogDen * eF * fogDist : fogDen * fogDist * (eC - eF) / (fogK * dyF);
		#ifdef FOG_EXP2
			float fogFactor = 1.0 - exp(-(fogDensity * fogDensity * fogDist * fogDist * 0.62 + integ));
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
const camera = new THREE.PerspectiveCamera(66, (FIX_W && FIX_H) ? FIX_W / FIX_H : window.innerWidth / window.innerHeight, 0.08, 3200);
window.__T = { THREE, scene, camera, renderer };

// ------------------------------------------------------------------ post-processing (HDR target + tonemap/grade/vignette)
const rtSize = () => { const s = new THREE.Vector2(); renderer.getDrawingBufferSize(s); return s; };
const AO_ON = !LOWQ && !MINQ;
const depthTex = new THREE.DepthTexture(1, 1, THREE.UnsignedIntType);
depthTex.minFilter = THREE.NearestFilter; depthTex.magFilter = THREE.NearestFilter;
let rt = new THREE.WebGLRenderTarget(rtSize().x, rtSize().y, { type: THREE.HalfFloatType, samples: AO_ON ? 4 : 0, depthBuffer: true });
if (AO_ON) rt.depthTexture = depthTex;
// ---- screen-space ambient occlusion (half-res, depth-only, derivative normals) — grounds props in crevices and under eaves
const aoU = {
  tDepth: { value: depthTex }, uInvProj: { value: new THREE.Matrix4() }, uProj: { value: new THREE.Matrix4() },
  uRes: { value: new THREE.Vector2(2, 2) }, uSeed: { value: 0 }, uRadius: { value: 0.95 }, uStrength: { value: 0.95 },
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
      if (dot(n, p) > 0.0) n = -n;           // orient toward camera (p is view-space, camera at origin)
      if (!gl_FrontFacing) n = -n;
      vec3 t1 = normalize(abs(n.y) < 0.9 ? cross(n, vec3(0.0, 1.0, 0.0)) : cross(n, vec3(1.0, 0.0, 0.0)));
      vec3 t2 = cross(n, t1);
      float dist = -p.z;
      float fade = 1.0 - smoothstep(55.0, 110.0, dist);   // far geometry: AO not needed (fog + detail cover it)
      float rot = hash(gl_FragCoord.xy + uSeed) * 6.2831;
      float occ = 0.0;
      for (int i = 0; i < 14; i++) {
        float fi = float(i);
        float a = fi * 2.399963 + rot;
        float r = uRadius * (0.30 + 0.70 * hash(vec2(fi * 7.13, uSeed + 1.0)));
        vec3 sdir = t1 * cos(a) + t2 * sin(a);
        float lift = 0.18 + 0.62 * hash(vec2(fi * 3.71, uSeed + 5.0));
        vec3 sp = p + (sdir * 0.85 + n * lift) * r;
        vec4 clip = uProj * vec4(sp, 1.0);
        vec2 suv = clip.xy / clip.w * 0.5 + 0.5;
        if (suv.x < 0.0 || suv.x > 1.0 || suv.y < 0.0 || suv.y > 1.0) continue;
        float od = texture2D(tDepth, suv).x;
        if (od >= 0.99999) continue;
        float oz = vpos(suv).z;
        float dz = oz - sp.z;                      // > 0: occluder is closer to camera than the sample point
        float range = smoothstep(0.0, 0.45, uRadius * 1.8 - abs(oz - p.z));
        if (dz > 0.035 && dz < uRadius * 2.2) occ += range;
      }
      float ao = 1.0 - (occ / 14.0) * 2.1 * uStrength;
      ao = mix(1.0, clamp(ao, 0.30, 1.0), fade);
      gl_FragColor = vec4(ao, ao, ao, 1.0);
    }`
});
aoScene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), aoMat));

const postScene = new THREE.Scene();
const postCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const postUniforms = {
  tDiffuse: { value: rt.texture }, tAO: { value: aoRT.texture }, uAO: { value: AO_ON ? 0.66 : 0.0 }, uAOPx: { value: new THREE.Vector2(1, 1) },
  uExposure: { value: 1.0 }, uGrade: { value: new THREE.Vector3(1.0, 1.0, 0.995) },
  uVignette: { value: 0.22 }, uTime: { value: 0 }, uGrain: { value: 0.016 }, uSat: { value: 1.03 }, uContrast: { value: 1.03 },
  uTint: { value: new THREE.Color(1, 1, 1) },
};
const postMat = new THREE.ShaderMaterial({
  uniforms: postUniforms, depthTest: false, depthWrite: false,
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`,
  fragmentShader: `
    varying vec2 vUv; uniform sampler2D tDiffuse, tAO; uniform float uExposure, uVignette, uTime, uGrain, uSat, uContrast, uAO; uniform vec2 uAOPx; uniform vec3 uGrade, uTint;
    vec3 aces(vec3 x){ return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0); }
    float hash(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
    void main(){
      vec3 c = texture2D(tDiffuse, vUv).rgb * uExposure * uTint;
      // ambient occlusion (5-tap softened half-res AO) applied in linear light before tonemapping
      if (uAO > 0.001) {
        float ao = texture2D(tAO, vUv).r * 0.40 + texture2D(tAO, vUv + vec2(uAOPx.x, 0.0)).r * 0.15 + texture2D(tAO, vUv - vec2(uAOPx.x, 0.0)).r * 0.15
                 + texture2D(tAO, vUv + vec2(0.0, uAOPx.y)).r * 0.15 + texture2D(tAO, vUv - vec2(0.0, uAOPx.y)).r * 0.15;
        // AO mainly occludes ambient/sky light; keep a floor so sunlit edges never get dirty halos
        c *= mix(1.0, clamp(ao + 0.16, 0.35, 1.0), uAO);
      }
      // filmic shoulder with a gentle toe lift so shadows never crush to black
      c = aces(c);
      c = c * 0.94 + 0.014;
      float l = dot(c, vec3(0.299, 0.587, 0.114));
      // highlight roll-off: desaturate the top of the range so braziers, glyphs and sky glow roll to warm white instead of clipped primaries
      c = mix(c, vec3(l), smoothstep(0.80, 1.0, l) * 0.55);
      c = mix(vec3(l), c, uSat);
      c = (c - 0.5) * uContrast + 0.5;
      c *= uGrade;
      // split-tone: restrained warm highlights, cool desaturated open shadows
      c += vec3(0.014, 0.008, -0.004) * smoothstep(0.5, 1.0, l);
      float sh = 1.0 - smoothstep(0.05, 0.42, l);
      c += vec3(0.010, 0.014, 0.024) * sh;
      c = mix(c, vec3(dot(c, vec3(0.299, 0.587, 0.114))), 0.10 * sh);
      vec2 q = vUv - 0.5;
      float vig = 1.0 - uVignette * smoothstep(0.32, 0.9, dot(q, q) * 2.2);
      c *= vig;
      c += (hash(vUv * 1000.0 + fract(uTime) * 37.0) - 0.5) * uGrain;
      c = clamp(c, 0.0, 1.0);
      gl_FragColor = vec4(pow(c, vec3(1.0 / 2.2)), 1.0);
    }`
});
postScene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), postMat));

// ------------------------------------------------------------------ image-based lighting: bake the beat's sky/sand palette into a PMREM env
const pmrem = new THREE.PMREMGenerator(renderer);
const envCache = new Map();
function envForState(key) {
  if (envCache.has(key)) return envCache.get(key);
  const s = STATES[key], W = 48, H = 24, data = new Float32Array(W * H * 4);
  const top = new THREE.Color(s.skyTop), hor = new THREE.Color(s.skyHor), fog = new THREE.Color(s.fogColor), gnd = new THREE.Color(s.hemiGnd), sunC = new THREE.Color(s.sunColor);
  const el = s.sunEl * Math.PI / 180, az = s.sunAz * Math.PI / 180;
  const sx = Math.sin(az) * Math.cos(el), sy = Math.sin(el), sz = -Math.cos(az) * Math.cos(el);
  const sunK = Math.min(1.25, s.sunEnergy / 2.2);
  const c = new THREE.Color();
  for (let j = 0; j < H; j++) {
    const phi = ((j + 0.5) / H - 0.5) * Math.PI, dy = Math.sin(phi), cy = Math.cos(phi);
    for (let i = 0; i < W; i++) {
      const th = ((i + 0.5) / W - 0.5) * Math.PI * 2;
      const dx = cy * Math.sin(th), dz = -cy * Math.cos(th);
      if (dy >= 0) {
        c.copy(top).lerp(hor, Math.pow(1 - dy, 3.2));
        c.lerp(fog, (1 - Math.min(1, dy / 0.42)) * 0.45);
        const sd = Math.max(0, dx * sx + dy * sy + dz * sz);
        const glow = (Math.pow(sd, 40) * 2.2 + Math.pow(sd, 6) * 0.35) * sunK;
        c.r += sunC.r * glow; c.g += sunC.g * glow; c.b += sunC.b * glow;
        c.multiplyScalar(1.12);
      } else {
        // ground hemisphere: sand albedo lit by the sky/sun (warm bright bounce, cooler when the sun is low or occluded)
        const k = Math.min(1, -dy / 0.55);
        c.copy(hor).lerp(gnd, 0.55 + 0.45 * k).multiplyScalar(0.88 - 0.22 * k);
        c.lerp(fog, 0.30 * (1 - k));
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

// ------------------------------------------------------------------ texture helper
const texLoader = new THREE.TextureLoader();
function tex(url, { srgb = true, repeat = null } = {}) {
  const t = texLoader.load(url, undefined, undefined, e => showErr('tex ' + url + ' ' + (e.message || '')));
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  if (repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(repeat[0], repeat[1]); }
  t.anisotropy = MAX_ANISO;
  return t;
}

// ------------------------------------------------------------------ world states (beats A..F)
const STATES = {
  A: { name: 'A — ARRIVAL', sunEl: 26, sunAz: 232, sunColor: '#ffe2c2', sunEnergy: 3.05, skyTop: '#4a78ad', skyHor: '#f0d3ad', fogColor: '#c6bcae', fogDensity: 0.00095,
       hemiSky: '#b9cdea', hemiGnd: '#b29574', hemiEnergy: 1.32, wind: 0.30, gust: 0.18, exposure: 1.0, dust: 0.14, leaves: 0.22, grade: [1.0, 1.0, 0.995], sat: 1.03, contrast: 1.03, tint: [1.0, 1.0, 1.0] },
  B: { name: 'B — UNEASE', sunEl: 15, sunAz: 240, sunColor: '#ffdcb8', sunEnergy: 2.6, skyTop: '#4d6c9a', skyHor: '#e8c197', fogColor: '#bcb2a3', fogDensity: 0.00130,
       hemiSky: '#afc1dc', hemiGnd: '#a89276', hemiEnergy: 1.26, wind: 0.45, gust: 0.30, exposure: 1.02, dust: 0.30, leaves: 0.45, grade: [1.0, 0.995, 0.99], sat: 0.955, contrast: 1.03, tint: [1.0, 0.995, 0.99] },
  C: { name: 'C — DUST STORM', sunEl: 16, sunAz: 245, sunColor: '#f0c898', sunEnergy: 1.5, skyTop: '#7c6f5c', skyHor: '#cdac84', fogColor: '#b59a78', fogDensity: 0.0068,
       hemiSky: '#b8aa93', hemiGnd: '#88745a', hemiEnergy: 1.10, wind: 1.0, gust: 0.85, exposure: 1.0, dust: 1.0, leaves: 1.0, grade: [1.0, 0.97, 0.92], sat: 0.92, contrast: 1.02, tint: [1.0, 0.97, 0.93] },
  D: { name: 'D — ROYAL ARCHIVE', sunEl: 18, sunAz: 250, sunColor: '#ffd6a6', sunEnergy: 2.4, skyTop: '#3f5c88', skyHor: '#d9b58e', fogColor: '#928b81', fogDensity: 0.0020,
       hemiSky: '#9aabc8', hemiGnd: '#8b7960', hemiEnergy: 1.14, wind: 0.18, gust: 0.1, exposure: 1.02, dust: 0.35, leaves: 0.12, grade: [1.0, 0.995, 0.985], sat: 1.02, contrast: 1.04, tint: [1.0, 0.995, 0.985] },
  E: { name: 'E — FALSE DEVAN', sunEl: 3, sunAz: 255, sunColor: '#9aa6c0', sunEnergy: 0.35, skyTop: '#0e131d', skyHor: '#232d3d', fogColor: '#111722', fogDensity: 0.0075,
       hemiSky: '#3a475e', hemiGnd: '#201c18', hemiEnergy: 0.42, wind: 0.12, gust: 0.05, exposure: 1.12, dust: 0.08, leaves: 0.0, grade: [0.96, 0.99, 1.05], sat: 0.95, contrast: 1.04, tint: [0.94, 0.98, 1.05] },
  F: { name: 'F — LAKE VISTA', sunEl: 11, sunAz: 282, sunColor: '#ffcf9e', sunEnergy: 2.25, skyTop: '#36527f', skyHor: '#f0bc8c', fogColor: '#aea59c', fogDensity: 0.0027,
       hemiSky: '#9fb0cf', hemiGnd: '#93816a', hemiEnergy: 1.38, wind: 0.32, gust: 0.22, exposure: 1.02, dust: 0.16, leaves: 0.28, grade: [1.0, 0.995, 0.985], sat: 1.03, contrast: 1.03, tint: [1.0, 0.995, 0.985] },
};
const COLOR_KEYS = ['sunColor', 'skyTop', 'skyHor', 'fogColor', 'hemiSky', 'hemiGnd'];
const NUM_KEYS = ['sunEl', 'sunAz', 'sunEnergy', 'fogDensity', 'hemiEnergy', 'wind', 'gust', 'exposure', 'dust', 'leaves', 'sat', 'contrast'];
function cloneState(s) { const o = { ...s }; for (const k of COLOR_KEYS) o[k] = new THREE.Color(s[k]); o.grade = [...s.grade]; o.tint = [...s.tint]; return o; }
let cur = cloneState(STATES.A), target = cloneState(STATES.A), stateKey = 'A', blend = 1.0, prev = cloneState(STATES.A);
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
  blend = Math.min(1.0, blend + dt / 1.6);
  const t = blend * blend * (3 - 2 * blend);
  for (const k of NUM_KEYS) cur[k] = prev[k] + (target[k] - prev[k]) * t;
  for (const k of COLOR_KEYS) cur[k].copy(prev[k]).lerp(target[k], t);
  for (let i = 0; i < 3; i++) { cur.grade[i] = prev.grade[i] + (target.grade[i] - prev.grade[i]) * t; cur.tint[i] = prev.tint[i] + (target.tint[i] - prev.tint[i]) * t; }
  cur.name = target.name;
}

// ------------------------------------------------------------------ lights + sky
const sun = new THREE.DirectionalLight('#ffe2c2', 3.05);
sun.castShadow = !MINQ;
sun.shadow.mapSize.set(LOWQ ? 1024 : (MINQ ? 1024 : 4096), LOWQ ? 1024 : (MINQ ? 1024 : 4096));
sun.shadow.camera.near = 10; sun.shadow.camera.far = 460;
sun.shadow.camera.left = -54; sun.shadow.camera.right = 54; sun.shadow.camera.top = 54; sun.shadow.camera.bottom = -54;
sun.shadow.bias = -0.0005; sun.shadow.normalBias = 0.55; sun.shadow.radius = 2.0;
scene.add(sun, sun.target);
const hemi = new THREE.HemisphereLight('#b5cbe8', '#a58a6b', 1.05);
scene.add(hemi);
// warm ground bounce: sand reflects sunlight up onto undersides, eaves and shaded walls (no shadows, cheap fill)
const bounce = new THREE.DirectionalLight('#d8a070', 0.35);
scene.add(bounce, bounce.target);
// subtle warm rim/back light behind the statue so its dark silhouette separates from the shadowed shrine pillars
const rimLight = new THREE.PointLight('#ffd6a6', 13, 13, 2.0);
rimLight.position.set(0.0, 7.6, -42.8);
scene.add(rimLight);
const lamp = new THREE.SpotLight('#ffcf9a', 0, 30, 0.6, 0.55, 1.3);
lamp.position.set(0.25, -0.15, 0.1); camera.add(lamp); scene.add(camera);
lamp.target.position.set(0, -0.1, -1); camera.add(lamp.target);
let lampOn = false;

const skyUniforms = {
  top: { value: new THREE.Color('#4a78ad') }, hor: { value: new THREE.Color('#f0d3ad') }, fogC: { value: new THREE.Color('#dbcbb4') },
  sunDir: { value: new THREE.Vector3(0, 0.4, -1) }, sunCol: { value: new THREE.Color('#ffe2c2') },
  sunI: { value: 1.0 }, dust: { value: 0.14 }, uTime: { value: 0 },
};
const sky = new THREE.Mesh(new THREE.SphereGeometry(2600, 40, 20), new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false, fog: false, uniforms: skyUniforms,
  vertexShader: `varying vec3 vDir; void main(){ vDir = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
  fragmentShader: `
    varying vec3 vDir; uniform vec3 top, hor, sunDir, sunCol, fogC; uniform float sunI, dust, uTime;
    float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7))) * 43758.5453); }
    float noise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
      return mix(mix(hash(i),hash(i+vec2(1,0)),f.x), mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x), f.y); }
    float fbm(vec2 p){ float a=0.5, s=0.0; for(int i=0;i<5;i++){ s+=a*noise(p); p=p*2.03+vec2(17.1,9.2); a*=0.5; } return s; }
    void main(){
      vec3 d = normalize(vDir);
      float h = max(d.y, 0.0);
      float t = pow(1.0 - h, 3.6);
      vec3 col = mix(top, hor, t);
      vec3 sd3 = normalize(sunDir);
      float sd = max(dot(d, sd3), 0.0);
      // broad horizon haze reaching up to ~20 deg, the same colour as the scene fog, so fully-fogged distant peaks
      // dissolve into the sky band instead of reading as pale cut-out pyramids
      col = mix(col, mix(fogC, hor, 0.55), (1.0 - smoothstep(-0.05, 0.42, d.y)) * 0.78);
      // sun disc + restrained corona
      col += sunCol * (pow(sd, 1800.0) * 9.0 + pow(sd, 64.0) * 0.32 + pow(sd, 6.0) * 0.16) * sunI;
      // ---- cloud layers: stretched cirrus + broken stratocumulus with eroded edges
      vec2 cuv = d.xz / (abs(d.y) + 0.22);
      float w1 = fbm(cuv * 0.85 + vec2(uTime * 0.006, uTime * 0.002));
      float w2 = fbm(cuv * 2.3 + vec2(-uTime * 0.010, uTime * 0.003) + 11.0);
      float w3 = fbm(cuv * 6.2 + 3.0 + vec2(uTime * 0.012, 0.0));
      float cov = w1 * 0.58 + w2 * 0.29 + w3 * 0.13;
      vec2 suv = vec2(cuv.x * 0.34, cuv.y * 1.9);
      float cir = fbm(suv * 1.1 + vec2(uTime * 0.009, 0.0)) * 0.7 + fbm(suv * 3.3 + 4.0) * 0.3;
      float cirrus = smoothstep(0.50, 0.76, cir) * (1.0 - smoothstep(0.30, 0.85, d.y));
      float band = smoothstep(0.012, 0.11, d.y) * (1.0 - smoothstep(0.26, 0.58, d.y));
      float cum = smoothstep(0.49, 0.70, cov) * band;
      float lit = smoothstep(0.49, 0.78, cov);
      vec3 cloudLit = mix(hor * 1.02, vec3(1.0, 0.985, 0.96) * (0.84 + 0.20 * sunI), 0.55 + 0.35 * pow(sd, 3.0));
      vec3 cloudShade = mix(fogC * 0.74, mix(hor, top, 0.35) * 0.86, 0.45) + vec3(0.015, 0.018, 0.030);
      vec3 ccol = mix(cloudShade, cloudLit, lit);
      ccol += sunCol * pow(sd, 7.0) * 0.26 * sunI * (0.35 + 0.65 * lit);
      col = mix(col, hor * 1.04 + sunCol * 0.05, cirrus * 0.40);
      col = mix(col, ccol, cum * 0.80);
      // dust veil in the storm beat, thickest low on the horizon
      float veil = dust * (0.20 + 0.55 * (1.0 - smoothstep(0.0, 0.55, d.y)));
      col = mix(col, fogC * (0.90 + 0.14 * noise(cuv * 2.2 + uTime * 0.05)), clamp(veil, 0.0, 0.92));
      // below horizon fades into ground haze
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
    // thin-leaf / cloth translucency: sunlight coming from behind the surface glows through instead of dying
    sh.fragmentShader = sh.fragmentShader.replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
      #if NUM_DIR_LIGHTS > 0
      {
        float bkL = pow(clamp(dot(-normal, directionalLights[0].direction), 0.0, 1.0), 1.5);
        float bk2 = 0.25 + 0.75 * clamp(dot(normal, vec3(0.0, 0.0, 1.0)) * 0.5 + 0.5, 0.0, 1.0);
        reflectedLight.directDiffuse += diffuseColor.rgb * directionalLights[0].color * bkL * bk2 * 0.36;
      }
      #endif`);
  };
  mat.customProgramCacheKey = () => 'wind' + amp + '_' + freq + '_' + instanced;
  mat.needsUpdate = true;
}
const FOLIAGE_WIND = { leaf_acacia: [0.16, 1.5], leaf_banyan: [0.14, 1.2], shrub_card: [0.10, 1.9], grass_card: [0.30, 2.2], cloth_red: [0.05, 1.7], cloth_ochre: [0.05, 1.7], cloth_indigo: [0.05, 1.7], cloth_cream: [0.05, 1.7] };
const GLOW = { glyph_glow: 0.50, orb_glow: 1.45, rune_teal: 1.05, coal: 1.5 };

// ------------------------------------------------------------------ loaders
const loader = new GLTFLoader();
const loadGLB = url => new Promise((res, rej) => loader.load(url, g => res(g.scene), undefined, e => rej(new Error('glb ' + url + ' ' + (e?.message || e)))));
const modelCache = new Map();
async function getModel(name) {
  if (modelCache.has(name)) return modelCache.get(name);
  const p = loadGLB(`/assets/models/${name}.glb`).then(scene => {
    scene.traverse(o => {
      if (!o.isMesh) return;
      const m = o.material;
      m.envMapIntensity = 0.92;
      if (GLOW[m.name]) { m.emissiveIntensity = GLOW[m.name]; o.castShadow = false; }
      if (m.aoMap) m.aoMapIntensity = 0.85;
      if (m.normalMap && m.name && m.name.startsWith('sandstone')) m.normalScale.set(1.15, 1.15);
      if (FOLIAGE_WIND[m.name]) patchWind(m, FOLIAGE_WIND[m.name][0], FOLIAGE_WIND[m.name][1], false);
      o.castShadow = !MINQ && !FOLIAGE_WIND[m.name]?.toString().includes('grass');
      o.receiveShadow = true;
      // crisp surfaces at grazing angles (megatexture, carved walls, paving all read sharp up close)
      for (const k of ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'emissiveMap']) {
        if (m[k]) { m[k].anisotropy = MAX_ANISO; m[k].needsUpdate = true; }
      }
    });
    return scene;
  });
  modelCache.set(name, p);
  return p;
}

// ------------------------------------------------------------------ height sampler + colliders
let HM = null;
function groundAt(x, z) {
  if (!HM) return 2.2;
  const { nx, nz, x0, x1, z0, z1, data } = HM;
  let u = (x - x0) / (x1 - x0) * (nx - 1), v = (z - z0) / (z1 - z0) * (nz - 1);
  u = Math.max(0, Math.min(nx - 1.001, u)); v = Math.max(0, Math.min(nz - 1.001, v));
  const i = Math.floor(u), j = Math.floor(v), fu = u - i, fv = v - j;
  const a = data[j * nx + i], b = data[j * nx + i + 1], c = data[(j + 1) * nx + i], d = data[(j + 1) * nx + i + 1];
  return (a * (1 - fu) + b * fu) * (1 - fv) + (c * (1 - fu) + d * fu) * fv;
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
        // world -> local (inverse of rot_y)
        let lx = (px - c.x) * cs - (pz - c.z) * sn, lz = (px - c.x) * sn + (pz - c.z) * cs;
        const qx = Math.max(-c.hx, Math.min(c.hx, lx)), qz = Math.max(-c.hz, Math.min(c.hz, lz));
        let dx = lx - qx, dz = lz - qz, d2 = dx * dx + dz * dz;
        if (d2 < radius * radius) {
          if (d2 > 1e-6) { const d = Math.sqrt(d2); lx = qx + dx / d * radius; lz = qz + dz / d * radius; }
          else { // inside box: push out along nearest face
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

// ------------------------------------------------------------------ world build
const world = { props: [], lights: [], zones: [], grass: [], shrubs: [], rocks: [], colliders: [] };
let waterMesh = null, terrainCore = null;
const waterU = {
  uTime: { value: 0 }, uFogD: { value: 0.002 }, uCam: { value: new THREE.Vector3() },
  uSunDir: { value: new THREE.Vector3(0, 0.3, -1) }, uSunCol: { value: new THREE.Color('#ffcf9e') },
  uHor: { value: new THREE.Color('#f0bc8c') }, uSky: { value: new THREE.Color('#36527f') }, uFogC: { value: new THREE.Color('#b3a89c') },
  uDepthTex: { value: null }, uLakeBox: { value: new THREE.Vector4(-250, -390, 0.004, 0.004) }, uWaterY: { value: 0.6 },
};
const lightPool = [], lightDefs = [];
let flamePoints = null, dustPoints = null, leafPoints = null;
const flameU = { uTime: { value: 0 }, uWind: windU.uWind, uScale: { value: 1 } };
const dustU = { uTime: { value: 0 }, uWind: windU.uWind, uDust: { value: 0.2 }, uCam: { value: new THREE.Vector3() }, uColor: { value: new THREE.Color('#e8cfa4') } };
const leafU = { uTime: { value: 0 }, uWind: windU.uWind, uLeaves: { value: 0.3 }, uCam: { value: new THREE.Vector3() } };

async function loadTerrain() {
  // dedicated seamless hardpan + fine gravel detail triple (albedo / normal), see pipeline/gen_ground_detail.py
  const detAlb = tex('/assets/textures/ground/grain_albedo.jpg', { srgb: true, repeat: [1, 1] });
  const detNrm = tex('/assets/textures/ground/grain_normal.jpg', { srgb: false, repeat: [1, 1] });
  detAlb.wrapS = detAlb.wrapT = THREE.RepeatWrapping; detNrm.wrapS = detNrm.wrapT = THREE.RepeatWrapping;
  // baked ground splat (R stony/scree, G dune sand, B dry earth / worn path / paving base) + lake bathymetry
  const splatTex = tex('/assets/terrain/terrain_core_splat.png', { srgb: false });
  splatTex.wrapS = splatTex.wrapT = THREE.ClampToEdgeWrapping;
  const lakeTex = tex('/assets/terrain/lake_depth.png', { srgb: false });
  lakeTex.wrapS = lakeTex.wrapT = THREE.ClampToEdgeWrapping;
  const lk = world.water || { x: -150, z: -290, r: 78, y: 0.6 };
  const lakeR = (lk.r || 78) * 1.25;
  waterU.uDepthTex.value = lakeTex;
  waterU.uLakeBox.value.set((lk.x || -150) - lakeR, (lk.z || -290) - lakeR, 1 / (2 * lakeR), 1 / (2 * lakeR));
  waterU.uWaterY.value = lk.y ?? 0.6;
  const [core, far] = await Promise.all([loadGLB('/assets/terrain/terrain_core.glb'), loadGLB('/assets/terrain/terrain_far.glb')]);
  for (const t of [core, far]) {
    t.traverse(o => {
      if (!o.isMesh) return;
      o.receiveShadow = true; o.castShadow = false;
      const m = o.material;
      m.metalness = 0; m.roughness = 1.0; m.envMapIntensity = 0.80;
      if (m.aoMap) m.aoMapIntensity = 0.8;
      for (const k of ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap']) {
        if (m[k]) { m[k].anisotropy = MAX_ANISO; m[k].needsUpdate = true; }
      }
      const isCore = t === core;
      if (isCore) { if (m.normalMap) m.normalScale.set(1.0, 1.0); }
      else {
        // distant hills: lower normal-map push, darker + slightly desaturated base so sunlit faces don't blow out to white
        if (m.normalMap) m.normalScale.set(0.65, 0.65);
        m.color.setRGB(0.97, 0.97, 0.99);
      }
      m.onBeforeCompile = (sh) => {
        sh.uniforms.uDetailMap = { value: detAlb };
        sh.uniforms.uDetailNormal = { value: detNrm };
        sh.uniforms.uDetailScale = { value: isCore ? 0.45 : 0.060 };
        sh.uniforms.uDetailAmt = { value: isCore ? 1.0 : 0.55 };
        sh.uniforms.uIsFar = { value: isCore ? 0.0 : 1.0 };
        sh.uniforms.uSplat = { value: splatTex };
        sh.uniforms.uWetOn = { value: isCore ? 1.0 : 0.0 };
        sh.uniforms.uLakeC = { value: new THREE.Vector3(lk.x || -150, lk.z || -290, lk.r || 78) };
        sh.uniforms.uWaterY = { value: lk.y ?? 0.6 };
        sh.vertexShader = 'varying vec3 vWPos;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vWPos = (modelMatrix * vec4(position,1.0)).xyz;');
        sh.fragmentShader = `varying vec3 vWPos; uniform sampler2D uDetailMap; uniform sampler2D uDetailNormal; uniform sampler2D uSplat; uniform float uDetailScale; uniform float uDetailAmt; uniform float uIsFar; uniform float uWetOn; uniform float uWaterY; uniform vec3 uLakeC;
          float th21(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
          float thEdge(vec2 p){
            vec2 ip = floor(p), fp = fract(p);
            float d1 = 8.0, d2 = 8.0;
            for (int j = -1; j <= 1; j++) {
              for (int i = -1; i <= 1; i++) {
                vec2 g = vec2(float(i), float(j));
                vec2 o = vec2(th21(ip + g), th21(ip + g + 17.3));
                vec2 r = g + o - fp;
                float d = dot(r, r);
                if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) { d2 = d; }
              }
            }
            return sqrt(d2) - sqrt(d1);
          }
        ` + sh.fragmentShader
          .replace('#include <map_fragment>', `#include <map_fragment>
            vec3 dcol = texture2D(uDetailMap, vWPos.xz * uDetailScale).rgb;
            float dl = dot(dcol, vec3(0.299,0.587,0.114));
            vec3 dcol2 = texture2D(uDetailMap, vWPos.xz * 1.37 + 0.37).rgb;
            float dl2 = dot(dcol2, vec3(0.299,0.587,0.114));
            // seamless hardpan/gravel grain at 2.2 m (detail texel ~2 mm): luminance detail + mild chroma from the pebbles
            float gv = clamp(dl / 0.222, 0.06, 2.6);
            float gl1 = pow(mix(gv, clamp(gv, 0.72, 1.32), uIsFar), 0.92);   // far mesh: soft clamp stops single bright pebble texels blowing out to "snow"
            vec3 dtint = dcol / max(dl, 0.02);
            diffuseColor.rgb *= mix(vec3(1.0), vec3(gl1) * mix(vec3(1.0), dtint, 0.38), uDetailAmt);
            // second, larger grain scale (0.73 m) so the 2.2 m tile never reads as a repeat
            float gl2 = pow(clamp(dl2 / 0.222, 0.1, 2.2), 0.65);
            diffuseColor.rgb *= mix(1.0, 0.78 + 0.22 * gl2, 0.80 * uDetailAmt);
            // ---- splat character: stony/scree reads cooler and coarser, dune sand warmer/lighter, dry earth & moss deeper
            vec3 spl = texture2D(uSplat, vMapUv).rgb;
            float stony = spl.r, dune = spl.g, worn = spl.b;
            diffuseColor.rgb *= mix(vec3(1.0), vec3(0.90, 0.92, 0.96), 0.55 * stony);
            diffuseColor.rgb *= mix(vec3(1.0), vec3(1.07, 1.02, 0.93), 0.60 * dune * (1.0 - 0.55 * uIsFar));
            diffuseColor.rgb *= mix(vec3(1.0), vec3(0.90, 0.885, 0.875), 0.42 * worn * (1.0 - 0.65 * uIsFar));
            // extra sparse dried-mud crack network only on dry-earth / worn patches (broken up, never a uniform grid)
            vec2 cp = vWPos.xz * 0.88 + 0.30 * vec2(sin(vWPos.z * 0.43), cos(vWPos.x * 0.37));
            float crack = (1.0 - smoothstep(0.005, 0.030, thEdge(cp)));
            crack *= smoothstep(0.18, 0.55, sin(vWPos.x * 0.071 + 1.0) * sin(vWPos.z * 0.061 + 0.4));
            crack *= (1.0 - uIsFar) * (0.10 + 0.90 * smoothstep(0.30, 0.62, worn)) * (1.0 - 0.70 * stony);
            diffuseColor.rgb *= 1.0 - 0.17 * crack;
            // ---- lake shoreline: wet, darkened, algae-tinged sand band with a damp gloss just above the waterline
            float wet = 0.0;
            if (uWetOn > 0.5) {
              float lakeD = length(vWPos.xz - uLakeC.xy);
              wet = (1.0 - smoothstep(uWaterY - 0.12, uWaterY + 0.62, vWPos.y)) * (1.0 - smoothstep(uLakeC.z * 0.94, uLakeC.z * 1.12, lakeD));
              wet = clamp(wet, 0.0, 1.0);
              diffuseColor.rgb *= mix(1.0, 0.56, wet);
              diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(0.80, 0.95, 0.90), wet * 0.55);
            }
            // large-scale macro variation (patchy dry / grey earth) so the baked map never reads as tiled
            float m1 = sin(vWPos.x * 0.043 + sin(vWPos.z * 0.029 + 0.7) * 1.8) * sin(vWPos.z * 0.051 + 1.3);
            float m2 = sin(vWPos.x * 0.19 + vWPos.z * 0.157 + 0.4) * sin(vWPos.z * 0.131 - vWPos.x * 0.073);
            diffuseColor.rgb *= 1.0 + (0.13 * m1 + 0.06 * m2) * mix(0.3, 1.0, 1.0 - uIsFar);
            diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(1.05, 1.01, 0.95), 0.55 * smoothstep(0.1, 0.9, m1) * (1.0 - 0.5 * uIsFar));
            // distant hills: sedimentary strata bands + wash streaks + aerial desaturation (rocks, not smooth clay cones)
            float strata = 0.5 + 0.5 * sin(vWPos.y * 0.42 + sin(vWPos.x * 0.0105 + vWPos.z * 0.008) * 3.0 + sin(vWPos.z * 0.06) * 0.6);
            float wash = texture2D(uDetailMap, vec2((vWPos.x + vWPos.z) * 0.012, vWPos.y * 0.030)).g;
            diffuseColor.rgb *= mix(1.0, 0.80 + 0.26 * strata + 0.20 * wash, 0.85 * uIsFar);
            float flum = dot(diffuseColor.rgb, vec3(0.299,0.587,0.114));
            diffuseColor.rgb = mix(diffuseColor.rgb, vec3(flum) * vec3(0.93, 0.95, 1.02), 0.26 * uIsFar);`)
          .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
            roughnessFactor = max(roughnessFactor, 0.90);   // matte desert ground: kill specular sheen
            roughnessFactor = clamp(roughnessFactor + 0.06 * (dl2 - 0.5) + 0.04 * crack - 0.05 * dune, 0.86, 1.0);
            roughnessFactor = mix(roughnessFactor, 0.30, wet * 0.92);   // damp shoreline sand catches the low sun`)
          .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
            vec3 dn = texture2D(uDetailNormal, vWPos.xz * uDetailScale).xyz * 2.0 - 1.0;
            normal = normalize(normal + (viewMatrix * vec4(dn.x, 0.0, dn.y, 0.0)).xyz * (0.85 * mix(1.0, 0.45, uIsFar)));
            // long, soft wind ripples in the sand (world-space, so they never tile with the grain detail)
            float ripA = sin((vWPos.x * 0.78 + vWPos.z * 0.62) * 3.1 + 1.7 * sin(vWPos.z * 0.27 + 0.6) + 0.9 * sin(vWPos.x * 0.21));
            float ripB = cos((vWPos.x * 0.37 - vWPos.z * 0.81) * 2.3 + 1.1 * sin(vWPos.x * 0.18 + vWPos.z * 0.07));
            vec2 ripG = vec2(0.78 * ripA + 0.37 * ripB, 0.62 * ripA - 0.81 * ripB);
            normal = normalize(normal + (viewMatrix * vec4(ripG.x, 0.0, ripG.y, 0.0)).xyz * 0.10 * (1.0 - uIsFar) * (0.30 + 0.70 * dune));`);
      };
      m.needsUpdate = true;
    });
  }
  scene.add(core, far);
  terrainCore = core;
  // lake water
  const w = world.water;
  const wgeo = new THREE.CircleGeometry(w.r * 1.12, 64);
  // lake water: custom cheap shader — deep teal body, sky/horizon fresnel, animated ripple normal, narrow sun glint,
  // and matched exponential fog. (A StandardMaterial at this low sun produced a huge blown-out white specular sheet.)
  waterU.uFogC.value.set(0xb3a89c); waterU.uHor.value.set(0xf0bc8c); waterU.uSky.value.set(0x36527f);
  waterMesh = new THREE.Mesh(wgeo, new THREE.ShaderMaterial({
    uniforms: waterU, fog: false,
    vertexShader: `varying vec3 vW; void main(){ vec4 wp = modelMatrix * vec4(position, 1.0); vW = wp.xyz; gl_Position = projectionMatrix * viewMatrix * wp; }`,
    fragmentShader: `
      varying vec3 vW;
      uniform float uTime, uFogD, uWaterY; uniform vec3 uCam, uSunDir, uSunCol, uHor, uSky, uFogC;
      uniform sampler2D uDepthTex; uniform vec4 uLakeBox;
      void main(){
        vec2 p = vW.xz;
        float depth = clamp(texture2D(uDepthTex, (p - uLakeBox.xy) * uLakeBox.zw).r, 0.0, 1.0);
        // two crossing fine ripple trains + micro chop -> gently perturbed normal (small amplitude: shimmer, not stripes)
        vec2 pw = p + 3.5 * vec2(sin(p.y * 0.071 + p.x * 0.043 + uTime * 0.21), cos(p.x * 0.063 - p.y * 0.051 - uTime * 0.17));
        float wx = 0.44 * cos(pw.x * 0.42 + pw.y * 0.31 + uTime * 0.75) + 0.30 * cos(pw.x * 1.15 - pw.y * 0.83 - uTime * 1.15)
                 + 0.20 * sin(pw.x * 2.9 + pw.y * 2.3 + uTime * 1.9) + 0.12 * sin(pw.x * 6.7 - pw.y * 5.1 - uTime * 2.7);
        float wz = 0.44 * cos(pw.y * 0.47 - pw.x * 0.29 - uTime * 0.7) + 0.30 * cos(pw.y * 1.31 + pw.x * 0.97 + uTime * 1.1)
                 + 0.20 * sin(pw.y * 2.6 - pw.x * 2.1 + uTime * 1.8) + 0.12 * sin(pw.y * 6.1 + pw.x * 4.9 - uTime * 2.5);
        vec3 n = normalize(vec3(wx * 0.031, 1.0, wz * 0.031));
        vec3 v = normalize(uCam - vW);
        float ndv = clamp(dot(n, v), 0.0, 1.0);
        float fres = 0.03 + 0.97 * pow(1.0 - ndv, 5.0);
        vec3 R = reflect(-v, n);
        // sky reflection leans toward the darker upper sky + gets dimmed/cooled by the water body so the lake stays teal
        vec3 refl = mix(uHor, uSky, clamp(0.30 + 0.70 * pow(clamp(R.y, 0.0, 1.0), 0.5), 0.0, 1.0));
        refl *= vec3(0.60, 0.72, 0.80);
        // water body by bathymetry: deep teal -> shallow turquoise -> sandy bed at the very edge
        float shallow = 1.0 - smoothstep(0.0, 0.21, depth);
        float shore = 1.0 - smoothstep(0.0, 0.042, depth);
        vec3 deep = vec3(0.012, 0.052, 0.068) * (0.88 + 0.12 * sin(p.x * 0.11 + p.y * 0.13));
        vec3 shal = vec3(0.068, 0.165, 0.155);
        vec3 body = mix(deep, shal, shallow * 0.82);
        body = mix(body, vec3(0.21, 0.185, 0.115), shore * (0.35 + 0.25 * sin(p.x * 0.9 + p.y * 0.7 + uTime * 0.4)));
        vec3 col = mix(body, refl, clamp(fres, 0.0, 0.60) * (1.0 - 0.40 * shore));
        // sun glitter: tight sparkles along the sun path plus a faint broad sheen
        vec3 h = normalize(uSunDir + v);
        float nh = clamp(dot(n, h), 0.0, 1.0);
        col += uSunCol * (pow(nh, 520.0) * 0.50 + pow(nh, 34.0) * 0.028) * (1.0 - 0.5 * shore);
        // shoreline foam: a broken, lapping line where the water meets the sand
        float ang = atan(p.y - (uLakeBox.y + uLakeBox.w * 0.5), p.x - (uLakeBox.x + uLakeBox.z * 0.5));
        float lap = 0.5 + 0.5 * sin(uTime * 1.15 + ang * 9.0 + sin(p.x * 0.41 + p.y * 0.33) * 2.4);
        float fnoise = 0.55 + 0.45 * sin(p.x * 2.9 + sin(p.y * 2.1 + uTime * 0.6) * 1.8) * sin(p.y * 2.5 - uTime * 0.45);
        float foam = smoothstep(0.026, 0.006, depth) * smoothstep(0.003, 0.011, depth);
        foam = clamp(foam * (0.25 + 0.75 * lap) * (0.50 + 0.50 * fnoise) * 1.05, 0.0, 0.80);
        col = mix(col, vec3(0.80, 0.82, 0.78), foam);
        // height-aware exponential fog (matches the terrain/material fog chunks)
        float d = length(uCam - vW);
        float fogK = 0.038, fogDen = uFogD * 1.18;
        float dyF = vW.y - uCam.y;
        float eC = exp(-fogK * max(uCam.y, 0.0)), eF = exp(-fogK * max(vW.y, 0.0));
        float integ = abs(dyF) < 0.08 ? fogDen * eF * d : fogDen * d * (eC - eF) / (fogK * dyF);
        float ff = 1.0 - exp(-(uFogD * uFogD * d * d * 0.62 + integ));
        gl_FragColor = vec4(mix(col, uFogC, clamp(ff, 0.0, 1.0)), 1.0);
      }`,
  }));
  waterMesh.rotation.x = -Math.PI / 2; waterMesh.position.set(w.x, w.y, w.z);
  scene.add(waterMesh);
}

// ---- contact-shadow blobs: soft baked-AO style dark discs where props meet the ground (cheap on mobile, no SSAO pass needed)
let blobTex = null, blobGeo = null, blobMat = null;
function initBlobs() {
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const g = c.getContext('2d');
  const grd = g.createRadialGradient(64, 64, 4, 64, 64, 62);
  grd.addColorStop(0.0, 'rgba(0,0,0,0.62)'); grd.addColorStop(0.42, 'rgba(0,0,0,0.36)');
  grd.addColorStop(0.78, 'rgba(0,0,0,0.10)'); grd.addColorStop(1.0, 'rgba(0,0,0,0.0)');
  g.fillStyle = grd; g.fillRect(0, 0, 128, 128);
  blobTex = new THREE.CanvasTexture(c);
  blobGeo = new THREE.PlaneGeometry(1, 1); blobGeo.rotateX(-Math.PI / 2);
  blobMat = new THREE.MeshBasicMaterial({ map: blobTex, transparent: true, depthWrite: false, color: 0x241a12, opacity: 0.85, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
}
const BLOB_R = { brazier: 1.05, pots: 0.95, stele: 1.15, pedestal: 1.85, well: 2.5, pillar_ruin: 1.45, ruin_arch: 2.5, khejri: 2.6, acacia_b: 2.4, banyan: 5.2, snag: 1.5, door_frame: 2.0, stair_ruin: 2.6, shrine: 2.4, stall_red: 3.0, stall_ochre: 3.0, stall_indigo: 3.0 };
function addBlob(o, p) {
  const br = BLOB_R[p.model]; if (!br || !blobGeo) return;
  const sc = (p.s || 1);
  const b = new THREE.Mesh(blobGeo, blobMat);
  b.position.set(p.pos[0], o.position.y + 0.035, p.pos[2]);
  b.scale.set(br * sc * 1.35, 1, br * sc * 1.35);
  b.renderOrder = 1;
  scene.add(b);
}
function placeProp(p) {
  return getModel(p.model).then(src => {
    const o = src.clone(true);
    // snap ground props to the walk height field so nothing hovers above / sinks under the sand
    const gy = groundAt(p.pos[0], p.pos[2]);
    const yy = Math.abs(gy - p.pos[1]) < 0.7 ? gy : p.pos[1];
    o.position.set(p.pos[0], yy, p.pos[2]);
    o.rotation.y = p.ry || 0;
    o.scale.setScalar(p.s || 1);
    if (p.tag) o.userData.tag = p.tag;
    scene.add(o);
    o.updateMatrixWorld(true);
    addBlob(o, p);
    return o;
  });
}

function buildInstanced(name, list, { castShadow = false, windAmp = 0, windFreq = 2.0, tintFn = null } = {}) {
  return getModel(name).then(src => {
    let geo = null, mat = null;
    src.traverse(o => { if (o.isMesh && !geo) { geo = o.geometry; mat = o.material; } });
    if (!geo) return;
    mat = mat.clone();
    if (name === 'pebbles' && mat.color) mat.color.multiplyScalar(0.70);
    if (name === 'shrub' && mat.color) mat.color.multiplyScalar(0.90);
    if (windAmp > 0) patchWind(mat, windAmp, windFreq, true);
    const im = new THREE.InstancedMesh(geo, mat, list.length);
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), pos = new THREE.Vector3(), scl = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0), col = new THREE.Color();
    list.forEach((it, i) => {
      pos.set(it[0], it[1], it[2]); q.setFromAxisAngle(up, it[4] || 0);
      const sc = it[3] || 1;
      if (name === 'grass') scl.set(sc * 1.02, sc * 0.82, sc * 1.02); else scl.setScalar(sc);
      m4.compose(pos, q, scl); im.setMatrixAt(i, m4);
      if (tintFn) { tintFn(i, col, it); im.setColorAt(i, col); }
    });
    im.instanceMatrix.needsUpdate = true;
    if (im.instanceColor) im.instanceColor.needsUpdate = true;
    im.castShadow = castShadow && !MINQ; im.receiveShadow = true;
    im.frustumCulled = false;
    scene.add(im);
  });
}

function buildLights() {
  for (const d of world.lights) lightDefs.push({ ...d, col: new THREE.Color(d.color), phase: Math.random() * 10 });
  for (let i = 0; i < 8; i++) { const l = new THREE.PointLight('#ff9a4a', 0, 16, 1.6); l.position.set(0, -100, 0); scene.add(l); lightPool.push(l); }
  // flame + ember points
  const br = world.lights.filter(l => l.kind === 'brazier');
  const N = br.length * 6;
  const pos = new Float32Array(N * 3), col = new Float32Array(N * 3), ph = new Float32Array(N), sz = new Float32Array(N);
  let k = 0;
  for (const b of br) {
    const c = new THREE.Color(b.color);
    for (let j = 0; j < 6; j++) {
      pos[k * 3] = b.pos[0] + (Math.random() - 0.5) * 0.28; pos[k * 3 + 1] = b.pos[1] + (j === 0 ? 0.0 : 0.05 + Math.random() * 0.25); pos[k * 3 + 2] = b.pos[2] + (Math.random() - 0.5) * 0.28;
      const hot = j === 0 ? 1.0 : 0.75;
      col[k * 3] = c.r * hot + (j === 0 ? 0.3 : 0); col[k * 3 + 1] = c.g * hot + (j === 0 ? 0.2 : 0); col[k * 3 + 2] = c.b * hot * 0.6;
      ph[k] = Math.random(); sz[k] = j === 0 ? 1.5 : 0.35 + Math.random() * 0.35;
      k++;
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('aColor', new THREE.BufferAttribute(col, 3));
  g.setAttribute('aPhase', new THREE.BufferAttribute(ph, 1)); g.setAttribute('aSize', new THREE.BufferAttribute(sz, 1));
  flamePoints = new THREE.Points(g, new THREE.ShaderMaterial({
    uniforms: flameU, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute vec3 aColor; attribute float aPhase; attribute float aSize; uniform float uTime, uWind; varying vec3 vCol; varying float vA;
      void main(){ vec3 p = position; float t = uTime * 2.6 + aPhase * 6.28;
        p.y += 0.12 + 0.16 * sin(t) + 0.06 * sin(t * 2.7);
        p.x += sin(t * 1.3 + aPhase * 9.0) * 0.05 + uWind * 0.22 * (0.5 + 0.5 * sin(t * 0.7));
        p.z += cos(t * 1.1 + aPhase * 5.0) * 0.05;
        vec4 mv = modelViewMatrix * vec4(p, 1.0); float depth = max(-mv.z, 0.5);
        gl_PointSize = min(aSize * (200.0 / depth), 46.0); gl_Position = projectionMatrix * mv;
        vCol = aColor; vA = (0.6 + 0.4 * sin(t * 1.7 + aPhase * 3.0)) * smoothstep(0.7, 2.6, depth); }`,
    fragmentShader: `varying vec3 vCol; varying float vA; void main(){ vec2 q = gl_PointCoord - 0.5; float d = length(q); float a = smoothstep(0.5, 0.0, d); a = a * a; gl_FragColor = vec4(vCol * a * vA * 1.6, a * vA); }`
  }));
  flamePoints.frustumCulled = false; scene.add(flamePoints);
  // rising embers: a few sparks per brazier that drift up, cool and fade (same point budget, additive)
  const EN = Math.min(140, br.length * 4);
  const ep = new Float32Array(EN * 3), eph = new Float32Array(EN), esz = new Float32Array(EN);
  for (let i = 0; i < EN; i++) {
    const b = br[i % br.length];
    ep[i * 3] = b.pos[0] + (Math.random() - 0.5) * 0.3; ep[i * 3 + 1] = b.pos[1] + 0.05; ep[i * 3 + 2] = b.pos[2] + (Math.random() - 0.5) * 0.3;
    eph[i] = Math.random(); esz[i] = 1.1 + Math.random() * 1.5;
  }
  const eg = new THREE.BufferGeometry();
  eg.setAttribute('position', new THREE.BufferAttribute(ep, 3)); eg.setAttribute('aPhase', new THREE.BufferAttribute(eph, 1)); eg.setAttribute('aSize', new THREE.BufferAttribute(esz, 1));
  const emberPoints = new THREE.Points(eg, new THREE.ShaderMaterial({
    uniforms: flameU, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute float aPhase; attribute float aSize; uniform float uTime, uWind; varying float vA;
      void main(){
        float rise = mod(uTime * (0.75 + aPhase * 0.55) + aPhase * 5.0, 4.2);
        vec3 p = position; p.y += 0.10 + rise;
        p.x += sin(uTime * 1.9 + aPhase * 23.0) * 0.16 * rise + uWind * 0.42 * rise * (0.4 + aPhase);
        p.z += cos(uTime * 1.6 + aPhase * 17.0) * 0.16 * rise;
        vec4 mv = modelViewMatrix * vec4(p, 1.0); float depth = max(-mv.z, 0.5);
        gl_PointSize = min(aSize * (120.0 / depth) * (1.0 - rise * 0.12), 14.0); gl_Position = projectionMatrix * mv;
        vA = (1.0 - smoothstep(1.2, 4.2, rise)) * smoothstep(0.5, 1.8, depth) * (0.65 + 0.35 * sin(uTime * 15.0 + aPhase * 40.0));
      }`,
    fragmentShader: `void main(){ vec2 q = gl_PointCoord - 0.5; float a = smoothstep(0.5, 0.05, length(q)); gl_FragColor = vec4(vec3(1.0, 0.52, 0.16) * a * vA * 1.9, a * vA); }`
  }));
  emberPoints.frustumCulled = false; scene.add(emberPoints);
  // dust motes: hug the ground (wrapped in a 38 x 3 m slab at ground level) instead of hanging in the sky
  const DN = LOWQ ? 220 : 420;
  const dp = new Float32Array(DN * 3), dph = new Float32Array(DN), dsz = new Float32Array(DN);
  for (let i = 0; i < DN; i++) { dp[i * 3] = Math.random() * 38; dp[i * 3 + 1] = Math.random() * 3.0; dp[i * 3 + 2] = Math.random() * 38; dph[i] = Math.random(); dsz[i] = 0.7 + Math.random() * 1.5; }
  const dg = new THREE.BufferGeometry();
  dg.setAttribute('position', new THREE.BufferAttribute(dp, 3)); dg.setAttribute('aPhase', new THREE.BufferAttribute(dph, 1)); dg.setAttribute('aSize', new THREE.BufferAttribute(dsz, 1));
  dustPoints = new THREE.Points(dg, new THREE.ShaderMaterial({
    uniforms: dustU, transparent: true, depthWrite: false, blending: THREE.NormalBlending,
    vertexShader: `attribute float aPhase; attribute float aSize; uniform float uTime, uWind, uDust; uniform vec3 uCam; varying float vA;
      void main(){ vec3 p = position; float t = uTime * (0.5 + uWind * 1.6) + aPhase * 40.0;
        vec3 box = vec3(38.0, 3.0, 38.0);
        p.x += t * (0.8 + uWind * 4.6); p.z += sin(t * 0.7 + aPhase * 20.0) * 0.9;
        p = mod(p - uCam + box * 0.5, box) - box * 0.5 + uCam;
        float gy = uCam.y - 1.65;
        float ly = mod(position.y + sin(t * 1.1 + aPhase * 13.0) * 0.32 + t * 0.22, box.y);
        p.y = gy + ly;
        vec4 mv = viewMatrix * vec4(p, 1.0); gl_PointSize = aSize * (52.0 / max(-mv.z, 0.6)) * (0.7 + uDust * 0.9); gl_Position = projectionMatrix * mv;
        float fg = smoothstep(0.0, 0.22, ly) * (1.0 - smoothstep(1.4, 2.9, ly));
        vA = (0.10 + 0.62 * uDust) * smoothstep(21.0, 3.0, length(p - uCam)) * fg; }`,
    fragmentShader: `uniform vec3 uColor; varying float vA; void main(){ vec2 q = gl_PointCoord - 0.5; float a = smoothstep(0.5, 0.05, length(q)); gl_FragColor = vec4(uColor, a * vA * 0.42); }`
  }));
  dustPoints.frustumCulled = false; scene.add(dustPoints);
  // wind-blown leaves (kept low to the ground)
  const LN = LOWQ ? 50 : 110;
  const lp = new Float32Array(LN * 3), lph = new Float32Array(LN), lsz = new Float32Array(LN);
  for (let i = 0; i < LN; i++) { lp[i * 3] = Math.random() * 46; lp[i * 3 + 1] = Math.random() * 5.0; lp[i * 3 + 2] = Math.random() * 46; lph[i] = Math.random(); lsz[i] = 0.9 + Math.random() * 1.5; }
  const lg = new THREE.BufferGeometry();
  lg.setAttribute('position', new THREE.BufferAttribute(lp, 3)); lg.setAttribute('aPhase', new THREE.BufferAttribute(lph, 1)); lg.setAttribute('aSize', new THREE.BufferAttribute(lsz, 1));
  leafPoints = new THREE.Points(lg, new THREE.ShaderMaterial({
    uniforms: leafU, transparent: true, depthWrite: false,
    vertexShader: `attribute float aPhase; attribute float aSize; uniform float uTime, uWind, uLeaves; uniform vec3 uCam; varying float vA; varying float vR;
      void main(){ vec3 p = position; float t = uTime * (1.0 + uWind * 2.2) + aPhase * 30.0;
        vec3 box = vec3(46.0, 5.0, 46.0);
        p.x += t * (1.2 + uWind * 4.2); p.z += sin(t * 0.9 + aPhase * 17.0) * 1.4;
        p = mod(p - uCam + box * 0.5, box) - box * 0.5 + uCam;
        float gy = uCam.y - 1.65;
        float ly = mod(position.y + sin(t * 1.7 + aPhase * 11.0) * 0.55 - t * 0.22, box.y);
        p.y = gy + 0.15 + ly;
        vec4 mv = viewMatrix * vec4(p, 1.0); float depth = max(-mv.z, 0.6);
        gl_PointSize = min(aSize * (58.0 / depth), 16.0); gl_Position = projectionMatrix * mv;
        vA = uLeaves * smoothstep(26.0, 5.0, length(p - uCam)) * (0.35 + 0.65 * smoothstep(0.0, 0.25, ly)) * smoothstep(1.0, 3.2, depth); vR = aPhase; }`,
    fragmentShader: `varying float vA; varying float vR; void main(){ vec2 q = gl_PointCoord - 0.5; float ang = vR * 6.28; q = mat2(cos(ang), -sin(ang), sin(ang), cos(ang)) * q; float a = smoothstep(0.40, 0.22, abs(q.x) * 1.6 + abs(q.y) * 0.6); vec3 c = mix(vec3(0.34, 0.29, 0.13), vec3(0.52, 0.42, 0.20), vR); gl_FragColor = vec4(c, a * vA * 0.78); }`
  }));
  leafPoints.frustumCulled = false; scene.add(leafPoints);
}

// ------------------------------------------------------------------ birds + landing dust (small life / feedback systems)
let birds = null; const birdData = [];
function buildBirds() {
  const N = MINQ ? 0 : 18;
  if (!N) return;
  const g = new THREE.BufferGeometry();
  const v = new Float32Array([-0.46, 0.13, -0.02, 0, 0, 0.05, 0, 0, -0.12, 0, 0, 0.05, 0.46, 0.13, -0.02, 0, 0, -0.12]);
  g.setAttribute('position', new THREE.BufferAttribute(v, 3)); g.computeVertexNormals();
  const mat = new THREE.MeshBasicMaterial({ color: '#2b241d', side: THREE.DoubleSide });
  birds = new THREE.InstancedMesh(g, mat, N); birds.frustumCulled = false; scene.add(birds);
  const h = i => { const x = Math.sin(i * 91.7 + 13.1) * 43758.5453; return x - Math.floor(x); };
  for (let i = 0; i < N; i++) {
    const lakeB = i < 9;
    birdData.push({
      cx: lakeB ? -150 + (h(i) - 0.5) * 150 : 40 + (h(i + 9) - 0.5) * 220,
      cz: lakeB ? -290 + (h(i + 3) - 0.5) * 110 : -40 + (h(i + 12) - 0.5) * 200,
      cy: (lakeB ? 16 : 34) + h(i + 5) * 26,
      r: 16 + h(i + 7) * 42, sp: (0.07 + h(i + 11) * 0.09) * (lakeB ? 1.0 : 0.6),
      ph: h(i + 13) * 6.28, dir: h(i + 17) > 0.5 ? 1 : -1, s: 0.95 + h(i + 19) * 1.25,
    });
  }
}
const _bm = new THREE.Matrix4(), _bq = new THREE.Quaternion(), _bp = new THREE.Vector3(), _bs = new THREE.Vector3(), _bu = new THREE.Vector3(0, 1, 0);
function updateBirds(t) {
  if (!birds) return;
  for (let i = 0; i < birdData.length; i++) {
    const b = birdData[i], a = t * b.sp * b.dir + b.ph;
    _bp.set(b.cx + Math.cos(a) * b.r, b.cy + Math.sin(t * 0.37 + b.ph) * 2.2 + Math.sin(a * 2.0) * 1.8, b.cz + Math.sin(a) * b.r * 0.72);
    const vx = -Math.sin(a) * b.dir, vz = Math.cos(a) * b.dir * 0.72;
    _bq.setFromAxisAngle(_bu, Math.atan2(vx, vz));
    const flap = 0.30 + 0.70 * Math.abs(Math.sin(t * 7.5 + b.ph * 3.0));
    const bank = Math.sin(t * 0.6 + b.ph) * 0.22;
    _bq.multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), bank * b.dir));
    _bs.set(b.s, b.s * flap, b.s);
    _bm.compose(_bp, _bq, _bs); birds.setMatrixAt(i, _bm);
  }
  birds.instanceMatrix.needsUpdate = true;
}
// landing dust puff (24 recycled points)
const LD_N = 28, LD = { mesh: null, pos: new Float32Array(LD_N * 3), vel: new Float32Array(LD_N * 3), life: new Float32Array(LD_N), ptr: 0 };
function buildLandDust() {
  const g = new THREE.BufferGeometry();
  for (let i = 0; i < LD_N; i++) LD.pos[i * 3 + 1] = -999;
  g.setAttribute('position', new THREE.BufferAttribute(LD.pos, 3));
  const m = new THREE.PointsMaterial({ color: '#d9c39c', size: 0.24, transparent: true, opacity: 0.5, depthWrite: false, sizeAttenuation: true });
  LD.mesh = new THREE.Points(g, m); LD.mesh.frustumCulled = false; scene.add(LD.mesh);
}
function landBurst(x, y, z, strength = 1) {
  if (!LD.mesh || MINQ) return;
  const n = Math.round(10 + 10 * strength);
  for (let k = 0; k < n; k++) {
    const i = LD.ptr++ % LD_N, a = Math.random() * 6.283, sp = (0.8 + Math.random() * 1.7) * strength;
    LD.pos[i * 3] = x + Math.cos(a) * 0.18; LD.pos[i * 3 + 1] = y + 0.05 + Math.random() * 0.08; LD.pos[i * 3 + 2] = z + Math.sin(a) * 0.18;
    LD.vel[i * 3] = Math.cos(a) * sp; LD.vel[i * 3 + 1] = 0.45 + Math.random() * 0.7 * strength; LD.vel[i * 3 + 2] = Math.sin(a) * sp;
    LD.life[i] = 0.42 + Math.random() * 0.28;
  }
}
function updateLandDust(dt) {
  if (!LD.mesh) return;
  let any = false;
  for (let i = 0; i < LD_N; i++) {
    if (LD.life[i] <= 0) continue;
    any = true; LD.life[i] -= dt;
    if (LD.life[i] <= 0) { LD.pos[i * 3 + 1] = -999; continue; }
    LD.vel[i * 3] *= 1 - 1.8 * dt; LD.vel[i * 3 + 2] *= 1 - 1.8 * dt; LD.vel[i * 3 + 1] -= 1.1 * dt;
    LD.pos[i * 3] += LD.vel[i * 3] * dt; LD.pos[i * 3 + 1] = Math.max(LD.pos[i * 3 + 1] + LD.vel[i * 3 + 1] * dt, -0.0 + 0.02); LD.pos[i * 3 + 2] += LD.vel[i * 3 + 2] * dt;
  }
  if (any) LD.mesh.geometry.attributes.position.needsUpdate = true;
}

function updateLights(dt, t) {
  // pick nearest 8 lights
  const cp = camera.position;
  const sorted = lightDefs.map(d => ({ d, dist: (d.pos[0] - cp.x) ** 2 + (d.pos[1] - cp.y) ** 2 + (d.pos[2] - cp.z) ** 2 })).sort((a, b) => a.dist - b.dist);
  for (let i = 0; i < lightPool.length; i++) {
    const l = lightPool[i], s = sorted[i];
    if (!s || s.dist > 70 * 70) { l.intensity = 0; continue; }
    const d = s.d;
    // fire lights: tight pool (short radius, inverse-square decay) lifted just above the bowl, so the sand around a brazier
    // gets a warm compact halo instead of a wide flat orange disc; intensity flickers with the flame sprites
    l.position.set(d.pos[0], d.pos[1] + 0.42, d.pos[2]);
    l.color.copy(d.col); l.distance = Math.min(d.dist, d.kind === 'brazier' ? 9.5 : 11.0); l.decay = 2.0;
    const fl = 0.86 + 0.14 * Math.sin(t * 9.3 + d.phase) * Math.sin(t * 5.7 + d.phase * 2.1) + 0.07 * Math.sin(t * 17.0 + d.phase * 3.3);
    l.intensity = d.intensity * fl * 1.22 * (0.35 + 0.65 * Math.min(1, cur.exposure));
  }
}

// ------------------------------------------------------------------ player
const player = { x: 0, y: 4.3, z: 162, yaw: 0, pitch: 0, vy: 0, onGround: true, eye: 1.7 };
let autoBeat = true, autoBeatLock = 0, curZone = null, pointerLocked = false, started = false;
const keys = {};
const POIS = [
  { x: 0, z: 118, r: 16, text: 'The mountain gate of Dharagarh. Roots older than the kingdom hold it together.' },
  { x: -21.5, z: 31, r: 7.5, text: 'The notebook house. A water-stained journal lies open on the table — the last entry ends mid-sentence.' },
  { x: 20, z: 17.5, r: 7.0, text: "Devan's shelter. The embers are still warm. Someone left in a hurry." },
  { x: -29.5, z: 58.5, r: 5.0, text: 'The courtyard well. The rope still swings, but the water is gone.' },
  { x: 22, z: 47.5, r: 5.0, text: 'A second well, dry as the first. Scratches on the rim count the days.' },
  { x: 0, z: -37, r: 8.0, text: "The statue's eyes seem to follow you. Its stone hand has moved since you last looked." },
  { x: 0, z: -72, r: 14, text: 'Shrine plaza. Three stone guardians wait for the first fight.' },
  { x: 0, z: -116, r: 12, text: 'Prithvi Astra hums above the dais. The earth remembers its name.' },
  { x: -42.5, z: -110, r: 5.0, text: 'The runes spell a door that is not a door. The False Devan is close.' },
  { x: -104, z: -212, r: 12, text: 'Lake Dharagarh glimmers far below — the way out.' },
];
const poiSeen = new Map();
let flyMode = false, flyT = 0, stepPhase = 0, bobDip = 0, fovCur = 66, wasGrounded = true;
const flyPts = [[0, 9, 156], [0, 9.5, 126], [0, 7.2, 108], [0, 6.2, 76], [4, 5.2, 46], [0, 5.4, 10], [0, 5.8, -20], [0, 5.2, -52],
                [0, 5.6, -82], [0, 6.4, -104], [0, 6.8, -113], [-24, 4.6, -112], [-50, 4.2, -110], [-84, 6.0, -160], [-118, 5.0, -214],
                [-160, 14, -268], [-78, 30, -300], [30, 40, -260], [72, 34, -170], [62, 26, -40], [52, 24, 80], [26, 20, 150], [0, 12, 162]];
let flyCurve = null;
let toastTimer = 0;
function showToast(txt, dur = 5.0) { const el = $('#toast'); if (!el) return; el.textContent = txt; el.style.opacity = '1'; toastTimer = dur; }

function updatePlayer(dt) {
  if (IS_SHOT) return;
  if (flyMode) {
    if (!flyCurve) flyCurve = new THREE.CatmullRomCurve3(flyPts.map(p => new THREE.Vector3(p[0], p[1], p[2])), true, 'catmullrom', 0.5);
    flyT = (flyT + dt * 0.0115) % 1;
    const p = flyCurve.getPointAt(flyT), p2 = flyCurve.getPointAt((flyT + 0.006) % 1);
    const bobF = Math.sin(simTime * 0.7) * 0.06;
    camera.position.set(p.x, p.y + bobF, p.z);
    camera.rotation.order = 'YXZ';
    camera.lookAt(p2.x, p2.y + bobF, p2.z);
    fovCur += (62 - fovCur) * Math.min(1, dt * 2.5); camera.fov = fovCur; camera.updateProjectionMatrix();
    return;
  }
  const running = !!keys['shift'];
  const sp = (running ? 8.0 : 4.4);
  let mx = 0, mz = 0;
  if (keys['w'] || keys['arrowup']) mz -= 1; if (keys['s'] || keys['arrowdown']) mz += 1;
  if (keys['a'] || keys['arrowleft']) mx -= 1; if (keys['d'] || keys['arrowright']) mx += 1;
  const isMoving = (mx !== 0 || mz !== 0);
  const len = Math.hypot(mx, mz) || 1; mx /= len; mz /= len;
  const cs = Math.cos(player.yaw), sn = Math.sin(player.yaw);
  const wx = mx * cs + mz * sn, wz = -mx * sn + mz * cs;
  let nx = player.x + wx * sp * dt, nz = player.z + wz * sp * dt;
  nx = Math.max(-195, Math.min(195, nx)); nz = Math.max(-195, Math.min(175, nz));
  const gy = groundAt(nx, nz);
  [nx, nz] = resolveCollisions(nx, nz, gy, 0.38);
  player.x = nx; player.z = nz;
  const g2 = groundAt(nx, nz);
  if (keys[' '] && player.onGround) { player.vy = 5.2; player.onGround = false; wasGrounded = false; }
  player.vy -= 16.0 * dt;
  const wasGround0 = player.onGround;
  player.y += player.vy * dt;
  if (player.y <= g2) {
    if (!wasGround0 && player.vy < -0.5) {
      const impact = Math.min(1.0, -player.vy / 9.0);
      if (impact > 0.30) { landBurst(player.x, g2, player.z, impact); bobDip = 0.05 + 0.10 * impact; }
    }
    player.y = g2; player.vy = 0; player.onGround = true;
  }
  // smooth eye height on steps
  player.eye += ((player.y + 1.7) - player.eye) * Math.min(1, dt * 14);
  // footstep bob + landing dip + slight run FOV kick
  if (isMoving && player.onGround) stepPhase += dt * (running ? 11.5 : 8.2);
  bobDip += (0 - bobDip) * Math.min(1, dt * 9.0);
  const bobAmt = (isMoving && player.onGround) ? (running ? 0.045 : 0.030) : 0;
  const bobY = Math.sin(stepPhase) * bobAmt * (isMoving ? 1 : 0);
  const swayX = Math.cos(stepPhase * 0.5) * bobAmt * 0.45 * (isMoving && player.onGround ? 1 : 0);
  fovCur += ((running && isMoving ? 70 : 66) - fovCur) * Math.min(1, dt * 4.5);
  camera.fov = fovCur; camera.updateProjectionMatrix();
  camera.position.set(player.x + Math.cos(player.yaw) * swayX, player.eye + bobY - bobDip, player.z - Math.sin(player.yaw) * swayX);
  camera.rotation.order = 'YXZ';
  camera.rotation.y = player.yaw; camera.rotation.x = player.pitch; camera.rotation.z = Math.sin(stepPhase * 0.5) * 0.006 * (isMoving && player.onGround ? 1 : 0);
  // zone detection
  let best = null, bd = 1e9;
  for (const z of world.zones) { const d = Math.hypot(player.x - z.x, player.z - z.z) - z.r; if (d < bd) { bd = d; best = z; } }
  if (best && best !== curZone && bd < 0) {
    curZone = best;
    const ze = $('#zone'); if (ze) ze.textContent = best.name;
    showToast(best.name, 2.4);
    if (autoBeat && performance.now() > autoBeatLock) { setState(best.beat); autoBeatLock = performance.now() + 4000; }
  }
  // POI toasts
  const now = performance.now();
  for (const p of POIS) {
    const d = Math.hypot(player.x - p.x, player.z - p.z);
    if (d < p.r && (now - (poiSeen.get(p) || -1e9)) > 14000) { poiSeen.set(p, now); showToast(p.text); }
  }
}

// ------------------------------------------------------------------ shots (QA tour)
const SHOTS = {
  arrival:   { cam: [0, 6.5, 152], look: [0, 11.0, 112], state: 'A' },
  gate:      { cam: [0, 7.4, 134], look: [0, 11.2, 118], state: 'A' },
  avenue:    { cam: [0, 5.9, 104], look: [0, 5.2, 40], state: 'A' },
  market:    { cam: [2.2, 4.6, 66], look: [-4.6, 4.4, 46], state: 'A' },
  courtyard: { cam: [-14.5, 6.4, 65], look: [-28.5, 4.9, 58.5], state: 'A' },
  house:     { cam: [-12.5, 5.4, 35.5], look: [-21.5, 4.8, 31], state: 'A' },
  shelter:   { cam: [12.5, 5.0, 20.5], look: [20, 4.4, 17.5], state: 'A' },
  square:    { cam: [9.5, 4.6, 7.5], look: [-10, 6.2, -12], state: 'B' },
  statue:    { cam: [0, 4.4, -24], look: [0, 5.6, -37], state: 'B' },
  plaza:     { cam: [0, 4.8, -43], look: [0, 5.0, -72], state: 'B' },
  storm:     { cam: [0, 5.0, -30], look: [0, 6.4, -70], state: 'C' },
  archive:   { cam: [0, 5.0, -79], look: [0, 6.8, -114], state: 'D' },
  orb:       { cam: [0, 5.6, -103], look: [0, 6.6, -116], state: 'D' },
  passage:   { cam: [-21.5, 4.4, -110], look: [-42, 4.0, -110], state: 'E' },
  falsedoor: { cam: [-35.5, 4.2, -110], look: [-43, 3.9, -110], state: 'E' },
  lake:      { cam: [-104, 0, -212], look: [-150, 1.0, -290], state: 'F', gy: 3.4 },
  lakeshore: { cam: [-118, 0, -238], look: [-150, 2.0, -290], state: 'F', gy: 2.6 },
  topdown:   { cam: [0, 190, 20], look: [0, 0, -20], state: 'A', fov: 60 },
};
function applyShot(name) {
  const s = SHOTS[name]; if (!s) return false;
  const c = [...s.cam];
  if (s.gy) c[1] = groundAt(c[0], c[2]) + s.gy;
  camera.position.set(c[0], c[1], c[2]);
  camera.fov = s.fov || 66; camera.updateProjectionMatrix();
  camera.rotation.order = 'YXZ'; camera.lookAt(s.look[0], s.look[1], s.look[2]);
  setState(s.state || 'A', true);
  windU.uTime.value = 12.0; flameU.uTime.value = 12.0; dustU.uTime.value = 12.0; leafU.uTime.value = 12.0; skyUniforms.uTime.value = 12.0;
  updateWorld(0.016, 12.0);
  return true;
}
window.__applyShot = applyShot;
window.__setShot = async function (name) {
  window.__SHOT_READY = false;
  try {
    if (!applyShot(name)) return { ok: false, err: 'unknown shot ' + name };
    renderFrame(0.016, 12.0);
    const dataUrl = renderer.domElement.toDataURL('image/jpeg', 0.9);
    const blob = await (await fetch(dataUrl)).blob();
    await fetch('/save?name=' + encodeURIComponent(name + '.jpg'), { method: 'POST', body: blob });
    window.__SHOT_READY = true;
    return { ok: true, w: renderer.domElement.width, h: renderer.domElement.height, errs: window.__ERRORS.slice(-3) };
  } catch (e) { showErr(e); return { ok: false, err: String(e) }; }
};
window.__PERF = () => ({ calls: renderer.info.render.calls, tris: renderer.info.render.triangles, geos: renderer.info.memory.geometries, tex: renderer.info.memory.textures, errs: window.__ERRORS.length });
// debug/iteration helper: render the current camera/state and save under any name
window.__snap = async function (name) {
  renderFrame(0.016, 12.0);
  const blob = await (await fetch(renderer.domElement.toDataURL('image/jpeg', 0.9))).blob();
  await fetch('/save?name=' + encodeURIComponent(name + '.jpg'), { method: 'POST', body: blob });
  return { ok: true, errs: window.__ERRORS.slice(-3) };
};
window.__SHOTS = SHOTS;

// ------------------------------------------------------------------ world update
function updateWorld(dt, t) {
  blendState(dt);
  const el = cur.sunEl * Math.PI / 180, az = cur.sunAz * Math.PI / 180;
  const toSun = new THREE.Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el));
  sun.color.copy(cur.sunColor); sun.intensity = cur.sunEnergy;
  skyUniforms.sunDir.value.copy(toSun);
  skyUniforms.top.value.copy(cur.skyTop); skyUniforms.hor.value.copy(cur.skyHor);
  skyUniforms.sunCol.value.copy(cur.sunColor); skyUniforms.sunI.value = Math.min(1.0, cur.sunEnergy / 2.2);
  skyUniforms.dust.value = cur.dust; skyUniforms.uTime.value = t;
  skyUniforms.fogC.value.copy(cur.fogColor);
  waterU.uTime.value = t; waterU.uFogD.value = cur.fogDensity; waterU.uCam.value.copy(camera.position);
  waterU.uSunDir.value.copy(toSun); waterU.uSunCol.value.copy(cur.sunColor).multiplyScalar(Math.min(1.0, cur.sunEnergy / 2.2));
  waterU.uSky.value.copy(cur.skyTop); waterU.uHor.value.copy(cur.skyHor); waterU.uFogC.value.copy(cur.fogColor);
  hemi.color.copy(cur.hemiSky); hemi.groundColor.copy(cur.hemiGnd); hemi.intensity = cur.hemiEnergy * 0.56;
  scene.environmentIntensity = 1.05 * (0.78 + 0.22 * Math.min(1.0, cur.exposure));
  if (!scene.fog) scene.fog = new THREE.FogExp2(cur.fogColor, cur.fogDensity);
  scene.fog.color.copy(cur.fogColor); scene.fog.density = cur.fogDensity;
  skyUniforms.fogC.value.copy(cur.fogColor);
  sky.position.copy(camera.position);
  // shadow frustum follows the view
  const fwd = new THREE.Vector3(); camera.getWorldDirection(fwd); fwd.y = 0; fwd.normalize();
  const sx = Math.round((camera.position.x + fwd.x * 20) / 6) * 6, sz = Math.round((camera.position.z + fwd.z * 20) / 6) * 6;
  sun.target.position.set(sx, groundAt(sx, sz), sz); sun.target.updateMatrixWorld();
  sun.position.copy(sun.target.position).addScaledVector(toSun, 240);
  // ground bounce comes from roughly below the scene, opposite the sun, so undersides pick up warm sand light
  bounce.color.copy(cur.sunColor).lerp(new THREE.Color('#d9a273'), 0.6);
  bounce.intensity = cur.sunEnergy * 0.26 * (1.0 - 0.55 * Math.min(1, cur.dust));
  bounce.target.position.copy(sun.target.position); bounce.target.updateMatrixWorld();
  bounce.position.set(sun.target.position.x - toSun.x * 9.0 - fwd.x * 0.0, sun.target.position.y - 12.0, sun.target.position.z - toSun.z * 9.0);
  // rim light breathes slightly and only matters near the statue
  rimLight.intensity = 13.0 * (0.9 + 0.1 * Math.sin(t * 1.3));
  // wind + particles
  windU.uTime.value = t; windU.uWind.value = cur.wind; windU.uGust.value = cur.gust;
  flameU.uTime.value = t; dustU.uTime.value = t; dustU.uDust.value = cur.dust; dustU.uCam.value.copy(camera.position);
  leafU.uTime.value = t; leafU.uLeaves.value = cur.leaves; leafU.uCam.value.copy(camera.position);
  updateBirds(t); updateLandDust(dt);
  updateLights(dt, t);
  // post
  postUniforms.uExposure.value = cur.exposure; postUniforms.uGrade.value.set(...cur.grade); postUniforms.uTime.value = t;
  postUniforms.uSat.value = cur.sat; postUniforms.uContrast.value = cur.contrast; postUniforms.uTint.value.setRGB(...cur.tint);
  lamp.intensity = lampOn ? 26 : 0;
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
  cv.addEventListener('click', () => { if (!IS_SHOT && !pointerLocked) cv.requestPointerLock?.(); });
  document.addEventListener('pointerlockchange', () => {
    pointerLocked = document.pointerLockElement === cv;
    const l = $('#lock'); if (l) l.style.display = pointerLocked ? 'none' : 'block';
    if (pointerLocked && !started) { started = true; }
  });
  document.addEventListener('mousemove', e => {
    if (!pointerLocked) return;
    player.yaw -= e.movementX * 0.0022; player.pitch -= e.movementY * 0.0022;
    player.pitch = Math.max(-1.45, Math.min(1.45, player.pitch));
  });
  window.addEventListener('keydown', e => {
    const k = e.key.toLowerCase(); keys[k] = true;
    if (k === 'f') { lampOn = !lampOn; }
    if (k >= '1' && k <= '6') { autoBeat = false; setState('ABCDEF'[+k - 1]); showToast('Beat ' + STATES['ABCDEF'[+k - 1]].name + ' (auto-beat off — press T)', 2.5); }
    if (k === 't') { autoBeat = !autoBeat; showToast('Auto-beat ' + (autoBeat ? 'on' : 'off'), 1.5); }
    if (k === 'v') {
      flyMode = !flyMode;
      if (flyMode) { flyT = 0; autoBeat = true; showToast('Cinematic fly-through — press V to return to walking', 3.2); }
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
    window.__STATUS = 'loading world';
    const [wj, hbuf] = await Promise.all([
      fetch('/assets/world.json').then(r => r.json()),
      fetch('/assets/terrain/height_core.bin').then(r => r.arrayBuffer()),
    ]);
    Object.assign(world, wj);
    HM = { ...wj.height, data: new Float32Array(hbuf) };
    COLL = wj.colliders || [];
    window.__STATUS = 'loading terrain';
    await loadTerrain();
    window.__STATUS = 'loading props';
    initBlobs();
    // props: load unique models first, then place
    const uniq = [...new Set(world.props.map(p => p.model))];
    await Promise.all(uniq.map(getModel));
    for (const p of world.props) placeProp(p);
    window.__STATUS = 'instancing';
    // snap instanced scatter to the walk height field (terrain mesh) and sink offsets so nothing hovers on uneven sand
    const snapY = (list, offFn) => list.map(it => {
      const g = groundAt(it[0], it[2]); const dy = Math.abs(g - it[1]) < 2.5 ? g : it[1];
      return [it[0], dy + (typeof offFn === 'function' ? offFn(it) : offFn), it[2], it[3], it[4]];
    });
    const h1 = i => { const s = Math.sin(i * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
    const tintOf = (i, col, a, b, c) => { const u = h1(i), v = h1(i + 71); col.setRGB(a[0] + (b[0] - a[0]) * u + c[0] * (v - 0.5), a[1] + (b[1] - a[1]) * u + c[1] * (v - 0.5), a[2] + (b[2] - a[2]) * u + c[2] * (v - 0.5)); };
    await Promise.all([
      buildInstanced('grass_blades', snapY(world.grass, -0.03), { windAmp: 0.30, windFreq: 2.2, castShadow: false,
        tintFn: (i, col) => tintOf(i, col, [0.78, 0.74, 0.60], [1.08, 1.00, 0.84], [0.08, 0.08, 0.06]) }),
      buildInstanced('shrub', snapY(world.shrubs, -0.07), { windAmp: 0.10, windFreq: 1.9, castShadow: true,
        tintFn: (i, col) => tintOf(i, col, [0.70, 0.78, 0.62], [1.06, 0.98, 0.76], [0.07, 0.07, 0.05]) }),
      buildInstanced('boulder_a', snapY(world.rocks.filter((_, i) => i % 3 === 0), it => -0.34 * it[3]), { castShadow: true,
        tintFn: (i, col) => tintOf(i, col, [0.82, 0.80, 0.76], [1.12, 1.06, 0.96], [0.06, 0.06, 0.07]) }),
      buildInstanced('boulder_b', snapY(world.rocks.filter((_, i) => i % 3 === 1), it => -0.34 * it[3]), { castShadow: true,
        tintFn: (i, col) => tintOf(i, col, [0.82, 0.80, 0.76], [1.12, 1.06, 0.96], [0.06, 0.06, 0.07]) }),
      buildInstanced('boulder_c', snapY(world.rocks.filter((_, i) => i % 3 === 2), it => -0.34 * it[3]), { castShadow: true,
        tintFn: (i, col) => tintOf(i, col, [0.82, 0.80, 0.76], [1.12, 1.06, 0.96], [0.06, 0.06, 0.07]) }),
      buildInstanced('pebbles', snapY(world.pebbles || [], -0.025), { castShadow: false,
        tintFn: (i, col) => tintOf(i, col, [0.62, 0.58, 0.52], [1.02, 0.94, 0.84], [0.05, 0.05, 0.05]) }),
      buildInstanced('sand_drift', snapY(world.drifts || [], 0.0), { castShadow: false,
        tintFn: (i, col) => tintOf(i, col, [0.78, 0.72, 0.62], [1.04, 0.97, 0.86], [0.04, 0.04, 0.03]) }),
    ]);
    initBlobs();
    buildLights();
    buildBirds();
    buildLandDust();
    bindInput();
    // initial state / camera
    const st = params.get('state') || 'A';
    setState(st, true);
    if (IS_SHOT) {
      const sname = params.get('shotName') || 'arrival';
      if (!applyShot(sname)) applyShot('arrival');
      renderFrame(0.016, 12.0);
      window.__APP_READY = true;
    } else {
      player.x = world.spawn.x; player.z = world.spawn.z; player.y = groundAt(player.x, player.z); player.eye = player.y + 1.7;
      camera.position.set(player.x, player.eye, player.z);
      tick();
      window.__APP_READY = true;
    }
    window.__STATUS = 'ready';
  } catch (e) { showErr(e); window.__STATUS = 'ERR ' + (e && e.message); }
})();
