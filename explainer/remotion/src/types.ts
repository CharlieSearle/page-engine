export type Word = {w: string; s: number; e: number};
export type Bar = {label: string; value: string; frac?: number; color?: string};
export type SceneSpec = {
  type: 'hook' | 'number' | 'text' | 'bars' | 'compare' | 'steps' | 'question';
  say: string; dur: number; words: Word[]; audio: string;
  visual?: string; icon?: string; tone?: 'bad' | 'good'; symbol?: string;
  text?: string; title?: string; body?: string; label?: string; caption?: string;
  number?: number; prefix?: string; suffix?: string;
  bars?: Bar[]; left?: {label: string; value: string}; right?: {label: string; value: string};
  items?: string[]; rows?: {text: string; ok: boolean}[]; file?: string;
  cta?: string; options?: string[]; disclaimer?: string | null;
};
export type Theme = {bg: string; fg: string; accent: string; muted: string; font?: string; body_font?: string; number_font?: string; scene_colours?: {bg: string; fg: string; accent: string}[]};
export type Props = {theme: Theme; seed: number; scenes: SceneSpec[]};
