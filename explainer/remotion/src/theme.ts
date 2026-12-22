import {createContext, useContext} from 'react';
import type {Theme} from './types';

export const FPS = 30, LEAD = 8, TRANS = 10;
const rgb = (h: string) => { const s = h.replace('#', ''); const x = s.length === 3 ? [...s].map((c) => c + c).join('') : s; return [0, 2, 4].map((i) => parseInt(x.slice(i, i + 2), 16)); };
export const lum = (h: string) => { const [r, g, b] = rgb(h).map((v) => { const c = v / 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
export const mix = (a: string, b: string, t: number) => { const x = rgb(a), y = rgb(b); return '#' + x.map((v, i) => Math.round(v + (y[i] - v) * t).toString(16).padStart(2, '0')).join(''); };
export const alpha = (h: string, a: number) => `rgba(${rgb(h).join(',')},${a})`;
export const contrast = (a: string, b: string) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
export const readable = (on: string) => (lum(on) > 0.3 ? '#0D0E12' : '#FFFFFF');

export const makeStyle = (t: Theme, seed: number) => {
  const reddish = rgb(t.accent)[0] > 180 && rgb(t.accent)[1] < 110;
  const blocks = !!t.scene_colours, clear = contrast(t.accent, t.bg) >= 3;
  const bad = blocks ? t.fg : reddish && lum(t.bg) < 0.3 ? '#FF9A3D' : lum(t.bg) > 0.3 ? '#C62828' : '#FF5C5C';
  return {
    accText: clear ? t.accent : t.fg,
    /** A colour set in the script, unless it would vanish into today's background. */
    safe: (c?: string) => (c && contrast(c, t.bg) >= 1.9 ? c : c ? t.fg : t.accent),
    bg: t.bg, fg: t.fg, acc: t.accent, mut: t.muted, onAcc: readable(t.accent),
    card: mix(t.bg, t.fg, blocks ? 0.12 : 0.055), line: mix(t.bg, t.fg, blocks ? 0.3 : 0.16), dim: mix(t.bg, t.fg, 0.24),
    bad,
    font: `"${t.font ?? 'Inter Display'}", Inter, sans-serif`,
    body: `"${t.body_font ?? 'Inter'}", sans-serif`,
    num: `"${t.number_font ?? 'Anton'}", "Inter Display", sans-serif`,
    mono: '"JetBrains Mono", "DejaVu Sans Mono", monospace',
    // look variants, picked from the seed so each video differs but re-renders identically
    pattern: blocks ? 'none' : ['dots', 'grid', 'stripes', 'rings'][seed % 4],
    marker: !clear || Math.floor(seed / 4) % 2 === 1,
    caps: clear ? ['colour', 'box'][Math.floor(seed / 8) % 2] : 'box',
    moves: Math.floor(seed / 16) % 3,
    seed,
  };
};
export type Style = ReturnType<typeof makeStyle>;
export const StyleCtx = createContext<Style>(null as unknown as Style);
export const useStyle = () => useContext(StyleCtx);
