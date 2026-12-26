/* Сцена «Тень Имени»: тёмный стол, модель на подставке, лампа, стена с тенью.
   Тень на стене — НЕ теневая карта three.js, а растр из того же расчёта, что и процент совпадения:
   каждая грань модели спроецирована из точки лампы (см. engine/raster.js). Единицы — мм. */
import * as THREE from 'three';
import { LightFx } from './fx.js';
import { blurBox } from './engine/raster.js';
import { spoolHex, spoolKind } from './colors.js';

export class Stage3D {
  constructor(canvas) {
    this.canvas = canvas;
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
    this.renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x0b0d0a);
    this.camera = new THREE.PerspectiveCamera(38, 1, 5, 20000);
    // свободная камера вокруг точки t: азимут, наклон, расстояние + инерция и плавные перелёты между видами
    this.cam = { t: new THREE.Vector3(0, 200, 300), r: 1200, az: 0.6, pol: 1.45, va: 0, vp: 0, fov: 38 }; this.fly = null; this.view3 = null;
    this.pad = { top: 120, bottom: 90, left: 0, right: 0 }; this.busyT = 0;
    this.renderer.shadowMap.enabled = true; this.renderer.shadowMap.type = THREE.PCFShadowMap; this.renderer.shadowMap.autoUpdate = false;
    this.renderer.localClippingEnabled = true;
    // свет — только от лампы (без ambient): точечный/мягкий — PointLight, направленный — узкий SpotLight
    this.lampLight = new THREE.PointLight(0xffdcae, 1, 0, 2); this.scene.add(this.lampLight);
    this.spot = new THREE.SpotLight(0xffe2b8, 1, 0, 0.42, 0.45, 2); this.scene.add(this.spot, this.spot.target); this.spot.visible = false;
    for (const l of [this.lampLight, this.spot]) { l.castShadow = true; l.shadow.mapSize.set(1024, 1024); l.shadow.camera.near = 25; l.shadow.camera.far = 3500; l.shadow.normalBias = 1.6; l.shadow.bias = -0.0006; l.shadow.radius = 3; l.shadow.intensity = 0.72; }
    // свет, отражённый от освещённой стены: идёт от стены в комнату, саму стену не засвечивает (не общий фон)
    this.bounce = new THREE.DirectionalLight(0xffcf98, 0.5); this.bounce.position.set(0, 0.25, -1); this.scene.add(this.bounce);
    this.work = new THREE.DirectionalLight(0xffe2bd, 0); this.work.position.set(0.2, 1, 0.3); this.scene.add(this.work);   // рабочий свет сверху — только в «Схеме»
    // стол и стена
    // нейтральный студийный куб: серые стены, тёмный пол (размер подгоняется под сцену в setModel)
    const grey = new THREE.MeshStandardMaterial({ color: 0xb4b0a8, roughness: 0.95 }), floorM = new THREE.MeshStandardMaterial({ color: 0x25211d, roughness: 0.6, metalness: 0 });
    this.cube = {
      back: new THREE.Mesh(new THREE.PlaneGeometry(1, 1), grey),
      left: new THREE.Mesh(new THREE.PlaneGeometry(1, 1), grey), right: new THREE.Mesh(new THREE.PlaneGeometry(1, 1), grey),
      ceil: new THREE.Mesh(new THREE.PlaneGeometry(1, 1), grey), floor: new THREE.Mesh(new THREE.PlaneGeometry(1, 1), floorM),
    };
    this.cube.left.rotation.y = Math.PI / 2; this.cube.right.rotation.y = -Math.PI / 2;
    this.cube.ceil.rotation.x = Math.PI / 2; this.cube.floor.rotation.x = -Math.PI / 2;
    for (const m of Object.values(this.cube)) this.scene.add(m);
    for (const k of ['left', 'right', 'floor']) this.cube[k].receiveShadow = true;   // на задней стене тень — из точного расчёта
    this.table = this.cube.floor; this.wallBack = this.cube.back;
    this.wallTex = new THREE.CanvasTexture(document.createElement('canvas'));
    this.wallTex.colorSpace = THREE.SRGBColorSpace;
    this.wallMat = new THREE.MeshBasicMaterial({ map: this.wallTex, transparent: true, depthWrite: false });   // тень — тёмный слой поверх освещённой стены
    this.wall = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), this.wallMat); this.wall.position.z = 0.5; this.scene.add(this.wall);
    this.fx = new LightFx(this.scene, this.wallTex);
    // лампа на ОСНОВАНИИ: диск на полу + стойка (растёт по высоте) + фонарь-головка в точке света
    this.lamp = new THREE.Group();
    const metal = new THREE.MeshStandardMaterial({ color: 0x5a4632, metalness: 0.7, roughness: 0.35 });
    this.lampBase = new THREE.Mesh(new THREE.CylinderGeometry(30, 36, 10, 32), metal); this.lampBase.position.y = 5;
    this.lampBase.userData.part = 'base';
    this.pole = new THREE.Mesh(new THREE.CylinderGeometry(4, 5, 1, 12), metal); this.pole.userData.part = 'base';
    this.head = new THREE.Group();
    const cage = new THREE.Mesh(new THREE.CylinderGeometry(13, 13, 30, 8, 1, true), new THREE.MeshStandardMaterial({ color: 0x3a2c1f, metalness: 0.6, roughness: 0.4, wireframe: true }));
    const cap = new THREE.Mesh(new THREE.CylinderGeometry(15, 15, 4, 16), metal); cap.position.y = -17;
    const roof = new THREE.Mesh(new THREE.ConeGeometry(16, 14, 8), metal); roof.position.y = 22;
    this.glow = new THREE.Mesh(new THREE.SphereGeometry(7, 20, 14), new THREE.MeshBasicMaterial({ color: 0xffd38a }));
    for (const m of [cage, cap, roof, this.glow]) m.userData.part = 'head';
    this.head.add(cage, cap, roof, this.glow);
    this.lamp.add(this.lampBase, this.pole, this.head);
    this.scene.add(this.lamp);
    this.fp = null;                                                   // вид от первого лица: { yaw, pitch }
    // модель: pivot — ось подставки (поворот и сдвиг по столу)
    this.pivot = new THREE.Group(); this.scene.add(this.pivot);
    this.inner = new THREE.Group(); this.pivot.add(this.inner);
    this.dio = new THREE.Group(); this.lan = new THREE.Group(); this.lan.visible = false; this.scene.add(this.dio, this.lan);      // мини-макет стоит вместе с деревом, но с ним не вращается; lan — фонарь на столе принтера
    this.dioWall = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false })); this.dioWall.position.z = 0.4; this.dioWall.visible = false; this.scene.add(this.dioWall);
    this.grow = { value: 1 };
    const patch = (m) => { m.onBeforeCompile = (sh) => { sh.uniforms.uGrow = this.grow; sh.vertexShader = 'attribute float birth;\nvarying float vBirth;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvBirth = birth;'); sh.fragmentShader = 'uniform float uGrow;\nvarying float vBirth;\n' + sh.fragmentShader.replace('void main() {', 'void main() {\nif (vBirth > uGrow) discard;'); }; return m; };
    this.distMat = patch(new THREE.MeshDistanceMaterial());
    this.mats = {}; for (const i of [0, 1, 2, 3]) for (const k of ['b', 'l']) this.mats[k + i] = patch(new THREE.MeshStandardMaterial({ color: 0x8a5a33, side: k === 'l' ? THREE.DoubleSide : THREE.FrontSide }));   // по катушке в каждом сопле
    this.mats.b9 = patch(new THREE.MeshStandardMaterial({ color: 0x35c4ff, emissive: 0x0b6f9c, roughness: 0.6, transparent: true, opacity: 0.92, depthTest: false }));   // съёмные опоры: видны сквозь листья, чтобы не искать
    this.makeGizmo();
    this.bright = 1;
    this.ray = new THREE.Raycaster(); this.ndc = new THREE.Vector2();
    this.ro = new ResizeObserver(() => this.resize()); this.ro.observe(canvas);
    this.alive = true;
    let prev = 0, slow = 0, n = 0;
    const loop = (now) => {
      if (!this.alive) return; requestAnimationFrame(loop);
      const active = this.fly || this.pts || now - this.busyT < 900 || Math.abs(this.cam.va) + Math.abs(this.cam.vp) > 1e-4;
      if (!active && now - prev < 30) return;                         // в покое — 30 кадров/с, бережём батарею
      const dt = Math.min(100, now - prev); prev = now;
      if (active && dt < 95) { slow = slow * 0.95 + dt * 0.05; if (++n > 50 && slow > 30) this.lighter(), n = 0; }
      this.stepCam(now); this.fx.dim = this.view3 === 'lamp' && this.fp ? 0.3 : 1; this.fx.tick(now / 1000, this.canvas.height); this.stepGizmo(now);
      if (this.dioT) { const k = Math.min(1, (now - this.dioT) / 900), e = 1 - (1 - k) ** 3; this.dio.scale.y = this.pivot.scale.y * Math.max(0.01, e); this.dioWall.material.opacity = e; this.shadows(); if (k >= 1) this.dioT = 0; }
      if (this.shadeT) { const k = Math.min(1, (now - this.shadeT) / 1100), e = k * k * (3 - 2 * k); this.wallMat.opacity = e; this.fx.u.uShade.value = e; if (k >= 1) this.shadeT = 0; }
      this.renderer.render(this.scene, this.camera); this.onFrame?.();
    };
    requestAnimationFrame(loop);
  }
  /** слабый телефон — меньше шагов луча, затем ниже чёткость */
  lighter() { this.q = (this.q || 0) + 1; if (this.q === 1) this.fx.steps(14); else if (this.q === 2) { this.renderer.setPixelRatio(1.25); this.resize(); } else if (this.q === 3) { this.fx.beams[1].visible = false; this.renderer.setPixelRatio(1); this.resize(); } }
  wake() { this.busyT = performance.now(); }
  shadows() { this.renderer.shadowMap.needsUpdate = true; this.wake(); }
  /** тень проступает на стене и в луче постепенно */
  reveal() { this.wallMat.opacity = 0; this.fx.u.uShade.value = 0; this.shadeT = performance.now(); this.fx.pulse = 0.7; }

  // ── камера
  applyCam() {
    const c = this.cam; c.pol = Math.max(0.03, Math.min(1.56, c.pol)); c.r = Math.max(90, Math.min(5000, c.r));
    this.camera.position.set(c.t.x + c.r * Math.sin(c.pol) * Math.sin(c.az), c.t.y + c.r * Math.cos(c.pol), c.t.z + c.r * Math.sin(c.pol) * Math.cos(c.az));
    if (this.camera.position.y < 6) this.camera.position.y = 6;
    if (this.camera.fov !== c.fov) { this.camera.fov = c.fov; this.camera.updateProjectionMatrix(); }
    this.camera.lookAt(c.t);
  }
  stepCam(now) {
    const c = this.cam;
    if (this.fly) {
      const f = this.fly, k = Math.min(1, (now - f.t0) / f.ms), e = k < 0.5 ? 4 * k * k * k : 1 - (-2 * k + 2) ** 3 / 2;
      for (const q of ['az', 'pol', 'r', 'fov']) c[q] = f.a[q] + (f.b[q] - f.a[q]) * e; c.t.lerpVectors(f.a.t, f.b.t, e);
      if (k >= 1) { this.fly = null; f.done?.(); }
    } else if (!this.pts && !this.fp) { c.az += c.va; c.pol += c.vp; c.va *= 0.92; c.vp *= 0.92; }
    if (!this.fp) this.applyCam();
  }
  flyTo(b, ms = 900) {
    if (this.fp) this.setFirstPerson(false);
    const c = this.cam; b = { fov: 38, ...b }; c.va = c.vp = 0; c.az = ((c.az + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
    while (b.az - c.az > Math.PI) b.az -= 2 * Math.PI; while (b.az - c.az < -Math.PI) b.az += 2 * Math.PI;
    if (!ms) { Object.assign(c, b, { t: b.t.clone() }); this.fly = null; this.applyCam(); return Promise.resolve(); }
    return new Promise(done => { this.fly = { t0: performance.now(), ms, a: { ...c, t: c.t.clone() }, b, done }; });
  }
  orbit(dx, dy) { const c = this.cam; this.fly = null; this.view3 = null; c.va = -dx * 0.0065; c.vp = -dy * 0.0065; c.az += c.va; c.pol += c.vp; }
  pan(dx, dy) {
    if (this.fp) return; const c = this.cam, k = 2 * c.r * Math.tan(c.fov * Math.PI / 360) / Math.max(1, this.canvas.clientHeight), e = this.camera.matrixWorld.elements; this.fly = null; this.view3 = null;
    for (const [i, a] of ['x', 'y', 'z'].entries()) c.t[a] += (-dx * e[i] + dy * e[4 + i]) * k; c.t.y = Math.max(0, c.t.y);
  }
  twist(a) { if (!this.fp) { this.cam.az += a; this.view3 = null; } }
  /** вид, в который вошли все точки keys, с учётом закрытых панелями краёв экрана */
  fit(keys, az, el, pl = 12, pr = 12) {
    const w = this.canvas.clientWidth || 400, h = this.canvas.clientHeight || 800, cm = new THREE.PerspectiveCamera(38, w / h, 5, 20000);
    const yt = 1 - 2 * this.pad.top / h, yb = -1 + 2 * this.pad.bottom / h, xl = -1 + 2 * pl / w, xr = 1 - 2 * pr / w, t = new THREE.Vector3(), dir = new THREE.Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el)); let r = 1200;
    for (const k of keys) t.addScaledVector(k, 1 / keys.length);
    for (let it = 0; it < 30; it++) {
      cm.position.copy(t).addScaledVector(dir, r); cm.lookAt(t); cm.updateMatrixWorld(true);
      let x0 = 9, x1 = -9, y0 = 9, y1 = -9; for (const k of keys) { const q = k.clone().project(cm); x0 = Math.min(x0, q.x); x1 = Math.max(x1, q.x); y0 = Math.min(y0, q.y); y1 = Math.max(y1, q.y); }
      const f = r * Math.tan(19 * Math.PI / 180), e = cm.matrixWorld.elements;
      t.addScaledVector(new THREE.Vector3(e[0], e[1], e[2]), ((x0 + x1) / 2 - (xl + xr) / 2) * f * cm.aspect * 0.8).addScaledVector(new THREE.Vector3(e[4], e[5], e[6]), ((y0 + y1) / 2 - (yt + yb) / 2) * f * 0.8);
      r = Math.max(110, r * (0.4 + 0.6 * Math.max((x1 - x0) / (xr - xl), (y1 - y0) / (yt - yb))));
    }
    return { t, r, az, pol: Math.PI / 2 - el, fov: 38 };
  }
  /** готовые виды: scene, front (тень), top, left, right, back, model */
  setView(name, ms = 900) {
    if (!this.view) return; if (this.fp) this.setFirstPerson(false);
    const v = this.view, L = this.lampPos, cM = this.pivot.position, side = L.x >= cM.x ? 1 : -1, V = (...q) => new THREE.Vector3(...q);
    const u0 = v.u0 + v.W * v.px * 0.2, u1 = v.u0 + v.W * v.px * 0.8, top = this.Wb + v.v1 - v.H * v.px * 0.16, bb = new THREE.Box3().setFromObject(this.shown()); if (!this.item && this.dio.children.length && name !== 'front') bb.union(new THREE.Box3().setFromObject(this.dio));
    const word = [V(u0, top, 0), V(u1, top, 0)], lamp = [V(L.x + 40, 0, L.z), V(L.x - 40, 0, L.z), V(L.x, L.y + 45, L.z)], model = []; for (let i = 0; i < 8; i++) model.push(V(i & 1 ? bb.max.x : bb.min.x, i & 2 ? bb.max.y : 0, i & 4 ? bb.max.z : bb.min.z));
    const all = [...word, V(u0, 0, 0), ...lamp, ...model], a = Math.abs(Math.atan((L.x - (u0 + u1) / 2) / L.z));
    const b = {
      scene: () => this.fit(all, 0.6 * side, 0.13, 82, 14), top: () => this.fit([...all, V(L.x, 0, L.z + 60)], 0, 1.54, 84, 76),
      front: () => this.fit([...word, V(u0, this.Wb * 0.55, 0), V(u1, this.Wb * 0.55, 0)], a < 0.45 ? -0.5 * side : -0.12 * side, 0.03, 84, 64),
      left: () => this.fit(all, -Math.PI / 2, 0.1, 40, 40), right: () => this.fit(all, Math.PI / 2, 0.1, 40, 40), back: () => this.fit([...model, ...lamp], Math.PI - 0.35 * side, 0.06),
      model: () => this.fit(model, 0.55 * side, 0.16, 84, 72),
    }[name]?.();
    if (!b) return; this.view3 = name; return this.flyTo(b, ms);
  }
  resize() { const w = this.canvas.clientWidth, h = this.canvas.clientHeight; if (!w || !h) return; this.renderer.setSize(w, h, false); this.camera.aspect = w / h; this.camera.updateProjectionMatrix(); }
  setGrow(t) { this.grow.value = t; if (t >= 1 || (this.gn = (this.gn || 0) + 1) % 4 === 0) this.shadows(); else this.wake(); }
  /** пластик в соплах: сцена показывает настоящие цвета катушек */
  setSpools(slots) {
    slots.forEach((id, i) => { for (const k of ['b', 'l']) { const m = this.mats[k + i], kind = spoolKind(id); m.color.set(spoolHex(id)); m.metalness = kind === 'metal' ? 0.55 : 0.05; m.roughness = kind === 'metal' ? 0.34 : 0.46; const clear = kind === 'clear'; if (m.transparent !== clear) { m.transparent = clear; m.needsUpdate = true; } m.opacity = clear ? 0.45 : 1; } });
    this.wake();
  }
  /** части модели и их сопла; форма и тень от перекраски не меняются */
  setParts(parts) {
    for (const m of [...this.inner.children]) { this.inner.remove(m); m.geometry.dispose(); }
    this.supMesh = null;
    for (const p of parts) {
      const g = new THREE.BufferGeometry(), nV = p.soup.length / 3, kind = p.thin ? 'l' : 'b'; let mat = this.mats[kind + p.slot];
      g.setAttribute('position', new THREE.BufferAttribute(p.soup, 3));
      g.setAttribute('birth', new THREE.BufferAttribute(p.birth && p.birth.length === nV ? p.birth : new Float32Array(nV), 1));
      if (p.tri) {                        // цельная вещь в два цвета: треугольники собраны в две группы
        const I = new Uint32Array(p.idx.length); let k = 0; mat = [p.slot, p.trim].map(s => this.mats[kind + s]);
        [p.slot, p.trim].forEach((s, q) => { const from = k; for (let i = 0; i < p.tri.length; i++) if (p.tri[i] === s) { I[k++] = p.idx[3 * i]; I[k++] = p.idx[3 * i + 1]; I[k++] = p.idx[3 * i + 2]; } g.addGroup(from, k - from, q); });
        g.setIndex(new THREE.BufferAttribute(I, 1));
      } else if (p.idx) g.setIndex(new THREE.BufferAttribute(p.idx, 1));
      g.computeVertexNormals(); const m = new THREE.Mesh(g, mat); m.userData.model = true; m.castShadow = m.receiveShadow = true; m.customDistanceMaterial = this.distMat; this.inner.add(m);
      if (p.role === 'sup') { m.material = this.mats.b9; this.supMesh = m; m.renderOrder = 50; m.visible = !!this.showSup; }   // на экране голубые — видно, что снимать
    }
    this.shadows(); this.wake();
  }
  /** мини-макет: части по соплам, миллиметры сцены */
  setDio(parts) {
    for (const m of [...this.dio.children]) { this.dio.remove(m); m.geometry.dispose(); }
    for (const p of parts || []) this.dio.add(this.solid(p.soup, this.mats['b' + p.slot], -this.center.x, -this.center.z));
    if (!parts) this.setDioShade(null); this.poseDio(); this.shadows();
  }
  solid(soup, mat, x = 0, z = 0) {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(soup, 3)); g.setAttribute('birth', new THREE.BufferAttribute(new Float32Array(soup.length / 3), 1)); g.computeVertexNormals();
    const m = new THREE.Mesh(g, mat); m.castShadow = m.receiveShadow = true; m.customDistanceMaterial = this.distMat; m.position.set(x, 0, z); return m;
  }
  growDio() { this.dioT = performance.now(); }
  poseDio() { this.dio.position.copy(this.pivot.position); this.dio.scale.copy(this.pivot.scale); }
  /** собственная тень макета на стене — под словом */
  setDioShade(s) {
    this.shade = s; this.dioWall.visible = !!s && !this.item; if (!s) return; const cv = document.createElement('canvas'); cv.width = s.W; cv.height = s.H; const x = cv.getContext('2d'), im = x.createImageData(s.W, s.H);
    for (let i = 0; i < s.img.length; i++) { im.data[4 * i] = 14; im.data[4 * i + 1] = 12; im.data[4 * i + 2] = 10; im.data[4 * i + 3] = 205 * Math.min(1, s.img[i]); } x.putImageData(im, 0, 0);
    this.dioWall.material.map?.dispose(); this.dioWall.material.map = new THREE.CanvasTexture(cv); this.dioWall.material.needsUpdate = true; this.dioWall.scale.set(s.W * s.px, s.H * s.px, 1); this.dioWall.position.set(s.u0 + s.W * s.px / 2, s.v1 - s.H * s.px / 2, 0.4); this.wake();
  }
  /** фонарь в сцене — тот же, что печатается: L — части из engine/diorama.js, s — во сколько раз сцена крупнее печати */
  setLantern(L, s, hex) {
    for (const g of [this.lampBase, this.pole]) this.lamp.remove(g); for (const m of [...this.head.children]) if (m !== this.glow) this.head.remove(m);
    const mat = (c) => (this.lanM ||= {})[c] ||= new THREE.MeshStandardMaterial({ roughness: 0.5, metalness: 0.1 }), mk = (p, part, c = p.c) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p.soup, 3)); g.computeVertexNormals(); const m = new THREE.Mesh(g, mat(c)); m.userData.part = part; m.scale.setScalar(s); return m; };
    for (const c of ['case', 'trim']) mat(c).color.set(hex[c]);
    this.lampBase = new THREE.Group(); for (const p of L.base) this.lampBase.add(mk(p, 'base')); this.pole = mk({ soup: L.post }, 'base', 'case'); this.lamp.add(this.lampBase, this.pole);
    this.lanS = { s, y0: L.baseTop * s, dy: -L.headDy * s }; for (const p of L.head) { const m = mk(p, 'head'); m.position.y = L.headDy * s; this.head.add(m); } this.glow.scale.setScalar(0.62);
    const l = this.lampPos; if (l) this.setLamp(l.x, l.y, l.z);
  }
  /** на столе принтера видна только та вещь, которую печатают: tree, dio или lamp (null — вся сцена) */
  setItem(kind, parts = null, box = null) {
    this.item = kind; this.inner.visible = !kind || kind === 'tree'; this.dio.visible = !kind || kind === 'dio'; this.lan.visible = kind === 'lamp'; this.dioWall.visible = !!this.shade && !kind; this.wall.visible = !kind || kind === 'tree';
    for (const m of [...this.lan.children]) { this.lan.remove(m); m.geometry.dispose(); } const p = this.pivot.position;
    if (kind === 'lamp') { for (const q of parts) this.lan.add(this.solid(q.soup, this.mats['b' + q.slot], -box.cx, -box.cz)); this.lan.position.set(p.x, 0, p.z); this.lan.scale.setScalar(box.s); }
    this.itemC = kind === 'dio' ? { x: p.x + box.cx - this.center.x, z: p.z + box.cz - this.center.z } : { x: p.x, z: p.z }; this.itemR = box ? Math.max(box.x, box.z) * 0.5 * (box.s || 1) : null; this.shadows();
  }
  shown() { return this.item === 'dio' ? this.dio : this.item === 'lamp' ? this.lan : this.inner; }
  /** миниатюра макета: рисуется этим же рендером в углу холста и сразу копируется, на экран не попадает */
  thumb(parts, slots, w = 264, h = 208) {
    const r = this.renderer, sc = new THREE.Scene(), pr = r.getPixelRatio(), bb = new THREE.Box3(), geo = [], out = document.createElement('canvas'); sc.background = new THREE.Color(0x1b1d17); out.width = w; out.height = h;
    sc.add(new THREE.HemisphereLight(0xfff2dd, 0x4a4238, 2.3)); const sun = new THREE.DirectionalLight(0xffe0b0, 3.4); sun.position.set(1.1, 1.5, 1); sc.add(sun);
    for (const p of parts) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p.soup, 3)); g.computeVertexNormals(); g.computeBoundingBox(); if (!p.ground) bb.union(g.boundingBox); geo.push(g); sc.add(new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: spoolHex(slots[p.slot]), roughness: 0.55 }))); }
    if (bb.isEmpty()) geo.forEach(g => bb.union(g.boundingBox)); const c = bb.getCenter(new THREE.Vector3()), s = bb.getSize(new THREE.Vector3()), cam = new THREE.PerspectiveCamera(26, w / h, 10, 5000), R = Math.max(s.x, s.z * 0.9, s.y * 1.5) * 0.5 / Math.tan(13 * Math.PI / 180) * 0.96; cam.position.set(c.x + R * 0.4, c.y + R * 0.42, c.z + R * 0.82); cam.lookAt(c.x, c.y * 0.92, c.z);
    const sz = r.getSize(new THREE.Vector2()), k = Math.min(1, sz.x * pr / w, sz.y * pr / h), W = Math.floor(w * k / pr), H = Math.floor(h * k / pr);
    r.setScissorTest(true); r.setViewport(0, 0, W, H); r.setScissor(0, 0, W, H); r.render(sc, cam);
    out.getContext('2d').drawImage(this.canvas, 0, this.canvas.height - H * pr, W * pr, H * pr, 0, 0, w, h); r.setScissorTest(false); r.setViewport(0, 0, sz.x, sz.y); geo.forEach(g => g.dispose()); r.render(this.scene, this.camera);
    return out.toDataURL('image/jpeg', 0.86);
  }
  setModel(d, parts) {
    this.setParts(parts);
    const pi = d.pedInfo; this.rPed = Math.max(pi.rx || 40, pi.rz || 40);
    this.center = { x: pi.cx, z: pi.cz };
    this.pivot.position.set(pi.cx, 0, pi.cz); this.inner.position.set(-pi.cx, 0, -pi.cz); this.inner.scale.setScalar(1);
    this.setLamp(d.lamp.Lx, d.lamp.Ly, d.lamp.D);
    this.view = d.view; this.Wb = d.lamp.Wb;
    // размер куба: лампа, модель и тень внутри с запасом
    const v = d.view, top = d.lamp.Wb + v.v1;
    const xs = [d.lamp.Lx, pi.cx, v.u0, v.u0 + v.W * v.px], x0 = Math.min(...xs) - 480, x1 = Math.max(...xs) + 480;
    const w = x1 - x0, cx = (x0 + x1) / 2, depth = d.lamp.D + 320;
    const height = Math.max(top + 140, 520, d.lamp.Ly + 90, w / Math.max(0.45, this.camera.aspect || 0.6) * 0.92);   // куб заполняет вертикальный экран
    const c = this.cube;
    c.back.scale.set(w, height, 1); c.back.position.set(cx, height / 2, -0.5);
    c.left.scale.set(depth, height, 1); c.left.position.set(x0, height / 2, depth / 2);
    c.right.scale.set(depth, height, 1); c.right.position.set(x1, height / 2, depth / 2);
    c.ceil.scale.set(w, depth, 1); c.ceil.position.set(cx, height, depth / 2);
    c.floor.scale.set(w * 4, depth * 4, 1); c.floor.position.set(cx, -0.2, depth / 2);
    this.box = { x0, x1, depth, height };
    this.spot.target.position.set(d.view.u0 + d.view.W * d.view.px / 2, top - d.view.H * d.view.px * 0.45, 0);
    const bb = new THREE.Box3().setFromObject(this.inner); this.hModel = bb.max.y;
    this.poseDio(); this.placeGizmo(); this.syncFx(); this.shadows();
  }
  /** съёмные опоры видны только на столе принтера */
  setSup(on) { this.showSup = on; if (this.supMesh) { this.supMesh.visible = on; this.shadows(); this.wake(); } }
  /** луч света и пыль — под текущие лампу, слово и место модели */
  syncFx() {
    const v = this.view, L = this.lampPos; if (!v || !L) return;
    const w = this.wall.position, sx = this.wall.scale.x, sy = this.wall.scale.y, D = L.z, sc = 1 - this.pivot.position.z / D;
    const rect = [w.x - sx * 0.52, Math.max(2, w.y - sy * 0.52), w.x + sx * 0.52, w.y + sy * 0.52];
    this.fx.set(L, rect, [w.x - sx / 2, w.y + sy / 2, sx, sy], sc, this.rPed / D * 0.8);
  }
  /** лампа: основание на полу в (x, z), стойка до высоты y, свет — в головке */
  setLamp(x, y, z) {
    this.lamp.position.set(x, 0, z);
    if (this.lanS) { const q = this.lanS, t = this.spot.target.position; this.pole.position.y = q.y0 - 2; this.pole.scale.y = Math.max(0.5, y - q.dy + 14 * q.s - this.pole.position.y) / 1000; this.lamp.rotation.y = Math.atan2(z - t.z, t.x - x); }
    else { const ph = Math.max(1, y - 19 - 10); this.pole.scale.y = ph; this.pole.position.y = 10 + ph / 2; }
    this.head.position.y = y;
    this.lampLight.position.set(x, y, z); this.spot.position.set(x, y, z); this.lampPos = { x, y, z };
    if (this.box && y + 60 > this.box.height) this.fitHeight(y + 60);
    this.placeGizmo(); this.syncFx(); this.shadows();
  }
  fitHeight(h) { const c = this.cube, b = this.box; b.height = h; c.back.scale.y = h; c.back.position.y = h / 2; c.left.scale.y = h; c.left.position.y = h / 2; c.right.scale.y = h; c.right.position.y = h / 2; c.ceil.position.y = h; }
  /** вид от первого лица: камера внутри куба на уровне глаз (за лампой), взгляд — на стену с тенью */
  setFirstPerson(on) {
    const b = this.box; if (!b) return;
    if (!on) { this.fp = null; this.lamp.visible = true; this.cam.fov = 38; this.camera.fov = 38; this.camera.updateProjectionMatrix(); return; }
    this.fly = null; this.view3 = on === 'lamp' ? 'lamp' : 'eyes';
    const cx = (b.x0 + b.x1) / 2, eye = Math.min(b.height * 0.62, Math.max(160, (this.Wb || 100) + 40));
    this.fp = { yaw: 0, pitch: 0, pos: new THREE.Vector3(cx, eye, b.depth - 40) };
    const tgt = this.spot.target.position;                            // центр слова на стене
    this.fp.yaw = Math.atan2(tgt.x - cx, b.depth - 40 - tgt.z); this.fp.pitch = Math.atan2(tgt.y - eye, b.depth - 40 - tgt.z);
    if (on === 'lamp') {                                                // глазами лампы: дерево отсюда выглядит как само слово
      const L = this.lampPos; this.fp.pos.set(L.x, L.y, L.z); this.fp.yaw = Math.atan2(tgt.x - L.x, L.z); this.fp.pitch = Math.atan2(tgt.y - L.y, Math.hypot(tgt.x - L.x, L.z)); this.lamp.visible = false;
      this.camera.fov = 34; this.camera.near = 5; this.camera.updateProjectionMatrix(); this.applyFp(); return;
    }
    this.camera.fov = 62; this.camera.near = 5; this.camera.updateProjectionMatrix();
    this.applyFp();
  }
  applyFp() {
    const f = this.fp; f.pitch = Math.max(-1.2, Math.min(1.2, f.pitch));
    this.camera.position.copy(f.pos);
    this.camera.lookAt(f.pos.x + Math.sin(f.yaw) * Math.cos(f.pitch), f.pos.y + Math.sin(f.pitch), f.pos.z - Math.cos(f.yaw) * Math.cos(f.pitch));
  }
  /** взгляд от первого лица: палец по экрану — повернуть голову */
  look(dx, dy) { if (!this.fp) return; this.fp.yaw += dx * 0.005; this.fp.pitch -= dy * 0.005; this.applyFp(); }
  /** шаг вперёд/назад (от первого лица) или приближение (обычный вид): k > 1 — ближе */
  zoom(k) {
    if (this.fp) { this.camera.fov = Math.max(22, Math.min(80, this.camera.fov / k)); this.camera.updateProjectionMatrix(); return; }
    this.fly = null; this.view3 = null; this.cam.r /= k; this.wake();
  }
  /** тип света: point — точечный, soft — мягкий, spot — направленный (узкий конус) */
  setLampType(t) { this.lampType = this.fx.type = t; this.shadows(); this.spot.visible = t === 'spot'; this.lampLight.visible = t !== 'spot'; this.setBright(this.bright); }
  setBright(b) {
    this.bright = b;
    const d = this.lampPos ? this.lampPos.z : 700;       // физическое затухание 1/r² — сила в «мм²»
    this.lampLight.intensity = 3.2 * d * d * b; this.spot.intensity = 6 * d * d * b;
    this.bounce.intensity = 0.75 * Math.min(1.3, b); this.fx.power = b; this.wake();
  }
  /** поза модели: поворот вокруг оси подставки, сдвиг по столу, масштаб (во время щипка) */
  setPose(ang, dx = 0, dz = 0, scale = 1) {
    if (!this.center) return;
    this.pivot.rotation.y = -ang; this.pivot.position.set(this.center.x + dx, 0, this.center.z + dz); this.pivot.scale.setScalar(scale); this.poseDio();
    this.placeGizmo(); this.syncFx(); this.shadows();
  }
  /** Текстура стены: освещённое пятно лампы и тень (темнота — из расчёта) */
  setShadow(img, dark, blurPx, errs) {
    const v = this.view; if (!v) return;
    const W = v.W, H = v.H, dk = dark || blurBox(img, W, H, blurPx / 2);
    let cv = this.wallTex.image;
    if (cv.width !== W || cv.height !== H) {      // новый размер — новая текстура (иначе WebGL оставит старую)
      cv = document.createElement('canvas'); cv.width = W; cv.height = H;
      this.wallTex.dispose(); this.wallTex = new THREE.CanvasTexture(cv); this.wallTex.colorSpace = THREE.SRGBColorSpace;
      this.wallMat.map = this.wallTex; this.wallMat.needsUpdate = true; this.fx.setMap(this.wallTex);
    }
    const ctx = cv.getContext('2d'), im = ctx.createImageData(W, H), px = im.data;
    const top = this.Wb + v.v1;
    // освещённость стены даёт сама лампа (three.js); здесь — только тень: тёмный слой с альфой = темнота
    for (let y = 0; y < H; y++) {
      const wy = top - (y + 0.5) * v.px;
      for (let x = 0; x < W; x++) {
        const i = y * W + x, k = 4 * i;
        const ex = Math.min(x, W - 1 - x) / (W * 0.04), ey = Math.min(y, H - 1 - y) / (H * 0.04), edge = Math.min(1, ex, ey);
        px[k] = 14; px[k + 1] = 12; px[k + 2] = 10;
        px[k + 3] = wy < 0 ? 0 : Math.round(255 * Math.min(1, dk[i]) * 0.9 * edge * Math.min(1, 0.55 + 0.45 * this.bright));
        if (errs) { const e = errs.err[((y / errs.sub) | 0) * errs.VC + ((x / errs.sub) | 0)]; if (e && wy > 0) { px[k] = e === 1 ? 235 : 60; px[k + 1] = e === 1 ? 58 : 150; px[k + 2] = e === 1 ? 45 : 235; px[k + 3] = Math.max(px[k + 3], 170); } }
      }
    }
    ctx.putImageData(im, 0, 0);
    this.wallTex.needsUpdate = true;
    this.wall.scale.set(W * v.px, H * v.px, 1);
    this.wall.position.set(v.u0 + W * v.px / 2, top - H * v.px / 2, 0.5);
    this.wallBase = { x: this.wall.position.x, y: this.wall.position.y }; this.syncFx(); this.wake();
  }
  /** что под пальцем: 'lamp' | 'model' | null */
  pick(cx, cy) {
    const r = this.canvas.getBoundingClientRect();
    this.ndc.set((cx - r.left) / r.width * 2 - 1, -(cy - r.top) / r.height * 2 + 1);
    this.ray.setFromCamera(this.ndc, this.camera);
    const gz = this.ray.intersectObjects(this.gizmo.children.filter(g => g.visible).flatMap(g => g.children.filter(m => m.userData.hit)), false)[0];
    if (gz) return gz.object.userData.hit;
    const lampHit = this.ray.intersectObjects(this.lamp.children, true)[0];
    const lampPart = lampHit ? (lampHit.object.userData.part === 'base' ? 'base' : 'lamp') : null;
    const modelHit = this.ray.intersectObjects([...this.inner.children, ...this.dio.children], false)[0];
    // лампа маленькая — даём ей «запас» вокруг
    if (!lampHit && this.lampPos) {
      const p = new THREE.Vector3(this.lampPos.x, this.lampPos.y, this.lampPos.z).project(this.camera);
      const sx = (p.x + 1) / 2 * r.width + r.left, sy = (1 - p.y) / 2 * r.height + r.top;
      if (Math.hypot(sx - cx, sy - cy) < 34) return 'lamp';
    }
    if (lampHit && (!modelHit || lampHit.distance < modelHit.distance)) return lampPart;
    if (this.lampPos) {                                               // основание — тоже с запасом
      const p = new THREE.Vector3(this.lampPos.x, 5, this.lampPos.z).project(this.camera);
      const sx = (p.x + 1) / 2 * r.width + r.left, sy = (1 - p.y) / 2 * r.height + r.top;
      if (Math.hypot(sx - cx, sy - cy) < 30) return 'base';
    }
    if (modelHit) return 'model';
    if (this.ray.intersectObject(this.wall, false)[0]) return 'wall';   // слово на стене — двигать пальцем
    // дерево ажурное — палец часто попадает между ветками: берём модель по её габариту на экране
    const box = new THREE.Box3().setFromObject(this.inner);
    if (box.isEmpty()) return null;
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
    for (let i = 0; i < 8; i++) {
      const p = new THREE.Vector3(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z).project(this.camera);
      const sx = (p.x + 1) / 2 * r.width + r.left, sy = (1 - p.y) / 2 * r.height + r.top;
      x0 = Math.min(x0, sx); x1 = Math.max(x1, sx); y0 = Math.min(y0, sy); y1 = Math.max(y1, sy);
    }
    const mx = (x1 - x0) * 0.12, my = (y1 - y0) * 0.12;
    if (cx > x0 + mx && cx < x1 - mx && cy > y0 + my && cy < y1 - my) return 'model';
    return this.ray.intersectObject(this.wall, false)[0] ? 'wall' : null;
  }
  /** точка на столе (y = 0) под пальцем */
  tablePoint(cx, cy) {
    const r = this.canvas.getBoundingClientRect();
    this.ndc.set((cx - r.left) / r.width * 2 - 1, -(cy - r.top) / r.height * 2 + 1);
    this.ray.setFromCamera(this.ndc, this.camera);
    const p = new THREE.Vector3();
    return this.ray.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), p) ? p : null;
  }
  /** точка под пальцем на вертикальной плоскости z = const (для подъёма лампы) */
  verticalPoint(cx, cy, z) {
    const r = this.canvas.getBoundingClientRect();
    this.ndc.set((cx - r.left) / r.width * 2 - 1, -(cy - r.top) / r.height * 2 + 1);
    this.ray.setFromCamera(this.ndc, this.camera);
    const p = new THREE.Vector3();
    return this.ray.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 0, 1), -z), p) ? p : null;
  }
  /** точка на задней стене (z = 0) под пальцем */
  wallPoint(cx, cy) {
    const r = this.canvas.getBoundingClientRect();
    this.ndc.set((cx - r.left) / r.width * 2 - 1, -(cy - r.top) / r.height * 2 + 1);
    this.ray.setFromCamera(this.ndc, this.camera);
    const p = new THREE.Vector3();
    return this.ray.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 0, 1), 0), p) ? p : null;
  }
  /** предпросмотр: сдвиг слова-тени по стене и «рост» модели вверх */
  moveShadow(dx, dy) { if (this.wallBase) this.wall.position.set(this.wallBase.x + dx, this.wallBase.y + dy, 0.5); this.syncFx(); this.wake(); }
  setStretch(sy) { this.pivot.scale.y = sy; this.placeGizmo(); this.shadows(); }

  // ── ручки 3D-управления: кольцо поворота и стрелка высоты у модели, кольцо и стрелка у лампы
  makeGizmo() {
    this.gizmo = new THREE.Group(); this.scene.add(this.gizmo);
    const mat = this.gzMat = new THREE.MeshBasicMaterial({ color: 0xffb866, transparent: true, opacity: 0.85, depthWrite: false, toneMapped: false, blending: THREE.AdditiveBlending }), none = new THREE.MeshBasicMaterial({ visible: false });
    const mk = (geo, m, hit) => { const q = new THREE.Mesh(geo, m); if (hit) q.userData.hit = hit; else q.raycast = () => {}; return q; };
    const arrow = (hit) => { const g = [mk(new THREE.CylinderGeometry(1.3, 1.3, 30, 8), mat), mk(new THREE.ConeGeometry(6, 14, 16), mat), mk(new THREE.CylinderGeometry(16, 16, 66, 8), none, hit)]; g[0].userData.dy = 15; g[1].userData.dy = 36; g[2].userData.dy = 24; return g; };
    this.gzM = new THREE.Group(); this.gzL = new THREE.Group(); this.gizmo.add(this.gzM, this.gzL);
    const flat = (m) => { m.rotation.x = -Math.PI / 2; m.position.y = 2.5; return m; };
    this.ringM = flat(mk(new THREE.TorusGeometry(1, 0.011, 8, 96), mat)); this.ringHit = flat(mk(new THREE.TorusGeometry(1, 0.14, 6, 40), none, 'rot'));
    this.knobs = [0, 1, 2, 3].map(() => mk(new THREE.SphereGeometry(5.5, 16, 12), mat)); this.arrM = arrow('rise');
    this.gzM.add(this.ringM, this.ringHit, ...this.knobs, ...this.arrM);
    this.ringL = flat(mk(new THREE.TorusGeometry(48, 0.9, 8, 72), mat)); this.arrL = arrow('lift'); this.gzL.add(this.ringL, ...this.arrL);
    this.select(null);
  }
  /** что выбрано: 'model' | 'lamp' | null */
  select(w) { this.sel = w; this.gzM.visible = w === 'model'; this.gzL.visible = w === 'lamp'; this.placeGizmo(); this.wake(); }
  placeGizmo() {
    if (!this.gzM || !this.center) return;
    const p = this.pivot.position, R = (this.rPed || 60) * this.pivot.scale.x + 20, a0 = -this.pivot.rotation.y; this.gzM.position.set(p.x, 0, p.z);
    this.ringM.scale.set(R, R, R); this.ringHit.scale.set(R, R, R * 0.6);
    this.knobs.forEach((k, i) => { const a = a0 + i * Math.PI / 2 + Math.PI / 4; k.position.set(Math.cos(a) * R, 4, Math.sin(a) * R); });
    const h = (this.hModel || 200) * this.pivot.scale.y + 12; for (const m of this.arrM) m.position.set(0, h + m.userData.dy, 0);
    const L = this.lampPos; if (L) { this.gzL.position.set(L.x, 0, L.z); for (const m of this.arrL) m.position.set(0, L.y + 42 + m.userData.dy, 0); }
  }
  stepGizmo(now) { if (this.sel) this.gzMat.opacity = 0.65 + 0.25 * Math.sin(now / 420); }

  // ── размеры в сцене («Схема») и стол принтера с послойным просмотром
  setDims(on) {
    if (!this.dims) { this.dims = new THREE.LineSegments(new THREE.BufferGeometry(), new THREE.LineDashedMaterial({ color: 0xffb866, dashSize: 12, gapSize: 8, toneMapped: false })); this.dims.raycast = () => {}; this.dims.frustumCulled = false; this.scene.add(this.dims); }
    this.work.intensity = on ? 3.2 : 0; this.dims.visible = !!on; this.dimsOn = !!on; if (on) this.updateDims(); this.wake();
  }
  updateDims() {
    if (!this.dimsOn || !this.view) return [];
    const L = this.lampPos, M = this.pivot.position, wx = this.spot.target.position.x, y = 3, P = [[L.x, y, L.z], [L.x, y, 0], [M.x, y, M.z], [M.x, y, 0], [L.x, y, L.z], [wx, y, 0], [wx, y, 0], [wx, y, L.z]].map(q => new THREE.Vector3(...q));
    this.dims.geometry.setFromPoints(P); this.dims.computeLineDistances();
    return [{ p: new THREE.Vector3(L.x, y, L.z * 0.55), t: `${Math.round(L.z / 10)} см` }, { p: new THREE.Vector3(M.x, y, M.z * 0.45), t: `${Math.round(M.z / 10)} см` }, { p: new THREE.Vector3((L.x + M.x) / 2, y, (L.z + M.z) / 2), t: `${Math.round(Math.hypot(L.x - M.x, L.z - M.z) / 10)} см · ${Math.round(Math.abs(Math.atan((L.x - wx) / L.z)) * 180 / Math.PI)}°` }, { p: new THREE.Vector3(L.x, L.y + 70, L.z), t: `лампа ↑ ${Math.round(L.y / 10)} см` }];
  }
  toScreen(p) { const q = p.clone().project(this.camera); return { x: (q.x + 1) / 2 * this.canvas.clientWidth, y: (1 - q.y) / 2 * this.canvas.clientHeight, on: q.z < 1 }; }
  setPlate(mm) {
    if (this.plate) { this.scene.remove(this.plate); this.plate.traverse(o => { o.geometry?.dispose(); o.material?.dispose?.(); }); this.plate = null; }
    if (!mm) return; const g = this.plate = new THREE.Group(), p = this.pivot.position;
    const base = new THREE.Mesh(new THREE.BoxGeometry(mm, 1.2, mm), new THREE.MeshStandardMaterial({ color: 0x15181a, roughness: 0.5, metalness: 0.4 })); base.receiveShadow = true;
    const grid = new THREE.GridHelper(mm, Math.round(mm / 16), 0xffb866, 0x6b5233); grid.position.y = 0.8; grid.material.transparent = true; grid.material.opacity = 0.55;
    g.add(base, grid); const c = this.itemC || p; g.position.set(c.x, 0.3, c.z); this.scene.add(g); this.wake();
  }
  /** срез: видно только ниже высоты h (null — вся модель) */
  setSlice(h) {
    const pl = h === null ? null : [this.slicePl ||= new THREE.Plane(new THREE.Vector3(0, -1, 0), 0)]; if (pl) pl[0].constant = h;
    for (const [k, m] of Object.entries(this.mats)) { const side = pl || k[0] === 'l' ? THREE.DoubleSide : THREE.FrontSide; if (!!m.clippingPlanes !== !!pl || m.side !== side) { m.clippingPlanes = pl; m.side = side; m.needsUpdate = true; } }
    if (!this.sliceRing) { this.sliceRing = new THREE.Mesh(new THREE.RingGeometry(0.985, 1, 96), new THREE.MeshBasicMaterial({ color: 0x7fe3ff, side: THREE.DoubleSide, transparent: true, opacity: 0.8, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false })); this.sliceRing.rotation.x = -Math.PI / 2; this.sliceRing.raycast = () => {}; this.scene.add(this.sliceRing); }
    this.sliceRing.visible = h !== null; if (h !== null) { const R = this.item && this.item !== 'tree' && this.itemR ? this.itemR * 1.3 : (this.rPed || 60) * 1.45, c = this.itemC || this.pivot.position; this.sliceRing.scale.set(R, R, 1); this.sliceRing.position.set(c.x, h, c.z); }
    this.wake();
  }
  snapshot() { this.renderer.render(this.scene, this.camera); return this.canvas.toDataURL('image/jpeg', 0.85); }
  dispose() { this.alive = false; this.ro.disconnect(); this.renderer.dispose(); }
}
