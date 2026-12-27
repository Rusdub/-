/** где растение касается стола: точки ног, не чаще 7 мм */
export function feetOf(soups, y = 5.5) { const F = []; for (const S of soups) for (let j = 0; j < S.length; j += 3) if (S[j + 1] < y && !F.some(f => Math.hypot(f[0] - S[j], f[1] - S[j + 2]) < 7)) F.push([S[j], S[j + 2]]); return F; }
