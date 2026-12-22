import React from 'react';
import {AbsoluteFill, Easing, Sequence, staticFile} from 'remotion';
import {Audio} from '@remotion/media';
import {TransitionSeries, linearTiming} from '@remotion/transitions';
import {slide} from '@remotion/transitions/slide';
import {wipe} from '@remotion/transitions/wipe';
import {FPS, LEAD, StyleCtx, TRANS, makeStyle} from './theme';
import {SCENES, chooseVisual} from './scenes';
import {Bg, Sfx} from './ui';
import type {Props} from './types';

export const plan = (p: Props) => {
  const last = p.scenes.length - 1;
  const frames = p.scenes.map((s, i) => Math.ceil(s.dur * FPS) + LEAD + (i === last ? 48 : TRANS + 4));
  const used = new Set<string>();
  const visuals = p.scenes.map((s, i) => { const v = chooseVisual(s, i, p.seed, used); used.add(v); return v; });
  return {frames, visuals, total: frames.reduce((a, b) => a + b, 0) - TRANS * Math.max(0, last)};
};
export const Video: React.FC<Props> = (p) => {
  const styles = React.useMemo(() => p.scenes.map((_, i) => { const c = p.theme.scene_colours; return makeStyle(c?.length ? {...p.theme, ...c[i % c.length], muted: c[i % c.length].fg} : p.theme, p.seed); }), [p]), st = styles[0] ?? makeStyle(p.theme, p.seed), {frames, visuals} = React.useMemo(() => plan(p), [p]);
  const move = (i: number) => { const k = (i + st.moves) % 3; return k === 0 ? slide({direction: 'from-bottom'}) : k === 1 ? slide({direction: 'from-right'}) : wipe({direction: 'from-left'}); };
  return (
      <AbsoluteFill style={{background: st.bg}}>
        <TransitionSeries>
          {p.scenes.flatMap((sc, i) => {
            const View = SCENES[sc.type];
            if (!View) throw new Error(`Unknown scene type: ${sc.type}`);
            return [
              <TransitionSeries.Sequence key={i} durationInFrames={frames[i]}>
                <StyleCtx.Provider value={styles[i]}><AbsoluteFill style={{isolation: 'isolate'}}><Bg /><View sc={sc} frames={frames[i]} visual={visuals[i]} />
                  <Sequence from={LEAD} layout="none"><Audio src={staticFile(sc.audio)} /></Sequence>{i > 0 && <Sfx n="whoosh" at={0} v={0.22} />}</AbsoluteFill></StyleCtx.Provider>
              </TransitionSeries.Sequence>,
              i < p.scenes.length - 1 ? <TransitionSeries.Transition key={`t${i}`} presentation={move(i) as never} timing={linearTiming({durationInFrames: TRANS, easing: Easing.bezier(0.7, 0, 0.2, 1)})} /> : null,
            ];
          })}
        </TransitionSeries>
      </AbsoluteFill>
  );
};
