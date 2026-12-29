// JALMANDAL — Procedural Fauna (Phase F1–F3):
//   - F1: Spatial Web Audio soundscape (wind, waterfalls, crickets, monsoon frogs, temple bells, distant peafowl)
//   - F2: GPU-instanced Swallowtail butterflies, iridescent dragonflies, golden Koi & Mahseer fish schools
//   - F3: Soaring Brahminy kites/eagles & low-gliding white egrets across the 2.1 x 2.1 km caldera
// Zero external downloads, zero skeleton overhead (< 6 draw calls total).

export function createFaunaSystem(THREE, scene) {
  const grp = new THREE.Group();
  grp.name = 'fauna';
  scene.add(grp);

  const uTime = { value: 0 };
  const uDay = { value: 1.0 };      // higher in beats A/B/C/E
  const uNight = { value: 0.3 };    // higher in beats D/E/F/H

  const rnd = (s => () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; })(20261229);

  // ------------------------------------------------------------------ 1. Swallowtail Butterflies (65)
  const makeButterflies = () => {
    const N = 65;
    const geo = new THREE.BufferGeometry();
    // Dual-wing V-shape (left wing + right wing sharing body spine along Z)
    const verts = new Float32Array([
      0, 0, -0.14,  -0.22, 0.04, -0.16,  -0.18, 0.02, 0.14,
      0, 0, -0.14,  -0.18, 0.02,  0.14,   0.00, 0.00, 0.12,
      0, 0, -0.14,   0.18, 0.02,  0.14,   0.22, 0.04, -0.16,
      0, 0, -0.14,   0.00, 0.00,  0.12,   0.18, 0.02, 0.14,
    ]);
    geo.setAttribute('position', new THREE.BufferAttribute(verts, 3));
    const aSeed = new Float32Array(N);
    const aCenter = new Float32Array(N * 3);
    const hubs = [
      [0, 10.6, 130, 16], [92, 13.6, 98, 26], [-90, 12.6, 100, 26],
      [-490, 4.2, 380, 44], [460, 6.2, 340, 42], [0, 3.0, -92, 22],
      [88, 3.4, -22, 20], [-74, 2.2, 24, 22],
    ];
    const m4 = new THREE.Matrix4(), col = new THREE.Color();
    const mat = new THREE.ShaderMaterial({
      uniforms: { uTime, uDay },
      side: THREE.DoubleSide,
      transparent: true,
      vertexShader: `
        attribute vec3 aCenter;
        attribute float aSeed;
        uniform float uTime, uDay;
        varying float vSide, vSeed;
        void main(){
          vSeed = aSeed;
          vSide = abs(position.x);
          float ph = uTime * (10.5 + 3.5 * fract(aSeed * 7.3)) + aSeed * 62.8;
          float flap = sin(ph) * 0.92;
          vec3 p = position;
          float wing = sign(p.x);
          p.y += abs(p.x) * sin(flap) * 1.15;
          p.x *= 0.45 + 0.55 * abs(cos(flap));
          float t = uTime * (0.45 + 0.25 * fract(aSeed * 13.1)) + aSeed * 31.4;
          vec3 pos = aCenter + vec3(
            sin(t) * 6.5 + cos(t * 2.3) * 2.2,
            sin(t * 1.7 + aSeed * 9.0) * 1.4,
            cos(t * 0.9) * 6.5 + sin(t * 1.9) * 2.4
          );
          float yaw = atan(cos(t) * 6.5, -sin(t * 0.9) * 6.5);
          float cs = cos(yaw), sn = sin(yaw);
          vec3 rp = vec3(p.x * cs + p.z * sn, p.y, -p.x * sn + p.z * cs);
          gl_Position = projectionMatrix * modelViewMatrix * vec4(pos + rp * (0.85 + 0.55 * fract(aSeed * 5.7)), 1.0);
        }`,
      fragmentShader: `
        uniform float uDay;
        varying float vSide, vSeed;
        void main(){
          vec3 c1 = vec3(0.95, 0.72, 0.22); // golden saffron swallowtail
          vec3 c2 = vec3(0.28, 0.74, 0.96); // sacred peacock-blue morph
          vec3 col = mix(c1, c2, step(0.62, fract(vSeed * 11.7)));
          col *= mix(0.35, 1.0, smoothstep(0.0, 0.14, vSide));
          gl_FragColor = vec4(col, 0.28 + 0.65 * uDay);
        }`,
    });
    const im = new THREE.InstancedMesh(geo, mat, N);
    for (let i = 0; i < N; i++) {
      const h = hubs[i % hubs.length];
      aSeed[i] = rnd();
      aCenter[i * 3] = h[0] + (rnd() - 0.5) * h[3];
      aCenter[i * 3 + 1] = h[1] + rnd() * 2.8;
      aCenter[i * 3 + 2] = h[2] + (rnd() - 0.5) * h[3];
      im.setMatrixAt(i, m4);
    }
    geo.setAttribute('aSeed', new THREE.InstancedBufferAttribute(aSeed, 1));
    geo.setAttribute('aCenter', new THREE.InstancedBufferAttribute(aCenter, 3));
    im.frustumCulled = false;
    grp.add(im);
  };

  // ------------------------------------------------------------------ 2. Golden Koi & Mahseer Fish Schools (90)
  const makeFish = () => {
    const N = 90;
    const geo = new THREE.ConeGeometry(0.14, 0.72, 5, 3);
    geo.rotateX(Math.PI * 0.5);
    const aOrbit = new Float32Array(N * 4); // cx, cz, radius, speed
    const aPhase = new Float32Array(N);
    const pools = [
      [0, -92, 20, 32],   // Lotus Sanctum ring
      [0, 34, 14, 24],    // Flooded Great Ghats
      [-74, 24, 16, 26],  // Drowned Bazaar
      [460, 370, 12, 28], // Chand-Baori Stepwell!
      [-490, 380, 38, 60],// Kurma Island shores
      [0, -565, 22, 46],  // Varunesh plunge pool
    ];
    const mat = new THREE.ShaderMaterial({
      uniforms: { uTime },
      vertexShader: `
        attribute vec4 aOrbit;
        attribute float aPhase;
        uniform float uTime;
        varying float vPh;
        void main(){
          vPh = aPhase;
          float ang = uTime * aOrbit.w + aPhase * 6.2831;
          float rad = aOrbit.z + sin(uTime * 0.7 + aPhase * 12.0) * 1.4;
          vec3 center = vec3(aOrbit.x + cos(ang) * rad, -0.28 - 0.25 * fract(aPhase * 5.3), aOrbit.y + sin(ang) * rad);
          // S-curve swim undulation along body
          vec3 p = position;
          p.x += sin(uTime * 9.0 + p.z * 6.0 + aPhase * 20.0) * 0.08 * (0.4 - p.z);
          float cs = cos(ang), sn = sin(ang);
          // tangent heading
          vec3 rp = vec3(p.x * cs + p.z * (-sn), p.y, p.x * sn + p.z * cs);
          gl_Position = projectionMatrix * modelViewMatrix * vec4(center + rp * (0.8 + 0.9 * fract(aPhase * 9.1)), 1.0);
        }`,
      fragmentShader: `
        varying float vPh;
        void main(){
          vec3 koiGold = vec3(0.96, 0.56, 0.16);
          vec3 koiWhite = vec3(0.92, 0.88, 0.82);
          vec3 mahseer = vec3(0.55, 0.74, 0.62);
          float k = fract(vPh * 13.7);
          vec3 col = k < 0.45 ? koiGold : (k < 0.72 ? koiWhite : mahseer);
          gl_FragColor = vec4(col, 1.0);
        }`,
    });
    const m4 = new THREE.Matrix4();
    const im = new THREE.InstancedMesh(geo, mat, N);
    for (let i = 0; i < N; i++) {
      const pl = pools[i % pools.length];
      aOrbit[i * 4] = pl[0];
      aOrbit[i * 4 + 1] = pl[1];
      aOrbit[i * 4 + 2] = pl[2] + rnd() * (pl[3] - pl[2]);
      aOrbit[i * 4 + 3] = (rnd() < 0.5 ? 1 : -1) * (0.14 + rnd() * 0.22);
      aPhase[i] = rnd();
      im.setMatrixAt(i, m4);
    }
    geo.setAttribute('aOrbit', new THREE.InstancedBufferAttribute(aOrbit, 4));
    geo.setAttribute('aPhase', new THREE.InstancedBufferAttribute(aPhase, 1));
    im.frustumCulled = false;
    grp.add(im);
  };

  // ------------------------------------------------------------------ 3. Iridescent Dragonflies (80)
  const makeDragonflies = () => {
    const N = 80;
    const geo = new THREE.PlaneGeometry(0.32, 0.08);
    geo.rotateX(-Math.PI * 0.5);
    const aPos = new Float32Array(N * 3);
    const aPh = new Float32Array(N);
    const hubs = [[0, 1.4, -92, 26], [-74, 1.1, 24, 30], [88, 1.5, -22, 24], [460, 1.4, 370, 38], [0, 1.2, 46, 20]];
    const mat = new THREE.ShaderMaterial({
      uniforms: { uTime },
      side: THREE.DoubleSide,
      transparent: true,
      vertexShader: `
        attribute vec3 aPos;
        attribute float aPh;
        uniform float uTime;
        varying float vPh;
        void main(){
          vPh = aPh;
          float t = uTime * (1.2 + 0.8 * fract(aPh * 5.1)) + aPh * 40.0;
          vec3 p = aPos + vec3(sin(t) * 4.2, sin(t * 2.0) * 0.55, sin(t * 2.0) * 2.2);
          gl_Position = projectionMatrix * modelViewMatrix * vec4(p + position, 1.0);
        }`,
      fragmentShader: `
        varying float vPh;
        void main(){
          vec3 c = mix(vec3(0.22, 0.86, 0.96), vec3(0.92, 0.82, 0.32), step(0.55, fract(vPh * 9.3)));
          gl_FragColor = vec4(c, 0.82);
        }`,
    });
    const m4 = new THREE.Matrix4();
    const im = new THREE.InstancedMesh(geo, mat, N);
    for (let i = 0; i < N; i++) {
      const h = hubs[i % hubs.length];
      aPos[i * 3] = h[0] + (rnd() - 0.5) * h[3];
      aPos[i * 3 + 1] = h[1] + rnd() * 1.8;
      aPos[i * 3 + 2] = h[2] + (rnd() - 0.5) * h[3];
      aPh[i] = rnd();
      im.setMatrixAt(i, m4);
    }
    geo.setAttribute('aPos', new THREE.InstancedBufferAttribute(aPos, 3));
    geo.setAttribute('aPh', new THREE.InstancedBufferAttribute(aPh, 1));
    im.frustumCulled = false;
    grp.add(im);
  };

  // ------------------------------------------------------------------ 4. Soaring Brahminy Kites & White Egrets (32)
  const makeSoaringBirds = () => {
    const N = 32;
    const geo = new THREE.BufferGeometry();
    // Wide gliding bird silhouette with dihedral wingtips
    const v = new Float32Array([
      0, 0, -0.55,  -1.45, 0.08, 0.15,   0, 0, 0.55,
      0, 0, -0.55,   0, 0, 0.55,         1.45, 0.08, 0.15,
    ]);
    geo.setAttribute('position', new THREE.BufferAttribute(v, 3));
    const aOrbit = new Float32Array(N * 4); // cx, cz, r, speed
    const aMeta = new Float32Array(N * 3);  // y, phase, kind (0=kite, 1=egret)
    const mat = new THREE.ShaderMaterial({
      uniforms: { uTime },
      side: THREE.DoubleSide,
      vertexShader: `
        attribute vec4 aOrbit;
        attribute vec3 aMeta;
        uniform float uTime;
        varying float vKind;
        void main(){
          vKind = aMeta.z;
          float ang = uTime * aOrbit.w + aMeta.y * 6.2831;
          float rad = aOrbit.z;
          vec3 c = vec3(aOrbit.x + cos(ang) * rad, aMeta.x + sin(uTime * 0.45 + aMeta.y * 9.0) * 2.5, aOrbit.y + sin(ang) * rad);
          vec3 p = position;
          float flapSpeed = vKind > 0.5 ? 4.2 : 1.6;
          float flapAmp = vKind > 0.5 ? 0.52 : (0.18 + 0.25 * max(0.0, sin(uTime * 0.3 + aMeta.y * 15.0)));
          p.y += abs(p.x) * sin(uTime * flapSpeed + aMeta.y * 22.0) * flapAmp;
          float sc = vKind > 0.5 ? 1.15 : 1.65;
          float cs = cos(-ang), sn = sin(-ang);
          vec3 rp = vec3(p.x * cs + p.z * sn, p.y, -p.x * sn + p.z * cs) * sc;
          gl_Position = projectionMatrix * modelViewMatrix * vec4(c + rp, 1.0);
        }`,
      fragmentShader: `
        varying float vKind;
        void main(){
          vec3 kite = vec3(0.32, 0.20, 0.14);
          vec3 egret = vec3(0.88, 0.92, 0.94);
          gl_FragColor = vec4(mix(kite, egret, vKind), 1.0);
        }`,
    });
    const m4 = new THREE.Matrix4();
    const im = new THREE.InstancedMesh(geo, mat, N);
    for (let i = 0; i < N; i++) {
      const isEgret = i >= 18;
      if (isEgret) {
        const hubs = [[0, -92, 42], [-74, 24, 38], [0, 30, 50], [-490, 380, 62]];
        const h = hubs[i % hubs.length];
        aOrbit[i * 4] = h[0]; aOrbit[i * 4 + 1] = h[1]; aOrbit[i * 4 + 2] = h[2] + rnd() * 28;
        aOrbit[i * 4 + 3] = (rnd() < 0.5 ? 1 : -1) * (0.16 + rnd() * 0.12);
        aMeta[i * 3] = 9.0 + rnd() * 11.0; aMeta[i * 3 + 1] = rnd(); aMeta[i * 3 + 2] = 1.0;
      } else {
        const hubs = [[0, -600, 140], [0, 640, 150], [0, 0, 260], [500, -390, 120]];
        const h = hubs[i % hubs.length];
        aOrbit[i * 4] = h[0]; aOrbit[i * 4 + 1] = h[1]; aOrbit[i * 4 + 2] = h[2] + rnd() * 90;
        aOrbit[i * 4 + 3] = (rnd() < 0.5 ? 1 : -1) * (0.07 + rnd() * 0.06);
        aMeta[i * 3] = 72.0 + rnd() * 58.0; aMeta[i * 3 + 1] = rnd(); aMeta[i * 3 + 2] = 0.0;
      }
      im.setMatrixAt(i, m4);
    }
    geo.setAttribute('aOrbit', new THREE.InstancedBufferAttribute(aOrbit, 4));
    geo.setAttribute('aMeta', new THREE.InstancedBufferAttribute(aMeta, 3));
    im.frustumCulled = false;
    grp.add(im);
  };

  makeButterflies();
  makeFish();
  makeDragonflies();
  makeSoaringBirds();

  // ------------------------------------------------------------------ 5. Procedural Spatial Soundscape (Phase F1)
  let ctx = null, master = null, windGain = null, fallGain = null, muted = true, unlocked = false;
  let nextBell = 5.0, nextPeafowl = 9.0, nextFrog = 3.0, nextCricket = 0.4;

  const makeNoise = (ac) => {
    const len = ac.sampleRate * 3;
    const buf = ac.createBuffer(1, len, ac.sampleRate);
    const d = buf.getChannelData(0);
    let last = 0;
    for (let i = 0; i < len; i++) {
      const w = Math.random() * 2 - 1;
      last = (last + 0.025 * w) / 1.025;
      d[i] = last * 3.0;
    }
    return buf;
  };

  const unlockAudio = () => {
    if (unlocked) return;
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    ctx = new AC();
    master = ctx.createGain();
    master.gain.value = 0.0;
    master.connect(ctx.destination);

    const nb = makeNoise(ctx);
    // Wind bed
    const wSrc = ctx.createBufferSource(); wSrc.buffer = nb; wSrc.loop = true;
    const wFilt = ctx.createBiquadFilter(); wFilt.type = 'bandpass'; wFilt.frequency.value = 340; wFilt.Q.value = 0.9;
    windGain = ctx.createGain(); windGain.gain.value = 0.14;
    wSrc.connect(wFilt); wFilt.connect(windGain); windGain.connect(master); wSrc.start();

    // Waterfall bed (proximity-modulated)
    const fSrc = ctx.createBufferSource(); fSrc.buffer = nb; fSrc.loop = true;
    const fFilt = ctx.createBiquadFilter(); fFilt.type = 'lowpass'; fFilt.frequency.value = 620;
    fallGain = ctx.createGain(); fallGain.gain.value = 0.05;
    fSrc.connect(fFilt); fFilt.connect(fallGain); fallGain.connect(master); fSrc.start();

    unlocked = true;
  };

  const playBell = () => {
    if (!ctx || muted) return;
    const now = ctx.currentTime;
    for (const [freq, amp, dec] of [[220, 0.09, 5.2], [442, 0.04, 3.8], [663, 0.02, 2.4]]) {
      const o = ctx.createOscillator(), g = ctx.createGain();
      o.type = 'sine'; o.frequency.setValueAtTime(freq, now);
      g.gain.setValueAtTime(0.0001, now);
      g.gain.exponentialRampToValueAtTime(amp, now + 0.03);
      g.gain.exponentialRampToValueAtTime(0.0001, now + dec);
      o.connect(g); g.connect(master); o.start(now); o.stop(now + dec + 0.1);
    }
  };

  const playPeafowl = () => {
    if (!ctx || muted) return;
    const now = ctx.currentTime;
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.type = 'triangle';
    o.frequency.setValueAtTime(1180, now);
    o.frequency.exponentialRampToValueAtTime(640, now + 0.62);
    g.gain.setValueAtTime(0.0001, now);
    g.gain.linearRampToValueAtTime(0.045, now + 0.08);
    g.gain.exponentialRampToValueAtTime(0.0001, now + 0.72);
    o.connect(g); g.connect(master); o.start(now); o.stop(now + 0.75);
  };

  const playFrog = () => {
    if (!ctx || muted) return;
    const now = ctx.currentTime;
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.type = 'sawtooth';
    const bp = ctx.createBiquadFilter(); bp.type = 'bandpass'; bp.frequency.value = 185 + Math.random() * 55; bp.Q.value = 4.0;
    o.frequency.setValueAtTime(92, now); o.frequency.linearRampToValueAtTime(118, now + 0.14);
    g.gain.setValueAtTime(0.0001, now); g.gain.linearRampToValueAtTime(0.06, now + 0.03); g.gain.exponentialRampToValueAtTime(0.0001, now + 0.22);
    o.connect(bp); bp.connect(g); g.connect(master); o.start(now); o.stop(now + 0.24);
  };

  const playCricket = () => {
    if (!ctx || muted) return;
    const now = ctx.currentTime;
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.type = 'sine'; o.frequency.value = 4150 + Math.random() * 480;
    g.gain.setValueAtTime(0.0001, now);
    g.gain.linearRampToValueAtTime(0.011, now + 0.02);
    g.gain.exponentialRampToValueAtTime(0.0001, now + 0.11);
    o.connect(g); g.connect(master); o.start(now); o.stop(now + 0.12);
  };

  const toggleSound = () => {
    unlockAudio();
    if (ctx && ctx.state === 'suspended') ctx.resume();
    muted = !muted;
    if (master && ctx) master.gain.setTargetAtTime(muted ? 0.0 : 0.72, ctx.currentTime, 0.25);
    return !muted;
  };

  const update = (dt, t, camPos, stateKey, windVal, rainVal) => {
    uTime.value = t;
    uDay.value = (stateKey === 'A' || stateKey === 'B' || stateKey === 'C' || stateKey === 'E') ? 1.0 : 0.25;
    uNight.value = (stateKey === 'D' || stateKey === 'E' || stateKey === 'F' || stateKey === 'H') ? 1.0 : 0.2;
    if (!unlocked || muted || !ctx) return;

    // Proximity to Varunesh twin waterfalls & mill sluices
    const dVar = Math.hypot(camPos.x, camPos.z + 632);
    const dMill = Math.hypot(camPos.x - 88, camPos.z + 25);
    const nearFall = Math.max(0.0, 1.0 - Math.min(dVar / 360, dMill / 90));
    if (windGain) windGain.gain.setTargetAtTime(0.08 + windVal * 0.20, ctx.currentTime, 0.3);
    if (fallGain) fallGain.gain.setTargetAtTime(0.03 + nearFall * 0.24 + rainVal * 0.14, ctx.currentTime, 0.3);

    nextBell -= dt; if (nextBell <= 0) { playBell(); nextBell = 14 + Math.random() * 14; }
    nextPeafowl -= dt; if (nextPeafowl <= 0) { if (uDay.value > 0.5) playPeafowl(); nextPeafowl = 18 + Math.random() * 20; }
    nextFrog -= dt; if (nextFrog <= 0) { if (rainVal > 0.1 || stateKey === 'E') playFrog(); nextFrog = 1.6 + Math.random() * 3.8; }
    nextCricket -= dt; if (nextCricket <= 0) { if (uNight.value > 0.5) playCricket(); nextCricket = 0.25 + Math.random() * 0.55; }
  };

  return { update, toggleSound, isSoundOn: () => !muted };
}
