/* Иллюстрации и тонкие линейные иконки (всё встроено — офлайн) */
export const GROUPS = [
  { id: 'nature', name: 'Природа', note: 'ветки и корни растут внутри букв, листья — ребром к свету' },
  { id: 'lace', name: 'Ажур', note: 'цельный предмет со сквозными каналами: слово появляется светом внутри тени' },
  { id: 'plastic', name: 'Пластика', note: 'сплошная форма: камень, волна, сложенная лента' },
];
export const STYLES = [
  { id: 'tree', g: 'nature', name: 'Дерево', img: './img/obj_tree.jpg' },
  { id: 'branch', g: 'nature', name: 'Ветка с листьями', img: './img/obj_branch.jpg' },
  { id: 'bonsai', g: 'nature', name: 'Бонсай', img: './img/obj_bonsai.jpg' },
  { id: 'bush', g: 'nature', name: 'Куст', img: './img/obj_bush.jpg' },
  { id: 'bird', g: 'nature', name: 'Птица на ветке', img: './img/obj_bird.jpg' },
  { id: 'coral', g: 'nature', name: 'Коралл', img: './img/obj_coral.jpg' },
  { id: 'roots', g: 'nature', name: 'Корни, лианы', img: './img/obj_roots.jpg' },
  { id: 'vase', g: 'lace', name: 'Ваза', img: './img/obj_vase.jpg' },
  { id: 'lamp', g: 'lace', name: 'Абажур', img: './img/obj_lamp.jpg' },
  { id: 'sphere', g: 'lace', name: 'Шар', img: './img/obj_sphere.jpg' },
  { id: 'lantern', g: 'lace', name: 'Фонарь', img: './img/obj_lantern.jpg' },
  { id: 'stone', g: 'plastic', name: 'Камень', img: './img/obj_stone.jpg' },
  { id: 'wave', g: 'plastic', name: 'Волна', img: './img/obj_wave.jpg' },
  { id: 'ribbon', g: 'plastic', name: 'Складки', img: './img/obj_ribbon.jpg' },
];

const P = {
  back: '<path d="M15 5l-7 7 7 7M8 12h12"/>',
  check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  checkHex: '<path d="M12 2.5l8.2 4.75v9.5L12 21.5l-8.2-4.75v-9.5z"/><path d="M8 12.2l2.8 2.8L16 9.6"/>',
  more: '<circle cx="5" cy="12" r="1.2"/><circle cx="12" cy="12" r="1.2"/><circle cx="19" cy="12" r="1.2"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  close: '<path d="M6 6l12 12M18 6L6 18"/>',
  image: '<rect x="3.5" y="4.5" width="17" height="15" rx="2"/><circle cx="9" cy="10" r="1.6"/><path d="M4 17l5-4.5 4 3.5 3-2.5 4 3.5"/>',
  mini: '<path d="M2.5 19.5h19M4.5 19.5v-6l4.2-3.4 4.2 3.4v6M17.2 19.5v-4.2"/><circle cx="17.2" cy="11.6" r="3.4"/><path d="M7.6 19.5v-3h2.2v3"/>',
  cube: '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><path d="M4 7.5l8 4.5 8-4.5M12 12v9"/>',
  leaf: '<path d="M5 19c0-8 5-13 14-14-1 9-6 14-14 14z"/><path d="M5 19l8-8"/>',
  angle: '<path d="M5 4v15h15"/><path d="M5 12a7 7 0 0 1 7 7"/>',
  height: '<path d="M12 3v18M8.5 6.5L12 3l3.5 3.5M8.5 17.5L12 21l3.5-3.5"/>',
  width: '<path d="M3 12h18M6.5 8.5L3 12l3.5 3.5M17.5 8.5L21 12l-3.5 3.5"/>',
  pos: '<circle cx="12" cy="12" r="3"/><path d="M12 3v4M12 17v4M3 12h4M17 12h4"/>',
  lamp: '<circle cx="12" cy="12" r="7.5"/>',
  download: '<path d="M12 4v11M7.5 10.5L12 15l4.5-4.5"/><path d="M4.5 16.5v3h15v-3"/>',
  share: '<circle cx="6" cy="12" r="2.4"/><circle cx="17.5" cy="6" r="2.4"/><circle cx="17.5" cy="18" r="2.4"/><path d="M8.2 10.9l7.1-3.7M8.2 13.1l7.1 3.7"/>',
  palette: '<path d="M12 3.5a8.5 8.5 0 1 0 0 17c1.3 0 1.7-1 1.2-2-.6-1.2.1-2.5 1.5-2.5H17a3.5 3.5 0 0 0 3.5-3.5c0-5-3.8-9-8.5-9z"/><circle cx="7.8" cy="11" r="1.1"/><circle cx="10.5" cy="7.5" r="1.1"/><circle cx="14.8" cy="7.8" r="1.1"/>',
  file: '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/><path d="M12 10.5l3.5 2v4L12 18.5l-3.5-2v-4z"/><path d="M8.5 12.5L12 14.5l3.5-2M12 14.5v4"/>',
  fileLines: '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 12h6M9 15h6M9 18h4"/>',
  ruler: '<rect x="7" y="2.5" width="10" height="19" rx="1"/><path d="M7 6h3M7 9h4M7 12h3M7 15h4M7 18h3"/>',
  scale: '<path d="M12 4v16M7 20h10M5 7h14"/><path d="M5 7l-3 7a3 3 0 0 0 6 0zM19 7l-3 7a3 3 0 0 0 6 0z"/>',
  bed: '<path d="M3 18V6M21 18V10M3 14h18M3 18h18"/><rect x="6" y="9.5" width="6" height="4.5" rx="1"/>',
  scheme: '<path d="M3 4h18M7 4l5 15 5-15"/><circle cx="12" cy="19" r="1.8"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  book: '<path d="M4 5.5C7 4 10 4 12 6c2-2 5-2 8-.5V19c-3-1.5-6-1.5-8 .5-2-2-5-2-8-.5z"/><path d="M12 6v13.5"/>',
  trash: '<path d="M4.5 7h15M9.5 7V4.5h5V7M6.5 7l1 13h9l1-13"/>',
  pen: '<path d="M14.5 3.5l6 6-9.5 9.5-6 1 1-6z"/><path d="M5 19l5-5"/><circle cx="11" cy="13" r="1.2"/>',
  treeL: '<path d="M12 21V11M12 15l-4-3M12 13l4-3M12 11l-2.5-4M12 11l2.5-4"/><path d="M6 12.5a4 4 0 0 1 1-7.5 5 5 0 0 1 10 0 4 4 0 0 1 1 7.5"/><path d="M8.5 21h7"/>',
  lantern: '<path d="M12 2v3M9.5 5h5M8 7.5h8M9 19.5h6M12 19.5v2.5"/><path d="M8 7.5c-2.5 3.5-2.5 8.5 0 12h8c2.5-3.5 2.5-8.5 0-12"/><path d="M12 7.5v12M9.8 7.5c-1.2 3.5-1.2 8.5 0 12M14.2 7.5c1.2 3.5 1.2 8.5 0 12"/>',
  home: '<path d="M4 11.5L12 4.5l8 7"/><path d="M6.5 10v9h11v-9"/><path d="M10.5 19v-5h3v5"/>',
  play: '<path d="M8 5.5v13l10.5-6.5z"/>',
  eye: '<path d="M2 12s3.6-6.5 10-6.5S22 12 22 12s-3.6 6.5-10 6.5S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  pin: '<path d="M9 3h6l-1 6 3.5 3.5v1.5h-11V12.500L10 9z"/><path d="M12 14v7"/>',
  pinOn: '<path fill="currentColor" d="M9 3h6l-1 6 3.5 3.5v1.500h-11V12.500L10 9z"/><path d="M12 14v7"/>',
  rotate: '<path d="M20 12a8 8 0 1 1-2.3-5.6"/><path d="M20 4v4.5h-4.5"/>',
};
export const I = (name, cls = 'i') => `<svg class="${cls}" viewBox="0 0 24 24" aria-hidden="true">${P[name] || ''}</svg>`;

/* Тонкий орнамент: ромб-узел (казахский «қошқар мүйіз» упрощённо) */
export const KNOT = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.2"><path d="M12 2l4 4-4 4-4-4zM12 14l4 4-4 4-4-4zM2 12l4-4 4 4-4 4zM14 12l4-4 4 4-4 4z"/><path d="M12 8l4 4-4 4-4-4z"/></svg>';
export const DIAMOND = '<svg viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="1.2"><path d="M7 1l6 6-6 6-6-6z"/><path d="M7 4.5L9.5 7 7 9.5 4.5 7z"/></svg>';
export const CORNER = '<svg viewBox="0 0 84 84" fill="none" stroke="currentColor" stroke-width="1"><path d="M2 82V2h80"/><path d="M8 82V8h74"/><path d="M14 60V14h46"/><path d="M14 30h16V14"/><path d="M20 40h18V20"/><circle cx="14" cy="14" r="2"/></svg>';
export const divider = () => `<div class="divider">${DIAMOND}</div>`;
