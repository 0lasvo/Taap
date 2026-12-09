import fs from 'node:fs';
const { schedule } = await import(process.argv[2]);
const casos = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
let mal = 0, total = 0;
for (const c of casos) for (const p of c.pasos) {
  total++;
  const js = schedule(p.antes, p.g, p.hoy, c.cid), py = p.despues;
  const dif = Object.keys(py).filter(k => !(js[k] === py[k] || (typeof py[k] === 'number' && Math.abs(js[k] - py[k]) < 1e-9)));
  if (dif.length) { mal++; if (mal <= 5) console.log('DIFERENCIA', c.cid, p.hoy, 'g=' + p.g, dif.map(k => `${k}: py=${py[k]} js=${js[k]}`).join(' | ')); }
}
console.log(`${total - mal} / ${total} pasos idénticos`);
