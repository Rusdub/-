/* Световые эффекты студии: объёмный луч, пылинки, сияние лампы.
   Луч честный: для каждой точки воздуха ищем, куда на стене попадает луч лампы через неё, и берём там темноту из
   того же расчёта, что и тень слова. Поэтому между деревом и стеной видны настоящие тёмные лучи в форме слова. */
import * as THREE from 'three';

const COMMON = `
uniform vec3 uL; uniform vec4 uRect; uniform vec4 uMapR; uniform sampler2D uMap;
uniform float uSc, uSr, uShade, uT;
float cone(vec2 w) { vec2 c = (uRect.xy + uRect.zw) * .5, h = (uRect.zw - uRect.xy) * .5; return 1. - smoothstep(.5, 1., length((w - c) / h)); }
float block(vec2 w, float f) {
  vec2 uv = vec2((w.x - uMapR.x) / uMapR.z, 1. - (uMapR.y - w.y) / uMapR.w);
  if (uv.x < 0. || uv.x > 1. || uv.y < 0. || uv.y > 1.) return 0.;
  return texture2D(uMap, uv).a * smoothstep(uSc - uSr, uSc + uSr, f) * uShade;
}`;

const BEAM_V = 'varying vec3 vW; void main() { vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }';
const BEAM_F = `
precision highp float;
varying vec3 vW; uniform float uI, uFront; uniform vec3 uCol;
${COMMON}
void main() {
  vec3 ro = cameraPosition, rd = normalize(vW - ro); float t0 = 0., t1 = length(vW - ro);
  vec3 a = vec3(uRect.xy, 0.) - uL, b = vec3(uRect.zy, 0.) - uL, c = vec3(uRect.zw, 0.) - uL, d = vec3(uRect.xw, 0.) - uL, m = a + b + c + d;
  for (int i = 0; i < 4; i++) {
    vec3 n = i == 0 ? cross(a, b) : i == 1 ? cross(b, c) : i == 2 ? cross(c, d) : cross(d, a);
    if (dot(n, m) < 0.) n = -n;
    float p = dot(ro - uL, n), q = dot(rd, n);
    if (p < 0.) { if (q <= 0.) discard; t0 = max(t0, -p / q); }
  }
  if (uFront > .5) { float z = uL.z * (1. - uSc), tz = (z - ro.z) / rd.z; if (tz <= 0.) discard; t1 = min(t1, tz); }   // воздух перед моделью
  if (t1 <= t0) discard;
  float dt = (t1 - t0) / float(STEPS), j = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))), sum = 0.;
  for (int i = 0; i < STEPS; i++) {
    vec3 P = ro + rd * (t0 + dt * (float(i) + j)); float f = (uL.z - P.z) / uL.z; if (f < .015) continue;
    vec2 w = uL.xy + (P.xy - uL.xy) / f;
    float smoke = .8 + .2 * sin(P.x * .034 + uT * .22 + sin(P.y * .044 - uT * .16) * 1.7) * sin(P.y * .029 + P.z * .024 + uT * .13);
    sum += cone(w) * (1. - block(w, f)) * smoke / (.12 + f * f * 1.6);
  }
  float g = 1. - exp(-sum * dt / uL.z * uI);
  gl_FragColor = vec4(uCol * g * .62, 1.);
}`;

const DUST_V = `
attribute vec4 seed; varying float vA; uniform float uPx, uI;
${COMMON}
void main() {
  vec2 h = seed.xy + .06 * vec2(sin(uT * .11 + seed.w * 40.), cos(uT * .09 + seed.w * 61.)) + vec2(0., .03 * sin(uT * .05 + seed.w * 17.));
  float f = clamp(seed.z + .03 * sin(uT * .07 + seed.w * 90.), .08, .98);
  vec2 w = mix(uRect.xy, uRect.zw, clamp(h, 0., 1.));
  vec3 P = vec3(uL.xy + (w - uL.xy) * f, uL.z * (1. - f));
  vA = cone(w) * (1. - block(w, f)) * (.35 + .65 * pow(.5 + .5 * sin(uT * (.4 + seed.w) + seed.w * 50.), 2.)) * min(1., uI) / (.55 + f);
  vec4 mv = viewMatrix * vec4(P, 1.); gl_Position = projectionMatrix * mv; gl_PointSize = clamp(uPx * (1.1 + 1.8 * seed.w) / -mv.z, 1., 9.);
}`;
const DUST_F = 'precision mediump float; varying float vA; uniform vec3 uCol; void main() { float r = length(gl_PointCoord - .5); gl_FragColor = vec4(uCol * vA * smoothstep(.5, .05, r), 1.); }';

export class LightFx {
  constructor(scene, map) {
    this.u = {
      uL: { value: new THREE.Vector3(0, 80, 700) }, uRect: { value: new THREE.Vector4(-1, 0, 1, 1) }, uMapR: { value: new THREE.Vector4(0, 0, 1, 1) }, uMap: { value: map },
      uSc: { value: 0.5 }, uSr: { value: 0.05 }, uShade: { value: 1 }, uT: { value: 0 }, uI: { value: 0.6 }, uCol: { value: new THREE.Color(1, 0.74, 0.42) }, uPx: { value: 900 },
    };
    const mk = (front) => new THREE.ShaderMaterial({ defines: { STEPS: 26 }, uniforms: { ...this.u, uFront: { value: front } }, vertexShader: BEAM_V, fragmentShader: BEAM_F, side: THREE.FrontSide, transparent: true, depthWrite: false, depthFunc: front ? THREE.GreaterDepth : THREE.LessEqualDepth, blending: THREE.AdditiveBlending, toneMapped: false });
    this.geo = new THREE.BufferGeometry(); this.geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(15), 3)); this.geo.setIndex([0, 1, 2, 0, 2, 3, 4, 1, 0, 4, 2, 1, 4, 3, 2, 4, 0, 3]);
    this.beams = [new THREE.Mesh(this.geo, mk(0)), new THREE.Mesh(this.geo, mk(1))];
    const n = 320, seed = new Float32Array(4 * n), dg = new THREE.BufferGeometry(); let q = 1234567; const rnd = () => (q = (q * 16807) % 2147483647) / 2147483647;
    for (let i = 0; i < 4 * n; i++) seed[i] = rnd();
    dg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(3 * n), 3)); dg.setAttribute('seed', new THREE.BufferAttribute(seed, 4));
    this.dust = new THREE.Points(dg, new THREE.ShaderMaterial({ uniforms: this.u, vertexShader: DUST_V, fragmentShader: DUST_F, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false }));
    for (const m of [...this.beams, this.dust]) { m.frustumCulled = false; m.renderOrder = 5; m.raycast = () => {}; scene.add(m); }
    // сияние лампы: мягкое пятно вместо твёрдого шара
    const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 0, 64, 64, 64);
    g.addColorStop(0, 'rgba(255,240,205,1)'); g.addColorStop(0.12, 'rgba(255,205,130,.75)'); g.addColorStop(0.4, 'rgba(255,150,60,.2)'); g.addColorStop(1, 'rgba(255,120,30,0)'); x.fillStyle = g; x.fillRect(0, 0, 128, 128);
    this.glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(c), blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, toneMapped: false }));
    this.glow.raycast = () => {}; this.glow.renderOrder = 6; scene.add(this.glow);
    this.power = 1; this.pulse = 0; this.type = 'soft';
  }
  /** rect — прямоугольник света на стене; sc — доля пути луча, где стоит модель; sr — её полутолщина */
  set(L, rect, mapR, sc, sr) {
    const u = this.u; u.uL.value.set(L.x, L.y, L.z); u.uRect.value.set(...rect); if (mapR) u.uMapR.value.set(...mapR); u.uSc.value = sc; u.uSr.value = Math.max(0.01, sr);
    const [a, b, c, d] = rect, p = this.geo.attributes.position; p.array.set([a, b, 1, c, b, 1, c, d, 1, a, d, 1, L.x, L.y, L.z - 3]); p.needsUpdate = true;
    this.glow.position.set(L.x, L.y, L.z);
  }
  setMap(t) { this.u.uMap.value = t; }
  steps(n) { for (const b of this.beams) { b.material.defines.STEPS = n; b.material.needsUpdate = true; } }
  tick(t, h) {
    this.pulse *= 0.96; const u = this.u, k = this.power * (1 + this.pulse), type = { point: 0.55, soft: 0.7, spot: 1.3 }[this.type] || 0.7;
    u.uT.value = t; u.uI.value = type * k * (this.dim ?? 1); u.uPx.value = h * 1.5 * (this.sc || 1) * 1.6; const s = 150 * (this.sc || 1) * 1.5 * (0.55 + 0.45 * k); this.glow.scale.set(s, s, 1); this.glow.material.opacity = Math.min(1, k);
  }
}
