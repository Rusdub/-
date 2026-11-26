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
    this.renderer.setSize(w, h, false); this.camera.aspect = w / h; this.camera.updateProjectionMatrix();
  }
  clear() {
    for (const m of [...this.inner.children]) { this.inner.remove(m); m.geometry.dispose(); }
  }
  setModel(d) {
    this.clear();
    const add = (pos, idx, mat) => {
      if (!pos.length) return;
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
      if (idx) g.setIndex(new THREE.BufferAttribute(idx, 1));
      g.computeVertexNormals(); this.inner.add(new THREE.Mesh(g, mat));
    };
    add(d.pos, d.idx, d.carve ? this.mats.clay : this.mats.body); add(d.twigs, null, this.mats.body); add(d.leaves, null, this.mats.leaf); add(d.ped, null, this.mats.ped);
    const pi = d.pedInfo;
    this.pivot.position.set(pi.cx, 0, pi.cz); this.inner.position.set(-pi.cx, 0, -pi.cz);
    this.pivot.rotation.y = 0;
    this.scene.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(this.inner), size = box.getSize(new THREE.Vector3()), c = box.getCenter(new THREE.Vector3());
    const r = Math.max(size.x, size.y, size.z);
    this.floor.scale.setScalar(r * 1.6); this.floor.position.set(pi.cx, -0.5, pi.cz);
    this.controls.target.copy(c);
    // смотрим со стороны лампы чуть сбоку: видно и объём, и что это «дерево»
    const L = d.lamp, dir = new THREE.Vector3(L.Lx - c.x, 0, L.D - c.z).normalize();
    const side = new THREE.Vector3(-dir.z, 0, dir.x);
    const v = (d.carve ? dir.multiplyScalar(0.95).add(side.multiplyScalar(0.45)) : dir.multiplyScalar(-0.35).add(side.multiplyScalar(1))).add(new THREE.Vector3(0, 0.35, 0)).normalize();
    this.camera.position.copy(c).addScaledVector(v, r * 2.1);
    this.camera.near = r / 50; this.camera.far = r * 50; this.camera.updateProjectionMatrix();
    this.controls.update();
  }
  /** угол поворота объекта (рад), как в растре тени */
  setRotation(ang) { this.pivot.rotation.y = -ang; }
  snapshot() { this.renderer.render(this.scene, this.camera); return this.canvas.toDataURL('image/jpeg', 0.85); }
  dispose() { this.alive = false; this.ro.disconnect(); this.renderer.dispose(); }
}
