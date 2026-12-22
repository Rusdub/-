/* Сцена «Тень Имени»: тёмный стол, модель на подставке, лампа, стена с тенью.
   Тень на стене — НЕ теневая карта three.js, а растр из того же расчёта, что и процент совпадения:
   каждая грань модели спроецирована из точки лампы (см. engine/raster.js). Единицы — мм. */
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { blurBox } from './engine/raster.js';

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
    this.controls = new OrbitControls(this.camera, canvas);
    this.controls.enableDamping = true; this.controls.enablePan = false;
    this.controls.minPolarAngle = 0.15; this.controls.maxPolarAngle = Math.PI * 0.47;
    this.controls.minAzimuthAngle = -1.2; this.controls.maxAzimuthAngle = 1.2;
    this.controls.touches = { ONE: THREE.TOUCH.ROTATE, TWO: null };   // два пальца — наши жесты (поворот/размер модели)
    // свет — только от лампы (без ambient): точечный/мягкий — PointLight, направленный — узкий SpotLight
    this.lampLight = new THREE.PointLight(0xffdcae, 1, 0, 2); this.scene.add(this.lampLight);
    this.spot = new THREE.SpotLight(0xffe2b8, 1, 0, 0.42, 0.45, 2); this.scene.add(this.spot, this.spot.target); this.spot.visible = false;
    // стол и стена
    // нейтральный студийный куб: серые стены, тёмный пол (размер подгоняется под сцену в setModel)
    const grey = new THREE.MeshStandardMaterial({ color: 0xb4b0a8, roughness: 0.95 }), floorM = new THREE.MeshStandardMaterial({ color: 0x1e1c1a, roughness: 0.8 });
    this.cube = {
      back: new THREE.Mesh(new THREE.PlaneGeometry(1, 1), grey),
      left: new THREE.Mesh(new THREE.PlaneGeometry(1, 1), grey), right: new THREE.Mesh(new THREE.PlaneGeometry(1, 1), grey),
      ceil: new THREE.Mesh(new THREE.PlaneGeometry(1, 1), grey), floor: new THREE.Mesh(new THREE.PlaneGeometry(1, 1), floorM),
    };
    this.cube.left.rotation.y = Math.PI / 2; this.cube.right.rotation.y = -Math.PI / 2;
    this.cube.ceil.rotation.x = Math.PI / 2; this.cube.floor.rotation.x = -Math.PI / 2;
    for (const m of Object.values(this.cube)) this.scene.add(m);
    this.table = this.cube.floor; this.wallBack = this.cube.back;
    this.wallTex = new THREE.CanvasTexture(document.createElement('canvas'));
    this.wallTex.colorSpace = THREE.SRGBColorSpace;
    this.wallMat = new THREE.MeshBasicMaterial({ map: this.wallTex, transparent: true, depthWrite: false });   // тень — тёмный слой поверх освещённой стены
    this.wall = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), this.wallMat); this.wall.position.z = 0.5; this.scene.add(this.wall);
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
    this.halo = new THREE.Mesh(new THREE.SphereGeometry(30, 20, 14), new THREE.MeshBasicMaterial({ color: 0xffb25a, transparent: true, opacity: 0.3, depthWrite: false }));
    for (const m of [cage, cap, roof, this.glow, this.halo]) m.userData.part = 'head';
    this.head.add(cage, cap, roof, this.glow, this.halo);
    this.lamp.add(this.lampBase, this.pole, this.head);
    this.scene.add(this.lamp);
    this.fp = null;                                                   // вид от первого лица: { yaw, pitch }
    // модель: pivot — ось подставки (поворот и сдвиг по столу)
    this.pivot = new THREE.Group(); this.scene.add(this.pivot);
    this.inner = new THREE.Group(); this.pivot.add(this.inner);
    this.grow = { value: 1 };
    const patch = (m) => { m.onBeforeCompile = (sh) => { sh.uniforms.uGrow = this.grow; sh.vertexShader = 'attribute float birth;\nvarying float vBirth;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvBirth = birth;'); sh.fragmentShader = 'uniform float uGrow;\nvarying float vBirth;\n' + sh.fragmentShader.replace('void main() {', 'void main() {\nif (vBirth > uGrow) discard;'); }; return m; };
    this.mats = {
      body: patch(new THREE.MeshStandardMaterial({ color: 0x8a5a33, roughness: 0.45, metalness: 0.25 })),
      trunk: patch(new THREE.MeshStandardMaterial({ color: 0x5b3a22, roughness: 0.7, metalness: 0.1 })),   // ствол и главные ветви (свободная зона)
      leaf: patch(new THREE.MeshStandardMaterial({ color: 0xc9925a, roughness: 0.35, metalness: 0.55, side: THREE.DoubleSide })),
      ped: patch(new THREE.MeshStandardMaterial({ color: 0x2b211a, roughness: 0.6 })),
      clay: patch(new THREE.MeshStandardMaterial({ color: 0xd9c7a8, roughness: 0.6, side: THREE.DoubleSide })),
    };
    this.bright = 1;
    this.ray = new THREE.Raycaster(); this.ndc = new THREE.Vector2();
    this.ro = new ResizeObserver(() => this.resize()); this.ro.observe(canvas);
    this.alive = true;
    const loop = () => { if (!this.alive) return; requestAnimationFrame(loop); if (!this.fp) this.controls.update(); this.renderer.render(this.scene, this.camera); };
    loop();
  }
  resize() { const w = this.canvas.clientWidth, h = this.canvas.clientHeight; if (!w || !h) return; this.renderer.setSize(w, h, false); this.camera.aspect = w / h; this.camera.updateProjectionMatrix(); }
  setGrow(t) { this.grow.value = t; }
  setModel(d, keepView) {
    for (const m of [...this.inner.children]) { this.inner.remove(m); m.geometry.dispose(); }
    const bt = d.birth || {};
    const add = (pos, idx, mat, birth) => {
      if (!pos.length) return;
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
      if (idx) g.setIndex(new THREE.BufferAttribute(idx, 1));
      g.setAttribute('birth', new THREE.BufferAttribute(birth && birth.length === pos.length / 3 ? birth : new Float32Array(pos.length / 3), 1));
      g.computeVertexNormals(); const m = new THREE.Mesh(g, mat); m.userData.model = true; this.inner.add(m);
    };
    const nT = !d.idx && d.trunkTris ? d.trunkTris * 9 : 0;   // первые trunkTris треугольников — ствол
    if (nT) { add(d.pos.subarray(0, nT), null, this.mats.trunk, bt.body && bt.body.subarray(0, nT / 3)); add(d.pos.subarray(nT), null, this.mats.body, bt.body && bt.body.subarray(nT / 3)); }
    else add(d.pos, d.idx, d.carve ? this.mats.clay : this.mats.body, bt.body);
    add(d.twigs, null, this.mats.body, bt.twigs); add(d.leaves, null, this.mats.leaf, bt.leaves); add(d.ped, null, this.mats.ped, null);
    const pi = d.pedInfo;
    this.center = { x: pi.cx, z: pi.cz };
    this.pivot.position.set(pi.cx, 0, pi.cz); this.inner.position.set(-pi.cx, 0, -pi.cz); this.inner.scale.setScalar(1);
    this.setLamp(d.lamp.Lx, d.lamp.Ly, d.lamp.D);
    this.view = d.view; this.Wb = d.lamp.Wb;
    // размер куба: лампа, модель и тень внутри с запасом
    const v = d.view, top = d.lamp.Wb + v.v1;
    const xs = [d.lamp.Lx, pi.cx, v.u0, v.u0 + v.W * v.px], x0 = Math.min(...xs) - 220, x1 = Math.max(...xs) + 220;
    const w = x1 - x0, cx = (x0 + x1) / 2, depth = d.lamp.D + 320;
    const height = Math.max(top + 140, 520, d.lamp.Ly + 90, w / Math.max(0.45, this.camera.aspect || 0.6) * 0.92);   // куб заполняет вертикальный экран
    const c = this.cube;
    c.back.scale.set(w, height, 1); c.back.position.set(cx, height / 2, -0.5);
    c.left.scale.set(depth, height, 1); c.left.position.set(x0, height / 2, depth / 2);
    c.right.scale.set(depth, height, 1); c.right.position.set(x1, height / 2, depth / 2);
    c.ceil.scale.set(w, depth, 1); c.ceil.position.set(cx, height, depth / 2);
    c.floor.scale.set(w, depth, 1); c.floor.position.set(cx, -0.2, depth / 2);
    this.box = { x0, x1, depth, height };
    this.spot.target.position.set(d.view.u0 + d.view.W * d.view.px / 2, top - d.view.H * d.view.px * 0.45, 0);
    if (this.fp) this.setFirstPerson(true); else if (!keepView || !this.framed) this.frame(d);
  }
  /** кадр: модель, лампа и пятно тени на стене */
  frame(d) {
    // вид в три четверти со стороны лампы: лампа, модель и слово на стене встают рядом, и всё крупнее;
    // расстояние подбирается так, чтобы ключевые точки сцены вошли в кадр
    const v = this.view, L = this.lampPos, cM = this.center, side = L.x >= cM.x ? 1 : -1, az = 0.6 * side, el = 0.13;
    const bb = new THREE.Box3().setFromObject(this.inner), top = this.Wb + v.v1 - v.H * v.px * 0.16;
    const keys = [[v.u0 + v.W * v.px * 0.2, top, 0], [v.u0 + v.W * v.px * 0.8, top, 0], [v.u0 + v.W * v.px * 0.2, 0, 0], [L.x + 40, 0, L.z], [L.x - 40, 0, L.z], [L.x, L.y + 45, L.z], [bb.min.x, 0, cM.z], [bb.max.x, bb.max.y, cM.z]].map(q => new THREE.Vector3(...q));
    const dir = new THREE.Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el));
    const target = new THREE.Vector3(); for (const k of keys) target.addScaledVector(k, 1 / keys.length);
    this.camera.near = 10; this.camera.far = 20000;
    let dist = 1200;
    for (let it = 0; it < 24; it++) {
      this.camera.position.copy(target).addScaledVector(dir, dist); this.camera.lookAt(target); this.camera.updateProjectionMatrix(); this.camera.updateMatrixWorld(true);
      let x0 = 9, x1 = -9, y0 = 9, y1 = -9; for (const k of keys) { const q = k.clone().project(this.camera); x0 = Math.min(x0, q.x); x1 = Math.max(x1, q.x); y0 = Math.min(y0, q.y); y1 = Math.max(y1, q.y); }
      const h = dist * Math.tan(THREE.MathUtils.degToRad(this.camera.fov) / 2), e = this.camera.matrixWorld.elements;
      target.addScaledVector(new THREE.Vector3(e[0], e[1], e[2]), (x0 + x1) / 2 * h * this.camera.aspect * 0.8).addScaledVector(new THREE.Vector3(e[4], e[5], e[6]), (y0 + y1) / 2 * h * 0.8);
      dist = Math.max(300, dist * (0.4 + 0.6 * Math.max((x1 - x0) / 1.84, (y1 - y0) / 1.6)));
    }
    this.controls.target.copy(target); this.maxDist = dist * 2.2; this.controls.update();
    this.framed = true;
  }
  /** лампа: основание на полу в (x, z), стойка до высоты y, свет — в головке */
  setLamp(x, y, z) {
    this.lamp.position.set(x, 0, z);
    const ph = Math.max(1, y - 19 - 10); this.pole.scale.y = ph; this.pole.position.y = 10 + ph / 2;
    this.head.position.y = y;
    this.lampLight.position.set(x, y, z); this.spot.position.set(x, y, z); this.lampPos = { x, y, z };
    if (this.box && y + 60 > this.box.height) this.fitHeight(y + 60);
  }
  fitHeight(h) { const c = this.cube, b = this.box; b.height = h; c.back.scale.y = h; c.back.position.y = h / 2; c.left.scale.y = h; c.left.position.y = h / 2; c.right.scale.y = h; c.right.position.y = h / 2; c.ceil.position.y = h; }
  /** вид от первого лица: камера внутри куба на уровне глаз (за лампой), взгляд — на стену с тенью */
  setFirstPerson(on) {
    const b = this.box; if (!b) return;
    this.controls.enabled = !on;
    if (!on) { this.fp = null; this.camera.fov = 38; this.camera.updateProjectionMatrix(); this.controls.enabled = true; this.frame(); return; }
    const cx = (b.x0 + b.x1) / 2, eye = Math.min(b.height * 0.62, Math.max(160, (this.Wb || 100) + 40));
    this.fp = { yaw: 0, pitch: 0, pos: new THREE.Vector3(cx, eye, b.depth - 40) };
    const tgt = this.spot.target.position;                            // центр слова на стене
    this.fp.yaw = Math.atan2(tgt.x - cx, b.depth - 40 - tgt.z); this.fp.pitch = Math.atan2(tgt.y - eye, b.depth - 40 - tgt.z);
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
    const t = this.controls.target, p = this.camera.position, v = p.clone().sub(t);
    const len = Math.max(120, Math.min(this.maxDist || 8000, v.length() / k)); v.setLength(len); p.copy(t).add(v); this.controls.update();
  }
  /** тип света: point — точечный, soft — мягкий, spot — направленный (узкий конус) */
  setLampType(t) { this.lampType = t; this.spot.visible = t === 'spot'; this.lampLight.visible = t !== 'spot'; this.setBright(this.bright); }
  setBright(b) {
    this.bright = b;
    const d = this.lampPos ? this.lampPos.z : 700;       // физическое затухание 1/r² — сила в «мм²»
    this.lampLight.intensity = 3.2 * d * d * b; this.spot.intensity = 6 * d * d * b;
    this.halo.material.opacity = 0.12 + 0.18 * Math.min(1.5, b);
  }
  /** поза модели: поворот вокруг оси подставки, сдвиг по столу, масштаб (во время щипка) */
  setPose(ang, dx = 0, dz = 0, scale = 1) {
    if (!this.center) return;
    this.pivot.rotation.y = -ang; this.pivot.position.set(this.center.x + dx, 0, this.center.z + dz); this.pivot.scale.setScalar(scale);
  }
  /** Текстура стены: освещённое пятно лампы и тень (темнота — из расчёта) */
  setShadow(img, dark, blurPx, wordCenterU) {
    const v = this.view; if (!v) return;
    const W = v.W, H = v.H, dk = dark || blurBox(img, W, H, blurPx / 2);
    let cv = this.wallTex.image;
    if (cv.width !== W || cv.height !== H) {      // новый размер — новая текстура (иначе WebGL оставит старую)
      cv = document.createElement('canvas'); cv.width = W; cv.height = H;
      this.wallTex.dispose(); this.wallTex = new THREE.CanvasTexture(cv); this.wallTex.colorSpace = THREE.SRGBColorSpace;
      this.wallMat.map = this.wallTex; this.wallMat.needsUpdate = true;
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
      }
    }
    ctx.putImageData(im, 0, 0);
    this.wallTex.needsUpdate = true;
    this.wall.scale.set(W * v.px, H * v.px, 1);
    this.wall.position.set(v.u0 + W * v.px / 2, top - H * v.px / 2, 0.5);
    this.wallBase = { x: this.wall.position.x, y: this.wall.position.y };
  }
  /** что под пальцем: 'lamp' | 'model' | null */
  pick(cx, cy) {
    const r = this.canvas.getBoundingClientRect();
    this.ndc.set((cx - r.left) / r.width * 2 - 1, -(cy - r.top) / r.height * 2 + 1);
    this.ray.setFromCamera(this.ndc, this.camera);
    const lampHit = this.ray.intersectObjects(this.lamp.children, true)[0];
    const lampPart = lampHit ? (lampHit.object.userData.part === 'base' ? 'base' : 'lamp') : null;
    const modelHit = this.ray.intersectObjects(this.inner.children, false)[0];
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
  moveShadow(dx, dy) { if (this.wallBase) this.wall.position.set(this.wallBase.x + dx, this.wallBase.y + dy, 0.5); }
  setStretch(sy) { this.pivot.scale.y = sy; }
  snapshot() { this.renderer.render(this.scene, this.camera); return this.canvas.toDataURL('image/jpeg', 0.85); }
  dispose() { this.alive = false; this.ro.disconnect(); this.controls.dispose(); this.renderer.dispose(); }
}
