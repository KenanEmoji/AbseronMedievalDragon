// Loads the baked Absheron world (tools/bake-world.mjs).
import { loadAsset } from '../core/assets.js';
async function gunzip(path) { const b = await loadAsset(path); return new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()); }
export async function loadAbseron(onStep = () => { }) {
  const m = JSON.parse(new TextDecoder().decode(await loadAsset('world/world.json'))), n = m.N * m.N; onStep(.1); const [h, a, b, it] = await Promise.all(['height', 's1', 's2', 'items'].map(f => gunzip(`world/${f}.bin`))); onStep(.6);
  const H = new Float32Array(n), k = (m.mx - m.mn) / 65535; for (let i = 0, v = 0; i < n; i++) { const d = h[i] | h[n + i] << 8; v = i % m.N ? (v + d) & 65535 : d; H[i] = m.mn + v * k; }
  const planes = q => { const o = new Uint8Array(n * 4); for (let c = 0; c < 4; c++) for (let i = 0, v = 0, p = c * n; i < n; i++) { v = i % m.N ? (v + q[p + i]) & 255 : q[p + i]; o[i * 4 + c] = v; } return o; }; const s1 = planes(a), s2 = planes(b); onStep(.9);
  const f = new Float32Array(it.buffer, it.byteOffset, m.count * 6), items = []; for (let i = 0; i < m.count; i++) { const q = i * 6; items.push({ n: m.names[f[q]], x: f[q + 1], y: f[q + 2], z: f[q + 3], r: f[q + 4], s: f[q + 5] }); }
  return { N: m.N, cell: m.cell, H, s1, s2, sea: true, items, places: m.places, people: m.people, caravans: m.caravans, gulls: m.gulls, flames: m.flames.map(q => ({ x: q[0], y: q[1], z: q[2], s: q[3], f: q[4] })), roads: m.roads, spawn: m.spawn, menu: m.menu };
}
