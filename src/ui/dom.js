export function el(tag, cls, ...kids) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  e.append(...kids);
  return e;
}
// "[E] yerə en" -> key cap + text
export const keyText = s => s.split(/(\[[^\]]+\])/).filter(Boolean).map(t => t[0] === '[' ? el('span', 'o-key', t.slice(1, -1)) : t);
