// Проверка ажура: тень = слово светом внутри силуэта, тело замкнутое.
import { generate } from '../src/engine/generator.js';
const R = 110, C = 190, cell = 3.2, ink = new Uint8Array(R*C);
for (let r=0;r<R;r++) for(let c=0;c<C;c++){ const d=Math.hypot(r-55,c-60); if (d<28&&d>16) ink[r*C+c]=1; if (c>=100&&c<=112&&r>=15&&r<=95) ink[r*C+c]=1; if (r>=84&&r<=95&&c>=100&&c<=150) ink[r*C+c]=1; }
for (const style of ['vase','lamp','sphere','lantern']) {
  const d = generate({ params: { style, lush: 0.6, seed: 7, s0:0.45, D: 900, lampX: 150, lampY: 15, Wb: 15+0, lampDiam:8, wordX: 0, dilMM:1.5 }, R, C, cell, ink }).msg;
  let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9,z0=1e9,z1=-1e9; for(let j=0;j<d.pos.length;j+=3){x0=Math.min(x0,d.pos[j]);x1=Math.max(x1,d.pos[j]);y0=Math.min(y0,d.pos[j+1]);y1=Math.max(y1,d.pos[j+1]);z0=Math.min(z0,d.pos[j+2]);z1=Math.max(z1,d.pos[j+2]);}
  const m=d.metrics;
  // watertight
  const E=new Map(); const I=d.idx; for(let t=0;t<I.length;t+=3)for(let k=0;k<3;k++){const a=I[t+k],b=I[t+(k+1)%3];const u=Math.min(a,b)+','+Math.max(a,b);E.set(u,(E.get(u)||0)+1);} let bad=0; for(const v of E.values()) if(v!==2) bad++;
  if (bad || m.iou < 0.97) process.exitCode = 1;
  console.log(style.padEnd(8), m.ms+'ms', 'IoU', (m.iou*100).toFixed(1), 'bridges', m.nBridges, 'grid', m.grid, 'size', (x1-x0)|0,(z1-z0)|0,(y1-y0)|0, 'y0',y0.toFixed(1), 'vol', m.vol.toFixed(0), 'badEdges', bad);
}
if (process.exitCode) process.exit(1);
