/* РОСТ ИЗ СВЕТА. Рисуется в реальном времени, готовых роликов нет.
   Пока отбор ищет модель, в воздухе светится само слово — из искр. Нашлась — искры слетаются в неё: сперва стебли, потом листья,
   потом раскрываются цветы. Нашлась лучше — перелетают в новую. Цели берутся с поверхности настоящей модели, поэтому растёт
   ровно то, что потом печатается. */
import * as THREE from 'three';

const V = `
attribute vec3 p0; attribute vec3 p1; attribute vec3 c1; attribute vec4 q;
uniform float uK, uT, uPx, uAmp, uAll; uniform vec3 uC0; varying vec3 vC; varying float vA;
vec3 flow(vec3 p, float t) { return .5 * vec3(sin(p.y * .045 + t * .9) + cos(p.z * .06 - t * .7), sin(p.z * .05 + t * .6) + cos(p.x * .04 + t * .8), sin(p.x * .05 - t * .75) + cos(p.y * .055 + t * .5)); }
void main() {
  float t = clamp((uK - q.x * .8) / .2, 0., 1.), e = t * t * (3. - 2. * t), air = sin(3.14159 * e), tw = .55 + .45 * sin(uT * (1.6 + 3. * q.y) + q.w * 40.);
  vec3 P = mix(p0, p1, e); P += flow(P + q.y * 70., uT + q.w * 6.) * (uAmp * air * (.4 + q.w) + 1.1 * (1. - e));
  vA = (mix(.5 * tw, 1., air) - .3 * step(.999, t) * tw) * uAll;
  vC = mix(uC0, c1, smoothstep(.05, .8, e)) * (1. + 1.3 * air);
  vec4 mv = viewMatrix * vec4(P, 1.); gl_Position = projectionMatrix * mv; gl_PointSize = clamp(uPx * (.45 + q.z) * (1. + .9 * air) / -mv.z, 1., 8.);
}`;
const F = 'precision mediump float; varying vec3 vC; varying float vA; void main() { float r = length(gl_PointCoord - .5); gl_FragColor = vec4(vC * vA * smoothstep(.5, .04, r), 1.); }';
const ease = (t) => t * t * (3 - 2 * t);

export class Growth {
  constructor(scene, n = 18000) {
    this.n = n; const g = this.geo = new THREE.BufferGeometry(), A = (k) => new THREE.BufferAttribute(new Float32Array(n * k), k); g.setAttribute('position', A(3)); for (const [k, s] of [['p0', 3], ['p1', 3], ['c1', 3], ['q', 4]]) g.setAttribute(k, A(s));
    for (let i = 0; i < n; i++) g.attributes.q.setXYZW(i, 0, Math.random(), Math.random() ** 2, Math.random());
    this.u = { uK: { value: 0 }, uT: { value: 0 }, uPx: { value: 900 }, uAmp: { value: 16 }, uAll: { value: 0 }, uC0: { value: new THREE.Color(1, 0.72, 0.36) } };
    this.pts = new THREE.Points(g, new THREE.ShaderMaterial({ uniforms: this.u, vertexShader: V, fragmentShader: F, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false }));
    this.pts.frustumCulled = false; this.pts.renderOrder = 7; this.pts.raycast = () => {}; this.pts.visible = false; scene.add(this.pts); this.fade = 0; this.fresh = true;
  }
  get on() { return this.pts.visible; }
  /** откуда лететь: где искра сейчас */
  from() {
    const a = this.geo.attributes, p = a.p0.array, r = a.p1.array, q = a.q.array, K = this.u.uK.value;
    for (let i = 0; i < this.n; i++) { const e = ease(Math.min(1, Math.max(0, (K - q[4 * i] * 0.8) / 0.2))); for (let k = 3 * i; k < 3 * i + 3; k++) p[k] += (r[k] - p[k]) * e; }
    a.p0.needsUpdate = true;
  }
  /** T — цели из sample(): { p, c, b }; from — функция (i) → точка, если лететь неоткуда */
  to(T, { amp = 16, from = null } = {}) {
    const a = this.geo.attributes, n = this.n, m = T.p.length / 3; if (!m) return;
    if (this.fresh || from) { for (let i = 0; i < n; i++) { const s = from ? from(i, T) : [T.p[3 * (i % m)], T.p[3 * (i % m) + 1], T.p[3 * (i % m) + 2]]; a.p0.array.set(s, 3 * i); } a.p0.needsUpdate = true; this.fresh = false; } else this.from();
    for (let i = 0; i < n; i++) { const j = i % m; for (let k = 0; k < 3; k++) { a.p1.array[3 * i + k] = T.p[3 * j + k]; a.c1.array[3 * i + k] = T.c[3 * j + k]; } a.q.array[4 * i] = T.b[j]; }
    a.p1.needsUpdate = a.c1.needsUpdate = a.q.needsUpdate = true; this.u.uK.value = 0; this.u.uAmp.value = amp; this.u.uAll.value = 1; this.fade = 0; this.pts.visible = true;
  }
  set k(v) { this.u.uK.value = v; }
  /** искры гаснут — остаётся сама вещь */
  out(ms = 1300) { if (this.pts.visible) this.fade = ms; }
  tick(now, dt, h) { if (!this.pts.visible) return; this.u.uT.value = now / 1000; this.u.uPx.value = h * 2.1; if (this.fade) { this.u.uAll.value -= dt / this.fade; if (this.u.uAll.value <= 0) { this.pts.visible = false; this.fade = 0; this.fresh = true; } } }
}

/** цели на поверхности: parts — [{ soup, birth?, hex, share? }]; искр на часть — по площади, мелкому (цветам) — больше */
export function sample(parts, n) {
  const areas = parts.map(({ soup: S, share = 1 }) => { const A = new Float32Array(S.length / 9); let s = 0; for (let i = 0, j = 0; j < S.length; i++, j += 9) { const ux = S[j + 3] - S[j], uy = S[j + 4] - S[j + 1], uz = S[j + 5] - S[j + 2], vx = S[j + 6] - S[j], vy = S[j + 7] - S[j + 1], vz = S[j + 8] - S[j + 2]; s += Math.sqrt((uy * vz - uz * vy) ** 2 + (uz * vx - ux * vz) ** 2 + (ux * vy - uy * vx) ** 2) * share; A[i] = s; } return A; });
  const total = areas.reduce((a, A) => a + (A[A.length - 1] || 0), 0), p = [], c = [], b = [], col = new THREE.Color(); if (!total) return { p, c, b };
  parts.forEach((q, k) => {
    const A = areas[k], S = q.soup, all = A[A.length - 1] || 0, m = Math.round(n * all / total); col.set(q.hex); const top = Math.max(col.r, col.g, col.b), g = 0.75 / Math.max(0.2, top), w = top < 0.2 ? 0.16 : 0.03; let t = 0;
    for (let i = 0; i < m; i++) {
      const at = (i + Math.random()) / m * all; while (t < A.length - 1 && A[t] < at) t++;
      let u = Math.random(), v = Math.random(); if (u + v > 1) { u = 1 - u; v = 1 - v; } const j = 9 * t; for (let x = 0; x < 3; x++) p.push(S[j + x] + (S[j + 3 + x] - S[j + x]) * u + (S[j + 6 + x] - S[j + x]) * v);
      c.push(col.r * g + w, col.g * g + w * 0.8, col.b * g + w * 0.5); b.push(Math.min(1, q.birth ? q.birth[3 * t] : q.at || 0));
    }
  });
  const o = Array.from({ length: b.length }, (_, i) => i); for (let i = o.length - 1; i > 0; i--) { const j = (Math.random() * (i + 1)) | 0, x = o[i]; o[i] = o[j]; o[j] = x; }     // вперемешку: перелёт — отовсюду
  const P = new Float32Array(p.length), C = new Float32Array(p.length), Q = new Float32Array(b.length); o.forEach((j, i) => { for (let x = 0; x < 3; x++) { P[3 * i + x] = p[3 * j + x]; C[3 * i + x] = c[3 * j + x]; } Q[i] = b[j]; }); return { p: P, c: C, b: Q };
}

/** Лепестки: срываются с кроны, кружат в луче и ложатся на землю */
export class Petals {
  constructor(scene, n = 34) {
    const g = new THREE.PlaneGeometry(5.6, 3.8, 4, 2), P = g.attributes.position; for (let i = 0; i < P.count; i++) { const x = P.getX(i) / 2.8, y = P.getY(i) / 1.9; P.setXYZ(i, P.getX(i), P.getY(i) * (1 - 0.55 * x * x), 0.9 * x * x + 0.5 * y * y); } g.computeVertexNormals();
    this.m = new THREE.InstancedMesh(g, new THREE.MeshStandardMaterial({ side: THREE.DoubleSide, roughness: 0.55 }), n); this.m.frustumCulled = false; this.m.raycast = () => {}; this.m.visible = false; this.m.receiveShadow = true; scene.add(this.m); this.n = n; this.L = []; this.o = new THREE.Object3D();
  }
  /** at — точки кроны, hex — цвет, floor — высота земли */
  set(at, hex) { this.at = at; this.m.material.color.set(hex); this.L = Array.from({ length: this.n }, (_, i) => this.born(i * 420 + Math.random() * 900)); this.m.visible = at.length > 0; }
  born(wait) { const n = this.at.length / 3, i = 3 * ((Math.random() * n) | 0); return { x: this.at[i], y: this.at[i + 1], z: this.at[i + 2], wait, r: [Math.random() * 6, Math.random() * 6, Math.random() * 6], s: 0.75 + Math.random() * 0.5, v: 0.018 + Math.random() * 0.014, f: Math.random() * 9, rest: 0 }; }
  stop() { this.m.visible = false; }
  tick(now, dt) {
    if (!this.m.visible) return; const o = this.o, t = now / 1000;
    this.L.forEach((p, i) => {
      let s = p.s; if (p.wait > 0) { p.wait -= dt; s = 0; } else if (p.y > 3.4) { p.y -= p.v * dt; p.x += Math.sin(t * 1.1 + p.f) * 0.012 * dt; p.z += (Math.cos(t * 0.9 + p.f * 1.7) * 0.01 + 0.004) * dt; p.r[0] += 0.0011 * dt; p.r[1] += 0.0007 * dt; p.r[2] += 0.0009 * dt; }
      else { p.y = 3.4; p.r[0] = -Math.PI / 2; p.r[1] = 0; p.rest += dt; if (p.rest > 6000) s *= Math.max(0, 1 - (p.rest - 6000) / 900); if (p.rest > 6900) this.L[i] = this.born(400 + Math.random() * 2500); }
      o.position.set(p.x, p.y, p.z); o.rotation.set(...p.r); o.scale.setScalar(Math.max(0.0001, s)); o.updateMatrix(); this.m.setMatrixAt(i, o.matrix);
    });
    this.m.instanceMatrix.needsUpdate = true;
  }
}
