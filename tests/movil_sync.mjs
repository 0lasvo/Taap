import fs from 'node:fs';
const { combinar, igual } = await import(process.argv[2]);
const casos = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
let mal = 0;
for (const c of casos) {
  const { comb, subidos, recibidos } = combinar(c.local, c.remoto, c.base, c.primera);
  const tablas = Object.keys(c.comb);
  const ok = subidos === c.s && recibidos === c.r && tablas.every(t => igual(comb[t] || {}, c.comb[t]));
  if (!ok) { mal++; if (mal <= 3) console.log('DIFERENCIA', subidos, c.s, recibidos, c.r, JSON.stringify(tablas.filter(t => !igual(comb[t] || {}, c.comb[t])))); }
}
console.log(`${casos.length - mal} / ${casos.length} combinaciones idénticas`);
