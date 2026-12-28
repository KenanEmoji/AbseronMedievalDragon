// Reads files from public/. The single-file build puts them in window.__ASSETS__ as base64.
const base = (import.meta.env && import.meta.env.BASE_URL) || './';

export async function loadAsset(path) {
  const packed = globalThis.__ASSETS__;
  if (packed && packed[path]) {
    const r = await fetch('data:application/octet-stream;base64,' + packed[path]);
    return r.arrayBuffer();
  }
  const r = await fetch(base + path);
  if (!r.ok) throw new Error(`${path}: ${r.status}`);
  return r.arrayBuffer();
}

export async function loadImage(path) {
  const type = path.endsWith('.png') ? 'image/png' : path.endsWith('.jpg') ? 'image/jpeg' : 'image/webp';
  const blob = new Blob([await loadAsset(path)], { type });
  return createImageBitmap(blob, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
}
