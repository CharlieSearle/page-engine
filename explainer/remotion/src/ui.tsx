import React from 'react';
import {AbsoluteFill, Sequence, interpolate, spring, staticFile, useCurrentFrame} from 'remotion';
import {Audio} from '@remotion/media';
import {FPS, LEAD, alpha, useStyle} from './theme';
import type {SceneSpec, Word} from './types';

export const pop = (f: number, s: number, damping = 14) => spring({frame: f - s, fps: FPS, config: {damping, stiffness: 190, mass: 0.7}});
export const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

let ctx: CanvasRenderingContext2D | null = null;
export const measure = (t: string, font: string, weight: number, size: number, track = 0) => {
  ctx = ctx ?? document.createElement('canvas').getContext('2d')!;
  ctx.font = `${weight} ${size}px ${font}`;
  return ctx.measureText(t).width + t.length * track * size;
};
type Tok = {w: string; hot: boolean};
const tokenize = (s: string): Tok[] => s.split('*').flatMap((p, i) => p.split(/\s+/).filter(Boolean).map((w) => ({w, hot: i % 2 === 1})));
const GAP = 0.24, TRACK = -0.032;
const wrap = (tk: Tok[], widths: number[], gap: number, maxW: number) => {
  const lines: number[][] = []; let cur: number[] = [], w = 0;
  tk.forEach((_, i) => { const n = cur.length ? w + gap + widths[i] : widths[i]; if (cur.length && n > maxW) { lines.push(cur); cur = [i]; w = widths[i]; } else { cur.push(i); w = n; } });
  if (cur.length) lines.push(cur);
  return lines;
};
/** Largest size at which the text fits width x height, with evenly balanced lines, so nothing can run off screen. */
export const fit = (text: string, o: {w: number; h: number; max: number; min?: number; font: string; weight: number; lh?: number}) => {
  const tk = tokenize(text), lh = o.lh ?? 1.06, base = tk.map((t) => measure(t.w, o.font, o.weight, 100, TRACK));
  let size = o.max;
  for (; size > (o.min ?? 22); size -= 2) {
    const ws = base.map((b) => (b * size) / 100);
    if (Math.max(...ws, 0) <= o.w && wrap(tk, ws, GAP * size, o.w).length * size * lh <= o.h) break;
  }
  const ws = base.map((b) => (b * size) / 100), n = wrap(tk, ws, GAP * size, o.w).length;
  let W = o.w;
  while (W > o.w * 0.5 && Math.max(...ws) <= W - 10 && wrap(tk, ws, GAP * size, W - 10).length === n) W -= 10;
  return {tk, size, lh, lines: wrap(tk, ws, GAP * size, W), height: n * size * lh};
};

export const Fit: React.FC<{text: string; w: number; h: number; max: number; at?: number; stagger?: number; starts?: number[]; font?: string; weight?: number; color?: string; align?: 'left' | 'center'; plain?: boolean; lh?: number}> = (p) => {
  const st = useStyle(), f = useCurrentFrame();
  const font = p.font ?? st.font, weight = p.weight ?? 900;
  const r = React.useMemo(() => fit(p.text, {w: p.w, h: p.h, max: p.max, font, weight, lh: p.lh ?? (st.marker && !p.plain ? 1.16 : 1.06)}), [p.text, p.w, p.h, p.max, font, weight, p.lh, st.marker, p.plain]);
  return (
    <div style={{fontFamily: font, fontWeight: weight, fontSize: r.size, lineHeight: r.lh, letterSpacing: `${TRACK}em`, color: p.color ?? st.fg, textAlign: p.align ?? 'left', width: p.w}}>
      {r.lines.map((ln, k) => (
        <div key={k} style={{display: 'flex', gap: `${GAP}em`, justifyContent: p.align === 'center' ? 'center' : 'flex-start', whiteSpace: 'nowrap'}}>
          {ln.map((i, pos) => {
            const q = pop(f, p.starts ? p.starts[i] : (p.at ?? 0) + i * (p.stagger ?? 1.5), 17), t = r.tk[i];
            const mark = t.hot && st.marker && !p.plain, joined = mark && pos < ln.length - 1 && r.tk[ln[pos + 1]].hot;
            return (
              <span key={i} style={{position: 'relative', opacity: Math.min(1, q * 1.6), translate: `0px ${(1 - q) * 0.5 * r.size}px`, color: mark ? st.onAcc : t.hot && !p.plain ? st.acc : undefined}}>
                {mark && <span style={{position: 'absolute', zIndex: -1, top: '0.06em', bottom: '0.02em', left: '-0.13em', right: joined ? `-${GAP + 0.02}em` : '-0.13em', background: st.acc, borderRadius: joined ? '0.12em 0 0 0.12em' : pos > 0 && r.tk[ln[pos - 1]].hot ? '0 0.12em 0.12em 0' : '0.12em', scale: `${interpolate(q, [0.2, 1], [0, 1], clamp)} 1`, transformOrigin: 'left'}} />}
                {t.w}
              </span>
            );
          })}
        </div>
      ))}
    </div>
  );
};

export const Sfx: React.FC<{n: 'thud' | 'tick' | 'ding' | 'rise' | 'scan' | 'rattle' | 'whoosh'; at: number; v?: number}> = ({n, at, v = 0.5}) => (
  <Sequence from={Math.max(0, Math.round(at))} layout="none"><Audio src={staticFile(`sfx/${n}.wav`)} volume={v} /></Sequence>
);

export const Bg: React.FC = () => {
  const f = useCurrentFrame(), st = useStyle(), d = -(f * 0.5) % 60;
  const img = {dots: `radial-gradient(${st.line} 2.5px, transparent 2.5px)`, grid: `linear-gradient(${alpha(st.line, 0.55)} 2px, transparent 2px), linear-gradient(90deg, ${alpha(st.line, 0.55)} 2px, transparent 2px)`,
    stripes: `repeating-linear-gradient(115deg, ${alpha(st.line, 0.33)} 0 26px, transparent 26px 78px)`, rings: 'none', none: 'none'}[st.pattern];
  return (
    <AbsoluteFill style={{background: st.bg, overflow: 'hidden'}}>
      {st.pattern === 'rings' ? (
        <svg width={1080} height={1920} style={{position: 'absolute'}}>{Array.from({length: 9}, (_, i) => <circle key={i} cx={900} cy={260} r={((i * 190 + f * 1.1) % 1710)} fill="none" stroke={st.line} strokeWidth={3} opacity={0.6} />)}</svg>
      ) : (
        <div style={{position: 'absolute', inset: -120, backgroundImage: img, backgroundSize: st.pattern === 'stripes' ? undefined : '60px 60px', translate: st.pattern === 'stripes' ? undefined : `0px ${d}px`, opacity: 0.75}} />
      )}
      <div style={{position: 'absolute', left: -200, top: 300, width: 1480, height: 1100, background: `radial-gradient(closest-side, ${alpha(st.acc, 0.1)}, transparent)`}} />
    </AbsoluteFill>
  );
};

const chunk = (ws: Word[]) => {
  const g: Word[][] = []; let c: Word[] = [];
  const len = (x: Word[]) => x.map((w) => w.w).join(' ').length;
  ws.forEach((w) => { if (c.length && (c.length === 3 || len([...c, w]) > 24)) { g.push(c); c = []; } c.push(w); if (/[.,?!:;]$/.test(w.w)) { g.push(c); c = []; } });
  if (c.length) g.push(c);
  for (let i = g.length - 1; i > 0; i--) if (g[i].length === 1 && !/[.?!]$/.test(g[i - 1].at(-1)!.w) && len([...g[i - 1], ...g[i]]) <= 24) { g[i - 1].push(...g[i]); g.splice(i, 1); }
  return g;
};
export const Captions: React.FC<{sc: SceneSpec}> = ({sc}) => {
  const st = useStyle(), f = useCurrentFrame() - LEAD, t = f / FPS;
  const g = React.useMemo(() => chunk(sc.words), [sc.words]);
  if (!g.length) return null;
  let k = 0; g.forEach((x, i) => { if (t >= x[0].s - 0.04) k = i; });
  const p = spring({frame: f - Math.round(g[k][0].s * FPS), fps: FPS, config: {damping: 16, stiffness: 260}});
  let lit = -1; g[k].forEach((w, i) => { if (t >= w.s - 0.04 && t < Math.max(w.e, w.s + 0.15) + 0.05) lit = i; });
  const full = g[k].map((w) => w.w).join(' '), size = Math.min(66, (66 * 860) / measure(full, st.font, 800, 66));
  return (
    <div style={{position: 'absolute', top: 1385, left: 60, right: 60, height: 90, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.12em', fontFamily: st.font, fontWeight: 800, fontSize: size, letterSpacing: '-0.02em', whiteSpace: 'nowrap', scale: String(0.86 + 0.14 * p)}}>
      {g[k].map((w, i) => {
        const on = i === lit, box = st.caps === 'box';
        return <span key={i} style={{padding: '0.02em 0.09em', borderRadius: '0.16em', background: on && box ? st.acc : 'transparent', color: on ? (box ? st.onAcc : st.acc) : st.fg, textShadow: on && box ? 'none' : `0 4px 24px ${st.bg}`}}>{w.w}</span>;
      })}
    </div>
  );
};

/** Content area: clear of TikTok/Instagram's top bar, side buttons and caption. */
export const Stage: React.FC<{children: React.ReactNode; gap?: number; justify?: 'center' | 'flex-start'; dur: number}> = ({children, gap = 48, justify = 'center', dur}) => {
  const f = useCurrentFrame();
  return <div style={{position: 'absolute', left: 80, top: 225, width: 920, height: 1125, display: 'flex', flexDirection: 'column', justifyContent: justify, gap, scale: String(interpolate(f, [0, dur], [1, 1.025], clamp))}}>{children}</div>;
};
export const Card: React.FC<{p: number; hot?: boolean; border?: string; style?: React.CSSProperties; children: React.ReactNode}> = ({p, hot, border, style, children}) => {
  const st = useStyle();
  return <div style={{borderRadius: 40, background: hot ? st.acc : st.card, border: `3px solid ${border ?? (hot ? st.acc : st.line)}`, color: hot ? st.onAcc : st.fg, opacity: Math.min(1, p * 1.8), ...style}}>{children}</div>;
};
export const Kicker: React.FC<{text?: string; center?: boolean}> = ({text, center}) => { const st = useStyle(); return text ? <Fit text={text.toUpperCase()} w={920} h={60} max={44} weight={700} color={st.mut} plain align={center ? 'center' : 'left'} lh={1.2} /> : null; };
