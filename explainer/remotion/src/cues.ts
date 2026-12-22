import {FPS, LEAD} from './theme';
import type {SceneSpec} from './types';

const ONES: Record<string, string> = {one: '1', two: '2', three: '3', four: '4', five: '5', six: '6', seven: '7', eight: '8', nine: '9', ten: '10'};
export const norm = (s: string) => { const x = s.toLowerCase().replace(/[^a-z0-9%£$.]/g, '').replace(/^[£$]|\.$|%$/g, ''); return ONES[x] ?? x; };
const STOP = new Set(['the', 'a', 'an', 'of', 'to', 'and', 'or', 'in', 'on', 'it', 'is', 'for', 'your', 'you', 'its']);
export const toks = (s: string) => s.replace(/\*/g, '').split(/[\s\-–]+/).map(norm).filter(Boolean);
const same = (a: string, b: string) => a === b || (a.length > 3 && b.length > 3 && (a.startsWith(b) || b.startsWith(a)));

/** Frame at which each phrase is spoken, in order. Phrases that aren't spoken are spread between their neighbours. */
export const cues = (sc: SceneSpec, phrases: string[], first = LEAD): number[] => {
  const ws = sc.words.map((w) => norm(w.w));
  let from = 0;
  const hit = phrases.map((p) => {
    const want = toks(p).filter((t) => !STOP.has(t));
    for (let i = from; i < ws.length; i++) if (want.some((t) => same(ws[i], t))) { from = i + 1; return LEAD + Math.round(sc.words[i].s * FPS) - 4; }
    return null;
  });
  const end = LEAD + sc.dur * FPS * 0.8;
  const out: number[] = [];
  hit.forEach((h, i) => {
    if (h !== null) { out.push(Math.max(h, i ? out[i - 1] + 5 : 0)); return; }
    const prev = i ? out[i - 1] : first - 12;
    let j = i; while (j < hit.length && hit[j] === null) j++;
    const next = j < hit.length ? (hit[j] as number) : Math.max(end, prev + 12);
    out.push(Math.round(prev + Math.min(28, Math.max(5, (next - prev) / (j - i + 1)))));
  });
  return out;
};
export const overlap = (a: string, b: string) => { const x = toks(a), y = toks(b); return x.filter((t) => y.some((u) => same(t, u))).length / Math.max(1, y.length); };
