/* ОТБОР. Строение модели не задано заранее: оно записано в генах, гены — случайные, а лучших выбирает физика.
   1. Рождается несколько случайных особей, каждая вырастает по своим генам (crown.js).
   2. Каждую оценивает расчёт: свет (совпадение тени), тяжесть (опора каждого слоя при печати, устойчивость),
      прочность на изгиб.
   3. Лучшие скрещиваются и мутируют, слабые отбрасываются.
   Одни и те же гены + номер = одна и та же модель, поэтому удачную можно закрепить. */
export const GENES = {
  // имя: [от, до] — широкие пределы, стиль их только сужает
  crotch: [0.08, 0.62],    // высота развилки ствола
  sway: [0, 2.6],          // изгиб ствола
  twist: [0, 1.6],         // закрутка ствола, оборотов
  merge: [0.08, 0.9],      // ветвиться поздно (общий ствол) или рано (пучок)
  gnarl: [0, 1.6],         // насколько ветви петляют
  limbs: [2, 9],           // сколько главных ветвей
  stand: [8, 170],         // «цена» нового ствола: мало — роща, много — одно дерево
  depth: [0.5, 1.05],      // глубина кроны
  peak: [0.02, 0.45],      // где крона шире: внизу или вверху
  prop: [26, 48],          // допустимый вылет до постоянной опоры, мм печати
  leaf: [0.7, 1.45],       // размер листа
  aspect: [0.42, 1.5],     // узкий или круглый лист
  shape: [0.62, 1.15],     // где лист шире
  tilt: [0.45, 1.35],      // разворот листьев
  bloom: [0.35, 0.85],     // какую долю слова рисуют цветы
  size: [0.7, 1.15],       // размер цветов
  open: [0.35, 1],         // бутоны или распустились
  full: [0.2, 1],          // сколько лепестков у розы
};
const NARROW = {
  tree: { stand: [60, 170], crotch: [0.2, 0.62] },
  bonsai: { stand: [80, 170], sway: [1.4, 3], twist: [0.4, 1.8], leaf: [0.55, 0.9], aspect: [1, 1.6] },
  branch: { stand: [90, 170], leaf: [1.2, 1.8], aspect: [0.4, 0.8], limbs: [2, 5] },
  sakura: { stand: [60, 170], crotch: [0.2, 0.6], sway: [0.4, 2.6], leaf: [0.6, 1], bloom: [0.5, 0.88] },
  magnolia: { stand: [60, 170], crotch: [0.2, 0.55], sway: [0.2, 2], leaf: [0.7, 1.1], bloom: [0.45, 0.8] },
  rose: { stand: [8, 45], crotch: [0.05, 0.12], sway: [0, 0.6], merge: [0.5, 1], leaf: [0.7, 1.2], bloom: [0.45, 0.85] },
  tulip: { stand: [8, 45], crotch: [0.05, 0.12], sway: [0, 0.3], merge: [0.5, 1], leaf: [0.9, 1.4], aspect: [0.4, 0.7], bloom: [0.45, 0.8] },
  jasmine: { stand: [8, 45], crotch: [0.05, 0.12], sway: [0, 0.9], merge: [0.5, 1], leaf: [0.7, 1.1], bloom: [0.45, 0.85] },
  bush: { stand: [8, 45], crotch: [0.05, 0.12], sway: [0, 0.6], merge: [0.5, 1] },
};
export const rngOf = (seed) => { let a = (seed * 2654435761) >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
const range = (style, k) => NARROW[style]?.[k] || GENES[k];
const r3 = (v) => Math.round(v * 1000) / 1000;
export function randomGenes(style, rnd) { const g = {}; for (const k in GENES) { const [a, b] = range(style, k); g[k] = r3(a + (b - a) * rnd()); } return g; }
export function breed(style, A, B, rnd) {
  const g = {};
  for (const k in GENES) { const [a, b] = range(style, k); let v = rnd() < 0.5 ? A[k] : B[k]; if (rnd() < 0.35) v += (b - a) * 0.35 * (rnd() + rnd() - 1); g[k] = r3(Math.min(b, Math.max(a, v))); }
  return g;
}
/** Приспособленность: тень важнее всего, но висящее в воздухе, хрупкое и валкое не выживает */
export function fitness(m) {
  const grip = Math.min(1, (m.holdN || 0) / 1), stable = Math.min(1, (m.tip || 0) / 15);
  return m.iou - 0.5 * Math.min(2, (m.parts || 1) - 1) - 0.12 * (m.air || 0) - 0.025 * (m.over || 0) + 0.05 * grip + 0.05 * stable - 0.002 * (m.snaps || 0);
}
/** evaluate({genes, seed}) → Promise<результат с .metrics>. onBest: первая годная особь — сразу, чтобы рост начался без ожидания;
    потом победитель, если он заметно лучше показанной. */
export async function evolve({ style, seed, evaluate, lanes = 1, founders = 5, gens = 1, kids = 4, onBest = () => {}, onStep = () => {}, alive = () => true }) {
  const rnd = rngOf(seed), pool = [], total = founders + gens * kids; let done = 0, shown = null;
  const batch = async (list, gen) => {
    const q = [...list];
    await Promise.all(Array.from({ length: Math.min(lanes, q.length) }, async () => {
      while (q.length && alive()) {
        const one = q.shift(), out = await evaluate(one); if (!alive() || !out) return;
        done++; const it = { ...one, out, gen, fit: fitness(out.metrics) }; pool.push(it); onStep(done, total, gen); if (!shown && !out.metrics.air && out.metrics.iou > 0.74) { shown = it; onBest(it, gen); }
      }
    }));
    if (!alive()) return;
    // сортировка с опорой на номер особи: итог не зависит от того, какой поток успел раньше
    pool.sort((a, b) => b.fit - a.fit || a.seed - b.seed); for (const x of pool.slice(4)) x.out = x.out && { metrics: x.out.metrics };
  };
  const born = (genes) => ({ genes, seed: 1 + Math.floor(rnd() * 99990) });
  await batch(Array.from({ length: founders }, () => born(randomGenes(style, rnd))), 0);
  for (let g = 1; g <= gens && alive(); g++) {
    const par = pool.slice(0, 3), next = [];
    for (let k = 0; k < kids; k++) { const a = par[k % par.length], b = par[(k + 1 + Math.floor(rnd() * 2)) % par.length]; next.push(born(breed(style, a.genes, b.genes, rnd))); }
    await batch(next, g);
  }
  if (alive() && pool.length && pool[0] !== shown && (!shown || pool[0].fit > shown.fit + 0.006)) onBest(pool[0], gens);
  return pool;
}
