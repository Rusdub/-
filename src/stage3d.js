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
    this.scene.add(new THREE.HemisphereLight(0x8a7a66, 0x0c0a08, 0.35));
    this.lampLight = new THREE.PointLight(0xffd9a0, 2.4, 0, 0); this.scene.add(this.lampLight);
    // стол и стена
    this.table = new THREE.Mesh(new THREE.PlaneGeometry(6000, 4000), new THREE.MeshStandardMaterial({ color: 0x2a2119, roughness: 0.85 }));
    this.table.rotation.x = -Math.PI / 2; this.table.position.set(0, -0.2, 1800); this.scene.add(this.table);
    this.wallBack = new THREE.Mesh(new THREE.PlaneGeometry(6000, 3000), new THREE.MeshStandardMaterial({ color: 0x15130f, roughness: 1 }));
    this.wallBack.position.set(0, 1500, -1); this.scene.add(this.wallBack);
    this.wallTex = new THREE.CanvasTexture(document.createElement('canvas'));
    this.wallTex.colorSpace = THREE.SRGBColorSpace;
    this.wallMat = new THREE.MeshBasicMaterial({ map: this.wallTex, transparent: true });
    this.wall = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), this.wallMat); this.wall.position.z = 0.5; this.scene.add(this.wall);
    // лампа-фонарь
    this.lamp = new THREE.Group();
    const metal = new THREE.MeshStandardMaterial({ color: 0x5a4632, metalness: 0.7, roughness: 0.35 });
    const base = new THREE.Mesh(new THREE.CylinderGeometry(16, 19, 6, 24), metal); base.position.y = 3;
    const cage = new THREE.Mesh(new THREE.CylinderGeometry(13, 13, 34, 8, 1, true), new THREE.MeshStandardMaterial({ color: 0x3a2c1f, metalness: 0.6, roughness: 0.4, wireframe: true }));
    cage.position.y = 23;
    this.glow = new THREE.Mesh(new THREE.SphereGeometry(7, 20, 14), new THREE.MeshBasicMaterial({ color: 0xffd38a }));
    this.halo = new THREE.Mesh(new THREE.SphereGeometry(30, 20, 14), new THREE.MeshBasicMaterial({ color: 0xffb25a, transparent: true, opacity: 0.3, depthWrite: false }));
    const roof = new THREE.Mesh(new THREE.ConeGeometry(16, 14, 8), metal); roof.position.y = 47;
    this.lamp.add(base, cage, roof, this.glow, this.halo);
    this.scene.add(this.lamp);
    // модель: pivot — ось подставки (поворот и сдвиг по столу)
    this.pivot = new THREE.Group(); this.scene.add(this.pivot);
    this.inner = new THREE.Group(); this.pivot.add(this.inner);
    this.grow = { value: 1 };
    const patch = (m) => { m.onBeforeCompile = (sh) => { sh.uniforms.uGrow = this.grow; sh.vertexShader = 'attribute float birth;\nvarying float vBirth;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvBirth = birth;'); sh.fragmentShader = 'uniform float uGrow;\nvarying float vBirth;\n' + sh.fragmentShader.replace('void main() {', 'void main() {\nif (vBirth > uGrow) discard;'); }; return m; };
    this.mats = {
      body: patch(new THREE.MeshStandardMaterial({ color: 0x8a5a33, roughness: 0.45, metalness: 0.25 })),
      leaf: patch(new THREE.MeshStandardMaterial({ color: 0xc9925a, roughness: 0.35, metalness: 0.55, side: THREE.DoubleSide })),
      ped: patch(new THREE.MeshStandardMaterial({ color: 0x2b211a, roughness: 0.6 })),
      clay: patch(new THREE.MeshStandardMaterial({ color: 0xd9c7a8, roughness: 0.6, side: THREE.DoubleSide })),
    };
    this.bright = 1;
    this.ray = new THREE.Raycaster(); this.ndc = new THREE.Vector2();
    this.ro = new ResizeObserver(() => this.resize()); this.ro.observe(canvas);
    this.alive = true;
    const loop = () => { if (!this.alive) return; requestAnimationFrame(loop); this.controls.update(); this.renderer.render(this.scene, this.camera); };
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
    add(d.pos, d.idx, d.carve ? this.mats.clay : this.mats.body, bt.body); add(d.twigs, null, this.mats.body, bt.twigs); add(d.leaves, null, this.mats.leaf, bt.leaves); add(d.ped, null, this.mats.ped, null);
    const pi = d.pedInfo;
    this.center = { x: pi.cx, z: pi.cz };
    this.pivot.position.set(pi.cx, 0, pi.cz); this.inner.position.set(-pi.cx, 0, -pi.cz); this.inner.scale.setScalar(1);
    this.setLamp(d.lamp.Lx, d.lamp.Ly, d.lamp.D);
    this.view = d.view; this.Wb = d.lamp.Wb;
    if (!keepView || !this.framed) this.frame(d);
  }
  /** кадр: модель, лампа и пятно тени на стене */
  frame(d) {
    const v = d.view, box = new THREE.Box3();
    this.scene.updateMatrixWorld(true);
    box.expandByObject(this.inner); box.expandByObject(this.lamp);
    const top = d.lamp.Wb + v.v1, uMid = v.u0 + v.W * v.px / 2;
    box.expandByPoint(new THREE.Vector3(uMid - v.W * v.px * 0.32, Math.max(0, top - v.H * v.px * 0.85), 0));
    box.expandByPoint(new THREE.Vector3(uMid + v.W * v.px * 0.32, top - v.H * v.px * 0.1, 0));
    const c = box.getCenter(new THREE.Vector3()), r = box.getSize(new THREE.Vector3()).length() / 2;
    // ракурс: из-за плеча лампы по диагонали «лампа → модель → стена» — видно всё и спереди-сбоку
    const lp = this.lampPos, wc = new THREE.Vector3(v.u0 + v.W * v.px / 2, 0, 0);
    const along = new THREE.Vector3(lp.x - wc.x, 0, lp.z).normalize(), side = new THREE.Vector3(along.z, 0, -along.x);
    if (side.z < 0) side.negate();
    const dir = along.multiplyScalar(0.6).add(side.multiplyScalar(0.55)).add(new THREE.Vector3(0, 0.62, 0)).normalize();
    const fov = THREE.MathUtils.degToRad(this.camera.fov) / 2, fit = Math.min(fov, Math.atan(Math.tan(fov) * this.camera.aspect));
    this.controls.target.copy(c); this.camera.position.copy(c).addScaledVector(dir, r / Math.sin(fit) * 0.92);
    this.camera.near = r / 40; this.camera.far = r * 40; this.camera.updateProjectionMatrix(); this.controls.update();
    this.framed = true;
  }
  setLamp(x, y, z) { this.lamp.position.set(x, 0, z); this.glow.position.y = y; this.halo.position.y = y; this.lampLight.position.set(x, Math.max(y, 25), z); this.lampPos = { x, y, z }; }
  setBright(b) { this.bright = b; this.lampLight.intensity = 2.4 * b; this.halo.material.opacity = 0.12 + 0.18 * Math.min(1.5, b); }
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
    const top = this.Wb + v.v1, lp = this.lampPos || { x: 0, z: 900 };
    // центр светового пятна — куда «смотрит» лампа (центр слова), размер — от расстояния до стены
    const cxu = wordCenterU ?? (v.u0 + W * v.px / 2), cyw = top - H * v.px * 0.45, sig = Math.min(Math.max(160, lp.z * 0.3), W * v.px * 0.3);
    for (let y = 0; y < H; y++) {
      const wy = top - (y + 0.5) * v.px;
      for (let x = 0; x < W; x++) {
        const i = y * W + x, k = 4 * i, wx = v.u0 + (x + 0.5) * v.px;
        const q = ((wx - cxu) ** 2 + (wy - cyw) ** 2) / (2 * sig * sig);
        const lit = Math.min(1.25, this.bright * Math.exp(-q));
        const t = Math.min(1, dk[i]) * 0.9, l = lit * (1 - t);
        const below = wy < 0;                                           // ниже уровня стола стены нет
        px[k] = 236 * l; px[k + 1] = 222 * l; px[k + 2] = 200 * l;
        const ex = Math.min(x, W - 1 - x) / (W * 0.12), ey = Math.min(y, H - 1 - y) / (H * 0.12);
        const edge = Math.min(1, ex) * Math.min(1, ey);                // к краям текстуры — плавно в тёмную стену
        px[k + 3] = below ? 0 : Math.round(255 * Math.min(1, lit * 1.4) * edge * edge * (3 - 2 * edge));
      }
    }
    ctx.putImageData(im, 0, 0);
    this.wallTex.needsUpdate = true;
    this.wall.scale.set(W * v.px, H * v.px, 1);
    this.wall.position.set(v.u0 + W * v.px / 2, top - H * v.px / 2, 0.5);
  }
  /** что под пальцем: 'lamp' | 'model' | null */
  pick(cx, cy) {
    const r = this.canvas.getBoundingClientRect();
    this.ndc.set((cx - r.left) / r.width * 2 - 1, -(cy - r.top) / r.height * 2 + 1);
    this.ray.setFromCamera(this.ndc, this.camera);
    const lampHit = this.ray.intersectObjects(this.lamp.children, false)[0];
    const modelHit = this.ray.intersectObjects(this.inner.children, false)[0];
    // лампа маленькая — даём ей «запас» вокруг
    if (!lampHit && this.lampPos) {
      const p = new THREE.Vector3(this.lampPos.x, this.lampPos.y, this.lampPos.z).project(this.camera);
      const sx = (p.x + 1) / 2 * r.width + r.left, sy = (1 - p.y) / 2 * r.height + r.top;
      if (Math.hypot(sx - cx, sy - cy) < 34) return 'lamp';
    }
    if (lampHit && (!modelHit || lampHit.distance < modelHit.distance)) return 'lamp';
    if (modelHit) return 'model';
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
    return cx > x0 + mx && cx < x1 - mx && cy > y0 + my && cy < y1 - my ? 'model' : null;
  }
  /** точка на столе (y = 0) под пальцем */
  tablePoint(cx, cy) {
    const r = this.canvas.getBoundingClientRect();
    this.ndc.set((cx - r.left) / r.width * 2 - 1, -(cy - r.top) / r.height * 2 + 1);
    this.ray.setFromCamera(this.ndc, this.camera);
    const p = new THREE.Vector3();
    return this.ray.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), p) ? p : null;
  }
  snapshot() { this.renderer.render(this.scene, this.camera); return this.canvas.toDataURL('image/jpeg', 0.85); }
  dispose() { this.alive = false; this.ro.disconnect(); this.controls.dispose(); this.renderer.dispose(); }
}
