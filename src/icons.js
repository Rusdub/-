/* Картинки для карточек объектов (встроенный SVG — работает офлайн) */
const W = 'stroke-linecap="round" stroke-linejoin="round"';
const trunk = '#8a5a3a', leaf = '#7fa84a', leaf2 = '#5f8a35', stone = '#9a8f84';

export const STYLES = [
  { id: 'tree', name: 'Дерево', svg: `<svg viewBox="0 0 100 100"><g ${W}>
    <circle cx="50" cy="34" r="22" fill="${leaf2}"/><circle cx="34" cy="44" r="15" fill="${leaf}"/><circle cx="66" cy="42" r="16" fill="${leaf}"/><circle cx="50" cy="26" r="14" fill="${leaf}"/>
    <path d="M50 92 L50 50 M50 64 L36 48 M50 58 L64 46" stroke="${trunk}" stroke-width="7" fill="none"/>
    <ellipse cx="50" cy="93" rx="24" ry="4" fill="#3b3029"/></g></svg>` },
  { id: 'branch', name: 'Ветка с листьями', svg: `<svg viewBox="0 0 100 100"><g ${W}>
    <path d="M12 78 C34 70 52 56 88 26" stroke="${trunk}" stroke-width="5" fill="none"/>
    <path d="M44 61 C46 48 40 40 34 36 M64 45 C72 46 80 52 84 58" stroke="${trunk}" stroke-width="3" fill="none"/>
    ${[[30, 70, -30], [40, 58, 30], [33, 37, -60], [55, 52, -20], [62, 40, 40], [76, 34, -40], [83, 57, 20], [88, 24, 10], [22, 74, 40]].map(([x, y, a]) => `<ellipse cx="${x}" cy="${y}" rx="9" ry="4" fill="${leaf}" transform="rotate(${a} ${x} ${y})"/>`).join('')}
  </g></svg>` },
  { id: 'bonsai', name: 'Бонсай', svg: `<svg viewBox="0 0 100 100"><g ${W}>
    <path d="M50 84 C42 70 60 62 50 50 C44 42 52 36 58 32" stroke="${trunk}" stroke-width="7" fill="none"/>
    <path d="M50 58 L30 52" stroke="${trunk}" stroke-width="4"/>
    <ellipse cx="62" cy="28" rx="20" ry="9" fill="${leaf2}"/><ellipse cx="28" cy="48" rx="15" ry="7" fill="${leaf}"/><ellipse cx="70" cy="48" rx="13" ry="6" fill="${leaf}"/>
    <path d="M28 84 H72 L66 94 H34 Z" fill="#6b4a36"/></g></svg>` },
  { id: 'stone', name: 'Камень', svg: `<svg viewBox="0 0 100 100"><g ${W}>
    <path d="M18 86 C12 66 22 42 42 34 C56 28 76 36 82 56 C88 74 80 88 62 90 C46 92 24 92 18 86 Z" fill="${stone}"/>
    <path d="M34 50 C40 46 48 46 52 50 M58 66 C64 62 70 64 72 70" stroke="#7d736a" stroke-width="3" fill="none"/>
    <ellipse cx="50" cy="92" rx="34" ry="4" fill="#3b3029"/></g></svg>` },
  { id: 'bird', name: 'Птица на ветке', svg: `<svg viewBox="0 0 100 100"><g ${W}>
    <path d="M8 74 C30 70 60 70 92 62" stroke="${trunk}" stroke-width="5" fill="none"/>
    <ellipse cx="30" cy="66" rx="7" ry="3" fill="${leaf}" transform="rotate(-20 30 66)"/><ellipse cx="80" cy="58" rx="8" ry="3" fill="${leaf}" transform="rotate(20 80 58)"/>
    <path d="M38 52 C40 38 54 32 64 38 C70 30 80 32 80 40 L88 42 L80 46 C78 58 66 66 52 64 L36 70 L42 60 Z" fill="#c9a45c"/>
    <circle cx="74" cy="39" r="2" fill="#2a1f18"/><path d="M50 52 C56 48 64 50 66 56" stroke="#a5843f" stroke-width="3" fill="none"/>
    <path d="M58 64 L56 72 M66 63 L66 71" stroke="#6b4a36" stroke-width="2"/></g></svg>` },
  { id: 'wave', name: 'Волна', svg: `<svg viewBox="0 0 100 100"><g ${W}>
    <path d="M8 80 C20 80 22 56 40 52 C56 48 66 62 58 70 C52 76 44 70 48 64 C60 74 76 48 92 52 L92 88 L8 88 Z" fill="#4f86a8"/>
    <path d="M8 88 C30 78 60 92 92 80 L92 92 L8 92 Z" fill="#3a6d8c"/>
    <path d="M40 52 C56 48 66 62 58 70" stroke="#cfe6f2" stroke-width="3" fill="none"/></g></svg>` },
];

export const LAMP_ICONS = {
  point: `<svg viewBox="0 0 60 40"><circle cx="14" cy="20" r="3" fill="#ffe7a8"/><path d="M17 20 L56 6 M17 20 L56 34" stroke="#ffe7a8" stroke-width="1.5"/><rect x="40" y="14" width="6" height="12" fill="#1d1915"/><rect x="54" y="2" width="3" height="36" fill="#cbbfa9"/><rect x="54" y="13" width="3" height="14" fill="#1d1915"/></svg>`,
  soft: `<svg viewBox="0 0 60 40"><circle cx="14" cy="20" r="8" fill="#ffe7a8" opacity=".9"/><path d="M18 13 L56 4 M18 27 L56 36" stroke="#ffe7a8" stroke-width="1.5" opacity=".7"/><rect x="40" y="14" width="6" height="12" fill="#1d1915"/><rect x="54" y="2" width="3" height="36" fill="#cbbfa9"/><rect x="54" y="11" width="3" height="18" fill="#6b5d50"/><rect x="54" y="15" width="3" height="10" fill="#1d1915"/></svg>`,
};
