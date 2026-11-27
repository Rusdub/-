/* «Так выглядит объект»: 3D-модель при обычном свете, вращается пальцем. */
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';

export class Viewer3D {
  constructor(canvas) {
    this.canvas = canvas;
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, preserveDrawingBuffer: true });
    this.renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x2a231d);
    this.camera = new THREE.PerspectiveCamera(35, 1, 1, 10000);
    this.controls = new OrbitControls(this.camera, canvas);
    this.controls.enableDamping = true; this.controls.enablePan = false;
    this.controls.maxPolarAngle = Math.PI * 0.62;
    this.scene.add(new THREE.HemisphereLight(0xfff3e0, 0x3a2f25, 1.25));
    const key = new THREE.DirectionalLight(0xffffff, 1.6); key.position.set(-1, 1.6, 1.2); this.scene.add(key);
    const rim = new THREE.DirectionalLight(0xffe2b0, 0.7); rim.position.set(1.2, 0.6, -1); this.scene.add(rim);
    this.pivot = new THREE.Group(); this.scene.add(this.pivot);
    this.inner = new THREE.Group(); this.pivot.add(this.inner);
    this.mats = {
      body: new THREE.MeshStandardMaterial({ color: 0x7a5034, roughness: 0.55, metalness: 0.05 }),
      leaf: new THREE.MeshStandardMaterial({ color: 0x6f9a3e, roughness: 0.6, side: THREE.DoubleSide }),
      ped: new THREE.MeshStandardMaterial({ color: 0x3b3029, roughness: 0.7 }),
      clay: new THREE.MeshStandardMaterial({ color: 0xd9c7a8, roughness: 0.6, side: THREE.DoubleSide }),
    };
    // анимация роста: у каждой вершины «время рождения» 0…1, показываем то, что уже выросло
    this.grow = { value: 1 };
    for (const m of Object.values(this.mats)) {
      m.onBeforeCompile = (sh) => {
        sh.uniforms.uGrow = this.grow;
        sh.vertexShader = 'attribute float birth;\nvarying float vBirth;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvBirth = birth;');
        sh.fragmentShader = 'uniform float uGrow;\nvarying float vBirth;\n' + sh.fragmentShader.replace('void main() {', 'void main() {\nif (vBirth > uGrow) discard;');
      };
    }
    const floor = new THREE.Mesh(new THREE.CircleGeometry(1, 64), new THREE.MeshStandardMaterial({ color: 0x232a20, roughness: 0.95 }));
    floor.rotation.x = -Math.PI / 2; this.floor = floor; this.scene.add(floor);
    this.ro = new ResizeObserver(() => this.resize()); this.ro.observe(canvas);
    this.alive = true;
    const loop = () => { if (!this.alive) return; requestAnimationFrame(loop); this.controls.update(); this.renderer.render(this.scene, this.camera); };
    loop();
  }
  setTheme(dark) { this.scene.background = new THREE.Color(dark ? 0x161a14 : 0xece5d8); this.floor.material.color.set(dark ? 0x232a20 : 0xd9cfbe); }
  resize() {
    const w = this.canvas.clientWidth, h = this.canvas.clientHeight; if (!w || !h) return;
    this.renderer.setSize(w, h, false); this.camera.aspect = w / h;
    // модель — в свободной части кадра (снизу могут быть ползунки)
    if (this.offsetY) this.camera.setViewOffset(w, h, 0, h * this.offsetY, w, h); else this.camera.clearViewOffset();
    this.camera.updateProjectionMatrix();
  }
  clear() {
    for (const m of [...this.inner.children]) { this.inner.remove(m); m.geometry.dispose(); }
  }
  setGrow(t) { this.grow.value = t; }
  setModel(d, keepView = false) {
    this.clear();
    const bt = d.birth || {};
    const add = (pos, idx, mat, birth) => {
      if (!pos.length) return;
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
      if (idx) g.setIndex(new THREE.BufferAttribute(idx, 1));
      g.setAttribute('birth', new THREE.BufferAttribute(birth && birth.length === pos.length / 3 ? birth : new Float32Array(pos.length / 3), 1));
      g.computeVertexNormals(); this.inner.add(new THREE.Mesh(g, mat));
    };
    add(d.pos, d.idx, d.carve ? this.mats.clay : this.mats.body, bt.body); add(d.twigs, null, this.mats.body, bt.twigs); add(d.leaves, null, this.mats.leaf, bt.leaves); add(d.ped, null, this.mats.ped, null);
    const pi = d.pedInfo;
    this.pivot.position.set(pi.cx, 0, pi.cz); this.inner.position.set(-pi.cx, 0, -pi.cz);
    this.scene.updateMatrixWorld(true);
    if (keepView && this.hasView) {     // живой пересчёт: камера следует за моделью, ракурс и масштаб сохраняются
      const c2 = new THREE.Box3().setFromObject(this.inner).getCenter(new THREE.Vector3());
      const delta = c2.clone().sub(this.controls.target);
      this.camera.position.add(delta); this.controls.target.copy(c2); this.controls.update();
      return;
    }
    this.hasView = true;
    this.pivot.rotation.y = 0;
    this.scene.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(this.inner), size = box.getSize(new THREE.Vector3()), c = box.getCenter(new THREE.Vector3());
    const r = Math.max(size.x, size.y, size.z);
    this.floor.scale.setScalar(r * 1.6); this.floor.position.set(pi.cx, -0.5, pi.cz);
    this.controls.target.copy(c);
    // смотрим со стороны лампы чуть сбоку: видно и объём, и что это «дерево»
    const L = d.lamp, dir = new THREE.Vector3(L.Lx - c.x, 0, L.D - c.z).normalize();
    const side = new THREE.Vector3(-dir.z, 0, dir.x);
    // дерево и пластика — с лицевого ракурса (зритель перед стеной, свет сбоку под 50°): буквы не видны;
    // ажур — со стороны лампы, чтобы был виден узор
    const v = (d.carve ? dir.multiplyScalar(0.95).add(side.multiplyScalar(0.45)) : new THREE.Vector3(-0.25 * Math.sign(L.Lx - c.x || 1), 0, 1)).add(new THREE.Vector3(0, 0.3, 0)).normalize();
    this.camera.position.copy(c).addScaledVector(v, r * (this.distK || 2.1));
    this.camera.near = r / 50; this.camera.far = r * 50; this.camera.updateProjectionMatrix();
    this.controls.update();
  }
  /** угол поворота объекта (рад), как в растре тени */
  setRotation(ang) { this.pivot.rotation.y = -ang; }
  snapshot() { this.renderer.render(this.scene, this.camera); return this.canvas.toDataURL('image/jpeg', 0.85); }
  dispose() { this.alive = false; this.ro.disconnect(); this.renderer.dispose(); }
}
