import React from 'react';
import {Easing, interpolate, random, useCurrentFrame} from 'remotion';
import {FPS, LEAD, alpha, mix, readable, useStyle} from './theme';
import {cues, norm, overlap} from './cues';
import {Card, Captions, Fit, Kicker, Sfx, Stage, clamp, fit, measure, pop} from './ui';
import {Icon, Lock, Tick} from './icons';
import {simulate} from './physics';
import type {SceneSpec} from './types';

export type S = {sc: SceneSpec; frames: number; visual: string};
const parts = (t: string) => (t.match(/[^.!?]+[.!?]*\**/g) ?? [t]).map((x) => x.trim()).filter(Boolean);
/** Sentences with *accent* marks kept balanced when a highlighted run spans more than one sentence. */
const sentences = (t: string) => { let open = false; return parts(t).map((p) => { const n = (p.match(/\*/g) ?? []).length; const s = (open ? '*' : '') + p; if (n % 2) open = !open; return s + (open ? '*' : ''); }); };
const WORDNUM: Record<string, string> = {one: '1', two: '2', three: '3', four: '4', five: '5', six: '6', seven: '7', eight: '8', nine: '9', ten: '10', zero: '0'};

/* ---------- choosing a look when the script doesn't name one ---------- */
export const chooseVisual = (sc: SceneSpec, i: number, seed: number, used: Set<string>): string => {
  if (sc.visual) return sc.visual;
  const alt = (a: string, b: string) => { const [x, y] = (seed + i) % 2 ? [b, a] : [a, b]; return used.has(x) ? y : x; };
  if (sc.type === 'hook') { const p = sentences(sc.text ?? ''); return p.length >= 2 && p.length <= 4 && p.every((x) => x.replace(/\*/g, '').split(' ').length <= 5) ? 'cards' : 'kinetic'; }
  if (sc.type === 'number') {
    const n = sc.number ?? 0, plain = !sc.prefix && Number.isInteger(n), suf = sc.suffix ?? '';
    if (suf === '%' && n > 0 && n <= 100) return 'ring';
    if (plain && n >= 12 && n <= 150 && suf === '') return alt('grid', 'drop');
    if (plain && n >= 12 && n <= 150 && suf === '+') return used.has('drop') ? 'big' : 'drop';
    return 'big';
  }
  if (sc.type === 'text') return sc.rows?.length ? 'access' : 'card';
  if (sc.type === 'bars') return (sc.bars ?? []).every((b) => b.label.length <= 12 && b.value.length <= 11) ? alt('columns', 'rows') : 'rows';
  if (sc.type === 'compare') return alt('side', 'stack');
  return 'default';
};

/* ---------- hook ---------- */
const Hook: React.FC<S> = ({sc, frames, visual}) => {
  const st = useStyle(), f = useCurrentFrame(), text = sc.text ?? '';
  const cap = overlap(sc.say, text) < 0.75 || overlap(text, sc.say) < 0.75;
  if (visual === 'cards') {
    const ps = sentences(text), c = cues(sc, ps); c[0] = -8;
    const H = Math.min(315, (1090 - 34 * (ps.length - 1)) / ps.length);
    return <><Stage dur={frames} gap={34}>{ps.map((raw, i) => {
      const hot = raw.includes('*'), clean = raw.replace(/\*/g, '').replace(/[.]$/, ''), [head, ...rest] = clean.split(' ');
      const lead = /^[£$€]?\d[\d,.]*[%+xkmbn]*$/i.test(head) ? head : WORDNUM[head.toLowerCase()], big = lead && rest.length ? lead : null;
      const size = H * 0.74, nw = big ? measure(big, st.num, 400, size) + 38 : 0, q = pop(f, c[i], 13);
      return <Card key={i} p={q} hot={hot} style={{height: H, display: 'flex', alignItems: 'center', gap: 38, padding: '0 46px', scale: String(0.6 + 0.4 * q), rotate: `${(1 - q) * (i % 2 ? 9 : -9)}deg`, boxSizing: 'border-box'}}>
        {big && <span style={{fontFamily: st.num, fontSize: size, lineHeight: 1, color: hot ? st.onAcc : st.accText}}>{big}</span>}
        <Fit text={big ? rest.join(' ') : clean} w={822 - nw} h={H - 50} max={104} at={c[i] - 6} stagger={0} color={hot ? st.onAcc : st.fg} plain /></Card>;
    })}</Stage>{c.map((x, i) => <Sfx key={i} n={i === c.length - 1 ? 'rise' : 'thud'} at={i === c.length - 1 ? x - 4 : x} v={0.45} />)}{cap && <Captions sc={sc} />}</>;
  }
  const words = text.replace(/\*/g, '').split(/\s+/).filter(Boolean);
  const raw = cues(sc, words), starts = words.map((_, i) => Math.min(raw[i], i * 5 + 14) - 14);
  return <><Stage dur={frames} gap={50}>{sc.icon && <Icon name={sc.icon} size={230} color={st.acc} hole={st.bg} draw={pop(f, -4, 30)} />}
    <Fit text={text} w={920} h={sc.icon ? 820 : 1080} max={176} starts={starts} /></Stage><Sfx n="thud" at={0} /><Sfx n="rise" at={8} v={0.3} />{cap && <Captions sc={sc} />}</>;
};

/* ---------- number ---------- */
const NumberScene: React.FC<S> = ({sc, frames, visual}) => {
  const st = useStyle(), f = useCurrentFrame(), target = sc.number ?? 0;
  const dec = Number.isInteger(target) ? 0 : (String(target).split('.')[1] ?? '').length;
  const fmt = (v: number) => `${sc.prefix ?? ''}${v.toLocaleString('en-GB', {minimumFractionDigits: dec, maximumFractionDigits: dec})}${sc.suffix ?? ''}`;
  const spoken = sc.words.find((w) => norm(w.w).replace(/[^0-9.]/g, '') === String(target));
  const land = Math.round(Math.min(frames - 34, Math.max(34, spoken ? LEAD + spoken.s * FPS + 16 : 46))), start = Math.max(0, land - 42);
  const n = interpolate(f, [start, land], [0, target], {...clamp, easing: Easing.out(Easing.cubic)}), bump = 1 + 0.1 * Math.max(0, 1 - Math.abs(f - land - 3) / 6);
  const count = Math.min(150, Math.max(1, Math.round(target))), size = Math.min(130, Math.sqrt((1080 * 440) / count) * 0.92);
  const sim = React.useMemo(() => (visual === 'drop' ? simulate(count, frames, Math.max(24, land - 4), size, st.seed + 7) : null), [visual, count, frames, land, size, st.seed]);
  const Num: React.FC<{w: number; h: number; max: number; color?: string; center?: boolean}> = ({w, h, max, color, center}) => {
    const fs = Math.min(max, h / 1.12, (max * w) / measure(fmt(target), st.num, 400, max));
    return <div style={{fontFamily: st.num, fontSize: fs, lineHeight: 1.12, color: color ?? st.accText, width: w, textAlign: center ? 'center' : 'left', whiteSpace: 'nowrap', scale: String(bump), fontVariantNumeric: 'tabular-nums'}}>{fmt(dec ? n : Math.round(n))}</div>;
  };
  const caption = (w: number, h: number, max: number, center = false) => sc.caption ? <Fit text={sc.caption} w={w} h={h} max={max} at={land - 4} align={center ? 'center' : 'left'} /> : null;

  if (visual === 'drop' && sim) {
    const now = sim[Math.min(f, frames - 1)], bad = sc.tone === 'bad';
    const cols = bad ? [st.bad, st.bad, mix(st.bad, '#FFB347', 0.45), st.acc] : [st.acc, st.acc, mix(st.acc, st.bg, 0.35), st.fg];
    return <>{now.map((b, i) => { if (!b) return null; const c = cols[Math.floor(random(`c${i}${st.seed}`) * 4)]; return <div key={i} style={{position: 'absolute', left: b.x - size / 2, top: b.y - size / 2, width: size, height: size, borderRadius: size * 0.24, rotate: `${b.a}rad`, background: c, color: readable(c), display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: st.font, fontWeight: 900, fontSize: size * 0.66, boxShadow: 'inset 0 -6px 0 rgba(0,0,0,.18)'}}>{sc.symbol}</div>; })}
      <div style={{position: 'absolute', left: 80, top: 225, width: 920, display: 'flex', flexDirection: 'column', gap: 6, filter: `drop-shadow(0 0 22px ${st.bg})`}}><Kicker text={sc.label} center /><Num w={920} h={350} max={320} center color={st.fg} />{caption(920, 150, 68, true)}</div>
      <Sfx n="rattle" at={8} /><Sfx n="ding" at={land} v={0.3} /><Captions sc={sc} /></>;
  }
  if (visual === 'grid') {
    const cols = count <= 30 ? 6 : count <= 60 ? 10 : count <= 100 ? 10 : 14, rows = Math.ceil(count / cols), gap = 14, cell = (856 - gap * (cols - 1)) / cols, h = Math.min(cell, (560 - gap * (rows - 1)) / rows), on = sc.tone === 'bad' ? st.bad : st.acc;
    const nw = Math.min(480, measure(fmt(target), st.num, 400, 290) + 10), q = pop(f, 2, 17);
    return <><Stage dur={frames} gap={30}><Kicker text={sc.label} />
      <div style={{display: 'flex', alignItems: 'center', gap: 36}}><Num w={nw} h={330} max={290} />{caption(920 - nw - 36, 300, 76)}</div>
      <Card p={q} style={{padding: 30, scale: String(0.9 + 0.1 * q)}}><div style={{display: 'grid', gridTemplateColumns: `repeat(${cols}, 1fr)`, gap}}>{Array.from({length: count}, (_, i) => { const lit = n >= target || n > Math.floor(random(`g${i}${st.seed}`) * count) + 1; return <div key={i} style={{height: h, borderRadius: Math.min(16, h * 0.24), background: lit ? on : st.line, scale: lit ? '1' : '0.8'}} />; })}</div></Card></Stage>
      <Sfx n="rattle" at={start} v={0.35} /><Sfx n="ding" at={land} v={0.25} /><Captions sc={sc} /></>;
  }
  if (visual === 'ring') {
    const R = 300, C = 2 * Math.PI * R;
    return <><Stage dur={frames} gap={40}><Kicker text={sc.label} center />
      <div style={{position: 'relative', width: 700, height: 700, margin: '0 auto', flexShrink: 0}}><svg width={700} height={700} style={{rotate: '-90deg'}}><circle cx={350} cy={350} r={R} fill="none" stroke={st.line} strokeWidth={62} /><circle cx={350} cy={350} r={R} fill="none" stroke={sc.tone === 'bad' ? st.bad : st.acc} strokeWidth={62} opacity={n > 0.4 ? 1 : 0} strokeLinecap="round" strokeDasharray={`${(C * Math.max(0.1, n)) / 100} ${C}`} /></svg>
        <div style={{position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center'}}><Num w={440} h={300} max={230} center color={st.fg} /></div></div>{caption(920, 200, 82, true)}</Stage>
      <Sfx n="rise" at={start} v={0.35} /><Sfx n="ding" at={land} v={0.3} /><Captions sc={sc} /></>;
  }
  return <>{[0, 1, 2].map((i) => { const a = interpolate(f, [land + i * 5, land + 26 + i * 5], [0, 1], clamp); return a > 0 && a < 1 ? <div key={i} style={{position: 'absolute', left: 540 - a * 760, top: 660 - a * 760, width: a * 1520, height: a * 1520, borderRadius: '50%', border: `6px solid ${alpha(st.acc, 0.5 * (1 - a))}`}} /> : null; })}
    <Stage dur={frames} gap={34}><Kicker text={sc.label} /><Num w={920} h={520} max={460} />
    <div style={{height: 16, borderRadius: 8, background: st.fg, width: 920 * interpolate(f, [start, land], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)})}} />{caption(920, 330, 100)}</Stage>
    <Sfx n="rise" at={start} v={0.35} /><Sfx n="thud" at={land} /><Captions sc={sc} /></>;
};

/* ---------- text ---------- */
const CODE = [62, 84, 48, 70, 90, 56, 78, 40, 66, 82], WEAK = [2, 5, 8];
const TextScene: React.FC<S> = ({sc, frames, visual}) => {
  const st = useStyle(), f = useCurrentFrame(), title = sc.title ?? '';
  if (visual === 'scan') {
    const from = Math.round(LEAD + sc.dur * FPS * 0.42), scan = interpolate(f, [from, from + 66], [0, 1], {...clamp, easing: Easing.inOut(Easing.quad)}), q = pop(f, 10, 17), found = WEAK.filter((w) => scan > (w + 0.5) / 10).length;
    return <><Stage dur={frames} gap={44}><Fit text={title} w={920} h={230} max={104} at={0} />
      <Card p={q} style={{height: 800, position: 'relative', overflow: 'hidden', translate: `0px ${(1 - q) * 160}px`}}>
        <div style={{height: 84, borderBottom: `3px solid ${st.line}`, display: 'flex', alignItems: 'center', padding: '0 32px', justifyContent: 'space-between', fontFamily: st.mono, fontSize: 32, color: st.mut}}><span>{sc.file ?? 'your_software.c'}</span><span style={{color: found ? st.bad : st.mut}}>{found} weak spot{found === 1 ? '' : 's'}</span></div>
        {CODE.map((w, i) => { const hit = WEAK.includes(i) && scan > (i + 0.5) / 10; return <div key={i} style={{position: 'absolute', top: 106 + i * 67, left: 32, right: 32, height: 54, display: 'flex', alignItems: 'center', gap: 26, borderRadius: 12, background: hit ? alpha(st.bad, 0.2) : 'transparent'}}><span style={{fontFamily: st.mono, fontSize: 28, color: st.mut, width: 44, textAlign: 'right'}}>{i + 1}</span><div style={{height: 20, width: `${w * 0.72}%`, borderRadius: 10, background: hit ? st.bad : st.dim}} />{hit && <span style={{fontFamily: st.font, fontWeight: 900, color: st.bad, fontSize: 40}}>!</span>}</div>; })}
        {scan > 0 && scan < 1 && <div style={{position: 'absolute', left: 0, right: 0, top: 96 + scan * 680, height: 6, background: st.acc, boxShadow: `0 0 50px 12px ${alpha(st.acc, 0.55)}`}} />}</Card></Stage>
      <Sfx n="scan" at={from} v={0.3} /><Captions sc={sc} /></>;
  }
  if (visual === 'access' && sc.rows?.length) {
    const rows = sc.rows.slice(0, 5), c = cues(sc, rows.map((r) => r.text), LEAD + 20), t0 = parts(title.replace(/\*/g, '')).length > 1 ? cues(sc, sentences(title)) : [0], icon = sc.icon, land = (t0[1] ?? 6) + 2;
    const shake = f > land ? Math.sin((f - land) * 2.4) * 14 * Math.exp(-(f - land) / 6) : 0, q = pop(f, 2, 15);
    const words = sentences(title).flatMap((s, i) => s.replace(/\*/g, '').split(/\s+/).filter(Boolean).map((_, k) => Math.max(0, t0[Math.min(i, t0.length - 1)] - 4) + k * 1.5));
    return <><Stage dur={frames} gap={34}><Fit text={title} w={920} h={icon ? 250 : 380} max={120} starts={words} />
      {icon && <div style={{display: 'flex', justifyContent: 'center', translate: `${shake}px 0px`, scale: String(0.7 + 0.3 * q)}}>{icon === 'lock' ? <Lock size={300} color={st.acc} hole={st.bg} open={Math.max(0, 1 - pop(f, land, 15))} /> : <Icon name={icon} size={300} color={st.acc} hole={st.bg} draw={pop(f, 4, 30)} />}</div>}
      <div style={{display: 'flex', flexDirection: 'column', gap: 20}}>{rows.map((r, i) => { const x = pop(f, c[i], 15); return <Card key={i} p={x} border={r.ok ? undefined : st.bad} style={{height: 122, display: 'flex', alignItems: 'center', gap: 34, padding: '0 42px', translate: `${(1 - x) * (i % 2 ? -1 : 1) * 260}px 0px`}}><Tick ok={r.ok} /><Fit text={r.text} w={720} h={100} max={56} weight={800} at={c[i] - 10} stagger={0} plain /></Card>; })}</div></Stage>
      {icon && <Sfx n="thud" at={land} v={0.6} />}{c.map((x, i) => <Sfx key={i} n="tick" at={x} />)}<Captions sc={sc} /></>;
  }
  const bodyAt = sc.body ? Math.max(12, Math.min(cues(sc, [sc.body.split(' ').slice(0, 5).join(' ')], LEAD + 22)[0], LEAD + sc.dur * FPS * 0.5)) : 0, q = pop(f, bodyAt, 17), d = interpolate(f, [2, 30], [0, 1], clamp);
  return <><Stage dur={frames} gap={54}>
    {sc.icon && <div style={{width: 250, height: 250, borderRadius: 60, background: st.acc, display: 'flex', alignItems: 'center', justifyContent: 'center', scale: String(pop(f, 0, 12)), rotate: `${Math.sin(f / 22) * 3}deg`}}><Icon name={sc.icon} size={156} color={st.onAcc} hole={st.acc} draw={d} /></div>}
    <Fit text={title} w={920} h={sc.icon ? 440 : 620} max={sc.body ? 124 : 150} at={0} />
    {sc.body && <Card p={q} style={{display: 'flex', overflow: 'hidden', translate: `0px ${(1 - q) * 90}px`}}><div style={{width: 16, background: st.acc, flexShrink: 0, scale: `1 ${q}`, transformOrigin: 'top'}} /><div style={{padding: '40px 40px'}}><Fit text={sc.body} w={818} h={250} max={62} weight={600} font={st.body} at={bodyAt} stagger={1} lh={1.25} plain /></div></Card>}</Stage>
    <Sfx n="thud" at={0} v={0.35} />{sc.body && <Sfx n="tick" at={bodyAt} />}<Captions sc={sc} /></>;
};

/* ---------- bars ---------- */
const Bars: React.FC<S> = ({sc, frames, visual}) => {
  const st = useStyle(), f = useCurrentFrame(), bars = (sc.bars ?? []).slice(0, 4), c = cues(sc, bars.map((b) => `${b.label} ${b.value}`), LEAD + 10);
  const grow = (i: number) => interpolate(f, [c[i], c[i] + 26], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)}), frac = (i: number) => Math.min(1, Math.max(0, bars[i].frac ?? 1));
  const sfx = c.map((x, i) => <Sfx key={i} n="rise" at={x} v={0.28} />);
  if (visual === 'columns') {
    const cw = (920 - 34 * (bars.length - 1)) / bars.length, H = 610;
    return <><Stage dur={frames} gap={50}><Fit text={sc.title ?? ''} w={920} h={240} max={98} /><div style={{display: 'flex', gap: 34, alignItems: 'flex-end', height: H + 150}}>{bars.map((b, i) => { const g = grow(i), col = st.safe(b.color); return <div key={i} style={{width: cw, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 16, opacity: interpolate(f, [4 + i * 4, 12 + i * 4], [0, 1], clamp)}}>
      <Fit text={b.value} w={cw} h={90} max={78} at={c[i]} stagger={0} color={b.color ? col : st.accText} align="center" plain /><div style={{width: '100%', height: Math.max(20, (H - 20) * frac(i) * g), borderRadius: 26, background: g > 0 ? col : st.line}} /><Fit text={b.label} w={cw} h={60} max={44} weight={700} at={4 + i * 4} stagger={0} align="center" color={st.mut} plain /></div>; })}</div></Stage>{sfx}<Captions sc={sc} /></>;
  }
  return <><Stage dur={frames} gap={56}><Fit text={sc.title ?? ''} w={920} h={260} max={104} />{bars.map((b, i) => { const g = grow(i), col = st.safe(b.color); return <div key={i} style={{opacity: interpolate(f, [4 + i * 4, 12 + i * 4], [0, 1], clamp)}}>
    <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', marginBottom: 16}}><Fit text={b.label} w={500} h={64} max={52} weight={700} at={4 + i * 4} stagger={0} plain /><div style={{display: 'flex', justifyContent: 'flex-end', width: 400}}><span style={{fontFamily: st.font, fontWeight: 900, letterSpacing: '-0.03em', color: b.color ? col : st.accText, opacity: interpolate(f, [c[i], c[i] + 6], [0, 1], clamp), whiteSpace: 'nowrap', fontSize: Math.min(72, (72 * 390) / measure(b.value, st.font, 900, 72))}}>{b.value}</span></div></div>
    <div style={{height: 74, borderRadius: 24, background: st.line, overflow: 'hidden'}}><div style={{height: '100%', borderRadius: 24, background: col, width: `${Math.max(3, 100 * frac(i)) * g}%`}} /></div></div>; })}</Stage>{sfx}<Captions sc={sc} /></>;
};

/* ---------- compare ---------- */
const Compare: React.FC<S> = ({sc, frames, visual}) => {
  const st = useStyle(), f = useCurrentFrame(), l = sc.left!, r = sc.right!, c = cues(sc, [`${l.label} ${l.value}`, `${r.label} ${r.value}`]);
  const a = pop(f, Math.min(c[0], 10), 15), b = pop(f, c[1], 12), stack = visual === 'stack', W = stack ? 920 : 443, H = stack ? 330 : 520, iw = W - 80;
  const side = (s: {label: string; value: string}, p: number, hot: boolean, from: number) => <Card p={p} hot={hot} style={{width: W, height: H, boxSizing: 'border-box', padding: 37, display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 14, scale: String(0.8 + 0.2 * p), translate: stack ? `0px ${(1 - p) * from}px` : `${(1 - p) * from}px 0px`}}>
    <Fit text={s.label} w={iw} h={110} max={50} weight={700} at={-20} stagger={0} color={hot ? st.onAcc : st.mut} plain align={stack ? 'left' : 'center'} />
    <div style={{fontFamily: st.num, lineHeight: 1.15, whiteSpace: 'nowrap', textAlign: stack ? 'left' : 'center', fontSize: Math.min(stack ? 170 : 210, (200 * iw) / measure(s.value, st.num, 400, 200)), color: hot ? st.onAcc : st.fg}}>{s.value}</div></Card>;
  return <><Stage dur={frames} gap={46}>{sc.title && <Fit text={sc.title} w={920} h={200} max={92} />}<div style={{display: 'flex', flexDirection: stack ? 'column' : 'row', gap: 34, position: 'relative'}}>{side(l, a, false, -120)}{side(r, b, true, 120)}
    <div style={{position: 'absolute', left: 460 - 52, top: stack ? H + 17 - 52 : H / 2 - 52, width: 104, height: 104, borderRadius: 52, background: st.fg, border: `10px solid ${st.bg}`, boxSizing: 'border-box', display: 'flex', alignItems: 'center', justifyContent: 'center', scale: String(b)}}><svg width={50} height={50} viewBox="0 0 24 24" fill="none" stroke={st.bg} strokeWidth={4} strokeLinecap="round" strokeLinejoin="round" style={{rotate: stack ? '90deg' : '0deg'}}><path d="M4 12h16M13 5l7 7-7 7" /></svg></div></div>
    {sc.caption && <Fit text={sc.caption} w={920} h={230} max={84} at={c[1] + 10} align={stack ? 'left' : 'center'} />}</Stage><Sfx n="thud" at={Math.min(c[0], 10)} v={0.4} /><Sfx n="thud" at={c[1]} v={0.6} /><Captions sc={sc} /></>;
};

/* ---------- steps ---------- */
const Steps: React.FC<S> = ({sc, frames}) => {
  const st = useStyle(), f = useCurrentFrame(), items = (sc.items ?? []).slice(0, 5), c = cues(sc, items, LEAD + 14), H = Math.min(200, (820 - 24 * (items.length - 1)) / items.length);
  let now = 0; c.forEach((x, i) => { if (f >= x) now = i; });
  return <><Stage dur={frames} gap={44}><Fit text={sc.title ?? ''} w={920} h={240} max={104} /><div style={{display: 'flex', flexDirection: 'column', gap: 24}}>{items.map((t, i) => { const q = pop(f, c[i], 15), on = i === now && f >= c[i]; return <Card key={i} p={q} border={on ? st.acc : undefined} style={{height: H, boxSizing: 'border-box', display: 'flex', alignItems: 'center', gap: 32, padding: '0 28px', translate: `${(1 - q) * 240}px 0px`}}>
    <div style={{width: H * 0.6, height: H * 0.6, borderRadius: H * 0.17, flexShrink: 0, background: on ? st.acc : st.line, color: on ? st.onAcc : st.fg, fontFamily: st.num, fontSize: H * 0.4, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>{i + 1}</div><Fit text={t} w={920 - 62 - 32 - H * 0.6} h={H - 36} max={64} weight={800} at={c[i] - 8} stagger={0} /></Card>; })}</div></Stage>{c.map((x, i) => <Sfx key={i} n="tick" at={x} />)}<Captions sc={sc} /></>;
};

/* ---------- question ---------- */
export const optionsOf = (sc: SceneSpec): string[] | null => {
  if (sc.options?.length === 2) return sc.options;
  const m = (sc.cta ?? '').match(/\b([A-Z0-9][A-Z0-9']*(?: [A-Z0-9][A-Z0-9']*)*) or ([A-Z0-9][A-Z0-9']*(?: [A-Z0-9][A-Z0-9']*)*)\b/);
  return m ? [m[1], m[2]] : null;
};
const Question: React.FC<S> = ({sc, frames}) => {
  const st = useStyle(), f = useCurrentFrame(), opt = optionsOf(sc), hasDis = !!sc.disclaimer;
  const c = opt ? cues(sc, opt, LEAD + 20) : [Math.round(sc.dur * FPS * 0.5)], a0 = Math.min(c[0], 30), a1 = opt ? Math.max(a0 + 8, Math.min(c[1], 56)) : 0;
  const cta = pop(f, Math.round(LEAD + sc.dur * FPS * 0.6), 16), known = opt?.every((o) => ['LOCK', 'OPEN'].includes(o.toUpperCase()));
  const same = opt ? Math.min(...opt.map((o) => fit(o, {w: 370, h: 260, max: 126, font: st.num, weight: 400}).size)) : 0;
  return <><Stage dur={frames} gap={50}><Fit text={sc.text ?? ''} w={920} h={opt ? 430 : 640} max={opt ? 118 : 160} at={0} />
    {opt ? <div style={{display: 'flex', gap: 40}}>{opt.map((o, k) => { const s = k ? a1 : a0, q = pop(f, s, 13); return <Card key={k} p={q} hot={k === 1} border={k ? st.acc : st.fg} style={{width: 440, height: known ? 530 : 400, boxSizing: 'border-box', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 22, scale: String(0.5 + 0.5 * q), rotate: `${f > s + 20 ? Math.sin((f - s - 20) / 9 + k * 3.1) * 1.5 : 0}deg`}}>
      {known && <Lock size={230} color={k ? st.onAcc : st.fg} hole={k ? st.acc : st.card} open={o.toUpperCase() === 'OPEN' ? pop(f, s + 6, 12) : 0} />}<Fit text={o} w={370} h={270} max={same} font={st.num} weight={400} at={s - 10} stagger={0} align="center" color={k ? st.onAcc : st.fg} plain lh={1.12} /></Card>; })}</div>
      : <div style={{display: 'flex', alignItems: 'center', gap: 30, scale: String(0.7 + 0.3 * cta), transformOrigin: 'left', opacity: cta}}><Icon name="chat" size={120} color={st.acc} hole={st.bg} draw={1} /><Fit text={sc.cta ?? 'Tell me below'} w={760} h={150} max={70} weight={800} at={-20} plain /></div>}
    {opt && <div style={{opacity: cta}}><Fit text={sc.cta ?? 'Comment your answer'} w={920} h={64} max={50} weight={700} at={-20} color={st.mut} align="center" plain /></div>}</Stage>
    {hasDis && <div style={{position: 'absolute', top: 1322, left: 80, width: 920, textAlign: 'center', fontFamily: st.body, fontWeight: 500, fontSize: 32, color: st.mut}}>{sc.disclaimer}</div>}
    <Sfx n="tick" at={a0} />{opt && <Sfx n="tick" at={a1} />}<Captions sc={sc} /></>;
};

export const SCENES: Record<SceneSpec['type'], React.FC<S>> = {hook: Hook, number: NumberScene, text: TextScene, bars: Bars, compare: Compare, steps: Steps, question: Question};
