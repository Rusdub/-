// Процедурная 3D-модель робота. Возвращает THREE.Group.
// Используется и во вьюере (index.html), и в экспорте в GLB (scripts/export-glb.mjs).
import * as THREE from 'three';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';

export function createRobot() {
  const robot = new THREE.Group();
  robot.name = 'Robot';

  const mat = {
    body: new THREE.MeshStandardMaterial({ name: 'Body', color: 0xe8ecf1, metalness: 0.3, roughness: 0.35 }),
    accent: new THREE.MeshStandardMaterial({ name: 'Accent', color: 0xff6b35, metalness: 0.2, roughness: 0.45 }),
    dark: new THREE.MeshStandardMaterial({ name: 'Dark', color: 0x2b2f38, metalness: 0.6, roughness: 0.4 }),
    glow: new THREE.MeshStandardMaterial({ name: 'Glow', color: 0x37e2ff, emissive: 0x37e2ff, emissiveIntensity: 1.6 }),
  };

  const mesh = (geo, m, name, x = 0, y = 0, z = 0) => {
    const o = new THREE.Mesh(geo, m);
    o.name = name;
    o.position.set(x, y, z);
    o.castShadow = o.receiveShadow = true;
    return o;
  };
  const rbox = (w, h, d, r = 0.08) => roundedBox(w, h, d, r);

  // --- Ноги ---
  for (const side of [-1, 1]) {
    const leg = new THREE.Group();
    leg.name = side < 0 ? 'LegL' : 'LegR';
    leg.position.set(0.32 * side, 1.15, 0);
    leg.add(mesh(new THREE.SphereGeometry(0.17, 24, 16), mat.dark, 'Hip'));
    leg.add(mesh(new THREE.CylinderGeometry(0.12, 0.1, 0.55, 20), mat.body, 'Thigh', 0, -0.33, 0));
    leg.add(mesh(new THREE.SphereGeometry(0.13, 20, 14), mat.accent, 'Knee', 0, -0.63, 0));
    leg.add(mesh(new THREE.CylinderGeometry(0.11, 0.14, 0.42, 20), mat.body, 'Shin', 0, -0.88, 0));
    leg.add(mesh(rbox(0.32, 0.14, 0.48, 0.05), mat.dark, 'Foot', 0, -1.08, 0.07));
    robot.add(leg);
  }

  // --- Таз и торс ---
  robot.add(mesh(rbox(0.85, 0.22, 0.45, 0.08), mat.dark, 'Pelvis', 0, 1.22, 0));
  robot.add(mesh(new THREE.CylinderGeometry(0.22, 0.3, 0.25, 24), mat.dark, 'Waist', 0, 1.4, 0));

  const torso = new THREE.Group();
  torso.name = 'Torso';
  torso.position.y = 1.95;
  torso.add(mesh(rbox(1.1, 0.9, 0.65, 0.16), mat.body, 'Chest'));
  torso.add(mesh(rbox(0.5, 0.36, 0.08, 0.05), mat.dark, 'ChestPanel', 0, 0.05, 0.33));
  const core = mesh(new THREE.CylinderGeometry(0.1, 0.1, 0.04, 32), mat.glow, 'Core', 0, 0.05, 0.38);
  core.rotation.x = Math.PI / 2;
  torso.add(core);
  for (let i = 0; i < 3; i++) {
    torso.add(mesh(rbox(0.07, 0.04, 0.03, 0.01), mat.accent, 'Led' + i, -0.15 + i * 0.15, -0.22, 0.38));
  }
  // рюкзак
  torso.add(mesh(rbox(0.7, 0.65, 0.25, 0.08), mat.dark, 'Backpack', 0, 0, -0.42));
  for (const side of [-1, 1]) {
    const vent = mesh(new THREE.CylinderGeometry(0.08, 0.1, 0.18, 20), mat.accent, 'Thruster', 0.2 * side, -0.38, -0.45);
    torso.add(vent);
  }
  robot.add(torso);

  // --- Руки ---
  for (const side of [-1, 1]) {
    const arm = new THREE.Group();
    arm.name = side < 0 ? 'ArmL' : 'ArmR';
    arm.position.set(0.7 * side, 2.25, 0);
    arm.rotation.z = 0.12 * side;
    arm.add(mesh(new THREE.SphereGeometry(0.22, 24, 16), mat.accent, 'Shoulder'));
    arm.add(mesh(new THREE.CylinderGeometry(0.1, 0.09, 0.5, 20), mat.body, 'UpperArm', 0, -0.35, 0));
    arm.add(mesh(new THREE.SphereGeometry(0.11, 20, 14), mat.dark, 'Elbow', 0, -0.62, 0));
    arm.add(mesh(new THREE.CylinderGeometry(0.12, 0.1, 0.45, 20), mat.body, 'Forearm', 0, -0.88, 0));
    const hand = new THREE.Group();
    hand.name = 'Hand';
    hand.position.y = -1.17;
    hand.add(mesh(rbox(0.2, 0.16, 0.18, 0.04), mat.dark, 'Palm'));
    for (const f of [-1, 1]) {
      hand.add(mesh(rbox(0.05, 0.16, 0.12, 0.02), mat.dark, 'Finger', 0.07 * f, -0.13, 0));
    }
    arm.add(hand);
    robot.add(arm);
  }

  // --- Голова ---
  const head = new THREE.Group();
  head.name = 'Head';
  head.position.y = 2.62;
  head.add(mesh(new THREE.CylinderGeometry(0.11, 0.14, 0.14, 20), mat.dark, 'Neck', 0, -0.12, 0));
  head.add(mesh(rbox(0.72, 0.52, 0.6, 0.18), mat.body, 'Skull', 0, 0.2, 0));
  head.add(mesh(rbox(0.6, 0.26, 0.06, 0.1), mat.dark, 'Visor', 0, 0.22, 0.29));
  for (const side of [-1, 1]) {
    const eye = mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.03, 24), mat.glow, 'Eye', 0.14 * side, 0.22, 0.33);
    eye.rotation.x = Math.PI / 2;
    head.add(eye);
    const ear = mesh(new THREE.CylinderGeometry(0.1, 0.1, 0.08, 24), mat.accent, 'Ear', 0.39 * side, 0.2, 0);
    ear.rotation.z = Math.PI / 2;
    head.add(ear);
  }
  head.add(mesh(new THREE.CylinderGeometry(0.015, 0.015, 0.3, 8), mat.dark, 'Antenna', 0.18, 0.6, -0.05));
  head.add(mesh(new THREE.SphereGeometry(0.05, 16, 12), mat.accent, 'AntennaTip', 0.18, 0.77, -0.05));
  robot.add(head);

  return robot;
}

// Скруглённый параллелепипед на основе ExtrudeGeometry со скосом.
function roundedBox(w, h, d, r) {
  r = Math.min(r, w / 2 - 0.001, h / 2 - 0.001, d / 2 - 0.001);
  const shape = new THREE.Shape();
  const x = -w / 2 + r, y = -h / 2 + r, iw = w - 2 * r, ih = h - 2 * r;
  shape.moveTo(x, y - r);
  shape.lineTo(x + iw, y - r);
  shape.quadraticCurveTo(x + iw + r, y - r, x + iw + r, y);
  shape.lineTo(x + iw + r, y + ih);
  shape.quadraticCurveTo(x + iw + r, y + ih + r, x + iw, y + ih + r);
  shape.lineTo(x, y + ih + r);
  shape.quadraticCurveTo(x - r, y + ih + r, x - r, y + ih);
  shape.lineTo(x - r, y);
  shape.quadraticCurveTo(x - r, y - r, x, y - r);
  const geo = new THREE.ExtrudeGeometry(shape, {
    depth: d - 2 * r, bevelEnabled: true, bevelThickness: r, bevelSize: r * 0.999,
    bevelSegments: 4, curveSegments: 6,
  });
  geo.translate(0, 0, -(d - 2 * r) / 2);
  // Сшиваем вершины, чтобы скосы были гладкими, а не гранёными.
  geo.deleteAttribute('normal');
  geo.deleteAttribute('uv');
  const smooth = mergeVertices(geo, 1e-4);
  smooth.computeVertexNormals();
  return smooth;
}
